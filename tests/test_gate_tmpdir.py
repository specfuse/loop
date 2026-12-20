#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3789 item 3 — gate commands get a per-run TMPDIR under the repository.

Gate commands run the project's own tools, and everything they wrote to
`TMPDIR` landed in the system temp dir, which every agent in a sandbox shares.
The driver now claims `<git-common-dir>/specfuse-tmp/run-<pid>-<id>/` at run
start, hands it to every gate as `TMPDIR`, removes it at exit, and sweeps a
killed run's folder at the next start. Because that folder sits inside the
git dir, `GIT_CEILING_DIRECTORIES` stops git's upward search there, so a temp
directory a test makes is still outside any repository.
"""

from __future__ import annotations

import inspect
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path

from specfuse.loop import loop, scratch


def _git(cwd, *args):
    return subprocess.run(
        ["git", *args], cwd=cwd, check=True, capture_output=True, text=True,
    ).stdout.strip()


class _Repo(unittest.TestCase):
    def setUp(self):
        loop._release_gate_tmpdir()
        self._tmp = tempfile.TemporaryDirectory()
        self.repo = Path(self._tmp.name).resolve() / "repo"
        self.repo.mkdir()
        _git(self.repo, "init", "-q", "-b", "main")
        self.feature_dir = self.repo / "feature"
        self.feature_dir.mkdir()
        self.scratch = self.repo / ".git" / scratch.SCRATCH_DIRNAME
        self._cwd = os.getcwd()
        os.chdir(self.repo)

    def tearDown(self):
        loop._release_gate_tmpdir()
        os.chdir(self._cwd)
        self._tmp.cleanup()

    def run_gate(self, command):
        return loop._run_gate({"name": "probe", "command": command}, self.feature_dir)


class GateTmpdirTest(_Repo):
    def test_a_gate_sees_this_runs_tmpdir_under_the_repo(self):
        claimed = loop.claim_gate_tmpdir()

        result = self.run_gate('printf %s "$TMPDIR" > {feature_dir}/seen')

        self.assertTrue(result["ok"], result["report"])
        self.assertEqual(claimed.parent, self.scratch)
        self.assertTrue(claimed.name.startswith(loop.GATE_TMP_PREFIX + "-"))
        self.assertEqual((self.feature_dir / "seen").read_text(), str(claimed))

    def test_a_temp_dir_a_gate_makes_is_outside_any_repository(self):
        loop.claim_gate_tmpdir()

        result = self.run_gate(
            'd="$(python3 -c "import tempfile; print(tempfile.mkdtemp())")"; '
            'case "$d" in "$TMPDIR"/*) ;; *) exit 3;; esac; '
            '! git -C "$d" rev-parse --git-dir 2>/dev/null')

        self.assertTrue(result["ok"], result["report"])

    def test_the_folder_is_removed_on_release(self):
        claimed = loop.claim_gate_tmpdir()
        (claimed / "left-by-a-test").write_text("x")
        loop._release_gate_tmpdir()
        self.assertFalse(claimed.exists())

    def test_a_killed_runs_folder_is_swept_at_the_next_claim(self):
        stale = self.scratch / f"{loop.GATE_TMP_PREFIX}-1-killed"
        stale.mkdir(parents=True)
        (stale / "big").write_text("x")
        past = time.time() - 3600
        os.utime(stale, (past, past))

        loop.claim_gate_tmpdir()

        self.assertFalse(stale.exists())

    def test_without_a_claim_the_inherited_tmpdir_is_unchanged(self):
        base = {"TMPDIR": "/somewhere/else"}
        self.assertEqual(loop.gate_child_env(base), base)

    def test_outside_a_repository_nothing_is_claimed(self):
        with tempfile.TemporaryDirectory() as bare:
            self.assertIsNone(loop.claim_gate_tmpdir(Path(bare)))


class DriverClaimsAtRunStartTest(unittest.TestCase):
    def test_the_run_claims_its_tmpdir_after_sweeping_session_worktrees(self):
        source = inspect.getsource(loop)
        at = source.index("        sweep_session_worktrees()\n")
        self.assertIn("claim_gate_tmpdir()", source[at:at + 200])


if __name__ == "__main__":
    unittest.main()
