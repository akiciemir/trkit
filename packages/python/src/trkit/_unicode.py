"""Shared Unicode plumbing for the trkit modules.

NFC/NFD live here (not in `_normalize`) so that `case` and `normalize` can both
use them without an import cycle.
"""

from __future__ import annotations

import unicodedata

SPEC_VERSION = "1.0.0"
SPEC_UNICODE_VERSION = "16.0.0"


def unicode_version() -> str:
    """Version of the Unicode tables this interpreter was built with."""
    return unicodedata.unidata_version


def spec_version() -> str:
    """trkit specification version implemented by this port."""
    return SPEC_VERSION


def nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def nfd(s: str) -> str:
    return unicodedata.normalize("NFD", s)


def check_str(s: object, fn: str) -> str:
    """Validate input. The only invalid input is a non-string (spec 00 section 3)."""
    if not isinstance(s, str):
        raise TypeError(f"{fn}() expects str, got {type(s).__name__}")
    return s