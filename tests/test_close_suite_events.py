#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0266/T03 — a reuse says what it reused, and a red close
suite halts the gate.

Every skip of the broad run or the close suite leaves `broad_run_reused` /
`close_suite_reused` naming the result event it reuses; a failing `tier: close`
gate stops the gate before the close, as a red broad run does.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import escalation, progress
from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_close_suite_oracle import (
    _close_unit_and_gate,
    _count,
    _verification,
)
from tests.test_gate_broad_run import (
    _BroadRunTestCase,
    _CwdRestoringTestCase,
    _fake_dispatch,
    _read_events,
    _read_frontmatter,
    scaffold_feature,
)

loop = load_loop()


def _of(events, event_type):
    return [e for e in events if e["event_type"] == event_type]


class ReuseEventTest(_CwdRestoringTestCase):

    def _two_calls(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter))
            fdir = scaffold_feature(
                root, "FEAT-2026-8511", "reuse-events", "feat/reuse-events")
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            events_path = fdir / "events.jsonl"

            def call():
                return loop.pre_close_verification(
                    wu, gate, fdir, "FEAT-2026-8511", events_path, None, cfg)

            self.assertIsNone(call())
            first = _read_events(events_path)
            self.assertIsNone(call())
            second = _read_events(events_path)
            self.assertEqual(_count(counter), 1)
            return first, second[len(first):]

    def test_close_suite_reuse_names_the_result_it_reuses(self):
        first, fresh = self._two_calls()
        result = _of(first, "close_suite_result")
        self.assertEqual(len(result), 1)
        reused = _of(fresh, "close_suite_reused")
        self.assertEqual(len(reused), 1, fresh)
        payload = reused[0]["payload"]
        self.assertEqual(payload["gate"], 1)
        self.assertEqual(payload["tree"], result[0]["payload"]["tree"])
        self.assertEqual(payload["gate_set"], result[0]["payload"]["gate_set"])
        self.assertTrue(payload["ran_at"])
        self.assertEqual(
            payload["reused_event"],
            {"event_type": "close_suite_result",
             "timestamp": result[0]["timestamp"]})
        self.assertFalse(_of(fresh, "close_suite_result"))

    def test_broad_run_reuse_names_the_result_it_reuses(self):
        first, fresh = self._two_calls()
        result = _of(first, "broad_run_result")
        self.assertEqual(len(result), 1)
        reused = _of(fresh, "broad_run_reused")
        self.assertEqual(len(reused), 1, fresh)
        payload = reused[0]["payload"]
        self.assertEqual(payload["gate"], 1)
        self.assertEqual(payload["tree"], result[0]["payload"]["tree"])
        self.assertEqual(payload["gate_set"], result[0]["payload"]["gate_set"])
        self.assertTrue(payload["ran_at"])
        self.assertEqual(
            payload["reused_event"],
            {"event_type": "broad_run_result",
             "timestamp": result[0]["timestamp"]})
        self.assertFalse(_of(fresh, "broad_run_result"))

    def test_reuse_with_no_result_event_names_null(self):
        """A record with no matching result event (a pre-T03 log) still
        reports the reuse, with `reused_event: null`."""
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter))
            fdir = scaffold_feature(
                root, "FEAT-2026-8512", "reuse-null", "feat/reuse-null")
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            events_path = fdir / "events.jsonl"

            def call():
                return loop.pre_close_verification(
                    wu, gate, fdir, "FEAT-2026-8512", events_path, None, cfg)

            self.assertIsNone(call())
            events_path.write_text("")
            self.assertIsNone(call())
            reused = _of(_read_events(events_path), "close_suite_reused")
            self.assertEqual(len(reused), 1)
            self.assertIsNone(reused[0]["payload"]["reused_event"])


class RedCloseSuiteTest(_BroadRunTestCase):

    def test_failing_close_gate_halts_before_the_close(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        marker = Path(tmp.name) / "fixed"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                "code:\n  - name: tests\n    command: \"true\"\n"
                "  - name: functional\n"
                f"    command: \"echo run >> '{counter}'; test -f '{marker}'\"\n"
                "    tier: close\n"
                "doc:\n  - name: noop\n    command: \"true\"\n"
                "plannext:\n  - name: noop\n    command: \"true\"\n")
            fdir = scaffold_feature(
                root, "FEAT-2026-8513", "red-close", "feat/red-close")
            self._patch("dispatch", _fake_dispatch)
            self._patch(
                "run_judge_session",
                lambda prompt, *, timeout=None: (
                    "```result\nverdict: met\n```", None))

            rc = loop.run(None, dry_run=False)
            self.assertNotEqual(rc, 0)
            self.assertEqual(_count(counter), 1)
            self.assertEqual(
                _read_frontmatter(fdir / "GATE-01.md").get("status"),
                "awaiting_review")
            close_fm = _read_frontmatter(fdir / "WU-G1-CLOSE.md")
            self.assertNotEqual(close_fm.get("status"), "done")
            self.assertEqual(close_fm.get("attempts", "0"), "0")
            self.assertEqual(
                _read_frontmatter(fdir / "WU-T01.md").get("attempts"), "1")

            events = _read_events(fdir / "events.jsonl")
            self.assertFalse([
                e for e in events if e["event_type"] == "attempt_outcome"
                and "G1-CLOSE" in e.get("correlation_id", "")])
            escalations = [
                e for e in _of(events, "human_escalation")
                if e["payload"].get("reason") == "close_suite_gate_failure"]
            self.assertEqual(len(escalations), 1)
            message = escalations[0]["payload"]["message"]
            for heading in escalation._PART_HEADINGS:
                self.assertIn(f"## {heading}", message)
            self.assertIn("functional", message)

            # Fixed: the next call re-runs the gate rather than reusing red.
            marker.write_text("ok\n")
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            self.assertIsNone(loop.pre_close_verification(
                wu, gate, fdir, "FEAT-2026-8513", fdir / "events.jsonl",
                None, cfg))
            self.assertEqual(_count(counter), 2)


class CloseSuiteActivityTest(unittest.TestCase):

    def test_close_suite_is_a_known_activity(self):
        self.assertIn("close_suite", progress.ACTIVITIES)
        for value in ("attempt", "broad_run", "judge", "close", "batch_wait",
                      "between"):
            self.assertIn(value, progress.ACTIVITIES)


class FormatCloseSuiteFailureTest(unittest.TestCase):

    def test_names_the_failing_gates_and_all_six_parts(self):
        text = loop.format_close_suite_failure(
            2, [{"gate": "functional", "failure_class": "test_failure",
                 "failure_signature": "boom"}], "abc123")
        for heading in escalation._PART_HEADINGS:
            self.assertIn(f"## {heading}", text)
        self.assertIn("functional", text)
        self.assertIn("abc123", text)
        self.assertIn("Gate 2", text)


if __name__ == "__main__":
    unittest.main()
