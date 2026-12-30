#!/usr/bin/env python3
"""Copy the data files into every port package and verify the copies.

Usage:  python tools/sync_data.py [--check] [python ...]

Each port reads its own packaged copy. `--check` compares every copy with data/
byte for byte, which is what CI runs.
"""

from __future__ import annotations

import argparse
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


def synced_files() -> list[str]:
    return [
        *DATA_FILES,
        "MANIFEST.json",
        "VERSION",
        *(f"vectors/{name}" for name in VECTOR_FILES),
        *(f"json/{name}" for name in JSON_FILES),
        *(f"unicode/{name}" for name in UNICODE_FILES),
    ]


def check(ports: list[str]) -> list[str]:
    problems: list[str] = []
    for name in synced_files():
        source = (DATA / name).read_bytes()
        for port in ports:
            copy = PORTS[port] / name
            if not copy.exists():
                problems.append(f"{port}: missing {name}")
            elif copy.read_bytes() != source:
                problems.append(f"{port}: {name} differs from data/{name}")
    return problems


def sync(port: str, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for name in synced_files():
        out = target / name
        out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(DATA / name, out)
    print(f"synced {port} -> {target.relative_to(ROOT).as_posix()}")


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check", action="store_true", help="verify only")
    parser.add_argument("ports", nargs="*", default=[], help="ports to sync (default: all)")
    args = parser.parse_args()

    wanted = args.ports or list(PORTS)
    for port in wanted:
        if port not in PORTS:
            print(f"unknown port: {port}", file=sys.stderr)
            return 2

    if args.check:
        problems = check(wanted)
        if problems:
            print("data out of sync:", file=sys.stderr)
            for problem in problems:
                print(f"  {problem}", file=sys.stderr)
            return 1
        print("data ok")
        return 0

    for port in wanted:
        sync(port, PORTS[port])
    return 0


if __name__ == "__main__":
    raise SystemExit(main())