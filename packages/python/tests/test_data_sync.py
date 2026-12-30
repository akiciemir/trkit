"""Data layer tests -- spec 05 sections 2 and 8."""

from __future__ import annotations

import hashlib
import json
import unittest
from pathlib import Path

import trkit
from trkit import _data

REPO_ROOT = Path(__file__).resolve().parents[3]


class TestManifest(unittest.TestCase):
    def test_manifest_matches(self) -> None:
        """The packaged data must hash exactly like data/MANIFEST.json says."""
        manifest = trkit.data_manifest()
        self.assertEqual(manifest["spec"], trkit.spec_version())

        for entry in manifest["files"]:
            path = trkit.data_path() / entry["path"]
            self.assertTrue(path.exists(), f"{entry['path']} is not packaged")
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest, entry["sha256"], entry["path"])
            self.assertEqual(path.stat().st_size, entry["bytes"], entry["path"])

    def test_repository_copy_is_identical(self) -> None:
        """The monorepo source of truth and the packaged copy must not drift."""
        for entry in trkit.data_manifest()["files"]:
            source = REPO_ROOT / "data" / entry["path"]
            copy = trkit.data_path() / entry["path"]
            self.assertTrue(source.exists(), f"{entry['path']} missing in data/")
            self.assertEqual(
                source.read_bytes(), copy.read_bytes(), f"{entry['path']} drifted"
            )

    def test_vectors_are_in_sync(self) -> None:
        repo_vectors = REPO_ROOT / "data" / "vectors"
        packaged = trkit.data_path() / "vectors"
        self.assertTrue(repo_vectors.is_dir(), "data/vectors is missing")
        # suffix.corpus.json is repo-only (PLAN §10), not a registered vector
        names = sorted(
            p.name for p in repo_vectors.glob("*.json") if p.name != "suffix.corpus.json"
        )
        self.assertTrue(names, "data/vectors is empty")
        for name in names:
            copy = packaged / name
            self.assertTrue(copy.exists(), f"{name} is not packaged")
            self.assertEqual(
                (repo_vectors / name).read_bytes(),
                copy.read_bytes(),
                f"{name} drifted",
            )

    def test_version_file(self) -> None:
        version = (trkit.data_path() / "VERSION").read_text(encoding="utf-8")
        fields = dict(
            line.split("=", 1) for line in version.strip().splitlines() if line
        )
        self.assertEqual(fields["spec"], trkit.spec_version())
        manifest_text = (trkit.data_path() / "MANIFEST.json").read_bytes()
        self.assertEqual(
            fields["manifest-sha256"], hashlib.sha256(manifest_text).hexdigest()
        )


class TestDataContent(unittest.TestCase):
    def test_schema_present(self) -> None:
        for name in ("exceptions.toml", "abbreviations.toml", "letters.toml",
                     "stopwords.tr.toml"):
            self.assertIn("schema", _data._read_toml(name), name)

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(_data.DataError):
            _data._read_toml("nope.toml")

    def test_exceptions_shape(self) -> None:
        data = trkit.exceptions()
        for section in ("words", "softening_exempt", "no_buffer", "double_final", "repair"):
            self.assertIn(section, data)
        self.assertEqual(data["words"]["rol"]["acc"], "rolü")

    def test_letters_and_abbreviations(self) -> None:
        self.assertEqual(trkit.letters()["Ç"], "çe")
        self.assertEqual(trkit.abbreviations()["TBMM"], "te be me me")

    def test_stopwords_are_folded(self) -> None:
        words = trkit.stopwords()
        self.assertTrue(words)
        self.assertEqual(words, sorted(words))
        for word in words:
            self.assertTrue(word.isascii(), word)
            self.assertEqual(trkit.fold(word), word, word)

    def test_exceptions_returns_a_copy(self) -> None:
        trkit.exceptions()["words"]["su"]["acc"] = "changed"
        self.assertEqual(trkit.suffix("su", "acc"), "suyu")

    def test_load_exceptions_returns_a_copy(self) -> None:
        merged = trkit.load_exceptions({"words": {"test": {"acc": "testi"}}})
        self.assertEqual(merged["words"]["test"]["acc"], "testi")
        self.assertNotIn("test", trkit.exceptions()["words"])


class TestVersions(unittest.TestCase):
    def test_spec_version(self) -> None:
        self.assertEqual(trkit.spec_version(), "1.0.0")
        self.assertEqual(trkit.__spec_version__, "1.0.0")

    def test_unicode_version_is_reported(self) -> None:
        self.assertRegex(trkit.unicode_version(), r"^\d+\.\d+\.\d+$")

    def test_manifest_is_json(self) -> None:
        json.dumps(trkit.data_manifest())


if __name__ == "__main__":
    unittest.main()