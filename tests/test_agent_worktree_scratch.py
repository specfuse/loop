#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3789 item 2 — agent item worktrees live under the repo and are swept.

`item_worktree` made each item's tree under `tempfile.mkdtemp()` in the system
temp dir, which every agent in a sandbox shares, and a killed run left it
there. The tree now goes under the repository's own
`<git-common-dir>/specfuse-tmp/specfuse-agent-*/`, held under an owner lock
for the item's lifetime, and a run with per-item worktrees sweeps what a killed
run left -- except a tree with uncommitted edits, which stays for the operator.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent import worktree  # noqa: E402
from specfuse.agent.run import (  # noqa: E402
    STATUS_COMPLETED,
    ActionItem,
    ActionOutcome,
    run_agent,
)
from specfuse.loop import scratch  # noqa: E402

_LATER = time.time() + 3600


def _git(root, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=check,
    )


class _Case(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        root = Path(self._tmp.name).resolve()
        subprocess.run(["git", "init", "-q", "-b", "main", str(root)], check=True)
        _git(root, "config", "commit.gpgSign", "false")
        _git(root, "config", "user.email", "test@example.com")
        _git(root, "config", "user.name", "Test")
        (root / "README.md").write_text("hello\n")
        (root / ".gitignore").write_text(".specfuse/.agent.lock\n")
        _git(root, "add", ".")
        _git(root, "commit", "-q", "-m", "init")
        (root / ".specfuse" / "features").mkdir(parents=True)
        self.root = root
        self.scratch = root / ".git" / scratch.SCRATCH_DIRNAME
        os.chdir(root)

    def tearDown(self):
        os.chdir(self._cwd)
        _git(self.root, "worktree", "prune", check=False)
        self._tmp.cleanup()

    def stale_item(self, name, *, commit=None, dirty=None):
        """A killed run's item: its tree registered, its folder unlocked."""
        holder = self.scratch / f"{worktree.ITEM_SCRATCH_PREFIX}-1-{name}"
        holder.mkdir(parents=True)
        tree = holder / name
        _git(self.root, "worktree", "add", "-q", "-b", f"agent/{name}", str(tree), "HEAD")
        if commit:
            (tree / "fix.txt").write_text(commit)
            _git(tree, "add", "fix.txt")
            _git(tree, "commit", "-q", "-m", "fix")
        if dirty:
            (tree / "unsaved.txt").write_text(dirty)
        return holder, tree

    def worktrees(self):
        return _git(self.root, "worktree", "list").stdout


class ItemTreeLocationTest(_Case):
    def test_the_tree_is_under_the_repo_and_gone_after_a_clean_item(self):
        with worktree.item_worktree("bug-1", "HEAD") as tree:
            path = Path(tree.working_dir)
            self.assertEqual(path.parent.parent, self.scratch)
            self.assertTrue(path.parent.name.startswith(worktree.ITEM_SCRATCH_PREFIX + "-"))
            # A live item's folder survives a sweep, however old it looks.
            self.assertEqual(worktree.sweep_item_worktrees(now=_LATER), [])
            self.assertTrue(path.is_dir())
        self.assertFalse(path.parent.exists())
        self.assertEqual(list(self.scratch.iterdir()), [])

    def test_an_explicit_parent_dir_is_still_honoured(self):
        with tempfile.TemporaryDirectory() as parent:
            with worktree.item_worktree("bug-2", "HEAD", parent_dir=parent) as tree:
                self.assertEqual(
                    Path(tree.working_dir).resolve().parent.parent, Path(parent).resolve())


class SweepTest(_Case):
    def test_a_killed_runs_clean_tree_is_removed_and_its_commits_kept(self):
        holder, tree = self.stale_item("bug-3", commit="the fix\n")
        notes = []

        removed = worktree.sweep_item_worktrees(report=notes.append, now=_LATER)

        self.assertEqual(removed, [holder])
        self.assertFalse(holder.exists())
        self.assertNotIn(str(tree), self.worktrees())
        self.assertEqual(_git(self.root, "show", "agent/bug-3:fix.txt").stdout, "the fix\n")
        self.assertTrue(any(str(holder) in n for n in notes), notes)

    def test_a_tree_with_uncommitted_edits_is_left_and_named(self):
        holder, tree = self.stale_item("bug-4", dirty="do not lose me\n")
        notes = []

        removed = worktree.sweep_item_worktrees(report=notes.append, now=_LATER)

        self.assertEqual(removed, [])
        self.assertEqual((tree / "unsaved.txt").read_text(), "do not lose me\n")
        self.assertIn(str(tree), self.worktrees())
        self.assertTrue(any("uncommitted" in n and str(tree) in n for n in notes), notes)

    def test_an_empty_leftover_folder_is_removed(self):
        empty = self.scratch / f"{worktree.ITEM_SCRATCH_PREFIX}-1-empty"
        empty.mkdir(parents=True)
        self.assertEqual(worktree.sweep_item_worktrees(now=_LATER), [empty])
        self.assertFalse(empty.exists())

    def test_outside_a_repository_nothing_is_swept(self):
        with tempfile.TemporaryDirectory() as bare:
            os.chdir(bare)
            self.assertEqual(worktree.sweep_item_worktrees(now=_LATER), [])


class _Provider:
    def __init__(self):
        self._pending = [ActionItem(item_id="bug-9", kind="bug")]

    def advertise(self, snapshot):
        return tuple(self._pending)

    def execute(self, item, working_dir=None):
        self._pending = []
        return ActionOutcome(status=STATUS_COMPLETED, detail="ok")

    def reconcile(self, item, outcome):
        pass


class RunSweepsAtStartTest(_Case):
    def test_an_isolated_run_sweeps_a_killed_runs_leftovers_first(self):
        holder, _ = self.stale_item("bug-5")
        past = time.time() - 3600
        os.utime(holder, (past, past))

        run_agent(
            specfuse_dir=self.root / ".specfuse",
            repo="acme/widget",
            runner=lambda argv, check=False: SimpleNamespace(
                returncode=0, stdout="[]", stderr=""),
            providers=(_Provider(),),
            policy_path=str(self.root / ".specfuse" / "agent-policy.yml"),
            features_root=self.root / ".specfuse" / "features",
            clock=lambda: 0.0,
            reporter=lambda line: None,
            isolate_items=True,
        )

        self.assertFalse(holder.exists())
        self.assertEqual(list(self.scratch.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
