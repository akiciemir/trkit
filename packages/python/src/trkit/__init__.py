"""trkit -- Turkish text hygiene for programmers.

Spec 1.0.0 / Unicode 16.0.0. Zero runtime dependencies.

    >>> import trkit
    >>> trkit.lower("ISPARTA")
    'ısparta'
    >>> trkit.title("ankara'nın kitapları")
    "Ankara'nın Kitapları"
    >>> trkit.slug("Çığlık Şöleni 2026!")
    'ciglik-soleni-2026'
"""

from __future__ import annotations

from ._case import APOSTROPHES, lower, title, upper
from ._data import (
    abbreviations,
    data_manifest,
    data_path,
    exceptions,
    letters,
    load_exceptions,
    stopwords,
)
from ._deasciify import deasciify
from ._normalize import casefold, clean, fix_mojibake, fold, normalize, slug
from ._numbers import numwords
from ._search import meilisearch_preset, search_key, search_tokens, stem_f5
from ._stem import stem
from ._suffix import SUFFIX_KINDS, canonical_kind, suffix
from ._tokenize import tokenize
from ._unicode import nfc, nfd, spec_version, unicode_version

__spec_version__ = spec_version()

__version__ = "0.5.0"

__all__ = [
    # case
    "lower",
    "upper",
    "title",
    "APOSTROPHES",
    # normalize
    "nfc",
    "nfd",
    "clean",
    "normalize",
    "fold",
    "casefold",
    "slug",
    "fix_mojibake",
    # search
    "search_key",
    "stem_f5",
    "search_tokens",
    "meilisearch_preset",
    # text
    "tokenize",
    "stem",
    "deasciify",
    # suffix
    "suffix",
    "canonical_kind",
    "SUFFIX_KINDS",
    "numwords",
    # data
    "exceptions",
    "letters",
    "abbreviations",
    "stopwords",
    "load_exceptions",
    "data_path",
    "data_manifest",
    # meta
    "spec_version",
    "unicode_version",
    "__spec_version__",
    "__version__",
]