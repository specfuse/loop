# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
# FEAT-LOOP-2026-0263/T07: the `waits:` front-matter block, `wait_checks:` and
# the `waiting` status are documented for authors and operators.

import pathlib
import unittest

ROOT = pathlib.Path(__file__).parent.parent
SKILLS = ROOT / "plugins" / "specfuse" / "skills"


def _read(path: pathlib.Path) -> str:
    return path.read_text(encoding="utf-8")


class TestUnitWaitsDocs(unittest.TestCase):
    def test_author_docs_name_each_waits_key_with_default(self):
        text = _read(ROOT / "docs" / "methodology.md")
        for needle in (
            "waits:",
            "not_before",
            "check",
            "every",
            "15",
            "give_up_after",
            "7d",
            "--wait-limit",
            "60m",
            "return code 4",
            "waiting",
        ):
            self.assertIn(needle, text, f"docs/methodology.md missing {needle!r}")

    def test_template_points_at_waits(self):
        text = _read(ROOT / ".specfuse" / "templates" / "WU.template.md")
        self.assertIn("waits", text)

    def test_verification_docs_name_wait_checks(self):
        text = _read(SKILLS / "verification" / "SKILL.md")
        self.assertIn("wait_checks:", text)
        self.assertIn("timeout_seconds", text)
        self.assertIn("300", text)

    def test_authoring_skill_names_waits(self):
        text = _read(SKILLS / "authoring-work-units" / "SKILL.md")
        self.assertIn("waits:", text)

    def test_skills_mention_waiting(self):
        for name in ("unblock-wu", "attention", "gate-status"):
            text = _read(SKILLS / name / "SKILL.md")
            self.assertIn("waiting", text, f"{name} skill missing 'waiting'")

    def test_packaged_copies_identical(self):
        data = ROOT / "specfuse" / "loop" / "data"
        pairs = [
            (ROOT / "docs" / "methodology.md", data / "docs" / "methodology.md"),
            (
                ROOT / ".specfuse" / "templates" / "WU.template.md",
                data / "templates" / "WU.template.md",
            ),
        ]
        for canon, packed in pairs:
            self.assertEqual(_read(canon), _read(packed), str(canon))


if __name__ == "__main__":
    unittest.main()
