#!/usr/bin/env python3
"""Generate data/MANIFEST.json and data/VERSION from the normative data files.

Usage:  python tools/gen_manifest.py [--check]

`--check` regenerates in memory and compares against what is on disk; it exits
1 when a data file changed without the manifest being refreshed (the same gate
CI runs, spec 05 section 2).
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"

# Order is fixed so the manifest is byte-stable across runs.
DATA_FILES = (
    "exceptions.toml",
    "abbreviations.toml",
    "letters.toml",
    "stopwords.tr.toml",
)
SPEC_VERSION = "1.0.0"
UNICODE_VERSION = "16.0.0"
GENERATED = "2026-10-15T00:00:00Z"  # bumped by hand when the data set changes


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build() -> tuple[str, str]:
    files = []
    for name in DATA_FILES:
        path = DATA / name
        files.append({"path": name, "sha256": sha256(path), "bytes": path.stat().st_size})

    manifest = {
        "spec": SPEC_VERSION,
        "unicode": UNICODE_VERSION,
        "generated": GENERATED,
        "files": files,
    }
    manifest_text = json.dumps(manifest, indent=2, ensure_ascii=False, sort_keys=False) + "\n"

    version_text = (
        f"spec={SPEC_VERSION}\n"
        f"unicode={UNICODE_VERSION}\n"
        f"manifest-sha256={hashlib.sha256(manifest_text.encode('utf-8')).hexdigest()}\n"
    )
    return manifest_text, version_text


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="verify without writing")
    args = parser.parse_args()

    manifest_text, version_text = build()
    targets = {DATA / "MANIFEST.json": manifest_text, DATA / "VERSION": version_text}

    stale = []
    for path, text in targets.items():
        current = path.read_text(encoding="utf-8") if path.exists() else None
        if current == text:
            continue
        if args.check:
            stale.append(path.relative_to(ROOT).as_posix())
        else:
            path.write_text(text, encoding="utf-8", newline="\n")
            print(f"wrote {path.relative_to(ROOT).as_posix()}")

    if stale:
        print("stale: " + ", ".join(stale), file=sys.stderr)
        print("run: python tools/gen_manifest.py", file=sys.stderr)
        return 1
    if args.check:
        print("manifest ok")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())