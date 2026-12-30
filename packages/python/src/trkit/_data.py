"""Loader for the normative data files -- spec/05-data.md.

Data ships inside the package (`trkit/data/`), copied from the repository root
by `tools/sync_data.py` and hash-pinned by `data/MANIFEST.json`.
"""

from __future__ import annotations

import copy
import json
import tomllib
import warnings
from functools import cache
from pathlib import Path
from typing import Any

from ._unicode import SPEC_VERSION

__all__ = [
    "data_path",
    "exceptions",
    "letters",
    "abbreviations",
    "stopwords",
    "load_exceptions",
    "data_manifest",
]

# spec 05 section 8 -- abuse guards.
MAX_DATA_BYTES = 2 * 1024 * 1024
MAX_KEYS = 100_000


class DataError(RuntimeError):
    """Raised when a data file is missing, malformed or fails a guard."""


def data_path() -> Path:
    return Path(__file__).resolve().parent / "data"


def _read_toml(name: str) -> dict[str, Any]:
    path = data_path() / name
    if not path.exists():
        raise DataError(f"missing data file: {name}")
    size = path.stat().st_size
    if size > MAX_DATA_BYTES:
        raise DataError(f"{name} exceeds {MAX_DATA_BYTES} bytes ({size})")
    with path.open("rb") as fh:
        doc = tomllib.load(fh)
    if "schema" not in doc:
        # spec 05 section 8: a missing schema field means a version mismatch.
        raise DataError(f"{name}: missing 'schema' field (version mismatch)")
    if doc.get("spec") not in (None, SPEC_VERSION):
        warnings.warn(
            f"{name}: spec {doc.get('spec')!r} != port spec {SPEC_VERSION!r}",
            stacklevel=2,
        )
    return doc


def _check_keys(doc: dict[str, Any], name: str) -> None:
    count = sum(len(v) for v in doc.values() if isinstance(v, dict))
    count += sum(len(v) for v in doc.values() if isinstance(v, list))
    if count > MAX_KEYS:
        raise DataError(f"{name}: {count} keys exceeds the {MAX_KEYS} limit")


@cache
def _cached(name: str) -> dict[str, Any]:
    doc = _read_toml(name)
    _check_keys(doc, name)
    return doc


def exception_table() -> dict[str, Any]:
    """The live table; callers outside the package get a copy from `exceptions()`."""
    return _cached("exceptions.toml")


def exceptions() -> dict[str, Any]:
    """Dictionary exceptions: `words`, `softening_exempt`, `no_buffer`, ... (a copy)."""
    return copy.deepcopy(exception_table())


def letters() -> dict[str, str]:
    """Turkish letter names, e.g. `Ç` -> `çe`."""
    return dict(_cached("letters.toml").get("letter", {}))


def abbreviations() -> dict[str, str]:
    """Known abbreviation readings, e.g. `TBMM` -> `te be me me`."""
    return dict(_cached("abbreviations.toml").get("abbr", {}))


def stopwords() -> list[str]:
    """Search stopwords, stored already folded to ASCII."""
    return list(_cached("stopwords.tr.toml").get("list", []))


def load_exceptions(overrides: dict[str, Any]) -> dict[str, Any]:
    """Return a copy of the exception table merged with caller overrides.

    `tomllib` is read-only, so users who need runtime edits get a copy back
    instead of mutating the packaged file.
    """
    merged = exceptions()
    for section, values in overrides.items():
        if isinstance(values, dict) and isinstance(merged.get(section), dict):
            merged[section].update(values)
        else:
            merged[section] = values
    return merged


def data_manifest() -> dict[str, Any]:
    """Parsed `MANIFEST.json` (packaged copy)."""
    path = data_path() / "MANIFEST.json"
    if not path.exists():
        raise DataError("missing MANIFEST.json")
    manifest: dict[str, Any] = json.loads(path.read_text(encoding="utf-8"))
    return manifest