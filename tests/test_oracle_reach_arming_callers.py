#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The callers that must keep `arming=False` do (#3970, FEAT-LOOP-2026-0265).

Criterion (clause 4): "`lint()` called without `arming` (from `rearm.py`,
`ids.py` and `evaluate_fix_unit_insertion`) returns the same list as on HEAD."

`ArmingFlagTest.test_no_finding_gives_equal_lists` compares the two modes on a
clean fixture, where the lists are equal whatever the flag does. These tests
build the 0262 fixture, where a definite oracle-reach finding is present, and
assert that the default `lint()` returns no ERROR for it (and the same list as
`arming=False`), and that a re-arm of that folder, `ids`' repository lint and
`evaluate_fix_unit_insertion`'s lint step do not treat it as an error. Each
starts by checking that `arming=True` does turn the finding into an ERROR, so
a fixture that stopped producing it fails loudly rather than passing hollow.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import ids, lint_plan
from tests._loop_loader import REPO_ROOT, load_loop
from tests.test_oracle_reach_oracle import FID, build_feature

loop = load_loop()

# The 0262 shape: T06 produces a module the gate oracle names, T04 runs first.
# T05 is blocked so `rearm` has a unit to re-arm.
UNITS = [
    ("T04", "implementation", "draft", ["tests/test_halt_decisions_pinned.py"]),
    ("T05", "implementation", "blocked_human", []),
    ("T06", "implementation", "draft", ["tests/test_status_plan_contract.py"]),
    ("G1-CLOSE", "close", "draft", []),
]

ROADMAP = (
    "---\nproject: acme-widget\n---\n\n# Roadmap\n\n"
    "| Feature ID | Title | Status | Folder | Detail |\n"
    "|------------|-------|--------|--------|--------|\n"
    f"| {FID} | Fixture | active | fixture | — |\n"
)


def _oracle_reach_errors(lines) -> list[str]:
    return [ln for ln in lines if "oracle-reach" in ln and "ERROR" in ln]


class CallersKeepArmingOffTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.feature = build_feature(
            self.root, units=UNITS, existing=("tests/test_status_contract.py",))
        (self.root / ".specfuse" / "roadmap.md").write_text(ROADMAP)
        armed = lint_plan.lint(self.feature, arming=True)
        self.assertEqual(len(_oracle_reach_errors(armed)), 1, armed)

    def test_default_lint_returns_no_error_and_equals_arming_false(self):
        default = lint_plan.lint(self.feature)
        self.assertEqual([e for e in default if e.startswith("ERROR")], [], default)
        self.assertEqual(default, lint_plan.lint(self.feature, arming=False))

    def test_rearm_of_the_folder_does_not_report_it_as_an_error(self):
        env = dict(os.environ, PYTHONPATH=str(REPO_ROOT))
        proc = subprocess.run(
            [sys.executable, "-m", "specfuse.loop.rearm", f"{FID}/T05",
             "--reason", "fixed the blocker"],
            cwd=self.root, env=env, capture_output=True, text=True, check=False)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(_oracle_reach_errors(proc.stderr.splitlines()), [], proc.stderr)
        self.assertNotIn("fails lint", proc.stderr)
        fm, _ = loop.read_frontmatter(self.feature / "WU-02-x.md")
        self.assertEqual(fm["status"], "pending")

    def test_ids_repository_lint_does_not_report_it_as_an_error(self):
        self.assertEqual(ids._validate_tree_here(self.root), [])

    def test_fix_unit_insertion_lint_step_does_not_refuse_on_it(self):
        _fm, gates = loop.load_graph(self.feature)
        gate = gates[0]
        ref = next(r for r in gate.refs if r["id"] == f"{FID}/T05")
        blocked = loop.load_wu(self.feature, ref)
        # The finding names T06, so a lint step run under arming would refuse
        # this draft with class `lint`.
        draft = {"id": f"{FID}/T06", "file": "WU-03-x.md"}
        _ok, refusing_class, reason = loop.evaluate_fix_unit_insertion(
            self.feature, gate, blocked, draft, {})
        self.assertNotEqual(refusing_class, "lint", reason)


if __name__ == "__main__":
    unittest.main()
