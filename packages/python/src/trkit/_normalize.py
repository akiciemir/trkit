"""Cleaning, folding, slugging and mojibake repair -- spec/02-normalize.md."""

from __future__ import annotations

import unicodedata
from typing import Literal

from ._case import lower
from ._unicode import check_str, nfc, nfd

__all__ = [
    "clean",
    "fold",
    "casefold",
    "slug",
    "fix_mojibake",
    "normalize",
]

# Unicode normalisation forms accepted by `clean` / `normalize` / `slug`
# (spec 02 section 6). `None` skips normalisation entirely.
Form = Literal["NFC", "NFD", "NFKC", "NFKD"]

# --- spec 02 section 2.1 -------------------------------------------------
_ZERO_WIDTH = frozenset("\u200b\u200c\u200d\ufeff\u2060")
_DIRECTIONS = frozenset(
    "\u200e\u200f\u202a\u202b\u202c\u202d\u202e\u2066\u2067\u2068\u2069"
)
_SOFT_HYPHEN = "\u00ad"

# --- spec 02 section 2.3 -------------------------------------------------
_PUNCT_MAP = {
    "\u2019": "'",  # right single quote
    "\u02bc": "'",  # modifier letter apostrophe
    "\u2018": "'",  # left single quote
    "\u00b4": "'",  # acute accent
    "`": "'",  # grave accent
    "\u201c": '"',  # left double quote
    "\u201d": '"',  # right double quote
    "\u2013": "-",  # en dash
    "\u2014": "-",  # em dash
    "\u2012": "-",  # figure dash
    "\u2212": "-",  # minus sign
}

# --- spec 02 section 2.2 -------------------------------------------------
_SPACES = frozenset(
    "\u00a0\u1680\u2000\u2001\u2002\u2003\u2004\u2005\u2006\u2007\u2008\u2009"
    "\u200a\u202f\u205f\u3000"
    "\t\n\r\u000b\u000c"
)

# --- spec 02 section 3 ---------------------------------------------------
_FOLD_MAP = {
    "\u00e7": "c",  # ç
    "\u011f": "g",  # ğ
    "\u0131": "i",  # ı
    "\u00f6": "o",  # ö
    "\u015f": "s",  # ş
    "\u00fc": "u",  # ü
    "\u00e2": "a",  # â
    "\u00ee": "i",  # î
    "\u00fb": "u",  # û
    "\u00e9": "e",  # é
    "\u00e8": "e",  # è
    "\u00f1": "n",  # ñ
}

# Latin combining diacritical marks only -- Arabic/Devanagari marks stay.
_LATIN_MARKS = frozenset(chr(cp) for cp in range(0x0300, 0x0370))


def clean(
    s: str,
    *,
    form: Form | None = "NFC",
    collapse_spaces: bool = True,
    trim: bool = True,
    directions: bool = False,
    keep_zwnj: bool = False,
) -> str:
    """Strip invisible characters, unify punctuation, normalise whitespace.

    `directions=False` (default) keeps bidi marks; `keep_zwnj=True` keeps
    U+200C. See the note in spec 02 section 2.1.
    """
    s = check_str(s, "clean")
    if not s:
        return ""

    # 1. Directional marks.
    if directions:
        s = "".join(c for c in s if c not in _DIRECTIONS)
    # 2. Invisible characters: zero width always, ZWNJ only when kept.
    s = "".join(
        c
        for c in s
        if c not in _ZERO_WIDTH or (keep_zwnj and c == "\u200c")
    )
    s = "".join(c for c in s if c != _SOFT_HYPHEN)
    # 3. Unicode normalisation after removals, so a removed character cannot
    #    leave a composable pair behind for a second pass (spec 02 P1).
    if form:
        s = unicodedata.normalize(form, s)
    # 4. Punctuation unification.
    s = "".join(_PUNCT_MAP.get(c, c) for c in s)
    # 5. Whitespace unification.
    s = "".join(" " if c in _SPACES else c for c in s)
    # 6. Collapse and trim.
    if collapse_spaces:
        s = " ".join(s.split())
    if trim:
        s = s.strip()
    return s


def fold(s: str, *, diacritics: bool = False) -> str:
    """Fold to ASCII: `fold(s) = fold_map(lower(NFC(s)))` (spec 02 section 3)."""
    s = lower(s)
    if not s:
        return ""
    if diacritics:
        s = "".join(c for c in nfd(s) if c not in _LATIN_MARKS)
    # spec 02 section 3: folding can expose a composable pair (û + U+0301, o + U+0308),
    # so fold again until nothing changes; a changing pass always composes, so it ends.
    out = _fold_pass(s)
    while (again := _fold_pass(out)) != out:
        out = again
    return out


def _fold_pass(s: str) -> str:
    return nfc("".join(_FOLD_MAP.get(c, c) for c in s))


# Alias so `normalize(fold=True)` can use the spec's option name.
_fold = fold


def casefold(s: str, *, diacritics: bool = False) -> str:
    """Comparison key. Required to be identical to `fold()` (spec 02 section 3.1)."""
    return fold(s, diacritics=diacritics)


def slug(
    s: str,
    *,
    sep: str = "-",
    keep: str = "",
    max_len: int | None = None,
    min_len: int = 1,
    form: Form | None = "NFC",
    collapse_spaces: bool = True,
    trim: bool = True,
    directions: bool = False,
    keep_zwnj: bool = False,
) -> str:
    """URL/ID safe key. Output never contains a Turkish letter.

    Apostrophes are dropped rather than turned into a separator, so
    `İstanbul'da yağmur` -> `istanbulda-yagmur` (spec 02 section 4, example
    table; the Turkish apostrophe marks a suffix and must not split a word).

    The remaining options are `clean()`'s and are applied before folding.
    """
    s = fold(
        clean(
            s,
            form=form,
            collapse_spaces=collapse_spaces,
            trim=trim,
            directions=directions,
            keep_zwnj=keep_zwnj,
        )
    )
    if not s:
        return ""

    keep_set = frozenset(keep)
    out: list[str] = []
    for c in s:
        if c == "'" and c not in keep_set:
            continue
        if ("a" <= c <= "z") or ("0" <= c <= "9") or c in keep_set:
            out.append(c)
        else:
            out.append(sep)

    # collapse runs of separators, then trim the edges.
    collapsed: list[str] = []
    for c in out:
        if c == sep and collapsed and collapsed[-1] == sep:
            continue
        collapsed.append(c)
    result = "".join(collapsed).strip(sep)

    if max_len is not None and len(result) > max_len:
        cut = result.rfind(sep, 0, max_len)
        result = result[:cut] if cut > 0 else result[:max_len]
        result = result.strip(sep)

    return result if len(result) >= min_len else ""


# --- spec 02 section 5 ---------------------------------------------------
# NOTE: `ç` was removed from this set (2026-10-15). Counting it made the most
# common repair impossible: "Ãç" scores 1 and "ç" also scored 1, so the
# strict-decrease rule rejected the fix. `ç` is a core Turkish letter and must
# never be treated as a mojibake marker.
_MOJI_SCORE_CHARS = frozenset("ÂÃÄÅàáâãäåèéêëìíîïðñòóôõö")
_MOJI_ENCODINGS = ("latin-1", "cp1252", "cp1254", "iso-8859-9")


def _moji_score(s: str) -> int:
    return sum(1 for c in s if c in _MOJI_SCORE_CHARS or "\u0080" <= c <= "\u009f")


def _decodable(c: str) -> bool:
    if c.isascii():  # fast path: latin-1 covers all of ASCII
        return True
    return any(_encode(c, enc) is not None for enc in _MOJI_ENCODINGS)


def _encode(s: str, encoding: str) -> bytes | None:
    try:
        return s.encode(encoding)
    except (UnicodeEncodeError, LookupError):
        return None


def _repair_segment(segment: str) -> str:
    best = segment
    best_score = _moji_score(segment)
    for enc in _MOJI_ENCODINGS:
        raw = _encode(segment, enc)
        if raw is None:
            continue
        try:
            candidate = raw.decode("utf-8")
        except UnicodeDecodeError:
            continue
        score = _moji_score(candidate)
        if score < best_score:  # only accepted when the score drops
            best, best_score = candidate, score
    return best


def _repair_pass(s: str) -> str:
    """One decoding pass: split into encodable segments, repair each of them."""
    result: list[str] = []
    segment: list[str] = []
    for c in s:
        if _decodable(c):
            segment.append(c)
            continue
        if segment:
            result.append(_repair_segment("".join(segment)))
            segment.clear()
        result.append(c)
    if segment:
        result.append(_repair_segment("".join(segment)))
    return "".join(result)


def fix_mojibake(s: str) -> str:
    """Undo UTF-8 text that was decoded as latin-1/cp1252/cp1254/iso-8859-9.

    Idempotent: a change is only kept when the mojibake score strictly drops.
    Mixed encodings inside one word are a documented limitation (spec 02 5.5).
    """
    s = check_str(s, "fix_mojibake")
    if not s:
        return ""

    for _ in range(2):  # double-encoded text is at most two passes deep
        candidate = _repair_pass(s)
        if candidate == s:
            break
        s = candidate
    return s


def normalize(
    s: str,
    *,
    form: Form | None = "NFC",
    mojibake: bool = False,
    collapse_spaces: bool = True,
    trim: bool = True,
    fold: bool = False,
    strip_diacritics: bool = False,
    directions: bool = False,
    keep_zwnj: bool = False,
) -> str:
    """Public one-call pipeline (spec 02 section 6).

    `fold` shadows the module-level function inside this scope only; the public
    option name matches the spec (`opts.fold`).
    """
    s = check_str(s, "normalize")
    if not s:
        return ""
    if mojibake:
        s = fix_mojibake(s)
    s = clean(
        s,
        form=form,
        collapse_spaces=collapse_spaces,
        trim=trim,
        directions=directions,
        keep_zwnj=keep_zwnj,
    )
    if fold or strip_diacritics:
        s = _fold(s, diacritics=strip_diacritics)
    return s