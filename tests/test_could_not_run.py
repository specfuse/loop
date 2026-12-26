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


def _report(output: str, gate: str = "tests", command: str = "npm test") -> str:
    return f"### {gate}: FAIL\n```\n$ {command}\n{output}\n```"


class CatalogueTest(unittest.TestCase):
    def _detect(self, output: str):
        return loop.detect_could_not_run(_report(output))

    def test_each_built_in_marker_yields_its_class(self):
        cases = [
            ("Error: listen EPERM: operation not permitted 127.0.0.1", "sandbox"),
            ("bind: Operation not permitted", "sandbox"),
            ("OSError: bind failed with EACCES", "sandbox"),
            ("mkdir: /var/x: Operation not permitted", "sandbox"),
            ("Error: EACCES: permission denied, mkdir '/var/x'", "sandbox"),
            ("mktemp: failed to create directory: Operation not permitted",
             "sandbox"),
            ("dial tcp: connection refused to localhost:5432", "environment"),
            ("connect: Connection refused 127.0.0.1:8080", "environment"),
            ("failed: connection refused ([::1]:6379)", "environment"),
            ("127.0.0.1:5432 - Connection refused", "environment"),
            ("Error: connect ECONNREFUSED 10.0.0.5:5432", "environment"),
            ("Cannot connect to the Docker daemon at unix:///var/run/docker.sock",
             "environment"),
        ]
        for output, failure_class in cases:
            with self.subTest(output=output):
                found = self._detect(output)
                self.assertIsNotNone(found)
                self.assertEqual(found["failure_class"], failure_class)

    def test_near_misses_stay_failed(self):
        cases = [
            "FAIL: test_bind (tests.test_net.NetTest)",
            "AssertionError: permission denied for user role 'viewer'",
            "AssertionError: Operation not permitted for role guest",
            "requests.ConnectionError: connection refused by db.example.com:5432",
            "connection refused: localhost.example.com",
        ]
        for output in cases:
            with self.subTest(output=output):
                self.assertIsNone(self._detect(output))

    def test_command_line_is_not_searched(self):
        self.assertIsNone(loop.detect_could_not_run(
            _report("AssertionError: 1 != 2",
                    command="run bind-check --no-EACCES Operation not permitted")))


class ProjectMarkerTest(unittest.TestCase):
    POOL = "pool exhausted: could not reach db"

    def _cfg(self, *entries):
        return {"defaults": {"environment_markers": list(entries)}}

    def test_declared_marker_classifies_a_failing_gate(self):
        cfg = self._cfg({"pattern": self.POOL, "class": "environment"})
        found = loop.detect_could_not_run(_report(self.POOL), cfg)
        self.assertEqual(found["failure_class"], "environment")
        self.assertEqual(found["marker"], self.POOL)
        self.assertIsNone(loop.detect_could_not_run(_report(self.POOL)))

    def test_project_marker_wins_over_built_in_on_the_same_output(self):
        output = "listen EPERM while reaching " + self.POOL
        cfg = self._cfg({"pattern": self.POOL, "class": "environment"})
        self.assertEqual(
            loop.detect_could_not_run(_report(output), cfg)["failure_class"],
            "environment")
        self.assertEqual(
            loop.detect_could_not_run(_report(output))["failure_class"],
            "sandbox")

    def test_malformed_entry_raises_naming_it(self):
        bad = [
            {"class": "sandbox"},
            {"pattern": "(unclosed", "class": "sandbox"},
            {"pattern": "x", "class": "other"},
            {"pattern": "x"},
            "not-a-mapping",
        ]
        for entry in bad:
            with self.subTest(entry=entry):
                with self.assertRaises(ValueError) as ctx:
                    loop.detect_could_not_run(
                        _report("boom"), self._cfg(entry))
                self.assertIn("environment_markers[0]", str(ctx.exception))

    def test_no_key_behaves_as_before(self):
        for cfg in (None, {}, {"defaults": {}}):
            with self.subTest(cfg=cfg):
                self.assertEqual(loop.resolve_environment_markers(cfg or {}), [])
                self.assertIsNone(
                    loop.detect_could_not_run(_report("boom"), cfg))
                self.assertEqual(
                    loop.detect_could_not_run(EPERM_REPORT, cfg)["marker"],
                    "listen EPERM")


class EvidenceTest(unittest.TestCase):
    def test_detector_returns_gate_command_marker_and_one_line_output(self):
        report = ("### lint: PASS\n```\n$ ruff check\n```\n\n"
                  "### integration: FAIL\n```\n$ make it\n"
                  "start\n  Cannot connect to the Docker daemon  at   sock\n"
                  "end\n```")
        found = loop.detect_could_not_run(report)
        self.assertEqual(found["gate"], "integration")
        self.assertEqual(found["command"], "make it")
        self.assertEqual(found["marker"], "Cannot connect to the Docker daemon")
        self.assertEqual(found["output"],
                         "Cannot connect to the Docker daemon at sock")

    def test_event_payload_carries_the_evidence(self):
        base = _Base("setUp")
        base.setUp()
        try:
            _rc, _out, _fm, events = base._run(
                _report("first\nconnect ECONNREFUSED 127.0.0.1:5432\nlast",
                        gate="integration", command="make it"))
        finally:
            base.tearDown()
        payload = [e["payload"] for e in events
                   if e["event_type"] == "attempt_outcome"][0]
        self.assertEqual(payload["outcome"], "could_not_run")
        self.assertEqual(payload["gate"], "integration")
        self.assertEqual(payload["command"], "make it")
        self.assertEqual(payload["marker"], "ECONNREFUSED")
        self.assertEqual(payload["output"],
                         "connect ECONNREFUSED 127.0.0.1:5432")


if __name__ == "__main__":
    unittest.main()
