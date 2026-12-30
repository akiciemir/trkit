"""Deterministic fuzz over the invariants in PLAN section 9.

`random.Random(0xC0FFEE)` keeps the run reproducible: same seed, same corpus,
same failures (spec 06 section 6).
"""

from __future__ import annotations

import random
import unittest

import trkit

SEED = 0xC0FFEE
ALPHABET = (
    "abcçdefgğhıijklmnoöprsştuüvyz"
    "ABCÇDEFGĞHIİJKLMNOÖPRSŞTUÜVYZ"
    "0123456789 '-.,_"
    "\u200b\u00ad\u2019\u2014\u0130\u0131\u0307"
)


def corpus(n: int = 400, max_len: int = 24) -> list[str]:
    rng = random.Random(SEED)
    out = ["", "I", "İ", "ı", "i", "ISPARTA", "İSTANBUL", "ışık"]
    for _ in range(n):
        length = rng.randrange(0, max_len)
        out.append("".join(rng.choice(ALPHABET) for _ in range(length)))
    return out


class TestInvariants(unittest.TestCase):
    def test_lower_idempotent(self) -> None:
        for s in corpus():
            once = trkit.lower(s)
            self.assertEqual(trkit.lower(once), once, ascii(s))

    def test_upper_idempotent(self) -> None:
        for s in corpus():
            once = trkit.upper(s)
            self.assertEqual(trkit.upper(once), once, ascii(s))

    def test_casefold_idempotent(self) -> None:
        for s in corpus():
            once = trkit.casefold(s)
            self.assertEqual(trkit.casefold(once), once, ascii(s))

    def test_upper_has_no_combining_dot(self) -> None:
        for s in corpus():
            self.assertNotIn("\u0307", trkit.upper(s), ascii(s))

    def test_clean_idempotent(self) -> None:
        for s in corpus():
            once = trkit.clean(s)
            self.assertEqual(trkit.clean(once), once, ascii(s))

    def test_fold_idempotent(self) -> None:
        for s in corpus():
            once = trkit.fold(s)
            self.assertEqual(trkit.fold(once), once, ascii(s))

    def test_slug_idempotent(self) -> None:
        for s in corpus():
            once = trkit.slug(s)
            self.assertEqual(trkit.slug(once), once, ascii(s))

    def test_slug_has_no_turkish_letters(self) -> None:
        for s in corpus():
            out = trkit.slug(s)
            for ch in "çğıöşüâîû":
                self.assertNotIn(ch, out, ascii(s))

    def test_slug_is_ascii(self) -> None:
        for s in corpus():
            self.assertTrue(trkit.slug(s).isascii(), ascii(s))

    def test_fold_has_no_turkish_letters(self) -> None:
        for s in corpus():
            out = trkit.fold(s)
            for ch in "çğıöşüâîû":
                self.assertNotIn(ch, out, ascii(s))

    def test_fold_and_casefold_agree(self) -> None:
        for s in corpus():
            self.assertEqual(trkit.fold(s), trkit.casefold(s), ascii(s))

    def test_empty_is_empty(self) -> None:
        for fn in (trkit.lower, trkit.upper, trkit.title, trkit.clean,
                   trkit.fold, trkit.casefold, trkit.slug, trkit.fix_mojibake,
                   trkit.normalize, trkit.nfc, trkit.nfd):
            self.assertEqual(fn(""), "", fn.__name__)

    def test_mojibake_idempotent(self) -> None:
        for s in corpus(150):
            once = trkit.fix_mojibake(s)
            self.assertEqual(trkit.fix_mojibake(once), once, ascii(s))


class TestCombiningMarks(unittest.TestCase):
    """2026-12-05: idempotency with combining marks and dim with exception words."""

    ALPHABET = list("aeiıoöuüIİŞşÇçĞğktâîûéßΣẞϴẗï ") + [
        chr(c) for c in (0x307, 0x301, 0x308, 0x302, 0x327, 0x323, 0x2019)
    ]

    def test_idempotent_with_marks(self) -> None:
        rnd = random.Random(0xC0FFEE)
        fns = (trkit.lower, trkit.upper, trkit.title, trkit.fold, trkit.search_key)
        for _ in range(5000):
            s = "".join(rnd.choice(self.ALPHABET) for _ in range(rnd.randint(0, 10)))
            for fn in fns:
                once = fn(s)
                self.assertEqual(fn(once), once, f"{fn.__name__}({s!r})")
            self.assertEqual(trkit.upper(trkit.lower(s)), trkit.upper(s), f"P4 {s!r}")
            self.assertFalse(set(trkit.search_key(s)) & set("çğıöşüâîû"), f"P2 {s!r}")

    def test_dim_uses_exception_acc(self) -> None:
        for word in trkit.exceptions()["words"]:
            poss = trkit.suffix(word, "poss")
            self.assertEqual(trkit.suffix(poss, "plur"), trkit.suffix(word, "dim"), word)


if __name__ == "__main__":
    unittest.main()