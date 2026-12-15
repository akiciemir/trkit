"""Run the shared golden vectors from inside unittest (spec 06)."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import sys
import unittest
from pathlib import Path

RUNNER = Path(__file__).resolve().parent.parent / "conformance" / "run.py"
DATA = Path(__file__).resolve().parents[3] / "data"


def _load_runner():
    spec = importlib.util.spec_from_file_location("trkit_conformance", RUNNER)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    sys.modules["trkit_conformance"] = module
    spec.loader.exec_module(module)
    return module


class TestConformance(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.runner = _load_runner()

    def test_all_vectors_pass(self) -> None:
        code = self.runner.main(["--data", str(DATA), "--quiet"])
        self.assertEqual(code, 0, "conformance runner reported a mismatch")

    def test_missing_module_is_exit_2(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            code = self.runner.main(["--data", str(DATA), "--module", "nope", "--quiet"])
        self.assertEqual(code, 2)

    def test_missing_data_dir_is_exit_2(self) -> None:
        with contextlib.redirect_stderr(io.StringIO()):
            code = self.runner.main(["--data", str(DATA / "does-not-exist"), "--quiet"])
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()