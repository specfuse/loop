#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Re-arming a close drops its verdict, reopens the gate, lints the feature."""

from __future__ import annotations

import unittest

from tests.test_rearm_oracle import BODY, REARMED_ONCE, Base, loop

DONE_CLOSE = REARMED_ONCE.replace(
    "re_arm_count: 1\n", "verdict: not_met\nre_arm_count: 1\n")
BLOCKED_INTERMEDIATE = (
    "---\nid: {fid}/T01\ntype: close-intermediate\nstatus: blocked_human\n"
    "attempts: 3\nverdict: met\n---\n" + BODY)
AWAITING = "---\ngate: 1\nstatus: awaiting_review\nfeature_oracle: \"true\"\n---\n\n# G\n"


class CloseVerdict(Base):
    def test_done_close_loses_verdict(self):
        wu = self.make(DONE_CLOSE)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertNotIn("verdict", fm)
        self.assertEqual(fm["status"], "pending")

    def test_blocked_close_intermediate_loses_verdict(self):
        wu = self.make(BLOCKED_INTERMEDIATE)
        # one-gate fixture: lint rejects a lone close-intermediate (exit 1);
        # the re-arm itself is still written, which is what this checks.
        self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        fm, _ = loop.read_frontmatter(wu)
        self.assertNotIn("verdict", fm)


class GateReopen(Base):
    def gate(self):
        return self.root / ".specfuse/features" / self.folder / "GATE-01.md"

    def test_awaiting_review_gate_reopens(self):
        self.make(DONE_CLOSE)
        self.gate().write_text(AWAITING)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(self.gate())
        self.assertEqual(fm["status"], "open")

    def test_open_gate_untouched(self):
        self.make(DONE_CLOSE)
        before = self.gate().read_bytes()
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.gate().read_bytes(), before)

    def test_dry_run_names_gate_change_and_writes_nothing(self):
        wu = self.make(DONE_CLOSE)
        self.gate().write_text(AWAITING)
        before = (wu.read_bytes(), self.gate().read_bytes())
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("GATE-01.md", r.stdout)
        self.assertIn("remove verdict", r.stdout)
        self.assertEqual((wu.read_bytes(), self.gate().read_bytes()), before)


class LintAfterRearm(Base):
    def test_clean_feature_prints_resume_command(self):
        self.make(DONE_CLOSE)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f"--feature {self.fid}", r.stdout.strip().splitlines()[-1])

    def test_lint_error_exits_1_without_resume_command(self):
        self.make(DONE_CLOSE)
        feat = self.root / ".specfuse/features" / self.folder
        (feat / "WU-02.md").write_text(
            "---\nid: {0}/T02\ntype: implementation\nstatus: pending\n"
            "attempts: 0\n---\n\n# T02\n".format(self.fid))
        plan = (feat / "PLAN.md").read_text().replace("```\n", (
            f"      - id: {self.fid}/T02\n        file: WU-02.md\n"
            "        depends_on: []\n```\n"), 1)
        (feat / "PLAN.md").write_text(plan)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 1)
        self.assertIn("missing section", r.stderr)
        self.assertIn("was written", r.stderr)
        self.assertNotIn(f"--feature {self.fid}", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
