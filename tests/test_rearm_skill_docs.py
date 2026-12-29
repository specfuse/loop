#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`/unblock-wu` calls the rearm command; the docs name it (FEAT-LOOP-2026-0264/T05)."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins/specfuse/skills/unblock-wu/SKILL.md"
SKILL_COPY = ROOT / ".specfuse/skills/unblock-wu/SKILL.md"
DOC_PAIRS = (
    (ROOT / "docs/methodology.md", ROOT / "specfuse/loop/data/docs/methodology.md"),
    (ROOT / "docs/skills.md", ROOT / "specfuse/loop/data/docs/skills.md"),
)
COMMAND = "python3 -m specfuse.loop.rearm"


class SkillCallsCommand(unittest.TestCase):
    def test_skill_copies_identical(self):
        self.assertEqual(SKILL.read_text(), SKILL_COPY.read_text())

    def test_skill_runs_rearm(self):
        for path in (SKILL, SKILL_COPY):
            text = path.read_text()
            for term in (COMMAND, "--reason", "--unsandboxed --rationale",
                         "--reproduced", "--override"):
                self.assertIn(term, text, f"{path}: {term}")
            self.assertNotIn("perform ONE frontmatter write", text)


class SkillKeepsRules(unittest.TestCase):
    def test_rules_kept(self):
        text = SKILL.read_text()
        for term in ("Per-WU decision required",
                     "The evidence text is the operator's, verbatim.",
                     "re-arm rationale required", "--done --evidence"):
            self.assertIn(term, text, term)
        self.assertIn("### 3b. Recording a completed human step (`--done --evidence`)", text)


class DocsNameCommand(unittest.TestCase):
    def test_docs_name_command_and_match_copies(self):
        for doc, copy in DOC_PAIRS:
            self.assertIn(COMMAND, doc.read_text(), str(doc))
            self.assertEqual(doc.read_text(), copy.read_text(), str(doc))


if __name__ == "__main__":
    unittest.main()
