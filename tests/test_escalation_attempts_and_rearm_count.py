#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""An escalated unit keeps its attempt count; a re-armed unit's events agree (#3865).

1. Every attempt writes `attempts: N` into the unit's frontmatter, uncommitted.
   The `reset --hard head_before` that precedes an escalation's bookkeeping
   erased it, so a unit that used 3 attempts was committed `blocked_human`
   with `attempts: 0`, and the re-arm copied that 0 into
   `re_arm_history[].prior_attempts`.
2. `attempt_outcome` read `re_arm_count` from an attribute `WorkUnit` never
   had, so it said 0 on a re-armed unit while `task_started` said 1.

Drives a real `loop.run()` with `dispatch` and `verify` stubbed.
"""

from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_guard_repair_e2e import _read_frontmatter, _write_minimal_feature

loop = load_loop()

_PASS = "```result\nstatus: complete\nfiles_changed:\n  - src/foo.py\n```\n"


def _events(fdir: Path, event_type: str) -> list[dict]:
    path = fdir / "events.jsonl"
    rows = [json.loads(ln) for ln in path.read_text().splitlines() if ln]
    return [r for r in rows if r["event_type"] == event_type]


class _Base(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._patches = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._patches:
            setattr(loop, name, original)

    def _patch(self, name, replacement):
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def _stub(self, fdir: Path, verify_t01, result_t01=_PASS):
        def fake_dispatch(wu, failure_note, cost_tracking=True):
            if wu.wu_id.endswith("/T01"):
                Path("src").mkdir(exist_ok=True)
                Path("src/foo.py").write_text("v\n")
                return result_t01
            (fdir / "RETROSPECTIVE.md").write_text(
                "# Retrospective\n\nNothing generalizes.\n")
            return "```result\nstatus: complete\n```\n"

        def fake_verify(wu, feature_dir, cfg=None):
            if wu.wu_id.endswith("/T01"):
                return verify_t01()
            return True, "(stub)"

        self._patch("dispatch", fake_dispatch)
        self._patch("verify", fake_verify)


class EscalationKeepsAttemptsTest(_Base):
    def _escalate(self, feature_id, verify_t01, max_attempts=3,
                  result_t01=_PASS):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_minimal_feature(
                root, feature_id, "attempts", "feat/attempts",
                produces=["src/foo.py"], max_attempts=max_attempts)
            self._stub(fdir, verify_t01, result_t01)
            loop.run(None, dry_run=False)
            fm = _read_frontmatter(fdir / "WU-T01.md")
            escalation = _events(fdir, "human_escalation")[-1]["payload"]
            committed = subprocess.run(
                ["git", "show", f"HEAD:{(fdir / 'WU-T01.md').relative_to(root)}"],
                capture_output=True, text=True, check=True).stdout
            return fm, escalation, committed

    def test_a_repeated_failure_keeps_the_attempt_count(self):
        fm, esc, committed = self._escalate(
            "FEAT-2026-9865",
            lambda: (False, "FAILED tests/test_x.py::test_same - boom"))
        self.assertIn(esc["reason"], ("spinning_detected",
                                      "spinning_signature_repeat"))
        self.assertEqual(fm.get("status"), "blocked_human")
        self.assertEqual(fm.get("attempts"), str(esc["attempts"]))
        self.assertIn(f"attempts: {esc['attempts']}\n", committed)

    def test_attempt_exhaustion_keeps_the_attempt_count(self):
        n = iter(range(100))
        fm, esc, _ = self._escalate(
            "FEAT-2026-9866",
            lambda: (False, f"FAILED tests/test_x.py::test_{next(n)} - boom"),
            max_attempts=2)
        self.assertIn(esc["reason"], ("spinning_detected",
                                      "spinning_signature_repeat"))
        self.assertEqual(fm.get("attempts"), "2")

    def test_an_agent_block_keeps_the_attempt_count(self):
        fm, esc, _ = self._escalate(
            "FEAT-2026-9867", lambda: (True, "(stub)"),
            result_t01=("```result\nstatus: blocked\n"
                        "blocked_reason: needs a decision\n```\n"))
        self.assertEqual(esc["reason"], "agent_reported_blocked")
        self.assertEqual(fm.get("attempts"), "1")


class RearmCountOnEveryEventTest(_Base):
    def test_attempt_outcome_carries_the_re_arm_count(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_minimal_feature(
                root, "FEAT-2026-9868", "rearm", "feat/rearm",
                produces=["src/foo.py"])
            wu_file = fdir / "WU-T01.md"
            wu_file.write_text(wu_file.read_text().replace(
                "attempts: 0\n",
                "attempts: 0\nre_arm_count: 1\nre_arm_history:\n"
                "  - at: \"2026-12-01T00:00:00+00:00\"\n"
                "    reason: \"operator fixed the fixture\"\n"
                "    prior_attempts: 3\n", 1))
            subprocess.run(["git", "commit", "-q", "-am", "re-arm"], check=True)
            self._stub(fdir, lambda: (True, "(stub)"))
            loop.run(None, dry_run=False)

            started = [e for e in _events(fdir, "task_started")
                       if e["correlation_id"].endswith("/T01")]
            outcomes = [e for e in _events(fdir, "attempt_outcome")
                        if e["correlation_id"].endswith("/T01")]
            self.assertEqual(started[-1]["payload"]["re_arm_count"], 1)
            self.assertEqual([o["payload"]["re_arm_count"] for o in outcomes],
                             [1])


if __name__ == "__main__":
    unittest.main()
