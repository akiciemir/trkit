"""Turkish-aware casing -- spec/01-case.md.

Every function is pure, NFC-normalises its input first and returns "" for "".
Implementation order is fixed by the spec: NFC -> Turkish table -> stdlib.
"""

from __future__ import annotations

import unicodedata

from ._unicode import check_str, nfc

__all__ = ["lower", "upper", "title", "APOSTROPHES"]

# spec 01 section 2.6 -- the apostrophe set title() collapses to U+0027.
APOSTROPHES = frozenset("'\u2019\u02bc\u2018\u00b4`")

# spec 01 section 2.2 -- the only four code points with a non-standard mapping.
_L_I_LOWER = "\u0131"  # I  -> ı
_L_I_UPPER = "\u0130"  # i  -> İ
_L_DOTLESS_UPPER = "I"  # ı -> I

_I_DOTTED = "i\u0307"
_DOT_ABOVE = "\u0307"


def _nfc_tr(s: str) -> str:
    """NFC, plus the composition NFC deliberately skips.

    U+0130 sits on Unicode's composition exclusion list, so NFC does NOT
    recompose "i" + U+0307 back into "İ". Turkish text arrives decomposed all
    the time, so trkit performs that one composition itself and drops any stray
    U+0307 afterwards -- in Turkish no casing output ever keeps the dot above.
    """
    return nfc(s).replace(_I_DOTTED, _L_I_UPPER)


def lower(s: str) -> str:
    """`I` -> `ı`, `İ` -> `i`, everything else -> standard lower().

    The two code points are rewritten *before* `str.lower()` so the stdlib keeps
    its context-sensitive behaviour for every other script (Greek final sigma).
    """
    s = check_str(s, "lower")
    if not s:
        return ""
    out = _nfc_tr(s).replace("I", _L_I_LOWER).replace(_L_I_UPPER, "i").lower()
    # spec 01 section 2.7: dropping U+0307 can expose a composable pair
    return nfc(out.replace(_DOT_ABOVE, ""))


def upper(s: str) -> str:
    """`i` -> `İ`, `ı` -> `I`, everything else -> standard upper()."""
    s = check_str(s, "upper")
    if not s:
        return ""
    # spec 01 P4 holds by construction: upper works on lower's output
    out = lower(s).replace("i", _L_I_UPPER).replace(_L_DOTLESS_UPPER, "I").upper()
    return nfc(out.replace(_DOT_ABOVE, ""))


def _upper1(c: str) -> str:
    """Uppercase exactly one character using the Turkish table."""
    if c == "i":
        return _L_I_UPPER
    if c == "\u0131":
        return "I"
    return c.upper()


def title(s: str) -> str:
    """Title-case that does not uppercase after an apostrophe or a digit.

    `"ankara'nın kitapları"` -> `"Ankara'nın Kitapları"`.
    """
    s = check_str(s, "title")
    if not s:
        return ""

    out: list[str] = []
    at_start = True  # START in the spec pseudo-code
    for c in _nfc_tr(s):
        if c in APOSTROPHES:
            out.append("'")
            at_start = False
            continue
        if c == _DOT_ABOVE:
            continue
        if unicodedata.category(c).startswith("M"):
            out.append(c)  # a combining mark belongs to the letter before it
            continue
        if not c.isalpha():
            out.append(c)
            at_start = not c.isdigit()
            continue
        if at_start:
            out.append(_upper1(c))
            at_start = False
        else:
            out.append(c)
    return nfc("".join(out))