#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0269/T05: the docs and example describe sensitivity keys."""

from __future__ import annotations

import unittest
from pathlib import Path

from specfuse.loop import _miniyaml
from specfuse.loop.lint_monitoring import validate_monitoring

_ROOT = Path(__file__).resolve().parent.parent
_CONCEPTS = _ROOT / "docs" / "concepts"
_PACKAGED = _ROOT / "specfuse" / "loop" / "data"
_EXAMPLE = _ROOT / ".specfuse" / "monitoring.yml.example"


def _section(text: str, heading: str) -> str:
    start = text.index(heading)
    end = text.find("\n### ", start + 1)
    return text[start:] if end == -1 else text[start:end]


class SecuritySensitiveDocsTest(unittest.TestCase):
    def test_schema_doc_names_every_key(self) -> None:
        text = (_CONCEPTS / "monitoring-schema.md").read_text()
        for key in ("sensitivity", "report_fields", "allow_diagnosis",
                    "allow_public_repo", "security"):
            self.assertIn(key, text)

    def test_finding_to_fix_doc(self) -> None:
        text = (_CONCEPTS / "monitoring-to-fix.md").read_text()
        for needle in ("`security` label", "allow_public_repo", "allow_diagnosis",
                       "security_sensitive", "Edit-history limit"):
            self.assertIn(needle, text)

    def test_runners_doc_names_sensitive_variant(self) -> None:
        text = (_CONCEPTS / "monitoring-runners.md").read_text()
        section = _section(text, "### What a finding contains")
        self.assertIn("sensitive variant", section)

    def test_example_parses_lints_and_has_sensitive_check(self) -> None:
        data = _miniyaml.parse(_EXAMPLE.read_text())
        self.assertEqual(validate_monitoring(_EXAMPLE), [])
        checks = [c for comp in data["components"] for c in comp.get("checks") or []]
        self.assertTrue(any(c.get("sensitivity") == "security" for c in checks))

    def test_packaged_copies_identical(self) -> None:
        for name in ("monitoring-schema.md", "monitoring-to-fix.md", "monitoring-runners.md"):
            self.assertEqual((_CONCEPTS / name).read_bytes(),
                             (_PACKAGED / "docs" / "concepts" / name).read_bytes())
        self.assertEqual(_EXAMPLE.read_bytes(),
                         (_PACKAGED / "monitoring.yml.example").read_bytes())


if __name__ == "__main__":
    unittest.main()
