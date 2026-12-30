#!/usr/bin/env python3
"""Real-index check for spec 04: does ASCII-keyboard "ISIK" find Turkish "isik"?

Indexes a small Turkish set (data/corpus/sample.tr.txt plus
ışık/Işık/IŞIK/ısı/İstanbul/ığdır); each document keeps the raw `title` and a
`search_key` field built by trkit.search_key. Applies trkit.meilisearch_preset()
(spec 04 §5). ASCII-keyboard queries run raw against `title`, and via
trkit.search_key against `search_key`. Prints a recall table; exits 0 only if
trkit recall is 100%; deletes the temporary index on exit.

    python -X utf8 tools/bench/meili_check.py --url http://127.0.0.1:7700 --key <key>
"""

from __future__ import annotations

import argparse
import json
import sys
import time
import urllib.error
import urllib.request
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "packages" / "python" / "src"))

import trkit  # noqa: E402

FIXED_TEXTS = ["ışık", "Işık", "IŞIK", "ısı", "İstanbul", "ığdır"]

# Meilisearch API name for the spec key `separatorToIndex`.
SETTINGS_RENAMES = {"separatorToIndex": "separatorTokens"}

CORPUS = Path(__file__).resolve().parents[2] / "data" / "corpus" / "sample.tr.txt"
CORPUS_LINES = 10

# ASCII-keyboard queries -> expected doc ids (fixed docs are ids 1..6).
QUERIES: list[tuple[str, set[int]]] = [
    ("ISIK", {1, 2, 3}),
    ("isik", {1, 2, 3}),
    ("ISI", {4}),
    ("istanbul", {5}),
    ("ISTANBUL", {5}),
    ("igdir", {6}),
    ("IGDIR", {6}),
]


class Meili:
    def __init__(self, url: str, key: str) -> None:
        self.url = url.rstrip("/")
        self.key = key

    def call(self, method: str, path: str, body: object | None = None) -> dict:
        data = None if body is None else json.dumps(body).encode("utf-8")
        req = urllib.request.Request(self.url + path, data=data, method=method)
        req.add_header("Authorization", "Bearer " + self.key)
        req.add_header("Content-Type", "application/json")
        try:
            with urllib.request.urlopen(req, timeout=30) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", "replace")
            raise SystemExit(f"{method} {path} -> {exc.code}: {detail}") from None
        return json.loads(raw) if raw else {}

    def wait(self, task_uid: int, timeout: float = 60.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            task = self.call("GET", f"/tasks/{task_uid}")
            if task["status"] == "succeeded":
                return
            if task["status"] in ("failed", "canceled"):
                raise SystemExit(f"task {task_uid} {task['status']}: {task.get('error')}")
            time.sleep(0.1)
        raise SystemExit(f"task {task_uid} timed out after {timeout:.0f}s")

    def wait_ready(self, timeout: float = 60.0) -> None:
        deadline = time.monotonic() + timeout
        while time.monotonic() < deadline:
            try:
                self.call("GET", "/health")
                return
            except OSError:
                time.sleep(0.3)
        raise SystemExit(f"no Meilisearch at {self.url} after {timeout:.0f}s")


def index_settings() -> dict:
    settings = {SETTINGS_RENAMES.get(name, name): value for name, value in trkit.meilisearch_preset().items()}
    if settings.get("prefixSearch") == "last":
        settings["prefixSearch"] = "indexingTime"  # Meilisearch has no 'last' value
    return settings


def build_docs() -> list[dict]:
    texts = list(FIXED_TEXTS)
    if CORPUS.exists():
        for line in CORPUS.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line:
                texts.append(line)
            if len(texts) >= len(FIXED_TEXTS) + CORPUS_LINES:
                break
    return [
        {"id": doc_id, "title": text, "search_key": trkit.search_key(text)}
        for doc_id, text in enumerate(texts, start=1)
    ]


def search(meili: Meili, uid: str, query: str, field: str) -> list[int]:
    body = {"q": query, "limit": 1000, "attributesToSearchOn": [field]}
    return [hit["id"] for hit in meili.call("POST", f"/indexes/{uid}/search", body)["hits"]]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--url", default="http://127.0.0.1:7700")
    parser.add_argument("--key", required=True)
    args = parser.parse_args()

    meili = Meili(args.url, args.key)
    meili.wait_ready()
    version = meili.call("GET", "/version").get("pkgVersion", "?")
    uid = "trkit-check-" + uuid.uuid4().hex[:8]
    docs = build_docs()

    print(f"meilisearch {version} at {meili.url}, index {uid}")
    print(f"documents: {len(docs)} ({len(FIXED_TEXTS)} fixed, rest from {CORPUS.name})")
    print(f"queries: {len(QUERIES)}")

    try:
        task = meili.call("POST", "/indexes", {"uid": uid, "primaryKey": "id"})
        meili.wait(task["taskUid"])
        task = meili.call("PATCH", f"/indexes/{uid}/settings", index_settings())
        meili.wait(task["taskUid"])
        task = meili.call("POST", f"/indexes/{uid}/documents", docs)
        meili.wait(task["taskUid"])

        rows = []
        raw_hits = 0
        key_hits = 0
        for query, expected in QUERIES:
            raw_ids = search(meili, uid, query, "title")
            key_ids = search(meili, uid, trkit.search_key(query), "search_key")
            raw_ok = bool(set(raw_ids) & expected)
            key_ok = bool(set(key_ids) & expected)
            raw_hits += raw_ok
            key_hits += key_ok
            raw_cell = str(raw_ids[0]) if raw_ids else "-"
            key_cell = str(key_ids[0]) if key_ids else "-"
            rows.append((query, sorted(expected), raw_cell, "hit" if raw_ok else "MISS",
                         key_cell, "hit" if key_ok else "MISS"))

        width = max(len(row[0]) for row in rows) + 2
        print()
        print(f"{'query':<{width}}{'expect':>8}  {'raw id':<8}{'raw':<6}  {'key id':<8}key")
        print("-" * (width + 36))
        for query, expected, raw_cell, raw_state, key_cell, key_state in rows:
            expect = ",".join(str(i) for i in expected)
            print(f"{query:<{width}}{expect:>8}  {raw_cell:<8}{raw_state:<6}  {key_cell:<8}{key_state}")

        total = len(rows)
        print()
        print(f"raw recall:   {raw_hits}/{total} ({100 * raw_hits // total}%)")
        print(f"trkit recall: {key_hits}/{total} ({100 * key_hits // total}%)")
        return 0 if key_hits == total else 1
    finally:
        try:
            task = meili.call("DELETE", f"/indexes/{uid}")
            meili.wait(task["taskUid"], timeout=30)
        except (OSError, SystemExit) as exc:
            print(f"cleanup failed: {exc}", file=sys.stderr)


if __name__ == "__main__":
    sys.exit(main())
