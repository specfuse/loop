#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Docs and skill name the answer-reference contract (FEAT-LOOP-2026-0268/T04)."""

from __future__ import annotations

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "plugins/specfuse/skills/unblock-wu/SKILL.md"
SKILL_COPY = ROOT / ".specfuse/skills/unblock-wu/SKILL.md"
DOCS = ROOT / "docs/methodology.md"
DOCS_COPY = ROOT / "specfuse/loop/data/docs/methodology.md"

DOC_TERMS = (
    "re_arm_history[].reason", "judge_edit_acknowledged.reason", "evidence",
    "judge_disabled_reason", "judge_disabled_answer_ref", "answer_ref",
    "failure_evidence", "INIT-YYYY-NNNN#(needs_human|standing)/<slug>",
    "re-arm-non-code-failure", "SPECFUSE_ORCH_STATE", "`INIT-` features only",
)
SKILL_TERMS = ("failure_evidence", "answer_ref", "gate", "command", "output",
               "could_not_run")


class AnswerRefsDocs(unittest.TestCase):
    def test_skill_copies_identical(self):
        self.assertEqual(SKILL.read_text(), SKILL_COPY.read_text())

    def test_skill_names_fields(self):
        text = SKILL.read_text()
        for term in SKILL_TERMS:
            self.assertIn(term, text)
        self.assertIn("The evidence text is the operator's, verbatim.", text)

    def test_docs_copies_identical(self):
        self.assertEqual(DOCS.read_text(), DOCS_COPY.read_text())

    def test_docs_name_contract(self):
        text = DOCS.read_text()
        for term in DOC_TERMS:
            self.assertIn(term, text, term)


if __name__ == "__main__":
    unittest.main()
