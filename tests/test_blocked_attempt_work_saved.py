#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A blocked attempt's work survives the reset that follows it (#3657).

When a session does real work and then reports `status: blocked`, the driver
resets the tree before it writes its bookkeeping. Before this fix nothing kept
the work: no stash, no ref, no dangling object, and `files_touched` on the
blocked `attempt_outcome` read `[]` because it was measured after the reset.

Drives a real `loop.run()` in a temp git repo, stubbing only `dispatch` and
`verify` (same seam as `tests/test_fix_unit_insertion_e2e.py`).
"""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_fix_unit_insertion_e2e import (
    _BLOCKED_NO_FIX_RESULT,
    _T01_ID,
    _read_events,
    _scaffold,
)

loop = load_loop()

_SAVED_REF = f"refs/specfuse/attempts/{_T01_ID}/1"


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True, check=check)


def _blocked_outcome(events: list[dict]) -> dict:
    rows = [e for e in events if e["event_type"] == "attempt_outcome"
            and e["payload"].get("outcome") == "blocked"]
    assert len(rows) == 1, rows
    return rows[0]["payload"]


class BlockedAttemptWorkSavedTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._patches: list[tuple[str, object]] = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._patches:
            setattr(loop, name, original)

    def _patch(self, name: str, replacement) -> None:
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def _run_blocked(self, root: Path, work) -> Path:
        def fake_dispatch(wu, failure_note, cost_tracking=True):
            work(root)
            return _BLOCKED_NO_FIX_RESULT

        def fake_verify(wu, feature_dir, gate_file=None):
            return True, "(stub)"

        feature_dir = _scaffold(root, with_draft=False)
        (root / "src").mkdir()
        (root / "src" / "app.py").write_text("original\n")
        # A scaffolded repo ignores the driver's lock file.
        (root / ".gitignore").write_text(".specfuse/.loop.lock\n")
        _git(root, "add", "src/app.py", ".gitignore")
        _git(root, "commit", "-q", "-m", "add app")
        self._patch("dispatch", fake_dispatch)
        self._patch("verify", fake_verify)
        rc = loop.run(None, dry_run=False)
        self.assertEqual(rc, 1, "a plain block must still halt the gate")
        return feature_dir

    def test_blocked_attempt_work_is_saved_under_a_ref(self):
        def work(root: Path) -> None:
            (root / "src" / "app.py").write_text("edited by the session\n")
            (root / "src" / "new_harness.py").write_text("37 cases\n")

        with integration_workspace() as root:
            os.chdir(root)
            feature_dir = self._run_blocked(root, work)

            # The reset still happens: the tree is back to the dispatch commit.
            self.assertEqual((root / "src" / "app.py").read_text(), "original\n")
            self.assertFalse((root / "src" / "new_harness.py").exists())

            # ...but the work is recoverable from the saved ref.
            self.assertEqual(
                _git(root, "show", f"{_SAVED_REF}:src/app.py").stdout,
                "edited by the session\n")
            self.assertEqual(
                _git(root, "show", f"{_SAVED_REF}:src/new_harness.py").stdout,
                "37 cases\n")

            events = _read_events(feature_dir)
            outcome = _blocked_outcome(events)
            self.assertEqual(
                sorted(outcome["files_touched"]),
                ["src/app.py", "src/new_harness.py"],
                "files_touched must name what the blocked session changed")
            self.assertEqual(outcome.get("saved_ref"), _SAVED_REF)

            escalation = [e for e in events if e["event_type"] == "human_escalation"]
            self.assertEqual(len(escalation), 1)
            self.assertEqual(escalation[0]["payload"].get("saved_ref"), _SAVED_REF)
            self.assertIn(_SAVED_REF, escalation[0]["payload"]["message"])

    def test_saved_ref_parent_is_the_dispatch_commit(self):
        def work(root: Path) -> None:
            (root / "src" / "app.py").write_text("edited\n")

        with integration_workspace() as root:
            os.chdir(root)
            self._run_blocked(root, work)
            parent = _git(root, "rev-parse", f"{_SAVED_REF}^").stdout.strip()
            # The driver commits its own bookkeeping after the reset, so the
            # dispatch commit is HEAD's first parent.
            dispatch_commit = _git(root, "rev-parse", "HEAD~1").stdout.strip()
            self.assertEqual(parent, dispatch_commit)
            diff = _git(root, "diff", "--name-only", parent, _SAVED_REF).stdout.split()
            self.assertEqual(diff, ["src/app.py"],
                             "only the session's own work is in the saved commit")

    def test_blocked_attempt_with_no_work_saves_nothing(self):
        with integration_workspace() as root:
            os.chdir(root)
            feature_dir = self._run_blocked(root, lambda _root: None)
            self.assertNotEqual(
                _git(root, "rev-parse", "--verify", "-q", _SAVED_REF,
                     check=False).returncode, 0,
                "no ref when the session changed nothing")
            outcome = _blocked_outcome(_read_events(feature_dir))
            self.assertEqual(outcome["files_touched"], [])
            self.assertNotIn("saved_ref", outcome)


if __name__ == "__main__":
    unittest.main()
