#!/usr/bin/env python3
"""Fetch a Turkish benchmark corpus (plan section 10.1).

Two modes:

    python -X utf8 tools/bench/fetch_corpus.py --sample
        Rewrites data/corpus/sample.tr.txt from the Hugging Face dataset
        viewer (first rows). No extra dependency.

    python -X utf8 tools/bench/fetch_corpus.py --full [--shard N]
        Downloads data/train-000N-of-00114.parquet and writes its text
        column to data/corpus/full.tr.txt. Requires `pyarrow` (dev only).

Source: ytu-ce-cosmos/Cosmos-Turkish-Corpus-v1.0, CC BY-4.0. Attribution is
kept in data/corpus/ATTRIBUTION.md; keep it with any copy of the sample.
"""

from __future__ import annotations

import argparse
import json
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CORPUS = ROOT / "data" / "corpus"
DATASET = "ytu-ce-cosmos/Cosmos-Turkish-Corpus-v1.0"
FIRST_ROWS = (
    "https://datasets-server.huggingface.co/first-rows"
    f"?dataset={DATASET.replace('/', '%2F')}&config=default&split=train"
)
PARQUET = (
    f"https://huggingface.co/datasets/{DATASET}/resolve/main/"
    "data/train-{shard:05d}-of-00114.parquet"
)


def fetch_sample() -> int:
    with urllib.request.urlopen(FIRST_ROWS, timeout=120) as response:
        doc = json.load(response)
    texts = [row["row"]["text"] for row in doc["rows"]]
    body = "\n\n".join(texts)
    CORPUS.mkdir(parents=True, exist_ok=True)
    (CORPUS / "sample.tr.txt").write_text(body + "\n", encoding="utf-8")
    print(f"wrote sample.tr.txt: {len(texts)} documents, {len(body)} chars")
    return 0


def fetch_full(shard: int) -> int:
    try:
        import pyarrow.parquet as pq
    except ImportError:
        print("--full needs pyarrow: pip install pyarrow", file=sys.stderr)
        return 2
    url = PARQUET.format(shard=shard)
    CORPUS.mkdir(parents=True, exist_ok=True)
    raw = CORPUS / f"shard-{shard:05d}.parquet"
    if not raw.exists():
        print(f"downloading {url}")
        urllib.request.urlretrieve(url, raw)  # noqa: S310
    table = pq.read_table(raw, columns=["text"])
    texts = table.column("text").to_pylist()
    body = "\n\n".join(texts)
    (CORPUS / "full.tr.txt").write_text(body + "\n", encoding="utf-8")
    print(f"wrote full.tr.txt: {len(texts)} documents, {len(body)} chars")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--sample", action="store_true", help="rewrite sample.tr.txt")
    mode.add_argument("--full", action="store_true", help="download one parquet shard")
    parser.add_argument("--shard", type=int, default=0, help="shard number for --full")
    args = parser.parse_args()
    if args.full:
        return fetch_full(args.shard)
    return fetch_sample()


if __name__ == "__main__":
    raise SystemExit(main())
