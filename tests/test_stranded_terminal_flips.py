#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A failed bookkeeping `git add` neither crashes nor strands the flips (#3890).

After a met, judged terminal close, the gate-reached bookkeeping commit's
`git add -f GATE-01.md events.jsonl` exited 128 (most likely a transient
index lock). `commit_bookkeeping` let the `CalledProcessError` escape with
git's stderr swallowed, so the driver died with a traceback before
`_fire_and_verify_terminal_flips` ran. A re-run could not recover: it only
fires the flips for a close it dispatched itself, so the met, judged close
stayed stranded with PLAN and the roadmap row `active`.

Three things now hold:

* a `git add` refused on an index lock is retried;
* one that keeps failing raises `BookkeepingCommitError` carrying git's
  stderr, which `run()` already turns into a clean halt;
* a later run that finds the terminal close done with a verdict that permits
  the flips, a judge that reviewed it, and PLAN not yet `done`, fires them.

The end-to-end cases reuse `tests/test_judge_close_path.py`'s fixture.
"""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_judge_close_path import (
    JudgeClosePathCase,
    _judge_output,
    _read_frontmatter,
)

loop = load_loop()

_LOCK_STDERR = ("fatal: Unable to create '/repo/.git/index.lock': File exists.\n"
                "Another git process seems to be running in this repository")


def _add_failure(stderr: str) -> subprocess.CalledProcessError:
    return subprocess.CalledProcessError(
        128, ["git", "add", "-f", "GATE-01.md"], output="", stderr=stderr)


class CommitBookkeepingAddFailureTest(unittest.TestCase):
    """`commit_bookkeeping` against a `git add` that fails."""

    def setUp(self):
        self._cwd = os.getcwd()
        self._patches: list[tuple[str, object]] = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in reversed(self._patches):
            setattr(loop, name, original)

    def _patch(self, name: str, replacement) -> None:
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def _repo(self, root: Path) -> Path:
        os.chdir(root)
        path = root / "state.md"
        path.write_text("v1\n")
        subprocess.run(["git", "add", "state.md"], check=True)
        subprocess.run(["git", "commit", "-q", "-m", "seed"], check=True)
        path.write_text("v2\n")
        return path

    def _failing_adds(self, failures: int, stderr: str):
        real_git = loop.git
        calls = {"add": 0}

        def git(*args):
            if args and args[0] == "add":
                calls["add"] += 1
                if calls["add"] <= failures:
                    raise _add_failure(stderr)
            return real_git(*args)

        self._patch("git", git)
        self._patch("BOOKKEEPING_ADD_RETRY_DELAYS", (0, 0))
        return calls

    def test_an_index_lock_is_retried_and_the_commit_lands(self):
        with integration_workspace() as root:
            path = self._repo(root)
            calls = self._failing_adds(1, _LOCK_STDERR)
            sha = loop.commit_bookkeeping([path], "chore(loop): bookkeeping")
            self.assertIsNotNone(sha)
            self.assertEqual(calls["add"], 2)
            shown = subprocess.run(["git", "show", "HEAD:state.md"],
                                   capture_output=True, text=True, check=True)
            self.assertEqual(shown.stdout, "v2\n")

    def test_a_lock_that_persists_halts_with_gits_stderr(self):
        with integration_workspace() as root:
            path = self._repo(root)
            self._failing_adds(99, _LOCK_STDERR)
            with self.assertRaises(loop.BookkeepingCommitError) as ctx:
                loop.commit_bookkeeping([path], "chore(loop): bookkeeping")
            self.assertIn("index.lock", str(ctx.exception))

    def test_a_non_lock_failure_is_not_retried(self):
        with integration_workspace() as root:
            path = self._repo(root)
            calls = self._failing_adds(99, "fatal: pathspec did not match")
            with self.assertRaises(loop.BookkeepingCommitError) as ctx:
                loop.commit_bookkeeping([path], "chore(loop): bookkeeping")
            self.assertEqual(calls["add"], 1)
            self.assertIn("pathspec did not match", str(ctx.exception))


class StrandedTerminalFlipsTest(JudgeClosePathCase):
    """A met, judged close whose flips a failed commit stranded."""

    def _strand(self, root: Path, feature_id: str, judge_output: str) -> Path:
        """Run 1: the close passes and is judged, then the gate-reached
        bookkeeping `git add` keeps failing."""
        fdir = self._write_feature(root, feature_id, close_verdict="met")
        self._install_stubs(fdir, "met", self._recording_runner(judge_output))
        real_git = loop.git

        gate_file = fdir / "GATE-01.md"

        def git(*args):
            # Only the gate-reached commit: the gate file then reads
            # awaiting_review (earlier bookkeeping commits it as open).
            if (args and args[0] == "add"
                    and any(str(a).endswith("GATE-01.md") for a in args)
                    and "status: awaiting_review" in gate_file.read_text()):
                raise _add_failure(_LOCK_STDERR)
            return real_git(*args)

        self._patch("git", git)
        self._patch("BOOKKEEPING_ADD_RETRY_DELAYS", (0, 0))
        try:
            self._run()
        except subprocess.CalledProcessError:
            pass  # before #3890 the driver died here
        self.assertNotEqual(
            _read_frontmatter(fdir / "PLAN.md").get("status"), "done",
            "fixture: run 1 must strand the flips")
        self._patch("git", real_git)
        # The halt leaves the bookkeeping on disk for the operator, who
        # commits it before re-running: the gate now reads awaiting_review.
        subprocess.run(["git", "add", "-A"], check=True)
        subprocess.run(["git", "commit", "-q", "-m", "leftover bookkeeping"],
                       check=True)
        return fdir

    def _rerun_without_dispatch(self) -> str:
        def no_dispatch(wu, failure_note, cost_tracking=True):
            raise AssertionError(f"re-run dispatched {wu.wu_id}")

        def no_judge(prompt, *, timeout=None):
            raise AssertionError("re-run judged the close again")

        self._patch("dispatch", no_dispatch)
        self._patch("run_judge_session", no_judge)
        return self._run()

    def test_a_rerun_fires_the_flips_a_failed_commit_stranded(self):
        with integration_workspace() as root:
            os.chdir(root)
            feature_id = "FEAT-2026-9891"
            fdir = self._strand(root, feature_id, _judge_output("met"))
            self._rerun_without_dispatch()
            self.assertEqual(
                _read_frontmatter(fdir / "PLAN.md").get("status"), "done")
            self.assertEqual(
                _read_frontmatter(fdir / "GATE-01.md").get("status"), "passed")
            roadmap = (root / ".specfuse/roadmap.md").read_text()
            self.assertIn(f"| {feature_id} | Test | done |", roadmap)

    def test_a_rerun_does_not_fire_flips_no_judge_reviewed(self):
        with integration_workspace() as root:
            os.chdir(root)
            feature_id = "FEAT-2026-9892"
            fdir = self._write_feature(root, feature_id, close_verdict="met")
            # The close is done and says met, but nothing judged it.
            close = fdir / "WU-close.md"
            close.write_text(close.read_text().replace(
                "status: pending", "status: done"))
            subprocess.run(["git", "add", "."], check=True)
            subprocess.run(["git", "commit", "-q", "-m", "close done"],
                           check=True)
            self._rerun_without_dispatch()
            self.assertEqual(
                _read_frontmatter(fdir / "PLAN.md").get("status"), "active",
                "an unjudged met close must not be flipped by a re-run")


if __name__ == "__main__":
    unittest.main()
