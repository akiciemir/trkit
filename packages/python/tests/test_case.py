"""Casing tests -- spec 01 section 6 property tests plus the golden traps."""

from __future__ import annotations

import unittest

import trkit


class TestLowerUpper(unittest.TestCase):
    def test_golden_pairs(self) -> None:
        self.assertEqual(trkit.lower("ISPARTA"), "ısparta")
        self.assertEqual(trkit.lower("İSTANBUL"), "istanbul")
        self.assertEqual(trkit.lower("I"), "ı")
        self.assertEqual(trkit.lower("İ"), "i")
        self.assertEqual(trkit.lower("KIZ"), "kız")
        self.assertEqual(trkit.lower("KİLİME"), "kilime")
        self.assertEqual(trkit.lower("IŞIK İSTANBUL"), "ışık istanbul")
        self.assertEqual(trkit.upper("ışık"), "IŞIK")
        self.assertEqual(trkit.upper("i"), "İ")
        self.assertEqual(trkit.upper("ı"), "I")

    def test_empty_string(self) -> None:
        for fn in (trkit.lower, trkit.upper, trkit.title, trkit.casefold):
            self.assertEqual(fn(""), "")

    def test_non_string_raises(self) -> None:
        for value in (None, 1, b"I", ["I"]):
            with self.assertRaises(TypeError):
                trkit.lower(value)  # type: ignore[arg-type]

    def test_input_not_mutated(self) -> None:
        source = "IŞIK"
        trkit.lower(source)
        trkit.upper(source)
        trkit.title(source)
        self.assertEqual(source, "IŞIK")

    def test_decomposed_input(self) -> None:
        # U+0130 is a composition exclusion, so NFC alone cannot fix this.
        self.assertEqual(trkit.lower("i\u0307"), "i")
        self.assertEqual(trkit.upper("i\u0307"), "İ")

    def test_no_combining_dot_in_upper(self) -> None:  # P2
        for s in ("İSTANBUL", "ışık", "i", "ı", "IŞIK"):
            self.assertNotIn("\u0307", trkit.upper(s))

    def test_ascii_matches_stdlib(self) -> None:  # P6 (corrected -- see note)
        # P6 as written in spec 01 section 6 cannot hold for I/i/ı/İ: those are
        # exactly the code points trkit exists to change. For every other ASCII
        # character the platform behaviour must be preserved byte for byte.
        for s in ("Hello World", "ABC-123_x", "  spaced  "):
            self.assertEqual(trkit.lower(s), s.lower())
            self.assertEqual(trkit.upper(s), s.upper())
        self.assertEqual(trkit.lower("I"), "ı")  # not str.lower()
        self.assertEqual(trkit.upper("i"), "İ")  # not str.upper()

    def test_round_trip(self) -> None:  # P4
        for s in ("IŞIK", "İSTANBUL", "ığdır", "Çağrı Düğmesi", "ışık"):
            self.assertEqual(trkit.upper(trkit.lower(s)), trkit.upper(s))

    def test_idempotent(self) -> None:  # P1, P3
        for s in ("IŞIK", "İstanbul", "KİLİME"):
            self.assertEqual(trkit.lower(trkit.lower(s)), trkit.lower(s))
            self.assertEqual(trkit.upper(trkit.upper(s)), trkit.upper(s))
            self.assertEqual(trkit.casefold(trkit.casefold(s)), trkit.casefold(s))


class TestCasefold(unittest.TestCase):
    def test_golden(self) -> None:
        self.assertEqual(trkit.casefold("İ"), "i")
        self.assertEqual(trkit.casefold("ı"), "i")
        self.assertEqual(trkit.casefold("IŞIK"), "isik")
        self.assertEqual(trkit.casefold("IŞIK İSTANBUL"), "isik istanbul")

    def test_casefold_is_fold(self) -> None:  # spec 02 section 3.1
        for s in ("IŞIK", "Çağrı", "Türkiye'de", ""):
            self.assertEqual(trkit.casefold(s), trkit.fold(s))


class TestTitle(unittest.TestCase):
    def test_apostrophe_does_not_start_a_word(self) -> None:
        self.assertEqual(
            trkit.title("ankara'nın kitapları"), "Ankara'nın Kitapları"
        )
        self.assertEqual(
            trkit.title("ankara\u2019n\u0131n"), "Ankara'n\u0131n"
        )

    def test_golden(self) -> None:
        self.assertEqual(trkit.title("ığdır"), "Iğdır")
        self.assertEqual(trkit.title("ışık"), "Işık")
        self.assertEqual(trkit.title("istanbul"), "İstanbul")
        self.assertEqual(trkit.title("t.c. kimlik"), "T.C. Kimlik")
        self.assertEqual(trkit.title("123abc"), "123abc")
        self.assertEqual(trkit.title("a-b c"), "A-B C")
        self.assertEqual(trkit.title("'' quoted''"), "'' Quoted''")

    def test_digits_keep_the_word_closed(self) -> None:
        self.assertEqual(trkit.title("1. sınıf ışık"), "1. Sınıf Işık")

    def test_title_is_idempotent(self) -> None:  # P5 (corrected -- see note)
        # The spec wrote P5 as "lower(title(x)) == title(lower(x))", which can
        # never hold: one side is lower case, the other is title case. The
        # property that does hold -- and that the implementation guarantees --
        # is idempotence.
        for s in ("ankara'nın kitapları", "IŞIK İSTANBUL", "ışık ığdır",
                  "t.c. kimlik", "İSTANBUL büyükŞehir"):
            once = trkit.title(s)
            self.assertEqual(trkit.title(once), once, s)


if __name__ == "__main__":
    unittest.main()