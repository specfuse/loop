# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Tests for the session permission profile (FEAT-LOOP-2026-0259/T01)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.invoke import build_claude_argv
from specfuse.agent.run import (
    ActionItem,
    ActionOutcome,
    STATUS_COMPLETED,
    run_agent,
)
from specfuse.loop import session_profile as sp


def _clean_env():
    env = {k: v for k, v in os.environ.items() if k not in (sp.MODE_ENV, sp.SETTINGS_ENV)}
    return mock.patch.dict(os.environ, env, clear=True)


class SessionArgvTest(unittest.TestCase):
    def test_both_set_returns_six_elements_in_order(self):
        settings = {"permissions": {"allow": ["Read"]}}
        env = {sp.MODE_ENV: "dontAsk", sp.SETTINGS_ENV: json.dumps(settings)}
        argv = sp.session_argv(env)
        self.assertEqual(len(argv), 6)
        self.assertEqual(argv[:4], ["--permission-mode", "dontAsk", "--setting-sources", "project"])
        self.assertEqual(argv[4], "--settings")
        self.assertEqual(json.loads(argv[5]), settings)

    def test_either_unset_returns_empty(self):
        self.assertEqual(sp.session_argv({sp.MODE_ENV: "dontAsk"}), [])
        self.assertEqual(sp.session_argv({sp.SETTINGS_ENV: "{}"}), [])
        self.assertEqual(sp.session_argv({}), [])

    def test_activated_restores_unset_after_normal_exit(self):
        with _clean_env():
            with sp.activated(sp.SessionProfile("dontAsk", {"a": 1}, "t")):
                self.assertEqual(os.environ[sp.MODE_ENV], "dontAsk")
                self.assertEqual(json.loads(os.environ[sp.SETTINGS_ENV]), {"a": 1})
            self.assertNotIn(sp.MODE_ENV, os.environ)
            self.assertNotIn(sp.SETTINGS_ENV, os.environ)

    def test_activated_restores_prior_values_after_exception(self):
        with _clean_env():
            os.environ[sp.MODE_ENV] = "plan"
            os.environ[sp.SETTINGS_ENV] = "{\"x\":1}"
            with self.assertRaises(RuntimeError):
                with sp.activated(sp.SessionProfile("dontAsk", {}, "t")):
                    raise RuntimeError("boom")
            self.assertEqual(os.environ[sp.MODE_ENV], "plan")
            self.assertEqual(os.environ[sp.SETTINGS_ENV], "{\"x\":1}")


class _ArgvProvider:
    def __init__(self, seen, raise_on_execute=False):
        self.seen = seen
        self.raise_on_execute = raise_on_execute
        self.done = False

    def advertise(self, snapshot):
        if self.done:
            return ()
        return (ActionItem(item_id="x-1", kind="bug", summary="x"),)

    def execute(self, item):
        self.done = True
        self.seen.append(build_claude_argv("sonnet", "high"))
        self.seen.append(dict(os.environ))
        if self.raise_on_execute:
            raise RuntimeError("boom")
        return ActionOutcome(status=STATUS_COMPLETED, detail="ok")

    def reconcile(self, item, outcome):
        pass


def _runner(argv, check=False):
    return SimpleNamespace(returncode=0, stdout="[]", stderr="")


def _run(provider):
    with tempfile.TemporaryDirectory() as tmp:
        specfuse_dir = Path(tmp) / ".specfuse"
        specfuse_dir.mkdir()
        features_root = specfuse_dir / "features"
        features_root.mkdir()
        lines = []
        summary = run_agent(
            specfuse_dir=specfuse_dir,
            repo="acme/widget",
            runner=_runner,
            providers=(provider,),
            policy_path=str(specfuse_dir / "agent-policy.yml"),
            features_root=features_root,
            clock=lambda: 0.0,
            reporter=lines.append,
        )
    return summary, lines


class RunCarriesProfileTest(unittest.TestCase):
    def test_session_argv_carries_profile(self):
        with _clean_env():
            seen = []
            _, lines = _run(_ArgvProvider(seen))
        argv = seen[0]
        self.assertEqual(argv[argv.index("--permission-mode") + 1], "dontAsk")
        self.assertEqual(argv[argv.index("--setting-sources") + 1], "project")
        self.assertIn("--settings", argv)
        self.assertEqual(argv[:6], ["claude", "-p", "--model", "sonnet", "--effort", "high"])
        self.assertTrue(any(ln.startswith("session profile: dontAsk (") for ln in lines))


class OutsideRunUnchangedTest(unittest.TestCase):
    def test_argv_unchanged_without_variables(self):
        with _clean_env():
            self.assertEqual(
                build_claude_argv("sonnet", "high"),
                ["claude", "-p", "--model", "sonnet", "--effort", "high"],
            )

    def test_variables_gone_after_run_returns(self):
        with _clean_env():
            _run(_ArgvProvider([]))
            self.assertNotIn(sp.MODE_ENV, os.environ)
            self.assertNotIn(sp.SETTINGS_ENV, os.environ)

    def test_variables_gone_after_run_raises(self):
        with _clean_env():
            with mock.patch("specfuse.agent.run.gather_snapshot", side_effect=RuntimeError("x")):
                with self.assertRaises(RuntimeError):
                    _run(_ArgvProvider([]))
            self.assertNotIn(sp.MODE_ENV, os.environ)
            self.assertNotIn(sp.SETTINGS_ENV, os.environ)


if __name__ == "__main__":
    unittest.main()
