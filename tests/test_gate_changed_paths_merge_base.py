#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3739: the terminal judge-editing stop reads only the gate's own changes.

`gate_changed_paths` diffed `baseline.entry_sha..HEAD`. When the feature branch
is later re-cut from (or merges) the integration branch, everything other PRs
landed there in between showed up as the gate's undeclared edits. Changes the
branch already shares with the integration branch are not the gate's own.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()

RULES = ".specfuse/rules/elsewhere.md"
FEATURE = ".specfuse/features/FEAT-2026-8804-x"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def _commit(root: Path, rel: str, text: str, message: str) -> str:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD")


class GateChangedPathsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)
        os.chdir(self.root)
        _git(self.root, "init", "-q", "-b", "main")
        for key, value in (("user.email", "test@example.com"), ("user.name", "Test"),
                           ("commit.gpgSign", "false")):
            _git(self.root, "config", key, value)
        self.fdir = self.root / FEATURE
        self.fdir.mkdir(parents=True)
        (self.fdir / "PLAN.md").write_text("---\nfeature_id: FEAT-2026-8804\nbase: main\n---\n")
        (self.fdir / "GATE-01.md").write_text("---\ngate: 1\nstatus: open\n---\n")
        self.start = _commit(self.root, "README.md", "x\n", "init")
        gate = self.fdir / "GATE-01.md"
        gate.write_text(gate.read_text().replace(
            "status: open\n",
            f"status: open\nbaseline:\n  sha: {self.start}\n  entry_sha: {self.start}\n"
            "  failing: []\n", 1))
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-q", "-m", "gate baseline")

    def test_changes_already_on_the_integration_branch_are_not_the_gates(self):
        _commit(self.root, RULES, "another PR\n", "other PR on main")
        _git(self.root, "checkout", "-q", "-b", "feat/x")
        _commit(self.root, "docs/x.md", "doc\n", "unit work")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn("docs/x.md", paths)
        self.assertNotIn(RULES, paths)

    def test_the_branchs_own_undeclared_edit_is_still_reported(self):
        _commit(self.root, "docs/other.md", "another PR\n", "other PR on main")
        _git(self.root, "checkout", "-q", "-b", "feat/x")
        _commit(self.root, RULES, "undeclared\n", "unit work")

        self.assertIn(RULES, loop.gate_changed_paths(self.fdir, 1))

    def test_a_branch_cut_at_the_gate_start_diffs_from_the_start(self):
        _git(self.root, "checkout", "-q", "-b", "feat/x")
        _commit(self.root, RULES, "undeclared\n", "unit work")
        _git(self.root, "checkout", "-q", "main")
        _commit(self.root, "docs/main-only.md", "x\n", "other PR on main")
        _git(self.root, "checkout", "-q", "feat/x")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn(RULES, paths)
        self.assertNotIn("docs/main-only.md", paths)

    def test_a_start_left_behind_by_a_squash_merge_is_not_used(self):
        # The gate's earlier work lived on a branch that was squash-merged, so
        # its start is not in HEAD's history; the resumed branch is cut from main.
        _git(self.root, "checkout", "-q", "-b", "feat/old")
        _commit(self.root, "docs/feature.md", "feature\n", "unit work, round 1")
        _git(self.root, "checkout", "-q", "main")
        _commit(self.root, RULES, "another PR\n", "other PR on main")
        _git(self.root, "merge", "-q", "--squash", "feat/old")
        _git(self.root, "commit", "-q", "-m", "feature squash-merged")
        gate = self.fdir / "GATE-01.md"
        old_start = _git(self.root, "rev-parse", "feat/old")
        gate.write_text(gate.read_text().replace(self.start, old_start))
        _git(self.root, "commit", "-q", "-am", "gate baseline from the old branch")
        _git(self.root, "checkout", "-q", "-b", "feat/x")
        _commit(self.root, "docs/round2.md", "round 2\n", "unit work, round 2")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn("docs/round2.md", paths)
        self.assertNotIn(RULES, paths)

    def test_work_committed_on_the_integration_branch_itself_is_reported(self):
        _commit(self.root, RULES, "undeclared\n", "unit work on main")

        self.assertIn(RULES, loop.gate_changed_paths(self.fdir, 1))

    def test_a_stale_local_integration_branch_is_not_the_measure(self):
        # #3780: the branch was cut from origin/main in a worktree, and the
        # local `main` ref was never moved forward. Main's merged work is not
        # the gate's own even though the local ref has not seen it.
        behind = _git(self.root, "rev-parse", "HEAD")
        _commit(self.root, RULES, "another PR\n", "other PR on main")
        _git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")
        _git(self.root, "checkout", "-q", "-b", "feat/x", "origin/main")
        _git(self.root, "branch", "-f", "main", behind)
        _commit(self.root, "docs/x.md", "doc\n", "unit work")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn("docs/x.md", paths)
        self.assertNotIn(RULES, paths)

    def test_a_local_integration_branch_ahead_of_its_remote_still_counts(self):
        # A local `main` with commits origin has not seen yet is the newer
        # measure; the remote-tracking ref must not pull the base back.
        _git(self.root, "update-ref", "refs/remotes/origin/main", "HEAD")
        _commit(self.root, RULES, "another PR\n", "other PR on local main")
        _git(self.root, "checkout", "-q", "-b", "feat/x")
        _commit(self.root, "docs/x.md", "doc\n", "unit work")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn("docs/x.md", paths)
        self.assertNotIn(RULES, paths)


if __name__ == "__main__":
    unittest.main()
