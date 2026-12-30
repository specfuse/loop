#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Unit cases for `specfuse.loop.oracle_reach` (FEAT-LOOP-2026-0265/T01)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop import oracle_reach
from tests.test_oracle_reach_oracle import build_feature


class CommandTokenTest(unittest.TestCase):
    def test_plain_token(self):
        self.assertIn("scripts/x.sh", oracle_reach._command_tokens("bash scripts/x.sh"))

    def test_double_colon_splits_a_node_id(self):
        toks = oracle_reach._command_tokens("python3 -m pytest tests/a.py::T::test_b")
        self.assertIn("tests/a.py", toks)

    def test_equals_takes_the_right_hand_side(self):
        toks = oracle_reach._command_tokens("run --spec=docs/x.md FILE=tests/y.py::t")
        self.assertIn("docs/x.md", toks)
        self.assertIn("tests/y.py", toks)

    def test_quotes_are_removed(self):
        toks = oracle_reach._command_tokens("test -f 'docs/x.md' \"tests/z.py\"")
        self.assertIn("docs/x.md", toks)
        self.assertIn("tests/z.py", toks)

    def test_and_and_separates_commands(self):
        toks = oracle_reach._command_tokens("pytest tests/a.py&&bash scripts/b.sh")
        self.assertIn("tests/a.py", toks)
        self.assertIn("scripts/b.sh", toks)


class SegmentBoundaryTest(unittest.TestCase):
    def test_exact_and_dotted_continuation_match(self):
        self.assertTrue(oracle_reach._item_in_command("tests.test_x", "-m unittest tests.test_x"))
        self.assertTrue(oracle_reach._item_in_command("tests.test_x", "-m unittest tests.test_x.Cls.t"))

    def test_longer_sibling_does_not_match(self):
        self.assertFalse(oracle_reach._item_in_command("tests.test_x", "-m unittest tests.test_xy"))

    def test_prefix_package_does_not_match(self):
        self.assertFalse(oracle_reach._item_in_command("tests.test_x", "-m unittest mytests.test_x"))


class FindingTest(unittest.TestCase):
    def test_format_names_every_part(self):
        f = oracle_reach.Finding(
            gate="F/GATE-01", path="tests/a.py", reached_by="tests.a",
            producers=("F/T03",), red_after=("F/T01", "F/T02"), first_unit="F/T01")
        line = oracle_reach.format_finding(f)
        for needle in ("F/GATE-01", "tests/a.py", "tests.a", "F/T03", "F/T01", "F/T02",
                       "skipped skeleton", "produces:"):
            self.assertIn(needle, line)
        self.assertNotIn("(probable)", line)

    def test_findings_for_the_0262_shape(self):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp))
            found = oracle_reach.oracle_reach_findings(feature)
        self.assertEqual([f.path for f in found], ["tests/test_status_plan_contract.py"])
        self.assertEqual(found[0].first_unit, "FEAT-2026-9265/T04")


if __name__ == "__main__":
    unittest.main()
