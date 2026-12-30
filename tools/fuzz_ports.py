#!/usr/bin/env python3
"""Differential fuzzing: random inputs, Python reference outputs, every port's conformance runner.

Usage:  python tools/fuzz_ports.py [--seed N] [--count N] [--out DIR]

Writes DIR/vectors/fuzz-*.json in the vector format (spec 06), so each port checks them
with its own runner:  <runner> --data DIR
fuzz-nfkc.json needs NFKC/NFKD, which the Go, Rust and PHP ports do not ship. max_len stays >= 1:
Go and Rust read MaxLen 0 as "no limit" (their zero value), Python as "empty".
"""

from __future__ import annotations

import argparse
import json
import random
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "python" / "src"))

import trkit  # noqa: E402

POOL = (
    "abcçdefgğhıijklmnoöprsştuüvyzqwx"
    "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZQWX"
    "âîûÂÎÛéèñ"
    "0123456789"
    "̧̇́̈̂̀̆"
    "ΣσςΑΒΓ"
    "ßẞŉǅǆﬁİı"
    "'’ʼ‘´`"
    ".,-!?\"“”–—‒−:;()/"
    " \t\n  　"
    "​‌‍﻿­⁠"
    "‎‮⁦"
    "ÃÄÅ±§¶¼Ÿ€"
    "０٤²Ⅷ½"
    "ИиЖжևﬀ"
    "가한"
    "\u2028\u2029\x85\x1c"
)
ASTRAL = ("𝐀", "😀", "𝟎", "𐐀", "𐐨", "𐌡")
WORDS = (
    "kitap ağaç renk ses göz kalp saat rol hak ilim akıl şehir ağız oğul burun gönül "
    "araba kedi köprü sürü elma kuzu ördek otobüs Ankara İstanbul Iğdır Ali Ayşe "
    "TBMM ODTÜ NATO PTT ABD AB UNESCO TRT KDV THY 5 12 45 100 1000 2024 3,5 12.000 -7 +3 "
    "çan şu örgü Zonguldak Kerkük çelenk kepenk üç kırk ok YouTube McDonald İSTANBUL TÜİK KİTAP "
    "1.000 1.234,5 3.14 -5 -0"
).split()
# dotted thousands, signs, trimming, and strings the grammar rejects
NUMBERS = ("1.000", "1.234,5", "-1.000.000,25", "1.00", "1000.000", "-5", "-0", "+12", " 42 ", "1.", "١٢", "1_000")
KINDS = ("nom", "gen", "dat", "abl", "loc", "eq", "ins", "acc", "poss", "plur", "dim", "ilgi", "çoğul", "accusative", "iyelik")
TURKISH = (
    "Öpüşmeği çağrıştıran çatırtılar. Şişli'de güneşli bir gün. Iğdır'ın ılık suyu. "
    "İstanbul Boğazı'nda gemiler. Çocuklar ağaçların gölgesinde oynuyor."
)


def text(rng: random.Random, max_len: int = 24) -> str:
    out = []
    for _ in range(rng.randint(0, max_len)):
        out.append(rng.choice(ASTRAL) if rng.random() < 0.03 else rng.choice(POOL))
    return "".join(out)


def words(rng: random.Random) -> str:
    return " ".join(rng.choice(WORDS) for _ in range(rng.randint(1, 4)))


def mojibake(rng: random.Random) -> str:
    start = rng.randrange(len(TURKISH))
    s = TURKISH[start : start + rng.randint(1, 40)]
    enc = rng.choice(("latin-1", "cp1252", "cp1254", "iso-8859-9"))
    broken = s
    for _ in range(rng.randint(1, 3)):
        broken = broken.encode("utf-8").decode(enc, errors="replace")
    return broken + (text(rng, 4) if rng.random() < 0.3 else "")


def asciified(rng: random.Random) -> str:
    start = rng.randrange(len(TURKISH))
    return trkit.fold(TURKISH[start : start + rng.randint(1, 60)]).replace("i", rng.choice("iI"))


def case(fn: str, inp: object, opts: dict | None = None) -> dict:
    call = {
        "lower": trkit.lower,
        "upper": trkit.upper,
        "title": trkit.title,
        "nfc": trkit.nfc,
        "nfd": trkit.nfd,
        "fix_mojibake": trkit.fix_mojibake,
        "search_key": trkit.search_key,
        "stem_f5": trkit.stem_f5,
        "stem": trkit.stem,
        "deasciify": trkit.deasciify,
    }
    o = opts or {}
    try:
        if fn in call:
            out: object = call[fn](inp)
        elif fn == "casefold":
            out = trkit.casefold(inp, **o)
        elif fn == "fold":
            out = trkit.fold(inp, **o)
        elif fn == "clean":
            out = trkit.clean(inp, **o)
        elif fn == "normalize":
            out = trkit.normalize(inp, **o)
        elif fn == "slug":
            out = trkit.slug(inp, **o)
        elif fn == "suffix":
            out = trkit.suffix(inp[0], inp[1], **o)  # type: ignore[index]
        elif fn == "numwords":
            out = trkit.numwords(inp)  # type: ignore[arg-type]
        elif fn == "search_tokens":
            out = [list(t) for t in trkit.search_tokens(inp)]  # type: ignore[arg-type]
        elif fn == "tokenize":
            out = [list(t) for t in trkit.tokenize(inp)]  # type: ignore[arg-type]
        else:
            raise KeyError(fn)
    except (ValueError, TypeError, OverflowError):
        return {}  # error messages differ per language; only successful outputs are compared
    c: dict = {"fn": fn, "in": inp, "out": out}
    if opts:
        c["opts"] = opts
    return c


def generate(seed: int, count: int) -> dict[str, list[dict]]:
    rng = random.Random(seed)
    files: dict[str, list[dict]] = {"case": [], "normalize": [], "suffix": [], "text": [], "nfkc": []}
    for _ in range(count):
        s = text(rng)
        for fn in ("lower", "upper", "title"):
            files["case"].append(case(fn, s))
        files["case"].append(case("casefold", s, {"diacritics": rng.random() < 0.5}))
        files["normalize"].append(case("fold", s, {"diacritics": rng.random() < 0.5}))
        files["normalize"].append(case("clean", s, rng.choice(({}, {"directions": True}, {"keep_zwnj": True}, {"collapse_spaces": False, "trim": False}))))
        # Go, Rust and PHP ship no compatibility table, so NFKC gets its own file
        files["nfkc"].append(case("clean", s, {"form": rng.choice(("NFKC", "NFKD"))}))
        files["normalize"].append(case("normalize", s, rng.choice(({}, {"fold": True}, {"strip_diacritics": True}, {"mojibake": True}))))
        files["normalize"].append(case("slug", s, rng.choice(({}, {"sep": "_"}, {"max_len": rng.randint(1, 10)}, {"keep": "."}, {"min_len": 3}, {"sep": "--", "max_len": 7}))))
        files["normalize"].append(case("fix_mojibake", mojibake(rng) if rng.random() < 0.7 else s))
        files["text"].append(case("search_key", s))
        files["text"].append(case("stem_f5", s))
        files["text"].append(case("search_tokens", s))
        files["text"].append(case("tokenize", s))
        files["text"].append(case("stem", rng.choice(WORDS) + text(rng, 3)))
        files["text"].append(case("deasciify", asciified(rng) if rng.random() < 0.7 else s))
        w = rng.choice(WORDS) if rng.random() < 0.7 else text(rng, 8)
        files["suffix"].append(case("suffix", [w, rng.choice(KINDS)], {"apostrophe": rng.random() < 0.8}))
        n = rng.choice((rng.randint(-999_999_999, 999_999_999), rng.randint(0, 2000), str(rng.randint(-10**6, 10**6)) + rng.choice(("", ",5", ".25")), rng.choice(NUMBERS)))
        files["suffix"].append(case("numwords", n))
    return {name: [c for c in cases if c] for name, cases in files.items()}


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=0xC0FFEE)
    parser.add_argument("--count", type=int, default=500)
    parser.add_argument("--out", type=Path, default=ROOT / "build" / "fuzz")
    args = parser.parse_args()
    out = args.out / "vectors"
    out.mkdir(parents=True, exist_ok=True)
    for name, cases in generate(args.seed, args.count).items():
        doc = {"spec": trkit.spec_version(), "unicode": "16.0.0", "module": name, "cases": cases}
        (out / f"fuzz-{name}.json").write_text(json.dumps(doc, ensure_ascii=False, indent=0), encoding="utf-8", newline="\n")
        print(f"fuzz-{name}.json {len(cases)} cases")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
