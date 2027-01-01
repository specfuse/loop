# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0265/T05: authoring surfaces state the oracle-reach rule."""

import pathlib
import re
import unittest

ROOT = pathlib.Path(__file__).parent.parent

# (canonical, copies)
PAIRS = [
    (".specfuse/rules/planning-discipline.md", ["specfuse/loop/data/rules/planning-discipline.md"]),
    (".specfuse/templates/GATE.template.md", ["specfuse/loop/data/templates/GATE.template.md"]),
    ("plugins/specfuse/skills/arm-gate/SKILL.md", [".specfuse/skills/arm-gate/SKILL.md"]),
    ("plugins/specfuse/skills/draft-feature/SKILL.md", [".specfuse/skills/draft-feature/SKILL.md"]),
    ("plugins/specfuse/skills/authoring-work-units/SKILL.md",
     [".specfuse/skills/authoring-work-units/SKILL.md"]),
    ("docs/methodology.md", ["specfuse/loop/data/docs/methodology.md"]),
]


def read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class OracleReachDocsTest(unittest.TestCase):
    def test_each_surface_names_the_check_and_the_fix(self):
        rule = read(".specfuse/rules/planning-discipline.md")
        m = re.search(r"^## 6\..*$", rule, re.M)
        self.assertIsNotNone(m, "planning-discipline.md has no `## 6.` heading")
        self.assertIn("oracle", m.group(0).lower())
        self.assertIn("every unit", m.group(0).lower())
        self.assertIn("--arming", rule)
        self.assertIn("skipped", rule)
        why = rule.split("## Why these live together", 1)[1]
        self.assertIn("§6", why)

        self.assertIn("specfuse lint --arming", read(".specfuse/templates/GATE.template.md"))
        self.assertIn("specfuse lint --arming",
                      read("plugins/specfuse/skills/arm-gate/SKILL.md"))
        for skill in ("draft-feature", "authoring-work-units"):
            text = read(f"plugins/specfuse/skills/{skill}/SKILL.md")
            self.assertIn("skipped", text, skill)
            self.assertIn("first unit", text, skill)
        self.assertIn("after every unit", read("docs/methodology.md"))

    def test_copies_are_byte_identical(self):
        for canonical, copies in PAIRS:
            for copy in copies:
                self.assertEqual(
                    (ROOT / canonical).read_bytes(), (ROOT / copy).read_bytes(),
                    f"{copy} differs from {canonical}")


if __name__ == "__main__":
    unittest.main()
