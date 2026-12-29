#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0272/T06 — the rule, the skills and the adopted close
scaffold say what the close-profile code does."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop import adopt_feature as af

REPO_ROOT = Path(__file__).resolve().parent.parent
RULE = REPO_ROOT / ".specfuse/rules/close-discipline.md"
RULE_PACKAGED = REPO_ROOT / "specfuse/loop/data/rules/close-discipline.md"
SKILLS = ("draft-feature", "arm-gate")


def _skill(name: str, vendored: bool = False) -> Path:
    base = ".specfuse/skills" if vendored else "plugins/specfuse/skills"
    return REPO_ROOT / base / name / "SKILL.md"


class CloseProfileDocsTest(unittest.TestCase):

    def test_rule_names_both_profiles_and_the_fallback(self):
        text = RULE.read_text()
        for needle in (
            "close_profile", "`full`", "`light`", "initiative:",
            "loop.reflection_required", "contract_changes_acknowledged", "close-p",
        ):
            self.assertIn(needle, text, needle)
        self.assertEqual(text, RULE_PACKAGED.read_text())

    def test_draft_feature_recommends_light_with_threshold(self):
        text = _skill("draft-feature").read_text()
        self.assertIn("close_profile: light", text)
        self.assertIn("at most 5 substantive", text)

    def test_arm_gate_names_the_cli(self):
        text = _skill("arm-gate").read_text()
        self.assertIn("python3 -m specfuse.loop.close_profile", text)

    def test_vendored_skills_are_byte_identical(self):
        for name in SKILLS:
            self.assertEqual(
                _skill(name).read_bytes(), _skill(name, True).read_bytes(), name)


class AdoptedCloseScaffoldTest(unittest.TestCase):

    def test_initiative_close_asks_for_light_artifacts(self):
        body = af._close_wu("INIT-2026-0001/F08", True)
        self.assertIn("## Measurements", body)
        self.assertIn("planned:", body)
        self.assertNotIn("## Cost analysis", body)

    def test_no_initiative_close_is_the_standalone_body(self):
        body = af._close_wu("FEAT-2026-0001", False)
        self.assertIn("## Cost analysis", body)
        self.assertNotIn("planned:", body)
        self.assertEqual(body, af._close_wu("FEAT-2026-0001"))

    def test_adopt_feature_passes_initiative_through(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = af.adopt_feature({
                "feature_id": "INIT-2026-0001/F08", "title": "Archive widgets",
                "initiative": "INIT-2026-0001", "body": "b", "url": "u",
            }, Path(tmp))
            close = (folder / af._CLOSE_FILE).read_text()
        self.assertIn("## Measurements", close)
        self.assertNotIn("## Cost analysis", close)


if __name__ == "__main__":
    unittest.main()
