"""search module tests (spec 04)."""

from __future__ import annotations

import unittest

import trkit


class TestSearchKey(unittest.TestCase):
    def test_examples(self) -> None:
        self.assertEqual(trkit.search_key("IŞIK"), "isik")
        self.assertEqual(trkit.search_key("ışık"), "isik")
        self.assertEqual(trkit.search_key("İSTANBUL'da"), "istanbul'da")
        self.assertEqual(trkit.search_key("Ğüneş"), "gunes")
        self.assertEqual(trkit.search_key("ÇİĞLIK"), "ciglik")

    def test_idempotent(self) -> None:
        for text in ("IŞIK İSTANBUL", "Ğüneş ÇİĞLIK", "a\u0307", "élan"):
            key = trkit.search_key(text)
            self.assertEqual(trkit.search_key(key), key)

    def test_no_turkish_letters(self) -> None:
        key = trkit.search_key("IŞIK ÇĞİÖŞÜ âîû")
        for ch in "çğıöşüâîû":
            self.assertNotIn(ch, key)


class TestStemF5(unittest.TestCase):
    def test_examples(self) -> None:
        self.assertEqual(trkit.stem_f5("kitaplar"), "kitap")
        self.assertEqual(trkit.stem_f5("kitabımızdan"), "kitab")
        self.assertEqual(trkit.stem_f5("IŞIK"), "isik")
        self.assertEqual(trkit.stem_f5("evden"), "evden")
        self.assertEqual(trkit.stem_f5("evde"), "evde")

    def test_idempotent_and_bounded(self) -> None:
        for text in ("kitaplar", "IŞIK", "İstanbul'da", "2026", "a"):
            stem = trkit.stem_f5(text)
            self.assertEqual(trkit.stem_f5(stem), stem)
            self.assertLessEqual(len(stem), max(5, len(trkit.search_key(text))))


class TestSearchTokens(unittest.TestCase):
    def test_apostrophe(self) -> None:
        self.assertEqual(
            trkit.search_tokens("İstanbul'da"),
            [["İstanbul'da", "istanbul'da", "istan"]],
        )

    def test_numbers_kept_single_chars_dropped(self) -> None:
        tokens = trkit.search_tokens("2026 yılı! a b İstanbul, Ankara")
        keys = [t[1] for t in tokens]
        self.assertIn("2026", keys)
        self.assertIn("istanbul", keys)
        self.assertNotIn("a", keys)
        self.assertNotIn("b", keys)

    def test_shape(self) -> None:
        for token in trkit.search_tokens("Merhaba dünya"):
            self.assertEqual(len(token), 3)
            self.assertEqual(token[2], trkit.stem_f5(token[1]))


class TestMeilisearchPreset(unittest.TestCase):
    def test_deterministic(self) -> None:
        self.assertEqual(trkit.meilisearch_preset(), trkit.meilisearch_preset())

    def test_shape(self) -> None:
        preset = trkit.meilisearch_preset()
        self.assertEqual(preset["separatorToIndex"], ["'", "-"])
        self.assertEqual(preset["prefixSearch"], "last")
        self.assertTrue(preset["typoTolerance"]["enabled"])
        self.assertEqual(
            preset["typoTolerance"]["minWordSizeForTypos"],
            {"oneTypo": 5, "twoTypos": 9},
        )
        self.assertEqual(preset["stopWords"], trkit.stopwords())
        self.assertEqual(preset["synonyms"]["tv"], ["televizyon"])
        self.assertEqual(preset["synonyms"]["telefon"], ["cep", "gsm"])


if __name__ == "__main__":
    unittest.main()
