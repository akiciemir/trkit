#!/usr/bin/env python3
"""Generate the shared golden vectors for suffix, numbers, search, tokenize, stem, deasciify.

The vectors are a contract: the Python engine writes them, every other port
must reproduce them byte for byte (spec 06 section 2). Hand-verified golden
pairs from spec 03 section 13 are listed explicitly; the rest of the table is
generated from `data/exceptions.toml` so a data change updates the contract.

    python -X utf8 tools/gen_vectors.py
"""

from __future__ import annotations

import json
import sys
import tomllib
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "packages" / "python" / "src"))

import trkit  # noqa: E402

VECTORS = ROOT / "data" / "vectors"
KINDS = ("gen", "dat", "abl", "loc", "acc", "poss", "plur")

GOLDEN_SUFFIX = [
    ("kitap", "acc", "kitabı"),
    ("ağaç", "acc", "ağacı"),
    ("ekmek", "acc", "ekmeği"),
    ("kitap", "gen", "kitabın"),
    ("ağaç", "gen", "ağacın"),
    ("ekmek", "gen", "ekmeğin"),
    ("kitap", "dat", "kitaba"),
    ("baba", "dat", "babaya"),
    ("kedi", "dat", "kediye"),
    ("kitap", "abl", "kitaptan"),
    ("ev", "abl", "evden"),
    ("top", "acc", "topu"),
    ("göz", "gen", "gözün"),
    ("göz", "dat", "göze"),
    ("süt", "loc", "sütte"),
    ("İstanbul", "acc", "İstanbul'u"),
    ("Ankara", "gen", "Ankara'nın"),
    ("Ankara", "abl", "Ankara'dan"),
    ("6", "dat", "6'ya"),
    ("45", "loc", "45'te"),
    ("100", "abl", "100'den"),
    ("TBMM", "dat", "TBMM'ye"),
    ("NATO", "dat", "NATO'ya"),
    ("ABD", "dat", "ABD'ye"),
    ("kedi", "gen", "kedinin"),
    ("böyle", "dat", "böyleye"),
    ("trk", "acc", "trk"),
    ("saat", "abl", "saatten"),
    ("oğul", "plur", "oğullar"),
    ("at", "acc", "atı"),
    ("uç", "acc", "ucu"),
    ("45,5", "dat", "45,5'e"),
    ("6.", "dat", "6."),
    ("renk", "gen", "rengin"),
    ("çelenk", "acc", "çelengi"),
    ("üç", "gen", "üçün"),
    ("ok", "acc", "oku"),
    ("hukuk", "acc", "hukuku"),
    ("araba", "acc", "arabayı"),
    ("kedi", "acc", "kediyi"),
    ("köprü", "acc", "köprüyü"),
    ("Ankara", "acc", "Ankara'yı"),
    ("6", "acc", "6'yı"),
    ("2", "acc", "2'yi"),
    ("NATO", "acc", "NATO'yu"),
    ("TBMM", "acc", "TBMM'yi"),
    ("araba", "poss", "arabası"),
    ("ev", "poss", "evi"),
    ("kitap", "poss", "kitabı"),
    ("su", "poss", "suyu"),
    ("hukuk", "poss", "hukuku"),
    ("burun", "poss", "burnu"),
    ("Ankara", "poss", "Ankara'sı"),
    ("6", "poss", "6'sı"),
    ("10", "poss", "10'u"),
    ("NATO", "poss", "NATO'su"),
    ("TÜİK", "poss", "TÜİK'i"),
    ("trk", "poss", "trk"),
    ("çan", "gen", "çanın"),
    ("örgü", "gen", "örgünün"),
    ("örgü", "dat", "örgüye"),
    ("araba", "ins", "arabayla"),
    ("ev", "ins", "evle"),
    ("Ankara", "ins", "Ankara'yla"),
    ("Ankara", "dim", "Ankara'sılar"),
    ("Zonguldak", "gen", "Zonguldak'ın"),
    ("Ahmet", "plur", "Ahmetler"),
    ("McDonald", "gen", "McDonald'ın"),
    ("YouTube", "gen", "YouTube'nin"),
    ("İSTANBUL", "gen", "İSTANBUL'un"),
    ("KİTAP", "acc", "KİTAP'ı"),
    ("KI\u0307TAP", "acc", "KİTAP'ı"),
    ("kayıp", "acc", "kaybı"),
    ("TÜİK", "abl", "TÜİK'ten"),
    ("TÜİK", "plur", "TÜİK'ler"),
    ("TÜİK", "dim", "TÜİK'iler"),
    ("TBMM", "nom", "TBMM"),
    ("TBMM", "plur", "TBMM'ler"),
    ("TDK", "abl", "TDK'den"),
    ("IBM", "dat", "IBM'e"),
    ("6", "nom", "6"),
    ("6", "ins", "6'yla"),
    ("40", "gen", "40'ın"),
    ("1923", "gen", "1923'ün"),
    ("1980", "plur", "1980'ler"),
    ("1.000", "dat", "1.000'e"),
    ("1.234,5", "gen", "1.234,5'ün"),
    ("3.14", "acc", "3.14'ü"),
    ("-5", "dat", "-5'e"),
]

NUMBERS = [
    0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 20, 40, 45, 99, 100, 101, 500,
    1000, 1001, 2026, 1_000_000, 45_000_000, 999_999_999, -7, "45,5", 45.9,
    "1.000", "1.234,5", "12.345.678", "-5", "-0", "3.14", " 42 ",
]

SEARCH = [
    ("search_key", "IŞIK", "isik"),
    ("search_key", "ışık", "isik"),
    ("search_key", "İSTANBUL'da", "istanbul'da"),
    ("search_key", "Ğüneş", "gunes"),
    ("search_key", "ÇİĞLIK", "ciglik"),
    ("search_key", "IŞIK İSTANBUL", "isik istanbul"),
    ("stem_f5", "kitaplar", "kitap"),
    ("stem_f5", "kitabımızdan", "kitab"),
    ("stem_f5", "IŞIK", "isik"),
    ("stem_f5", "evden", "evden"),
    ("stem_f5", "evde", "evde"),
    ("search_tokens", "İstanbul'da", [["İstanbul'da", "istanbul'da", "istan"]]),
    ("search_tokens", "2026 yılı! a b İstanbul, Ankara",
     [["2026", "2026", "2026"], ["yılı", "yili", "yili"],
      ["İstanbul", "istanbul", "istan"], ["Ankara", "ankara", "ankar"]]),
]


def _case(fn: str, value, out, **extra) -> dict:
    case = {"fn": fn, "in": value, "out": out}
    case.update(extra)
    return case


def _visible(text: str) -> str:
    """Write format and non-ASCII space characters as \\u escapes so editors cannot drop them."""
    return "".join(
        f"\\u{ord(c):04x}"
        if unicodedata.category(c) in ("Cf", "Zl", "Zp") or (c != " " and c.isspace())
        else c
        for c in text
    )


def _write(name: str, module: str, note: str, cases: list[dict]) -> None:
    lines = [
        "{",
        '  "spec": "1.0.0",',
        '  "unicode": "16.0.0",',
        f'  "module": "{module}",',
        f'  "note": {json.dumps(note, ensure_ascii=False)},',
        '  "cases": [',
    ]
    body = [f"    {_visible(json.dumps(c, ensure_ascii=False))}" for c in cases]
    lines.append(",\n".join(body))
    lines.append("  ]")
    lines.append("}")
    (VECTORS / name).write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    print(f"wrote {name}: {len(cases)} cases")


def suffix_cases() -> list[dict]:
    cases = [_case("suffix", [w, k], out) for w, k, out in GOLDEN_SUFFIX]
    data = tomllib.loads((ROOT / "data" / "exceptions.toml").read_text("utf-8"))
    for word, entry in data["words"].items():
        for kind in KINDS:
            if kind in entry:
                cases.append(_case("suffix", [word, kind], entry[kind],
                                   note="exceptions.toml"))
        if "acc" in entry:
            if "poss" not in entry:
                cases.append(_case("suffix", [word, "poss"], trkit.suffix(word, "poss"),
                                   note="acc after a consonant, -sI after a vowel"))
            # spec 03 P2: dim == plur(poss)
            cases.append(_case("suffix", [word, "dim"], trkit.suffix(word, "dim"),
                               note="exceptions.toml poss + plur"))
    cases.append(_case("suffix", ["Ankara", "dat"], "Ankaraya",
                       opts={"apostrophe": False}))
    cases.append(_case("suffix", ["6", "dat"], "6ya",
                       opts={"apostrophe": False}))
    for kind, out in (("belirtme", "arabayı"), ("accusative", "arabayı"),
                      ("iyelik", "arabası"), ("possessive", "arabası")):
        cases.append(_case("suffix", ["araba", kind], out, note="alias"))
    return cases


def number_cases() -> list[dict]:
    return [_case("numwords", n, trkit.numwords(n)) for n in NUMBERS]


def search_cases() -> list[dict]:
    cases = [_case(fn, value, out) for fn, value, out in SEARCH]
    cases.append(_case("meilisearch_preset", None, trkit.meilisearch_preset()))
    return cases


TOKENIZE = [
    "",
    "   ",
    "İstanbul'da 1.000,50 TL harcadık.",
    "2026'da %50 indirim!",
    "e-posta: ali@ornek.com.tr",
    "3. sınıf, 3,14 ve 1.2.3",
    "H2O ve 5inci kat",
    "Ankara’nın başkenti",
    "kel\u00adime\u200b son",
    "\u200bbaşta görünmez",
    "Dr. Ayşe Öztürk (Prof.) geldi...",
    "a.b a,b 1.b a'1",
    "x' 'y ''",
    "Ğ ğ İ ı Ş ş",
    "tab\tve\nsatır",
    "emoji 😀 burada",
    "çift  boşluk",
]

DEASCIIFY_EDGE = [
    "",
    "Opusmegi cagristiran catirtilar.",
    "Turkce karakterleri duzelt",
    "Istanbul cok guzel bir sehir",
    "Ilk once IGDIR, sonra Isparta",
    "gunaydin ogretmenim",
    "zaten Türkçe yazılmış metin",
    "karisik Türkçe ve ascii metin",
    "1234 !?.,;",
    "ISIK ISIGI ISIKLAR",
]


def _corpus() -> str:
    return (ROOT / "data" / "corpus" / "sample.tr.txt").read_text(encoding="utf-8")


def tokenize_cases() -> list[dict]:
    return [_case("tokenize", s, [list(t) for t in trkit.tokenize(s)]) for s in TOKENIZE]


def stem_cases() -> list[dict]:
    words = sorted({t[0] for t in trkit.tokenize(_corpus()) if t[3] == "word"})
    extra = ["", "KİTAPLARIMIZ", "İstanbul'da", "ağaçlardan", "gözlükçülerden"]
    return [_case("stem", w, trkit.stem(w)) for w in extra + words]


def deasciify_cases() -> list[dict]:
    asciify = str.maketrans("çÇğĞıİöÖşŞüÜ", "cCgGiIoOsSuU")
    sentences = [s.strip() for s in _corpus().replace("\n", " ").split(". ")]
    picked = [s for s in sentences if 30 <= len(s) <= 160][::5][:200]
    inputs = DEASCIIFY_EDGE + [s.translate(asciify) for s in picked]
    return [_case("deasciify", s, trkit.deasciify(s)) for s in inputs]


def main() -> int:
    _write("suffix.json", "suffix",
           "Suffix engine contract. Generated from spec 03 section 13 golden "
           "pairs plus data/exceptions.toml; regenerate with tools/gen_vectors.py.",
           suffix_cases())
    _write("numbers.json", "numbers",
           "numwords() contract (spec 03 section 9).",
           number_cases())
    _write("search.json", "search",
           "Search contract (spec 04). search_key/stem_f5/search_tokens/"
           "meilisearch_preset.",
           search_cases())
    _write("tokenize.json", "tokenize",
           "tokenize() contract (spec 07): [text, start, end, kind], code point offsets.",
           tokenize_cases())
    _write("stem.json", "stem",
           "stem() contract (spec 08): Snowball Turkish 3.2.0 after Turkish lower(). "
           "Words from data/corpus/sample.tr.txt (CC BY 4.0, see data/corpus).",
           stem_cases())
    _write("deasciify.json", "deasciify",
           "deasciify() contract (spec 09). Sentences from data/corpus/sample.tr.txt "
           "(CC BY 4.0) with Turkish letters replaced by ASCII.",
           deasciify_cases())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
