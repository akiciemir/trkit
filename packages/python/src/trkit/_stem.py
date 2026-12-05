"""stem: Snowball Turkish stemmer (spec 08), output identical to libstemmer."""

from __future__ import annotations

from ._case import lower
from ._snowball.turkish_stemmer import TurkishStemmer
from ._unicode import check_str

__all__ = ["stem"]


def stem(word: str) -> str:
    """Snowball Turkish stem of one lowercased word: `stem("kitapları") == "kitap"`."""
    word = check_str(word, "stem")
    if not word:
        return ""
    # A fresh stemmer per call: the generated class keeps its cursor state on the instance.
    stemmer = TurkishStemmer()
    stemmer.set_current(lower(word))
    stemmer.stem()
    result: str = stemmer.get_current()
    return result
