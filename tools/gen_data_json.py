#!/usr/bin/env python3
"""Export the normative TOML data as JSON for the non-Python ports.

TOML is the source of truth (spec 05). Python reads it with `tomllib`; the
other ports get this generated JSON at build time (plan section 8.3). Run it
after any data change; `sync_data.py` copies the result into every package.

    python -X utf8 tools/gen_data_json.py
"""

from __future__ import annotations

import json
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
OUT = DATA / "json"

FILES = (
    "exceptions.toml",
    "abbreviations.toml",
    "letters.toml",
    "stopwords.tr.toml",
)


def main() -> int:
    OUT.mkdir(exist_ok=True)
    for name in FILES:
        with (DATA / name).open("rb") as handle:
            doc = tomllib.load(handle)
        target = OUT / (name.removesuffix(".toml") + ".json")
        target.write_text(
            json.dumps(doc, ensure_ascii=False, indent=1) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        print(f"wrote {target.relative_to(ROOT).as_posix()}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
