#!/usr/bin/env python3
"""Build data/json/deasciify.json from Deniz Yüret's turkish.el (MIT).

Usage:  python tools/gen_deasciify.py --source path/to/turkish.el

Source: https://github.com/emres/turkish-mode (turkish.el). Each decision list
becomes {pattern: rank}; |rank| is the position in the list (first occurrence
wins) and the sign is the class (positive: the target letter becomes Turkish).
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "json" / "deasciify.json"
SOURCE_URL = "https://github.com/emres/turkish-mode/blob/master/turkish.el"

BLOCK = re.compile(r"^\s*'?\(*\(\?([cgiosu]) (.*)$")
ENTRY = re.compile(r'\("((?:[^"\\]|\\.)*)"( \. t)?\)')


def unescape(s: str) -> str:
    return re.sub(r"\\(.)", r"\1", s)


def parse(text: str) -> dict[str, dict[str, int]]:
    start = text.index("(defvar turkish-pattern-table")
    tables: dict[str, dict[str, int]] = {}
    for line in text[start:].splitlines():
        m = BLOCK.match(line)
        if not m:
            continue
        table: dict[str, int] = {}
        for rank, entry in enumerate(ENTRY.finditer(m.group(2)), start=1):
            pattern = unescape(entry.group(1))
            if pattern not in table:
                table[pattern] = rank if entry.group(2) else -rank
        tables[m.group(1)] = table
    if sorted(tables) != list("cgiosu"):
        raise SystemExit(f"expected 6 decision lists, found {sorted(tables)}")
    return tables


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--source", required=True, type=Path, help="turkish.el")
    args = parser.parse_args()
    tables = parse(args.source.read_text(encoding="utf-8"))
    doc = {
        "schema": 1,
        "source": SOURCE_URL,
        "license": "MIT, Copyright (C) 2006, 2010 Deniz Yüret; see data/LICENSE-deasciify.txt",
        "context_size": 10,
        "patterns": tables,
    }
    OUT.write_text(
        json.dumps(doc, ensure_ascii=False, separators=(",", ":")) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    sizes = ", ".join(f"{k}={len(v)}" for k, v in tables.items())
    print(f"wrote {OUT.relative_to(ROOT).as_posix()}: {sizes}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
