# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Item worktrees branch from origin's tip, not a stale local HEAD (#3964).

`specfuse agent` cut every item's worktree from the operator checkout's local
`HEAD` with no fetch. An unattended lane's own merges are what make that
checkout stale, so the next run's PRs opened on an old base and conflicted on
`CHANGELOG.md` from birth.

Real repositories throughout: a bare `origin`, the operator's clone of it, and
a second clone standing in for whoever (often the lane itself) merged on
GitHub since the operator last pulled.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.run import (  # noqa: E402
    ActionItem,
    ActionOutcome,
    STATUS_COMPLETED,
    run_agent,
)


def _git(root, *args, check=True):
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True,
        text=True,
        check=check,
    )


def _configure(root):
    _git(root, "config", "commit.gpgSign", "false")
    _git(root, "config", "user.email", "test@example.com")
    _git(root, "config", "user.name", "Test")


def _empty_json_runner(argv, check=False):
    return SimpleNamespace(returncode=0, stdout="[]", stderr="")


class _FakeClock:
    def __call__(self) -> float:
        return 0.0


class _BaseRecordingProvider:
    """Records the commit each item's worktree started on, then runs an
    optional action (e.g. a merge landing on origin mid-run)."""

    def __init__(self, items, *, action=None):
        self._pending = list(items)
        self._action = action
        self.bases = {}

    def advertise(self, snapshot):
        return tuple(self._pending)

    def execute(self, item, working_dir=None):
        self._pending = [i for i in self._pending if i.item_id != item.item_id]
        self.bases[item.item_id] = (
            _git(working_dir, "rev-parse", "HEAD").stdout.strip()
            if working_dir
            else None
        )
        if self._action is not None:
            self._action(item)
        return ActionOutcome(status=STATUS_COMPLETED, detail="ok")

    def reconcile(self, item, outcome):
        pass


class _StaleCheckoutCase(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._tmp = tempfile.TemporaryDirectory()
        top = Path(self._tmp.name).resolve()
        self.origin = top / "origin.git"
        subprocess.run(
            ["git", "init", "-q", "--bare", "-b", "main", str(self.origin)],
            check=True,
        )
        self.upstream = top / "upstream"
        subprocess.run(
            ["git", "clone", "-q", str(self.origin), str(self.upstream)],
            check=True, capture_output=True,
        )
        _configure(self.upstream)
        _git(self.upstream, "checkout", "-q", "-b", "main")
        (self.upstream / "README.md").write_text("hello\n")
        (self.upstream / ".gitignore").write_text(".specfuse/.agent.lock\n")
        _git(self.upstream, "add", ".")
        _git(self.upstream, "commit", "-q", "-m", "init")
        _git(self.upstream, "push", "-q", "origin", "main")

        self.root = top / "operator"
        subprocess.run(
            ["git", "clone", "-q", str(self.origin), str(self.root)],
            check=True, capture_output=True,
        )
        _configure(self.root)
        self.specfuse_dir = self.root / ".specfuse"
        self.specfuse_dir.mkdir()
        self.features_root = self.specfuse_dir / "features"
        self.features_root.mkdir()
        os.chdir(self.root)

    def tearDown(self):
        os.chdir(self._cwd)
        _git(self.root, "worktree", "prune", check=False)
        self._tmp.cleanup()

    def merge_on_origin(self, name):
        """A PR merged on the remote that the operator has not pulled."""
        (self.upstream / f"{name}.txt").write_text(f"{name}\n")
        _git(self.upstream, "add", ".")
        _git(self.upstream, "commit", "-q", "-m", name)
        _git(self.upstream, "push", "-q", "origin", "main")
        return _git(self.upstream, "rev-parse", "HEAD").stdout.strip()

    def head(self):
        return _git(self.root, "rev-parse", "HEAD").stdout.strip()

    def run_isolated(self, provider):
        self.report_lines = []
        return run_agent(
            specfuse_dir=self.specfuse_dir,
            repo="acme/widget",
            runner=_empty_json_runner,
            providers=(provider,),
            policy_path=str(self.specfuse_dir / "agent-policy.yml"),
            features_root=self.features_root,
            clock=_FakeClock(),
            reporter=self.report_lines.append,
            isolate_items=True,
        )


class TestItemBaseIsOriginTip(_StaleCheckoutCase):

    def test_checkout_behind_origin_bases_item_on_origin_tip(self):
        stale = self.head()
        tip = self.merge_on_origin("merged-pr")
        provider = _BaseRecordingProvider([ActionItem(item_id="bug-1", kind="bug")])

        self.run_isolated(provider)

        self.assertEqual(provider.bases["bug-1"], tip)
        # The operator's own checkout is not moved: only the item's base is.
        self.assertEqual(self.head(), stale)
        report = "\n".join(self.report_lines)
        self.assertIn("behind 'origin/main'", report)

    def test_merge_mid_run_reaches_the_next_item(self):
        tips = {}

        def merge_after_first(item):
            if item.item_id == "bug-1":
                tips["after"] = self.merge_on_origin("merged-mid-run")

        provider = _BaseRecordingProvider(
            [
                ActionItem(item_id="bug-1", kind="bug"),
                ActionItem(item_id="bug-2", kind="bug"),
            ],
            action=merge_after_first,
        )

        self.run_isolated(provider)

        self.assertEqual(provider.bases["bug-1"], self.head())
        self.assertEqual(provider.bases["bug-2"], tips["after"])

    def test_local_commits_origin_lacks_keep_local_head_and_warn(self):
        self.merge_on_origin("merged-pr")
        (self.root / "local.txt").write_text("unpushed\n")
        _git(self.root, "add", "local.txt")
        _git(self.root, "commit", "-q", "-m", "unpushed")
        local = self.head()
        provider = _BaseRecordingProvider([ActionItem(item_id="bug-1", kind="bug")])

        self.run_isolated(provider)

        self.assertEqual(provider.bases["bug-1"], local)
        report = "\n".join(self.report_lines)
        self.assertIn("WARNING", report)
        self.assertIn("'origin/main' does not", report)


if __name__ == "__main__":
    unittest.main()
