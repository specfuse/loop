#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3789 item 1 — red-on-base checkouts live under the repo and are swept.

The bug lane's red-on-base probe checked out the target repository under the
system temp dir, which every agent in a sandbox shares, and a killed probe left
its checkout there for good. The checkout now goes under the repository's own
``<git-common-dir>/specfuse-tmp/``, in a folder claimed under an owner lock,
and each probe first removes the folders whose owner is gone.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from specfuse.loop import scratch
from specfuse.loop.bug_lane_run import red_on_base_worktree_root
from specfuse.loop.red_on_base import SCRATCH_PREFIX, probe_red_on_base

REPO_ROOT = Path(__file__).resolve().parent.parent


def _git(cwd, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout.strip()


def _runner(cmd, cwd=None, check=False):
    return subprocess.run(cmd, cwd=cwd, check=check, capture_output=True, text=True)


def _age(path: Path, seconds: int = 3600) -> None:
    past = time.time() - seconds
    os.utime(path, (past, past))


class _Repo(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name).resolve() / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-q", "-b", "main")
        _git(self.repo, "config", "user.email", "t@example.com")
        _git(self.repo, "config", "user.name", "t")
        (self.repo / "only_at_base.txt").write_text("x\n")
        _git(self.repo, "add", ".")
        _git(self.repo, "commit", "-q", "-m", "base")
        self.base = _git(self.repo, "rev-parse", "HEAD")
        self._cwd = os.getcwd()
        os.chdir(self.repo)

    def tearDown(self):
        os.chdir(self._cwd)
        self._tmp.cleanup()


class ScratchRootTest(_Repo):
    def test_root_is_under_the_git_common_dir(self):
        self.assertEqual(
            scratch.scratch_root(self.repo), self.repo / ".git" / scratch.SCRATCH_DIRNAME)

    def test_a_linked_worktree_shares_the_main_checkouts_root(self):
        linked = Path(self._tmp.name).resolve() / "linked"
        _git(self.repo, "worktree", "add", "-q", "--detach", str(linked))
        self.assertEqual(scratch.scratch_root(linked), scratch.scratch_root(self.repo))

    def test_outside_a_repository_there_is_no_root(self):
        with tempfile.TemporaryDirectory() as bare:
            self.assertIsNone(scratch.scratch_root(bare))

    def test_the_bug_lane_puts_the_checkout_under_the_repo_not_system_temp(self):
        self.assertEqual(
            red_on_base_worktree_root(self.repo),
            str(self.repo / ".git" / scratch.SCRATCH_DIRNAME))


class ClaimAndSweepTest(_Repo):
    def setUp(self):
        super().setUp()
        self.root = scratch.scratch_root(self.repo)

    def test_a_claimed_folder_survives_a_sweep_and_goes_on_release(self):
        held = scratch.claim(self.root, "probe")
        _age(held.path)
        self.assertEqual(scratch.sweep(self.root, "probe"), [])
        self.assertTrue(held.path.is_dir())
        held.release()
        self.assertFalse(held.path.exists())

    def test_a_dead_owners_folder_is_swept(self):
        code = (
            "import os, sys; from specfuse.loop import scratch; "
            "d = scratch.claim(sys.argv[1], 'probe'); (d.path / 'big').write_text('x'); "
            "print(d.path); sys.stdout.flush(); os._exit(0)"
        )
        done = subprocess.run(
            [sys.executable, "-c", code, str(self.root)], cwd=REPO_ROOT,
            check=True, capture_output=True, text=True,
        )
        stale = Path(done.stdout.strip())
        self.assertTrue(stale.is_dir())
        _age(stale)
        self.assertEqual(scratch.sweep(self.root, "probe"), [stale])
        self.assertFalse(stale.exists())

    def test_a_young_unlocked_folder_is_left_for_its_owner(self):
        young = self.root / "probe-1-young"
        young.mkdir(parents=True)
        self.assertEqual(scratch.sweep(self.root, "probe"), [])
        self.assertTrue(young.is_dir())

    def test_only_the_named_prefix_is_swept(self):
        other = self.root / "run-1-other"
        other.mkdir(parents=True)
        _age(other)
        self.assertEqual(scratch.sweep(self.root, "probe"), [])
        self.assertTrue(other.is_dir())


class RedOnBaseProbeTest(_Repo):
    def setUp(self):
        super().setUp()
        self.root = Path(red_on_base_worktree_root(self.repo))

    def _probe(self):
        return probe_red_on_base(
            _runner, base_sha=self.base, test_files=["only_at_base.txt"],
            command_template="test -f {tests}", worktree_root=str(self.root),
        )

    def test_the_probe_leaves_nothing_behind(self):
        self.assertIs(self._probe().verdict, False)
        self.assertEqual(list(self.root.iterdir()), [])
        self.assertNotIn(str(self.root), _git(self.repo, "worktree", "list"))

    def test_a_killed_probes_checkout_is_removed_by_the_next_probe(self):
        stale = self.root / f"{SCRATCH_PREFIX}-1-killed"
        stale.mkdir(parents=True)
        _git(self.repo, "worktree", "add", "-q", "--detach", str(stale / "tree"), self.base)
        _age(stale)
        self.assertIn(str(stale / "tree"), _git(self.repo, "worktree", "list"))

        self.assertIs(self._probe().verdict, False)

        self.assertFalse(stale.exists())
        self.assertNotIn(str(stale), _git(self.repo, "worktree", "list"))
        self.assertEqual(list(self.root.iterdir()), [])


if __name__ == "__main__":
    unittest.main()
