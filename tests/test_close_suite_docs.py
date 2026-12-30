#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0266/T06 — every surface that excludes `tier: broad` from the
session's tier also names `tier: close`; the example and the close rule describe
what the driver does."""

from __future__ import annotations

import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

CANONICAL = (
    ".specfuse/verification.yml.example",
    ".specfuse/rules/verification-discipline.md",
    ".specfuse/rules/result-contract.md",
    ".specfuse/templates/WU.template.md",
    "plugins/specfuse/skills/verification/SKILL.md",
    "plugins/specfuse/skills/derive-verification/SKILL.md",
)
# canonical file -> every copy that must be byte-identical to it
COPIES = {
    ".specfuse/verification.yml.example": ("specfuse/loop/data/verification.yml.example",),
    ".specfuse/rules/verification-discipline.md": ("specfuse/loop/data/rules/verification-discipline.md",),
    ".specfuse/rules/result-contract.md": ("specfuse/loop/data/rules/result-contract.md",),
    ".specfuse/rules/close-discipline.md": ("specfuse/loop/data/rules/close-discipline.md",),
    ".specfuse/templates/WU.template.md": ("specfuse/loop/data/templates/WU.template.md",),
    "plugins/specfuse/skills/verification/SKILL.md": (".specfuse/skills/verification/SKILL.md",),
    "plugins/specfuse/skills/derive-verification/SKILL.md": (".specfuse/skills/derive-verification/SKILL.md",),
}


def _read(rel: str) -> str:
    return (REPO_ROOT / rel).read_text()


class CloseSuiteDocsTest(unittest.TestCase):

    def test_every_tier_broad_surface_names_tier_close(self):
        for rel in CANONICAL:
            self.assertIn("tier: close", _read(rel), rel)

    def test_example_describes_the_close_suite(self):
        text = _read(".specfuse/verification.yml.example")
        for needle in ("close_suite", "_reuse_tree_key", "close_suite_gate_failure",
                       "`.specfuse/`", "changelog", "needs:"):
            self.assertIn(needle, text, needle)

    def test_close_discipline_names_driver_record_and_current_key(self):
        text = _read(".specfuse/rules/close-discipline.md")
        section = text[text.index("## 5."):text.index("## Split with project-local")]
        self.assertIn("driver record", section)
        self.assertIn("current key", section)

    def test_copies_are_byte_identical(self):
        for canon, copies in COPIES.items():
            for copy in copies:
                self.assertEqual(_read(canon), _read(copy), f"{copy} != {canon}")


if __name__ == "__main__":
    unittest.main()
