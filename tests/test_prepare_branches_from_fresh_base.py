#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3686 — a new feature branch is cut from origin's base, not a stale local copy.

`ensure_base_ref` no-ops when the base ref exists locally, so `run --prepare`
cut the feature branch from local `main` even when it was several merged PRs
behind `origin/main` -- the normal state when `main` is checked out in another
worktree or simply not pulled. The staleness check compared against the same
stale ref, so it could not fire, and the feature ran and was reviewed on an
old base.

Pinned here, with a real bare origin and no mocking:

* local base behind origin: the branch is cut from origin's tip (after the
  driver's own fetch), and does not track the base, so a bare push cannot
  land on it;
* local base holding commits origin lacks: the local base is kept, with a
  warning -- those commits may be what the feature needs;
* origin unreachable: the local base is used, with a warning, and the run
  goes on.
"""

from __future__ import annotations

import io
import os
import subprocess
import unittest
from contextlib import contextmanager, redirect_stdout
from pathlib import Path
from tempfile import TemporaryDirectory

from tests._loop_loader import load_loop

loop = load_loop()


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, check=True,
    ).stdout.strip()


def _configure(root: Path) -> None:
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")
    _git(root, "config", "commit.gpgSign", "false")


def _commit(root: Path, rel: str, msg: str) -> str:
    (root / rel).write_text(msg + "\n")
    _git(root, "add", rel)
    _git(root, "commit", "-q", "-m", msg)
    return _git(root, "rev-parse", "HEAD")


@contextmanager
def _clones():
    """(work, other, origin): two clones of one bare origin, both on `main`."""
    with TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        base = Path(tmp)
        origin, seed = base / "origin.git", base / "seed"
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(origin)], check=True)
        subprocess.run(["git", "clone", "-q", str(origin), str(seed)], check=True,
                       capture_output=True)
        _configure(seed)
        _commit(seed, "README.md", "init")
        _git(seed, "push", "-q", "-u", "origin", "main")
        work, other = base / "work", base / "other"
        for clone in (work, other):
            subprocess.run(["git", "clone", "-q", str(origin), str(clone)], check=True)
            _configure(clone)
        yield work, other, origin


@contextmanager
def _chdir(path: Path):
    prev = Path.cwd()
    os.chdir(path)
    try:
        yield
    finally:
        os.chdir(prev)


def _prepare(work: Path, branch: str) -> str:
    out = io.StringIO()
    with _chdir(work), redirect_stdout(out):
        loop.ensure_feature_branch({"branch": branch})
    return out.getvalue()


class NewBranchIsCutFromOriginsBase(unittest.TestCase):

    def test_local_main_behind_origin_branches_from_origins_tip(self):
        with _clones() as (work, other, _origin):
            stale = _git(work, "rev-parse", "main")
            _commit(other, "a.txt", "merged PR one")
            fresh = _commit(other, "b.txt", "merged PR two")
            _git(other, "push", "-q", "origin", "main")
            # The worktree stands detached, as in the report; local main is
            # untouched and two commits behind origin.
            _git(work, "checkout", "-q", "--detach")

            out = _prepare(work, "feat/x")

            self.assertEqual(_git(work, "rev-parse", "feat/x"), fresh, out)
            self.assertEqual(_git(work, "rev-parse", "main"), stale)
            self.assertIn("origin/main", out)
            upstream = subprocess.run(
                ["git", "-C", str(work), "config", "branch.feat/x.merge"],
                capture_output=True, text=True, check=False,
            ).stdout.strip()
            self.assertEqual(upstream, "", "feature branch must not track the base")

    def test_local_main_with_unpushed_commits_is_kept(self):
        with _clones() as (work, other, _origin):
            _commit(other, "a.txt", "merged PR one")
            _git(other, "push", "-q", "origin", "main")
            local_only = _commit(work, "local.txt", "local-only commit")

            out = _prepare(work, "feat/y")

            self.assertEqual(_git(work, "rev-parse", "feat/y"), local_only)
            self.assertIn("WARNING", out)

    def test_unreachable_origin_falls_back_to_local_main(self):
        with _clones() as (work, _other, origin):
            local = _git(work, "rev-parse", "main")
            _git(work, "remote", "set-url", "origin", str(origin) + "-gone")

            out = _prepare(work, "feat/z")

            self.assertEqual(_git(work, "rev-parse", "feat/z"), local)
            self.assertIn("WARNING", out)

    def test_local_only_base_is_used_without_a_warning(self):
        with _clones() as (work, _other, _origin):
            _git(work, "checkout", "-q", "-b", "release/local")
            tip = _commit(work, "r.txt", "local release branch")

            out = io.StringIO()
            with _chdir(work), redirect_stdout(out):
                loop.ensure_feature_branch(
                    {"branch": "feat/v", "base": "release/local"})

            self.assertEqual(_git(work, "rev-parse", "feat/v"), tip)
            self.assertNotIn("WARNING", out.getvalue())

    def test_up_to_date_local_main_prints_no_warning(self):
        with _clones() as (work, _other, _origin):
            local = _git(work, "rev-parse", "main")

            out = _prepare(work, "feat/w")

            self.assertEqual(_git(work, "rev-parse", "feat/w"), local)
            self.assertNotIn("WARNING", out)


if __name__ == "__main__":
    unittest.main()
