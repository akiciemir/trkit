"""Normalization tests -- spec 02 section 7 property tests."""

from __future__ import annotations

import unittest

import trkit

ZWSP = "\u200b"
ZWNJ = "\u200c"
RLO = "\u202e"
NBSP = "\u00a0"
SHY = "\u00ad"


class TestClean(unittest.TestCase):
    def test_whitespace(self) -> None:
        self.assertEqual(trkit.clean("a" + NBSP + "b"), "a b")
        self.assertEqual(trkit.clean("a\tb\nc"), "a b c")
        self.assertEqual(trkit.clean("  Türkçe   metin  "), "Türkçe metin")
        self.assertEqual(trkit.clean(""), "")

    def test_invisible_characters(self) -> None:
        self.assertEqual(trkit.clean("I" + ZWSP + "I"), "II")
        self.assertEqual(trkit.clean("a" + SHY + "b"), "ab")

    def test_zwnj_option(self) -> None:
        self.assertEqual(trkit.clean("a" + ZWNJ + "b", keep_zwnj=True), "a" + ZWNJ + "b")
        self.assertEqual(trkit.clean("a" + ZWNJ + "b"), "ab")

    def test_directions_option(self) -> None:
        self.assertEqual(trkit.clean("a" + RLO + "b"), "a" + RLO + "b")
        self.assertEqual(trkit.clean("a" + RLO + "b", directions=True), "ab")

    def test_punctuation(self) -> None:
        self.assertEqual(trkit.clean("\u201cmerhaba\u201d"), '"merhaba"')
        self.assertEqual(trkit.clean("a\u2014b"), "a-b")
        self.assertEqual(trkit.clean("ankara\u2019n\u0131n"), "ankara'n\u0131n")

    def test_idempotent(self) -> None:  # P1
        for s in ("  a  b  ", "a" + ZWSP + "b", "\u201cm\u201d", "a\u00adb"):
            once = trkit.clean(s)
            self.assertEqual(trkit.clean(once), once)

    def test_options_are_forwarded(self) -> None:
        self.assertEqual(
            trkit.clean("  a  b  ", collapse_spaces=False, trim=False), "  a  b  "
        )


class TestFold(unittest.TestCase):
    def test_golden(self) -> None:
        self.assertEqual(trkit.fold("IŞIK İSTANBUL"), "isik istanbul")
        self.assertEqual(trkit.fold("Çağrı"), "cagri")
        self.assertEqual(trkit.fold("ışık"), "isik")

    def test_idempotent(self) -> None:  # P2
        for s in ("IŞIK", "Çağrı Düğmesi", "Türkiye'de", "ışık"):
            once = trkit.fold(s)
            self.assertEqual(trkit.fold(once), once)

    def test_no_turkish_letters(self) -> None:
        out = trkit.fold("çğıöşüâîû ÇĞİÖŞÜ")
        for ch in "çğıöşüâîû":
            self.assertNotIn(ch, out)

    def test_diacritics_option(self) -> None:
        self.assertEqual(trkit.fold("\u00e0 la carte"), "\u00e0 la carte")
        self.assertEqual(trkit.fold("\u00e0 la carte", diacritics=True), "a la carte")


class TestSlug(unittest.TestCase):
    def test_golden(self) -> None:
        self.assertEqual(
            trkit.slug("\u00c7\u0131\u011fl\u0131k \u015e\u00f6leni 2026!"),
            "ciglik-soleni-2026",
        )
        self.assertEqual(trkit.slug("IŞIK İSTANBUL"), "isik-istanbul")
        self.assertEqual(trkit.slug("  Türkçe   metin  "), "turkce-metin")
        self.assertEqual(trkit.slug("İstanbul'da yağmur"), "istanbulda-yagmur")
        self.assertEqual(trkit.slug("---"), "")
        self.assertEqual(trkit.slug("ŞÖLENİ"), "soleni")
        self.assertEqual(trkit.slug(""), "")

    def test_no_turkish_letters(self) -> None:  # P4
        for s in ("Çığlık Şöleni", "IŞIK İSTANBUL", "Çağrı Düğmesi", "ğüzel"):
            for ch in "çğıöşüâîû":
                self.assertNotIn(ch, trkit.slug(s))

    def test_idempotent(self) -> None:  # P3
        for s in ("Çığlık Şöleni 2026!", "IŞIK İSTANBUL", "file.txt", "a--b"):
            once = trkit.slug(s)
            self.assertEqual(trkit.slug(once), once)

    def test_options(self) -> None:
        self.assertEqual(trkit.slug("file.txt", keep="."), "file.txt")
        self.assertEqual(trkit.slug("file.txt"), "file-txt")
        self.assertEqual(trkit.slug("a b c", sep="_"), "a_b_c")
        self.assertEqual(trkit.slug("uzun başlık metni", max_len=8), "uzun")
        self.assertEqual(trkit.slug("ab", min_len=3), "")


class TestMojibake(unittest.TestCase):
    def test_golden(self) -> None:
        self.assertEqual(trkit.fix_mojibake("\u00c4\u00b1"), "\u0131")
        self.assertEqual(trkit.fix_mojibake("\u00c3\u00a7"), "\u00e7")
        self.assertEqual(trkit.fix_mojibake("\u00c3\u00bc"), "\u00fc")
        self.assertEqual(trkit.fix_mojibake("\u00c5\u017e"), "\u015e")
        self.assertEqual(trkit.fix_mojibake(""), "")

    def test_untouched(self) -> None:
        for s in ("\u00c4rger", "na\u00efve", "T\u00fcrk\u00e7e \u0130stanbul 2026"):
            self.assertEqual(trkit.fix_mojibake(s), s)

    def test_idempotent(self) -> None:  # P5
        for s in ("\u00c4\u00b1", "\u00c3\u00a7i\u00c3\u00a7l\u00c3\u00bck", "emoji \U0001f389"):
            once = trkit.fix_mojibake(s)
            self.assertEqual(trkit.fix_mojibake(once), once)


class TestNormalize(unittest.TestCase):
    def test_pipeline(self) -> None:
        self.assertEqual(trkit.normalize("  IŞIK   İSTANBUL!  "), "IŞIK İSTANBUL!")
        self.assertEqual(
            trkit.normalize("  IŞIK   İSTANBUL!  ", fold=True), "isik istanbul!"
        )

    def test_mojibake_is_off_by_default(self) -> None:
        broken = "\u00c3\u00a7i\u00c3\u00a7l\u00c3\u00bck"
        self.assertEqual(trkit.normalize(broken), broken)
        self.assertEqual(trkit.normalize(broken, mojibake=True), "\u00e7i\u00e7l\u00fck")

    def test_nfc_nfd_round_trip(self) -> None:
        for s in ("\u0130", "\u015f", "caf\u00e9"):
            self.assertEqual(trkit.nfc(trkit.nfd(s)), s)


if __name__ == "__main__":
    unittest.main()