"""FEAT-LOOP-2026-0267/T04: the methodology doc defines could_not_run, its two
failure classes and the project-extensible marker list."""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOC = ROOT / "docs" / "methodology.md"
PACKAGED = ROOT / "specfuse" / "loop" / "data" / "docs" / "methodology.md"


class CouldNotRunDocs(unittest.TestCase):
    def test_methodology_names_the_terms(self):
        text = DOC.read_text(encoding="utf-8")
        for term in ("could_not_run", "sandbox", "environment",
                     "environment_markers"):
            with self.subTest(term=term):
                self.assertIn(term, text)

    def test_defaults_doc_names_environment_markers(self):
        text = DOC.read_text(encoding="utf-8")
        self.assertIn("defaults.environment_markers", text)

    def test_close_reports_unrun_gate_as_unverified(self):
        text = DOC.read_text(encoding="utf-8")
        self.assertIn("What the loop did NOT verify", text)

    def test_packaged_copy_identical(self):
        self.assertEqual(DOC.read_bytes(), PACKAGED.read_bytes())


if __name__ == "__main__":
    unittest.main()
