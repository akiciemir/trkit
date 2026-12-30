"""Search helpers -- spec/04-search.md.

One rule: index and query use the SAME function. `search_key` output is pure
ASCII lowercase; apostrophes are kept. `stem_f5` truncates to 5 (known cheap
baseline, not a real stemmer; spec 04 section 3).
"""

from __future__ import annotations

from typing import Any

from ._case import APOSTROPHES, lower
from ._data import stopwords
from ._normalize import fold
from ._unicode import check_str, nfc

__all__ = ["search_key", "stem_f5", "search_tokens", "meilisearch_preset"]

_ASCII_APOSTROPHE = "'"

# Meilisearch preset (spec 04 section 5). Synonyms are a starting point users
# extend; `meilisearch_settings()` per-field suggestions are out of scope here.
_MEILISEARCH_SYNONYMS = {
    "tv": ["televizyon"],
    "telefon": ["cep", "gsm"],
}
_MEILISEARCH_TYPO_DISABLED = ["türkiye", "istanbul"]


def search_key(token: str) -> str:
    """`search_key(t) = fold(lower(NFC(t)))` (spec 04 section 2)."""
    token = check_str(token, "search_key")
    if not token:
        return ""
    return fold(lower(nfc(token)))


def stem_f5(token: str) -> str:
    """First 5 characters of `search_key(token)` (spec 04 section 3)."""
    key = search_key(token)
    return key if len(key) <= 5 else key[:5]


def _is_token_char(ch: str) -> bool:
    return ch.isalnum() or ch in APOSTROPHES or ch == _ASCII_APOSTROPHE


def search_tokens(text: str) -> list[list[str]]:
    """`[(display, key, stem), ...]` (spec 04 section 4).

    Splitting: `[a-z0-9]+`, apostrophes kept (both sides separately
    queryable); empty or single-character tokens are dropped.
    """
    text = check_str(text, "search_tokens")
    if not text:
        return []

    tokens: list[list[str]] = []
    current: list[str] = []
    for ch in nfc(text):
        if _is_token_char(ch):
            current.append(ch)
        elif current:
            _emit(tokens, current)
            current = []
    if current:
        _emit(tokens, current)
    return tokens


def _emit(tokens: list[list[str]], current: list[str]) -> None:
    display = "".join(current).strip("".join(APOSTROPHES | {_ASCII_APOSTROPHE}))
    if len(display) <= 1:
        return
    key = search_key(display)
    tokens.append([display, key, stem_f5(key)])


def meilisearch_preset() -> dict[str, Any]:
    """Dict ready to merge into Meilisearch settings (spec 04 section 5)."""
    return {
        "stopWords": list(stopwords()),
        "synonyms": {k: list(v) for k, v in _MEILISEARCH_SYNONYMS.items()},
        "typoTolerance": {
            "enabled": True,
            "minWordSizeForTypos": {"oneTypo": 5, "twoTypos": 9},
            "disableOnWords": list(_MEILISEARCH_TYPO_DISABLED),
        },
        "separatorToIndex": [_ASCII_APOSTROPHE, "-"],
        "prefixSearch": "last",
    }
