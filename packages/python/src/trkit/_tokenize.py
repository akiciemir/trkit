"""tokenize: split text into word, number and punctuation tokens (spec 07)."""

from __future__ import annotations

import unicodedata

from ._case import APOSTROPHES
from ._unicode import check_str

__all__ = ["tokenize"]

Token = tuple[str, int, int, str]


def _cat(c: str) -> str:
    return unicodedata.category(c)


def _in_run(c: str) -> bool:
    cat = _cat(c)
    return cat[0] in "LMN" or cat == "Cf"


def tokenize(s: str) -> list[Token]:
    """`[(text, start, end, kind)]`, offsets in code points, kind word/number/punct."""
    s = check_str(s, "tokenize")
    out: list[Token] = []
    n, i = len(s), 0
    while i < n:
        c = s[i]
        if c.isspace() or _cat(c) == "Cf":
            i += 1
            continue
        if not _in_run(c):
            out.append((c, i, i + 1, "punct"))
            i += 1
            continue
        j = i + 1
        while j < n:
            c = s[j]
            nxt = s[j + 1] if j + 1 < n else ""
            number_sep = c in ".," and _cat(s[j - 1]) == "Nd" and nxt and _cat(nxt) == "Nd"
            joiner = (
                c in APOSTROPHES and _cat(s[j - 1])[0] in "LMN" and nxt and _cat(nxt)[0] in "LMN"
            )
            if not (_in_run(c) or number_sep or joiner):
                break
            j += 1
        while _cat(s[j - 1]) == "Cf":
            j -= 1
        text = s[i:j]
        head = text
        for k, ch in enumerate(text):
            if ch in APOSTROPHES:
                head = text[:k]
                break
        kind = "word" if any(_cat(ch)[0] == "L" for ch in head) else "number"
        out.append((text, i, j, kind))
        i = j
    return out
