#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`--unsandboxed --rationale`, multi-line reasons, `--answer-ref` and
copied `failure_evidence` (FEAT-LOOP-2026-0264/T04)."""

from __future__ import annotations

import json
import unittest

from specfuse.loop import lint_plan
from tests.test_rearm_oracle import BLOCKED, Base, loop

RATIONALE = "needs host docker: socket outside the sandbox"


class Unsandboxed(Base):
    def go(self, *args):
        return self.run_rearm(f"{self.fid}/T01", *args)

    def test_rationale_has_two_homes(self):
        wu = self.make(BLOCKED)
        r = self.go("--unsandboxed", "--rationale", RATIONALE)
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertIs(fm["unsandboxed"], True)
        self.assertEqual(fm["unsandboxed_rationale"], RATIONALE)
        self.assertEqual(fm["re_arm_history"][0]["reason"], RATIONALE)
        ref = {"id": f"{self.fid}/T01", "file": "WU-01.md"}
        self.assertTrue(loop.load_wu(wu.parent, ref).unsandboxed)

    def assertRefusedUnchanged(self, *args):
        wu = self.make(BLOCKED)
        before = wu.read_bytes()
        r = self.go(*args)
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(wu.read_bytes(), before)

    def test_missing_rationale(self):
        self.assertRefusedUnchanged("--unsandboxed")

    def test_reason_refused(self):
        self.assertRefusedUnchanged("--unsandboxed", "--rationale", "x",
                                    "--reason", "y")

    def test_blank_rationale(self):
        self.assertRefusedUnchanged("--unsandboxed", "--rationale", "  ")

    def test_rationale_alone(self):
        self.assertRefusedUnchanged("--rationale", "x")


class MultilineReason(Base):
    def test_three_lines_round_trip(self):
        wu = self.make(BLOCKED)
        reason = "first: line\n# second\nthird"
        r = self.run_rearm(f"{self.fid}/T01", "--reason", reason)
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertEqual(fm["re_arm_history"][0]["reason"], reason)
        self.assertEqual(lint_plan.lint(wu.parent), [])


class OptionalFields(Base):
    REF = "INIT-2099-0001#needs_human/x"

    def event(self, outcome):
        return json.dumps({
            "event_type": "attempt_outcome", "correlation_id": f"{self.fid}/T01",
            "timestamp": "2020-01-01T00:00:00+00:00",
            "payload": {"outcome": outcome, "gate": "tests",
                        "command": "pytest -q", "output": "line1\nline2: x"}})

    def test_answer_ref_written(self):
        wu = self.make(BLOCKED)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x",
                           "--answer-ref", self.REF)
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertEqual(fm["re_arm_history"][0]["answer_ref"], self.REF)

    def test_malformed_answer_ref_refused(self):
        wu = self.make(BLOCKED)
        before = wu.read_bytes()
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x",
                           "--answer-ref", "nope")
        self.assertNotEqual(r.returncode, 0)
        self.assertEqual(wu.read_bytes(), before)

    def test_failure_evidence_copied(self):
        wu = self.make(BLOCKED)
        (wu.parent / "events.jsonl").write_text(self.event("could_not_run") + "\n")
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertEqual(fm["re_arm_history"][0]["failure_evidence"],
                         {"gate": "tests", "command": "pytest -q",
                          "output": "line1\nline2: x"})

    def test_no_evidence_otherwise(self):
        wu = self.make(BLOCKED)
        (wu.parent / "events.jsonl").write_text(self.event("failed") + "\n")
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertNotIn("failure_evidence", fm["re_arm_history"][0])


if __name__ == "__main__":
    unittest.main()
