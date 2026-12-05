#!/usr/bin/env python3
"""Turkish search recall benchmark (plan section 10.1).

    python -X utf8 tools/bench/bench.py [--corpus PATH]

Words come from the committed Cosmos sample. Each word is also written the
way it looks when Turkish letters are typed on an ASCII keyboard
(ı->i, ş->s, ğ->g, ç->c, ö->o, ü->u). A search engine then has to match the
broken query to the original word. `search_key` must reach 100%; plain
`str.lower` is the control and should collapse.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "packages" / "python" / "src"))

import trkit  # noqa: E402

ASCII = str.maketrans({
    "ı": "i", "İ": "i", "ş": "s", "Ş": "S", "ğ": "g", "Ğ": "G",
    "ç": "c", "Ç": "C", "ö": "o", "Ö": "O", "ü": "u", "Ü": "U",
    "â": "a", "Â": "A", "î": "i", "Î": "I", "û": "u", "Û": "U",
})
WORD = re.compile(r"[A-Za-zÇĞİÖŞÜçğıöşüâîû]+", re.UNICODE)


def words(path: Path) -> list[str]:
    seen: dict[str, None] = {}
    for match in WORD.finditer(path.read_text(encoding="utf-8")):
        token = match.group(0)
        if len(token) >= 3:
            seen.setdefault(token, None)
    return list(seen)


def recall(pairs: list[tuple[str, str]], key) -> float:
    hits = sum(1 for original, broken in pairs if key(original) == key(broken))
    return hits / len(pairs) if pairs else 0.0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--corpus", default=str(ROOT / "data" / "corpus" / "sample.tr.txt"))
    args = parser.parse_args()
    path = Path(args.corpus)
    if not path.exists():
        print(f"missing corpus: {path}\nrun tools/bench/fetch_corpus.py --sample",
              file=sys.stderr)
        return 2

    words_ = words(path)
    pairs = [(w, w.translate(ASCII)) for w in words_ if w != w.translate(ASCII)]
    pairs = [(a, b) for a, b in pairs if a.isascii() is False and b.isascii()]
    if not pairs:
        print("no Turkish-letter words in the corpus", file=sys.stderr)
        return 2

    engine = recall(pairs, trkit.search_key)
    control = recall(pairs, str.lower)
    print(f"corpus      {path.name}: {len(words_)} unique words, "
          f"{len(pairs)} corrupted queries")
    print(f"search_key  {engine * 100:6.2f}%  target 100%")
    print(f"str.lower   {control * 100:6.2f}%  control (expected low)")
    print(f"stem_f5     {recall(pairs, trkit.stem_f5) * 100:6.2f}%")
    return 0 if engine == 1.0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
