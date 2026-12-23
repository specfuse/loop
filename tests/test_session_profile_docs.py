"""The lifecycles doc carries an "Unattended session permissions" section
(FEAT-LOOP-2026-0259/T07)."""

import re
import unittest
from pathlib import Path

DOC = Path(__file__).resolve().parent.parent / "docs" / "lifecycles.md"
HEADING = "### Unattended session permissions"


def _section() -> str:
    text = DOC.read_text(encoding="utf-8")
    start = text.find(HEADING)
    if start < 0:
        return ""
    rest = text[start + len(HEADING):]
    end = re.search(r"^#{1,3} |^---$", rest, re.MULTILINE)
    return rest[: end.start()] if end else rest


class SessionProfileDocsTest(unittest.TestCase):
    def test_section_exists(self):
        self.assertTrue(_section(), f"{HEADING!r} missing from docs/lifecycles.md")

    def test_section_covers_required_terms(self):
        section = _section()
        for term in (
            "agent-settings.json",
            "dontAsk",
            "bypass_rationale",
            "denied tool calls",
            "merge posture",
            "dedicated OS user",
            "#3647",
        ):
            with self.subTest(term=term):
                self.assertIn(term, section)


if __name__ == "__main__":
    unittest.main()
