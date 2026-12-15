#!/usr/bin/env python3
"""Copy the normative data files into every port package and verify the hashes.

Usage:  python tools/sync_data.py [--check] [python ...]

Each port reads its own packaged copy; the sha256 in data/MANIFEST.json is the
contract (spec 05 section 2). `--check` only verifies, which is what CI runs.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data"
# Keep in sync with gen_manifest.DATA_FILES.
DATA_FILES = (
    "exceptions.toml",
    "abbreviations.toml",
    "letters.toml",
    "stopwords.tr.toml",
)
VECTOR_FILES = (
    "case.json",
    "normalize.json",
    "slug.json",
    "mojibake.json",
    "suffix.json",
    "numbers.json",
    "search.json",
    "tokenize.json",
    "stem.json",
    "deasciify.json",
)
PORTS = {
    "python": ROOT / "packages" / "python" / "src" / "trkit" / "data",
    "go": ROOT / "packages" / "go" / "data",
    "js": ROOT / "packages" / "js" / "data",
    "php": ROOT / "packages" / "php" / "data",
    "java": ROOT / "packages" / "java" / "data",
    "rust": ROOT / "packages" / "rust" / "data",
    "csharp": ROOT / "packages" / "csharp" / "data",
    "ruby": ROOT / "packages" / "ruby" / "data",
}
JSON_FILES = (
    "exceptions.json",
    "abbreviations.json",
    "letters.json",
    "stopwords.tr.json",
    "deasciify.json",
)
UNICODE_FILES = ("nfc.json",)


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def manifest_files() -> list[dict]:
    return json.loads((DATA / "MANIFEST.json").read_text(encoding="utf-8"))["files"]


def check() -> list[str]:
    problems: list[str] = []
    for entry in manifest_files():
        name = entry["path"]
        for port, target in PORTS.items():
            if not target.exists():
                continue  # port not created yet
            copy = target / name
            if not copy.exists():
                problems.append(f"{port}: missing {name}")
            elif sha256(copy) != entry["sha256"]:
                problems.append(f"{port}: {name} hash mismatch")
    return problems


def sync(port: str, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in (*DATA_FILES, "MANIFEST.json", "VERSION"):
        shutil.copyfile(DATA / name, target / name)
    for folder, names in (
        ("vectors", VECTOR_FILES),
        ("json", JSON_FILES),
        ("unicode", UNICODE_FILES),
    ):
        out = target / folder
        out.mkdir(parents=True, exist_ok=True)
        for name in names:
            source = DATA / folder / name
            if source.exists():
                shutil.copyfile(source, out / name)
    print(f"synced {port} -> {target.relative_to(ROOT).as_posix()}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="verify only")
    parser.add_argument("ports", nargs="*", default=[], help="ports to sync (default: all)")
    args = parser.parse_args()

    if args.check:
        problems = check()
        if problems:
            print("data out of sync:", file=sys.stderr)
            for problem in problems:
                print(f"  {problem}", file=sys.stderr)
            return 1
        print("data ok")
        return 0

    wanted = args.ports or list(PORTS)
    for port in wanted:
        if port not in PORTS:
            print(f"unknown port: {port}", file=sys.stderr)
            return 2
        sync(port, PORTS[port])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())