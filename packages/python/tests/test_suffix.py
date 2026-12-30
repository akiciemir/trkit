"""suffix + numwords tests (spec 03)."""

from __future__ import annotations

import unittest
from unittest import mock

import trkit


class TestGoldenPairs(unittest.TestCase):
    def test_softening(self) -> None:
        pairs = [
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
        ]
        for word, kind, expected in pairs:
            self.assertEqual(trkit.suffix(word, kind), expected, (word, kind))

    def test_absorb_and_buffer(self) -> None:
        pairs = [
            ("göz", "gen", "gözün"),
            ("göz", "dat", "göze"),
            ("süt", "loc", "sütte"),
            ("kedi", "gen", "kedinin"),
            ("böyle", "dat", "böyleye"),
        ]
        for word, kind, expected in pairs:
            self.assertEqual(trkit.suffix(word, kind), expected, (word, kind))

    def test_proper_nouns(self) -> None:
        self.assertEqual(trkit.suffix("İstanbul", "acc"), "İstanbul'u")
        self.assertEqual(trkit.suffix("Ankara", "gen"), "Ankara'nın")
        self.assertEqual(trkit.suffix("Ankara", "abl"), "Ankara'dan")

    def test_numbers(self) -> None:
        self.assertEqual(trkit.suffix("6", "dat"), "6'ya")
        self.assertEqual(trkit.suffix("45", "loc"), "45'te")
        self.assertEqual(trkit.suffix("100", "abl"), "100'den")
        self.assertEqual(trkit.suffix("45,5", "dat"), "45,5'e")
        self.assertEqual(trkit.suffix("6.", "dat"), "6.")

    def test_acronyms(self) -> None:
        self.assertEqual(trkit.suffix("TBMM", "dat"), "TBMM'ye")
        self.assertEqual(trkit.suffix("NATO", "dat"), "NATO'ya")
        self.assertEqual(trkit.suffix("ABD", "dat"), "ABD'ye")

    def test_exception_table_wins(self) -> None:
        self.assertEqual(trkit.suffix("saat", "abl"), "saatten")
        self.assertEqual(trkit.suffix("oğul", "plur"), "oğullar")
        self.assertEqual(trkit.suffix("at", "acc"), "atı")
        self.assertEqual(trkit.suffix("uç", "acc"), "ucu")

    def test_vowelless_word_untouched(self) -> None:
        self.assertEqual(trkit.suffix("trk", "acc"), "trk")

    def test_apostrophe_option(self) -> None:
        self.assertEqual(trkit.suffix("Ankara", "dat", apostrophe=False), "Ankaraya")
        self.assertEqual(trkit.suffix("6", "dat", apostrophe=False), "6ya")

    def test_aliases_and_errors(self) -> None:
        self.assertEqual(trkit.suffix("kitap", "belirtme"), "kitabı")
        self.assertEqual(trkit.suffix("araba", "accusative"), "arabayı")
        self.assertEqual(trkit.suffix("araba", "iyelik"), "arabası")
        self.assertEqual(trkit.suffix("kitap", "isim"), "kitap")
        self.assertEqual(trkit.canonical_kind("çoğul"), "plur")
        with self.assertRaises(ValueError):
            trkit.suffix("kitap", "nope")
        with self.assertRaises(ValueError):
            trkit.canonical_kind(3)  # type: ignore[arg-type]

    def test_repair(self) -> None:
        self.assertEqual(trkit.suffix("Ã§iÃ§lÃ¼k", "acc"), "çiçlüğü")

    def test_lookup_does_not_fold(self) -> None:
        pairs = (("çan", "gen", "çanın"), ("şu", "dat", "şuya"), ("kâr", "acc", "kârı"))
        for word, kind, want in pairs:
            self.assertEqual(trkit.suffix(word, kind), want)

    def test_number_strings(self) -> None:
        for text, want in (
            ("1.000", "bin"),
            ("1.234,5", "bin iki yüz otuz dört"),
            ("1.23", "bir"),
            ("-5", "eksi beş"),
        ):
            self.assertEqual(trkit.numwords(text), want)
        for text in ("", "1_000", "٣", "5x", "--5", "1."):
            with self.assertRaises(ValueError):
                trkit.numwords(text)

    def test_abbreviation_suffix_field(self) -> None:
        table = {"TC": {"reading": "em", "suffix": "ye"}}
        with mock.patch.object(trkit._suffix, "abbreviations", lambda: table):
            self.assertEqual(trkit.suffix("TC", "dat"), "TC'ye")


class TestNumWords(unittest.TestCase):
    def test_examples(self) -> None:
        self.assertEqual(trkit.numwords(0), "sıfır")
        self.assertEqual(trkit.numwords(45), "kırk beş")
        self.assertEqual(trkit.numwords(100), "yüz")
        self.assertEqual(trkit.numwords(1000), "bin")
        self.assertEqual(trkit.numwords(999999999),
                         "dokuz yüz doksan dokuz milyon dokuz yüz doksan "
                         "dokuz bin dokuz yüz doksan dokuz")

    def test_decimal_and_sign(self) -> None:
        self.assertEqual(trkit.numwords("45,5"), "kırk beş")
        self.assertEqual(trkit.numwords(-7), "eksi yedi")
        self.assertEqual(trkit.numwords(45.9), "kırk beş")

    def test_errors(self) -> None:
        with self.assertRaises(ValueError):
            trkit.numwords(10**9)
        with self.assertRaises(TypeError):
            trkit.numwords(True)
        with self.assertRaises(ValueError):
            trkit.numwords("abc")


if __name__ == "__main__":
    unittest.main()
