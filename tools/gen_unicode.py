#!/usr/bin/env python3
"""Generate the NFC/NFD tables for ports without a Unicode normalizer (Go, PHP).

Python's `unicodedata` is the build-time source (Unicode 16.0.0, same version
as the spec). The output is `data/unicode/nfc.json`:

    {
      "version": "16.0.0",
      "decompose": {"<cp>": [<cp>, ...], ...},   # canonical decomposition
      "compose":   {"<cp>,<cp>": <cp>, ...},     # primary composites only
      "ccc":       {"<cp>": <class>, ...},       # canonical combining class
      "lower":     {"<cp>": <cp>, ...},          # simple 1:1 case mappings
      "upper":     {"<cp>": <cp>, ...}
    }

Hangul syllables decompose/compose algorithmically (Unicode chapter 3.12);
the tables leave them out and every port implements the Hangul branch.

JS and Java use their built-in normalizers and do not need this file.
"""

from __future__ import annotations

import json
import sys
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "unicode" / "nfc.json"

HANGUL_S_BASE = 0xAC00
HANGUL_S_COUNT = 11172


def is_hangul_syllable(cp: int) -> bool:
    return HANGUL_S_BASE <= cp < HANGUL_S_BASE + HANGUL_S_COUNT


def main() -> int:
    decompose: dict[str, list[int]] = {}
    compose: dict[str, int] = {}
    ccc: dict[str, int] = {}
    lower: dict[str, int] = {}
    upper: dict[str, int] = {}

    for cp in range(sys.maxunicode + 1):
        if is_hangul_syllable(cp):
            continue
        ch = chr(cp)
        klass = unicodedata.combining(ch)
        if klass:
            ccc[str(cp)] = klass
        low = ch.lower()
        if len(low) == 1 and low != ch:
            lower[str(cp)] = ord(low)
        up = ch.upper()
        if len(up) == 1 and up != ch:
            upper[str(cp)] = ord(up)
        raw = unicodedata.decomposition(ch)
        if not raw or raw.startswith("<"):
            continue
        parts = [int(part, 16) for part in raw.split()]
        decompose[str(cp)] = parts
        if len(parts) == 2:
            left, right = parts
            if unicodedata.normalize("NFC", chr(left) + chr(right)) == ch:
                compose[f"{left},{right}"] = cp

    doc = {
        "version": unicodedata.unidata_version,
        "decompose": decompose,
        "compose": compose,
        "ccc": ccc,
        "lower": lower,
        "upper": upper,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: "
          f"{len(decompose)} decompositions, {len(compose)} pairs, {len(ccc)} ccc")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
