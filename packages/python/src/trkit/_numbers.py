"""Turkish number readings -- spec 03 section 9.

`numwords(n)` returns the reading a Turkish speaker would use; the `suffix`
module only needs its last word to pick the vowel harmony.
"""

from __future__ import annotations

import re

__all__ = ["numwords", "MAX_NUMBER"]

MAX_NUMBER = 999_999_999

_ONES = (
    "sıfır", "bir", "iki", "üç", "dört", "beş", "altı", "yedi", "sekiz", "dokuz",
)
_TENS = (
    "", "on", "yirmi", "otuz", "kırk", "elli", "altmış", "yetmiş", "seksen", "doksan",
)

_NEGATIVE = "eksi"

_NUMBER = re.compile(r"[+-]?[0-9]+([.,][0-9]+)*")
_GROUPED = re.compile(r"[+-]?[0-9]{1,3}(\.[0-9]{3})+(,[0-9]+)?")


def numwords(n: int | str | float) -> str:
    """`numwords(45) == 'kırk beş'`, `numwords(1000) == 'bin'`.

    Range is 0..999999999 (spec 03 section 9). A float, or a string with a
    decimal part, is read as its **whole** part -- that is what the suffix
    path needs (`"45,5"` -> `"kırk beş"`). Dots between groups of three are
    thousands separators (`"1.000"` -> `"bin"`).
    """
    value = _to_int(n)
    if abs(value) > MAX_NUMBER:
        raise ValueError(f"numwords() supports 0..{MAX_NUMBER}, got {value}")

    if value < 0:
        return f"{_NEGATIVE} {_under_million(-value)}"
    return _under_million(value)


def _to_int(n: int | str | float) -> int:
    if isinstance(n, bool):  # bool is an int subclass; reject it explicitly
        raise TypeError("numwords() expects an int, str or float")
    if isinstance(n, int):
        return n
    if isinstance(n, float):
        return int(n)  # whole part only (spec 03 section 9)
    if isinstance(n, str):
        text = n.strip()
        if not _NUMBER.fullmatch(text):
            raise ValueError(f"numwords() cannot read {n!r} as a number")
        if _GROUPED.fullmatch(text):
            text = text.replace(".", "")
        return int(re.split(r"[.,]", text)[0])
    raise TypeError(f"numwords() expects int, str or float, got {type(n).__name__}")


def _under_thousand(n: int) -> str:
    hundreds, rest = divmod(n, 100)
    if hundreds == 0:
        return _under_hundred(n)
    head = "yüz" if hundreds == 1 else f"{_ONES[hundreds]} yüz"
    return f"{head} {_under_hundred(rest)}" if rest else head


def _under_million(n: int) -> str:
    millions, rest = divmod(n, 1_000_000)
    if millions == 0:
        return _under_thousand_scale(n)
    head = f"{numwords(millions)} milyon"
    return f"{head} {_under_thousand_scale(rest)}" if rest else head


def _under_thousand_scale(n: int) -> str:
    thousands, rest = divmod(n, 1000)
    if thousands == 0:
        return _under_thousand(n)
    head = "bin" if thousands == 1 else f"{numwords(thousands)} bin"
    return f"{head} {_under_thousand(rest)}" if rest else head


def _under_hundred(n: int) -> str:
    tens, ones = divmod(n, 10)
    if tens == 0:
        return _ONES[ones]
    if ones == 0:
        return _TENS[tens]
    return f"{_TENS[tens]} {_ONES[ones]}"