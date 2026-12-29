#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`specfuse.loop.rearm` refusals, spinning attestation and --dry-run."""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from tests.test_rearm_oracle import BLOCKED, REARMED_ONCE, Base, loop

HUMAN = BLOCKED.replace("type: implementation", "type: human")
PENDING = BLOCKED.replace("status: blocked_human", "status: pending")
DONE_IMPL = REARMED_ONCE.replace("type: close", "type: implementation")
SIG = "AssertionError: boom"
SPINNING = BLOCKED.replace(
    "attempts: 3\n",
    "attempts: 3\nescalation_reason: spinning_signature_repeat\n"
    f"escalation_failure_signature: \"{SIG}\"\n")


class Refusals(Base):
    def assertRefused(self, text, *args, expect=None):
        wu = self.make(text)
        before = {p.name: p.read_bytes() for p in wu.parent.iterdir()}
        r = self.run_rearm(f"{self.fid}/T01", *args)
        self.assertNotEqual(r.returncode, 0, r.stdout)
        if expect:
            self.assertIn(expect, r.stderr)
        after = {p.name: p.read_bytes() for p in wu.parent.iterdir()}
        self.assertEqual(before, after)
        return r

    def test_empty_reason_is_refused(self):
        self.assertRefused(BLOCKED, "--reason", "")

    def test_whitespace_reason_is_refused(self):
        self.assertRefused(BLOCKED, "--reason", "   ")

    def test_human_unit_is_refused(self):
        self.assertRefused(HUMAN, "--reason", "x",
                           expect=f"/unblock-wu {self.fid}/T01 --done --evidence")

    def test_pending_unit_is_refused(self):
        self.assertRefused(PENDING, "--reason", "x", expect="re-armable")

    def test_done_implementation_is_refused(self):
        self.assertRefused(DONE_IMPL, "--reason", "x", expect="re-armable")


class Spinning(Base):
    def gate(self, wu):
        return loop.rearm_reproduction_gate(SimpleNamespace(file=wu))

    def test_neither_flag_refused(self):
        wu = self.make(SPINNING)
        before = wu.read_bytes()
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x")
        self.assertEqual(r.returncode, 2)
        self.assertEqual(wu.read_bytes(), before)

    def test_reproduced(self):
        wu = self.make(SPINNING)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", "--reproduced")
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertEqual(fm["reproduced_signature"],
                         fm["escalation_failure_signature"])
        self.assertEqual(self.gate(wu), (True, ""))

    def test_override(self):
        wu = self.make(SPINNING)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", "--override")
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, _ = loop.read_frontmatter(wu)
        self.assertIs(fm["re_arm_override"], True)
        self.assertEqual(self.gate(wu), (True, ""))

    def test_flags_exclusive(self):
        self.make(SPINNING)
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "x",
                           "--reproduced", "--override")
        self.assertNotEqual(r.returncode, 0)

    def test_flag_on_non_spinning_refused(self):
        for flag in ("--reproduced", "--override"):
            wu = self.make(BLOCKED)
            before = wu.read_bytes()
            r = self.run_rearm(f"{self.fid}/T01", "--reason", "x", flag)
            self.assertEqual(r.returncode, 2)
            self.assertEqual(wu.read_bytes(), before)


class DryRun(Base):
    def test_dry_run_writes_nothing(self):
        wu = self.make(BLOCKED)
        before = {p.name: p.read_bytes() for p in wu.parent.iterdir()}
        r = self.run_rearm(f"{self.fid}/T01", "--reason", "why", "--dry-run")
        self.assertEqual(r.returncode, 0, r.stderr)
        for token in ("status", "attempts", "re_arm_count", "re_arm_history",
                      "prior_status", "reason"):
            self.assertIn(token, r.stdout)
        after = {p.name: p.read_bytes() for p in wu.parent.iterdir()}
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
