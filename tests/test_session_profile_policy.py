# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Tests for the bypass opt-in (FEAT-LOOP-2026-0259/T03)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.run import run_agent
from specfuse.loop import agent_policy
from tests.test_session_profile import _ArgvProvider, _clean_env, _runner

BASE = (REPO_ROOT / ".specfuse" / "agent-policy.yml.example").read_text()


def _policy(tmp, sessions_lines=None):
    text = BASE
    if sessions_lines is not None:
        block = "  sessions:\n" + "".join(f"    {ln}\n" for ln in sessions_lines)
        text = text.replace("\nbudgets:", "\n" + block + "\nbudgets:", 1)
    path = Path(tmp) / "agent-policy.yml"
    path.write_text(text)
    return path


class ResolvePermissionTest(unittest.TestCase):
    def _resolve(self, lines):
        with tempfile.TemporaryDirectory() as tmp:
            return agent_policy.resolve_session_permission(_policy(tmp, lines))

    def test_absent(self):
        self.assertEqual(self._resolve(None), ("dontAsk", None, None))

    def test_bypass_with_rationale(self):
        self.assertEqual(
            self._resolve(["permission_mode: bypassPermissions",
                           'bypass_rationale: "sealed ci box"']),
            ("bypassPermissions", "sealed ci box", None))

    def test_bypass_empty_rationale(self):
        mode, rat, why = self._resolve(
            ["permission_mode: bypassPermissions", 'bypass_rationale: ""'])
        self.assertEqual((mode, rat), ("dontAsk", None))
        self.assertIn("bypass_rationale", why)

    def test_bypass_no_key(self):
        mode, rat, why = self._resolve(["permission_mode: bypassPermissions"])
        self.assertEqual((mode, rat), ("dontAsk", None))
        self.assertTrue(why)

    def test_unknown_mode(self):
        mode, rat, why = self._resolve(["permission_mode: auto"])
        self.assertEqual((mode, rat), ("dontAsk", None))
        self.assertIn("auto", why)


class ValidationTest(unittest.TestCase):
    def _findings(self, lines):
        with tempfile.TemporaryDirectory() as tmp:
            out = agent_policy.validate_agent_policy(_policy(tmp, lines))
        return [f for f in out if "sessions" in f]

    def test_auto_errors(self):
        f = self._findings(["permission_mode: auto"])
        self.assertTrue(any(x.startswith("ERROR:") and
                            "rules.sessions.permission_mode" in x for x in f))

    def test_bypass_without_rationale_errors(self):
        f = self._findings(["permission_mode: bypassPermissions"])
        self.assertTrue(any(x.startswith("ERROR:") and
                            "rules.sessions.bypass_rationale" in x for x in f))

    def test_valid_and_absent_clean(self):
        self.assertEqual(self._findings(
            ["permission_mode: bypassPermissions",
             'bypass_rationale: "sealed ci box"']), [])
        self.assertEqual(self._findings(None), [])

    def test_example_and_repo_policy_have_no_sessions_finding(self):
        for p in (REPO_ROOT / ".specfuse" / "agent-policy.yml.example",
                  REPO_ROOT / ".specfuse" / "agent-policy.yml"):
            if p.is_file():
                self.assertEqual(
                    [f for f in agent_policy.validate_agent_policy(p)
                     if "sessions" in f], [])


class RunReportsModeTest(unittest.TestCase):
    def _run(self, lines):
        with tempfile.TemporaryDirectory() as tmp:
            sd = Path(tmp) / ".specfuse"
            sd.mkdir()
            (sd / "features").mkdir()
            policy = _policy(sd, lines)
            seen, out = [], []
            with _clean_env():
                run_agent(specfuse_dir=sd, repo="acme/widget", runner=_runner,
                          providers=(_ArgvProvider(seen),),
                          policy_path=str(policy), features_root=sd / "features",
                          clock=lambda: 0.0, reporter=out.append)
            ev = sd / "agent-events.jsonl"
            events = ([json.loads(x) for x in ev.read_text().splitlines()]
                      if ev.is_file() else [])
        return seen[0], out, events

    def test_valid_bypass(self):
        argv, out, events = self._run(
            ["permission_mode: bypassPermissions",
             'bypass_rationale: "sealed ci box"'])
        self.assertEqual(argv[argv.index("--permission-mode") + 1],
                         "bypassPermissions")
        self.assertTrue(any("sealed ci box" in ln for ln in out))
        evs = [e for e in events if e["event_type"] == "session_profile"]
        self.assertEqual(len(evs), 1)
        self.assertEqual(evs[0]["payload"],
                         {"mode": "bypassPermissions", "rationale": "sealed ci box"})

    def test_ignored_bypass(self):
        argv, out, events = self._run(["permission_mode: bypassPermissions"])
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "dontAsk")
        self.assertTrue(any(ln.startswith(
            "session profile: dontAsk — bypassPermissions ignored:") for ln in out))
        self.assertEqual(events, [])


if __name__ == "__main__":
    unittest.main()
