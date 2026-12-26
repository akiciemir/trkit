#!/usr/bin/env python3
"""trkit conformance runner (Python port).

    python packages/python/conformance/run.py [--data data] [--module case]
                                               [--json] [--quiet]

Exit codes (spec 06 section 3):
    0  every record matched (or was an expected failure)
    1  at least one real mismatch
    2  a vector file could not be read / schema error / version mismatch
"""

from __future__ import annotations

import argparse
import json
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import trkit  # noqa: E402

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
# Repo-only CC BY-SA error corpus (PLAN §10); not a conformance vector file.
NON_VECTOR_FILES = {"suffix.corpus.json"}
REQUIRED_FIELDS = ("fn", "in", "out")


def _suffix(pair: list[str], **opts: Any) -> str:
    """suffix vectors carry [word, kind] in one `in` field (spec 03 s13)."""
    return trkit.suffix(pair[0], pair[1], **opts)


def _tokenize(text: str) -> list[list[Any]]:
    """Tokens are tuples; vectors store them as JSON arrays."""
    return [list(token) for token in trkit.tokenize(text)]


def _preset(_in: Any = None, **_opts: Any) -> dict:
    return trkit.meilisearch_preset()


FUNCTIONS: dict[str, Callable[..., Any]] = {
    "lower": trkit.lower,
    "upper": trkit.upper,
    "title": trkit.title,
    "casefold": trkit.casefold,
    "nfc": trkit.nfc,
    "nfd": trkit.nfd,
    "clean": trkit.clean,
    "fold": trkit.fold,
    "normalize": trkit.normalize,
    "slug": trkit.slug,
    "fix_mojibake": trkit.fix_mojibake,
    "suffix": _suffix,
    "numwords": trkit.numwords,
    "search_key": trkit.search_key,
    "stem_f5": trkit.stem_f5,
    "search_tokens": trkit.search_tokens,
    "meilisearch_preset": _preset,
    "tokenize": _tokenize,
    "stem": trkit.stem,
    "deasciify": trkit.deasciify,
}


class VectorError(RuntimeError):
    pass


def load(path: Path) -> dict[str, Any]:
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise VectorError(f"{path}: {exc}") from exc
    for field in ("spec", "unicode", "module", "cases"):
        if field not in doc:
            raise VectorError(f"{path}: missing '{field}'")
    if doc["spec"] != trkit.spec_version():
        raise VectorError(
            f"{path}: spec {doc['spec']} != port {trkit.spec_version()}"
        )
    if not isinstance(doc["cases"], list) or not doc["cases"]:
        raise VectorError(f"{path}: 'cases' must be a non-empty list")
    return doc


def run_file(path: Path) -> dict[str, Any]:
    doc = load(path)
    mismatches: list[dict[str, Any]] = []
    passed = xfail = 0

    for index, case in enumerate(doc["cases"], start=1):
        missing = [f for f in REQUIRED_FIELDS if f not in case]
        if missing:
            raise VectorError(f"{path}: case #{index} missing {missing}")
        fn = FUNCTIONS.get(case["fn"])
        if fn is None:
            raise VectorError(f"{path}: unknown fn {case['fn']!r}")

        actual = fn(case["in"], **(case.get("opts") or {}))
        if actual == case["out"]:
            passed += 1
            continue
        if case.get("xfail"):
            xfail += 1
            continue
        mismatches.append(
            {
                "index": index,
                "fn": case["fn"],
                "in": case["in"],
                "expected": case["out"],
                "actual": actual,
                "note": case.get("note", ""),
            }
        )

    total = len(doc["cases"])
    return {
        "module": doc["module"],
        "file": path.name,
        "total": total,
        "passed": passed,
        "failed": len(mismatches),
        "xfail": xfail,
        "mismatches": mismatches,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="trkit-conformance")
    parser.add_argument(
        "--data",
        default=str(Path(__file__).resolve().parents[3] / "data"),
        help="directory holding vectors/*.json",
    )
    parser.add_argument("--module", action="append", default=[], help="limit to module(s)")
    parser.add_argument("--json", action="store_true", dest="as_json")
    parser.add_argument("--quiet", action="store_true")
    args = parser.parse_args(argv)

    data = Path(args.data)
    if not data.is_dir():
        print(f"data directory not found: {data}", file=sys.stderr)
        return 2

    paths = sorted((data / "vectors").glob("*.json")) if (data / "vectors").is_dir() else []
    paths = [p for p in paths if p.name not in NON_VECTOR_FILES]
    if args.module:
        paths = [p for p in paths if p.stem in args.module]
    if not paths:
        print("no vector files selected", file=sys.stderr)
        return 2

    reports: list[dict[str, Any]] = []
    try:
        for path in paths:
            reports.append(run_file(path))
    except VectorError as exc:
        print(str(exc), file=sys.stderr)
        return 2

    failed = sum(r["failed"] for r in reports)
    total = sum(r["total"] for r in reports)

    if args.as_json:
        payload: dict[str, Any] = {
            "spec": trkit.spec_version(),
            "unicode": trkit.unicode_version(),
            "total": total,
            "passed": total - failed,
            "failed": failed,
            "xfail": sum(r["xfail"] for r in reports),
            "files": reports,
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    elif not args.quiet:
        for report in reports:
            status = "PASS" if report["failed"] == 0 else "FAIL"
            line = (
                f"{status} {report['file']} "
                f"{report['passed']}/{report['total']}"
            )
            if report["failed"]:
                line += f" ({report['failed']} mismatch)"
            print(line)
            for mismatch in report["mismatches"][:20]:
                print(
                    f"  #{mismatch['index']}  {mismatch['fn']}  "
                    f'in={mismatch["in"]!r} '
                    f'expected={mismatch["expected"]!r} '
                    f'got={mismatch["actual"]!r}'
                )

    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())