#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A gate the sandbox or environment refused is `could_not_run`, not a failed
attempt (FEAT-LOOP-2026-0267, #3870).

Drives `loop.run()` against a fixture feature with stubbed dispatch and gate
output; nothing here needs a real sandbox.
"""

from __future__ import annotations

import contextlib
import io
import os
import unittest

from tests._loop_loader import load_loop
from tests._workspace import with_deliverable
from tests.test_driver_integration import (
    integration_workspace,
    write_minimal_feature,
    _read_frontmatter,
    _read_events,
)

loop = load_loop()

EPERM_REPORT = (
    "### tests: FAIL\n```\n$ npm test\n"
    "Error: listen EPERM: operation not permitted 127.0.0.1\n"
    "    at Server.setupListenHandle\n```"
)
ASSERT_REPORT = (
    "### tests: FAIL\n```\n$ npm test\n"
    "AssertionError: expected 1 to equal 2\n```"
)
FEATURE_ID = "FEAT-2026-9301"
WU_ID = f"{FEATURE_ID}/T01"


class _Base(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._patches = []
        self.dispatch_calls = 0

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._patches:
            setattr(loop, name, original)

    def _patch(self, name, replacement):
        self._patches.append((name, getattr(loop, name)))
        if name == "dispatch":
            replacement = with_deliverable(replacement)
        setattr(loop, name, replacement)

    def _run(self, gate_output: str):
        """Run the fixture feature once; return (rc, printed, fdir)."""
        with integration_workspace() as root:
            os.chdir(root)
            write_minimal_feature(root, FEATURE_ID, "cnr", "feat/cnr", [
                (WU_ID, "implementation", "pending"),
            ])

            def fake_dispatch(wu, failure_note, cost_tracking=True):
                self.dispatch_calls += 1
                return "(stub)\n", {"cost_usd": 0.01, "input_tokens": 10,
                                    "output_tokens": 5}

            self._patch("dispatch", fake_dispatch)
            self._patch("verify",
                        lambda wu, fd, cfg=None, gate_file=None:
                        (False, gate_output))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = loop.run(None, dry_run=False)
            fdir = root / f".specfuse/features/{FEATURE_ID}-cnr"
            return (rc, out.getvalue(), _read_frontmatter(fdir / "WU-T01.md"),
                    _read_events(fdir / "events.jsonl"))


class OutcomeTest(_Base):
    def test_listen_eperm_is_could_not_run_sandbox(self):
        _rc, _out, _fm, events = self._run(EPERM_REPORT)
        outcomes = [e["payload"] for e in events
                    if e["event_type"] == "attempt_outcome"
                    and e["correlation_id"] == WU_ID]
        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes[0]["outcome"], "could_not_run")
        self.assertEqual(outcomes[0]["failure_class"], "sandbox")
        self.assertEqual(outcomes[0]["gate"], "tests")
        self.assertEqual(outcomes[0]["command"], "npm test")
        self.assertEqual(outcomes[0]["marker"], "listen EPERM")
        self.assertIn("listen EPERM", outcomes[0]["output"])
        self.assertNotIn("\n", outcomes[0]["output"])

    def test_ordinary_assertion_failure_is_still_failed(self):
        _rc, _out, _fm, events = self._run(ASSERT_REPORT)
        first = [e["payload"] for e in events
                 if e["event_type"] == "attempt_outcome"
                 and e["correlation_id"] == WU_ID][0]
        self.assertEqual(first["outcome"], "failed")
        self.assertEqual(first["failure_class"], "tests")

    def test_detector_ignores_a_marker_in_a_passing_gate(self):
        report = ("### lint: PASS\n```\n$ lint\nlisten EPERM noted\n```\n\n"
                  + ASSERT_REPORT)
        self.assertIsNone(loop.detect_could_not_run(report))


class NotChargedTest(_Base):
    def test_attempt_given_back_unit_blocked_and_run_halts(self):
        rc, _out, fm, events = self._run(EPERM_REPORT)
        self.assertEqual(self.dispatch_calls, 1)
        self.assertEqual(rc, 1)
        self.assertEqual(fm.get("status"), "blocked_human")
        self.assertEqual(int(fm.get("attempts", 0)), 0)
        esc = [e["payload"] for e in events
               if e["event_type"] == "human_escalation"
               and e["correlation_id"] == WU_ID]
        self.assertEqual([p["reason"] for p in esc], ["could_not_run"])
        self.assertFalse([e for e in events
                          if e["event_type"] == "spinning_detected"])


class BriefTest(_Base):
    def test_halt_names_gate_and_marker_quotes_line_and_gives_command(self):
        _rc, out, _fm, events = self._run(EPERM_REPORT)
        self.assertIn("could not run: tests, listen EPERM", out)
        self.assertIn("Error: listen EPERM: operation not permitted 127.0.0.1",
                      out)
        self.assertIn("outside the sandbox", out)
        self.assertRegex(out, r"(?m)^    \S.* --feature " + FEATURE_ID)
        esc = [e["payload"] for e in events
               if e["event_type"] == "human_escalation"][0]
        self.assertIn("could not run: tests, listen EPERM", esc["message"])


if __name__ == "__main__":
    unittest.main()
