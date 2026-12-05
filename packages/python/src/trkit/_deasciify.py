"""deasciify: restore Turkish letters in ASCII-typed text (spec 09).

Deniz Yüret's decision-list method (turkish.el, MIT). Each ASCII c/g/i/o/s/u
is judged by the patterns that match its context; Turkish letters already in
the input are never changed.
"""

from __future__ import annotations

import json
import string
from functools import cache
from typing import Any

from ._data import data_path
from ._unicode import check_str

__all__ = ["deasciify"]

_TOGGLE = {
    "c": "ç", "C": "Ç", "g": "ğ", "G": "Ğ", "i": "ı", "I": "İ",
    "o": "ö", "O": "Ö", "s": "ş", "S": "Ş", "u": "ü", "U": "Ü",
}  # fmt: skip

_LOWER_ASCII = {c: c.lower() for c in string.ascii_letters}
# Right context: every letter as plain lowercase ASCII.
_RIGHT = {
    **_LOWER_ASCII,
    "ç": "c", "Ç": "c", "ğ": "g", "Ğ": "g", "ı": "i", "İ": "i",
    "ö": "o", "Ö": "o", "ş": "s", "Ş": "s", "ü": "u", "Ü": "u",
}  # fmt: skip
# Left context: Turkish letters as uppercase ASCII, the rest lowercase.
_LEFT = {
    **_LOWER_ASCII,
    "ç": "C", "Ç": "C", "ğ": "G", "Ğ": "G", "ı": "I", "İ": "i",
    "ö": "O", "Ö": "O", "ş": "S", "Ş": "S", "ü": "U", "Ü": "U",
}  # fmt: skip


@cache
def _table() -> tuple[int, dict[str, dict[str, int]]]:
    path = data_path() / "json" / "deasciify.json"
    doc: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return int(doc["context_size"]), doc["patterns"]


def _context(chars: list[str], point: int, size: int) -> str:
    s = [" "] * (2 * size + 1)
    s[size] = "X"
    i, index, space = size + 1, point + 1, False
    while i < len(s) and not space and index < len(chars):
        x = _RIGHT.get(chars[index])
        if x is None:
            i, space = i + 1, True
        else:
            s[i], i, space = x, i + 1, False
        index += 1
    s = s[:i]
    i, index, space = size - 1, point - 1, False
    while i >= 0 and index >= 0:
        x = _LEFT.get(chars[index])
        if x is None:
            if not space:
                i, space = i - 1, True
        else:
            s[i], i, space = x, i - 1, False
        index -= 1
    return "".join(s)


def _matches(patterns: dict[str, int], context: str, size: int) -> bool:
    rank = 2 * len(patterns)
    for start in range(size + 1):
        for end in range(size + 1, len(context) + 1):
            r = patterns.get(context[start:end], 0)
            if r and abs(r) < abs(rank):
                rank = r
    return rank > 0


def deasciify(s: str) -> str:
    """Restore Turkish letters: `deasciify("Opusmegi cagristiran") == "Öpüşmeği çağrıştıran"`."""
    s = check_str(s, "deasciify")
    size, table = _table()
    chars = list(s)
    for i, c in enumerate(chars):
        if c not in _TOGGLE:
            continue
        m = _matches(table[c.lower()], _context(chars, i, size), size)
        if m != (c == "I"):
            chars[i] = _TOGGLE[c]
    return "".join(chars)
