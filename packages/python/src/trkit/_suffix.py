"""Turkish noun suffixes -- spec/03-suffix.md.

Noun suffixes only: plural, genitive, cases. No verb conjugation, and no
morphological analyser: rules first, `data/exceptions.toml` wins over them.
"""

from __future__ import annotations

import re
from typing import Any

from ._case import lower, upper
from ._data import abbreviations, exceptions, letters
from ._normalize import fold
from ._numbers import numwords
from ._unicode import check_str

__all__ = ["suffix", "SUFFIX_KINDS", "canonical_kind"]

# spec 03 section 2
SUFFIX_KINDS: dict[str, tuple[str, ...]] = {
    "nom": ("nominal", "isim"),
    "gen": ("genitive", "ilgi", "genel"),
    "dat": ("dative", "yönelme", "hedef"),
    "abl": ("ablative", "ayrilma", "çıkma"),
    "loc": ("locative", "bulunma"),
    "eq": ("equative", "esitlik"),
    "ins": ("instrumental", "arac"),
    "acc": ("accusative", "belirtme", "iyelik"),
    "plur": ("plural", "cogul", "çoğul"),
    "dim": (),
}

_LOOKUP: dict[str, str] = {}
for _canonical, _aliases in SUFFIX_KINDS.items():
    _LOOKUP[_canonical] = _canonical
    for _alias in _aliases:
        _LOOKUP[_alias] = _canonical
del _canonical, _aliases, _alias

# spec 03 section 4 -- vowel harmony
_FRONT_VOWELS = frozenset("eiöüî")
_BACK_VOWELS = frozenset("aıouâû")
_TURKISH_VOWELS = frozenset("aeıioöuüâîû")
_ASCII_VOWELS = frozenset("aeiou")
_FRONT = frozenset("eiöü")   # + circumflex, folded away
_BACK = frozenset("aıou")

# The I of -(n)In and -I: it follows the root's last vowel with a/e lowered
# to ı/i. That single mapping explains every case:
#   at -> atı, top -> topu, ev -> evin, okul -> okulun, İstanbul -> İstanbul'un,
#   kitap -> kitabın, göz -> gözün.
_I_BY_VOWEL = {
    "a": "ı", "e": "i", "ı": "ı", "i": "i",
    "o": "u", "u": "u", "ö": "ü", "ü": "ü",
    "â": "ı", "î": "i", "û": "u",
    "b": "ı", "c": "i", "d": "ı", "f": "ı", "g": "ı", "h": "ı",
    "k": "ı", "l": "ı", "m": "ı", "n": "ı", "p": "ı", "r": "ı",
    "s": "ı", "t": "ı", "v": "ı", "y": "ı", "z": "ı", "j": "ı",
}

# spec 03 section 6 -- consonant softening before a vowel-initial suffix
_SOFTENING = {"p": "b", "ç": "c", "k": "ğ"}
# spec 03 section 7 -- D for -DAn / -DA
_HARD_CONSONANTS = frozenset("fstkçşhp")

_NUMBER_RE = re.compile(r"[+-]?\d+(?:[.,]\d+)*")
_ACRONYM_RE = re.compile(r"^[A-Z]{2,}$")
_PUNCT_EDGES = ".,:;!?"
_PUNCT_INSIDE = re.compile(r"[^A-Za-z]+")


def canonical_kind(kind: str) -> str:
    """Canonical suffix name. An unknown name is an error in every port."""
    if not isinstance(kind, str):
        raise ValueError(f"suffix kind must be a string, got {type(kind).__name__}")
    try:
        return _LOOKUP[kind]
    except KeyError:
        raise ValueError(
            f"unknown suffix kind {kind!r}; expected one of "
            + ", ".join(sorted(SUFFIX_KINDS))
        ) from None


# --- helpers ---------------------------------------------------------------


def _last_vowel(word: str) -> str | None:
    """Last Turkish vowel, then last ASCII vowel, else None (spec 03 section 4)."""
    for ch in reversed(word):
        if ch in _TURKISH_VOWELS:
            return ch
    for ch in reversed(word):
        if ch in _ASCII_VOWELS:
            return ch
    return None


def _is_front(vowel: str) -> bool:
    return vowel in _FRONT_VOWELS or vowel in _FRONT


def _ends_with_vowel(word: str) -> bool:
    return bool(word) and word[-1] in _TURKISH_VOWELS


def _soften(word: str) -> str:
    return word[:-1] + _SOFTENING[word[-1]] if word[-1] in _SOFTENING else word


def _benzeşme(word: str) -> str:
    """D of -DAn / -DA: t after a hard consonant, d otherwise (spec 03 s7)."""
    if not word or _ends_with_vowel(word) or word[-1] not in _TURKISH_VOWELS:
        return "t" if word and word[-1] in _HARD_CONSONANTS else "d"
    return "d"


def _restore_case(form: str, original: str) -> str:
    """Re-apply the input's capitalisation: "Ankara" -> "Ankara'dan"."""
    if original and original[0].isupper() and form:
        return upper(form[0]) + form[1:]
    return form


def _table() -> dict[str, Any]:
    return exceptions()


def _word_entry(table: dict[str, Any], word: str) -> dict[str, str] | None:
    """Look up a word in [words]; accepts Turkish keys and folded keys."""
    entry: dict[str, str] | None = table.get("words", {}).get(word)
    if entry is not None:
        return entry
    folded = fold(word)
    found: dict[str, str] | None = table.get("words", {}).get(folded)
    return found


# --- the engine -------------------------------------------------------------


def suffix(word: str, kind: str, *, apostrophe: bool = True) -> str:
    """`suffix("kitap", "acc")` -> `"kitabı"`.

    `kind` accepts the canonical names and the aliases of spec 03 section 2.
    `apostrophe=False` suppresses the apostrophe (URLs, labels, slugs).
    """
    kind = canonical_kind(kind)
    word = check_str(word, "suffix").strip()
    if not word:
        return ""

    table = _table()

    # 1. repair (spec 03 section 11)
    word = table.get("repair", {}).get(word, word)
    if not word:
        return ""

    original = word
    base = lower(word)
    if not base:
        return ""

    # 2. numbers (spec 03 section 9)
    match = _NUMBER_RE.match(base)
    if match:
        return _number_path(original, match.group(0), word[match.end():], kind,
                            apostrophe, table)

    # 3. acronyms and abbreviations (spec 03 section 10)
    reading = _reading(original)
    if reading:
        return _acronym_path(original, reading[0], kind, apostrophe, table,
                             reading[1])

    # 4. the exception table wins over every rule (spec 05 section 3.1)
    entry = _word_entry(table, base)
    if entry and kind in entry:
        return _restore_case(entry[kind], original)

    return _restore_case(_rule(base, original, kind, apostrophe, table), original)


def _rule(base: str, original: str, kind: str, apostrophe: bool,
          table: dict[str, Any]) -> str:
    vowel = _last_vowel(base)
    if vowel is None:
        return base  # vowel-less token ("trk"): left alone, no error
    front = _is_front(vowel)
    a = "e" if front else "a"

    ends_vowel = _ends_with_vowel(base)
    # spec 03 section 5.1 -- a final ö/ü swallows the buffer and asks for ü
    absorb = front and vowel in "öü"
    # spec 03 section 8: proper nouns take the apostrophe on every suffix.
    mark = "'" if (apostrophe and original[:1].isupper()) else ""

    if kind == "dim":  # spec 03 section 3: acc first (exception table included), then plural
        entry = _word_entry(table, base)
        if entry and "acc" in entry:
            acc = entry["acc"]
        else:
            acc = _rule(base, original, "acc", apostrophe, table)
        return _rule(lower(acc), acc, "plur", apostrophe, table)

    if kind == "nom":
        return base

    if kind == "plur":
        doubled = table.get("double_final", {}).get(base)
        if doubled:
            return _restore_case(doubled, original)
        return f"{base}{mark}l{a}r"

    if kind in ("eq", "ins"):
        return f"{base}{mark}l{a}"

    if kind in ("abl", "loc"):
        # spec 03 section 3 / section 7: -(n)DA(n); no softening
        return f"{base}{mark}{_benzeşme(base)}{a}" + ("n" if kind == "abl" else "")

    # --- gen / dat / acc: vowel-initial suffixes ---------------------------
    # The buffer only appears after a vowel-final root (spec 03 section 5).
    buffer = "" if (absorb or not ends_vowel) else (
        "n" if kind == "gen" else "y" if kind == "dat" else "s"
    )

    exempt = kind in table.get("softening_exempt", {}).get(base, [])
    stem = _soften(base) if (not ends_vowel and not exempt) else base

    i = _I_BY_VOWEL.get(vowel, "i" if front else "ı")

    if kind == "gen":
        return f"{stem}{mark}{buffer}{i}n"
    if kind == "dat":
        return f"{stem}{mark}{buffer}{a}"
    return f"{stem}{mark}{buffer}{i}"  # acc


# --- number path (spec 03 section 9) ----------------------------------------


def _number_path(original: str, core: str, tail: str, kind: str,
                 apostrophe: bool, table: dict[str, Any]) -> str:
    if tail:
        return original  # "6." keeps its punctuation, no suffix
    text = core.replace(".", ",")
    whole = int(text.split(",", 1)[0])
    reading = numwords(whole)
    last = reading.split(" ")[-1]
    piece = _rule(last, last, kind, apostrophe, table)
    # keep only the part the suffix added
    added = piece[len(last):] if piece.startswith(last) else piece
    sign = ""
    body = text
    if body[:1] in "+-":
        sign, body = body[0], body[1:]
    mark = "'" if apostrophe else ""
    return f"{sign}{body}{mark}{added}"


# --- acronym path (spec 03 section 10) -------------------------------------


def _reading(word: str) -> tuple[str, str | None] | None:
    """The reading whose last word decides the vowel harmony, plus an
    optional explicit suffix (spec 03 section 10).

    An explicit entry in abbreviations.toml wins. Otherwise an all-caps
    acronym is read with its **last** letter name, which is all the suffix
    needs: TBMM -> "emme" -> "ye" -> TBMM'ye, NATO -> "o" -> "ya" -> NATO'ya.
    """
    bare = _PUNCT_INSIDE.sub("", word)
    known = abbreviations().get(bare) or abbreviations().get(word)
    override = None
    if isinstance(known, dict):  # {reading = ..., suffix = ...}
        override = known.get("suffix")
        known = known.get("reading")
    if known:
        return str(known), str(override) if override else None
    if _ACRONYM_RE.match(bare):
        last = letters().get(bare[-1])
        if last:
            return last, None
    return None


def _acronym_path(original: str, reading: str, kind: str, apostrophe: bool,
                  table: dict[str, Any], override: str | None = None) -> str:
    if override:
        added = override
    else:
        last = reading.split(" ")[-1]
        if not last:
            return original
        piece = _rule(last, last, kind, apostrophe, table)
        added = piece[len(last):] if piece.startswith(last) else piece
    mark = "'" if apostrophe else ""
    return f"{original}{mark}{added}"
