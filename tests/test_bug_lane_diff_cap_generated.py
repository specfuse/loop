#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The bug lane's size cap does not count generated files (#3770).

`rules.bugs.max_diff_lines` summed every non-test file, so an EF Core fix whose
`dotnet ef migrations add` scaffolded a 19,953-line `.Designer.cs` snapshot was
declined `diff_too_large` at "20014 production lines" for a 58-line fix. A file
the repository's `.gitattributes` marks `linguist-generated` no longer counts.

The attributes are read from the PR's *base* branch, never from the PR: a fix
that marks its own hand-written file generated must not shrink its own count.
"""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from specfuse.loop.bug_lane import REASON_DIFF_TOO_LARGE, REASON_ELIGIBLE
from specfuse.loop.bug_lane_run import _evidence_for, run_bug_lane
from tests.test_bug_lane_run import (
    _AGENT_POLICY_OFF,
    _AGENT_POLICY_ON,
    _ISSUE_NUMBER,
    _REPO,
    _Result,
    _StubRunner,
    _dump,
)

DESIGNER = "Infrastructure/Migrations/20261217060332_Rewrite.Designer.cs"
MIGRATION = "Infrastructure/Migrations/20261217060332_Rewrite.cs"
_FILES = [
    {"path": DESIGNER, "additions": 19953, "deletions": 0},
    {"path": MIGRATION, "additions": 58, "deletions": 0},
    {"path": "tests/test_thing.py", "additions": 150, "deletions": 0},
]


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


class _Repo:
    """A checkout whose `main` carries *base_attributes* and whose PR branch
    (checked out, as after a `/fix-bug` session) carries *pr_attributes*."""

    def __init__(self, base_attributes: str, pr_attributes: "str | None" = None):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)
        _git(self.root, "init", "-q", "-b", "main")
        for key, value in (("user.email", "test@example.com"), ("user.name", "Test"),
                           ("commit.gpgSign", "false")):
            _git(self.root, "config", key, value)
        (self.root / ".gitattributes").write_text(base_attributes)
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-q", "-m", "base")
        _git(self.root, "update-ref", "refs/remotes/origin/main", "main")
        _git(self.root, "checkout", "-q", "-b", "fix/issue-1")
        if pr_attributes is not None:
            (self.root / ".gitattributes").write_text(pr_attributes)
            _git(self.root, "commit", "-q", "-am", "pr edits attributes")

    def cleanup(self):
        self._tmp.cleanup()


def _runner(repo: "_Repo", files=None):
    """The shared stub, serving the PR's base ref and running `git` for real."""
    def override(args):
        if args[:3] == ["gh", "pr", "view"]:
            return _Result(stdout=json.dumps(
                {"files": files or _FILES, "baseRefName": "main"}))
        if args[:1] == ["git"]:
            done = subprocess.run(args, capture_output=True, text=True, check=False)
            return _Result(returncode=done.returncode, stdout=done.stdout)
        return None
    return _StubRunner(override=override)


class GeneratedFilesDoNotCountTest(unittest.TestCase):
    def _run(self, repo, policy=_AGENT_POLICY_OFF, files=None):
        self.addCleanup(repo.cleanup)
        return run_bug_lane(_runner(repo, files), _REPO, _ISSUE_NUMBER,
                            working_dir=str(repo.root), ci_deadline_seconds=0,
                            policy_path=_dump(policy))

    def test_a_linguist_generated_file_does_not_count(self):
        repo = _Repo("**/Migrations/*.Designer.cs linguist-generated=true\n")

        self.assertEqual(self._run(repo).reason, REASON_ELIGIBLE)

    def test_without_the_attribute_the_file_still_counts(self):
        repo = _Repo("*.png binary\n")

        self.assertEqual(self._run(repo, _AGENT_POLICY_ON).reason, REASON_DIFF_TOO_LARGE)

    def test_a_pr_cannot_mark_its_own_files_generated(self):
        # The PR's tree says everything is generated; the base says nothing is.
        repo = _Repo("*.png binary\n", pr_attributes="* linguist-generated=true\n")

        self.assertEqual(self._run(repo, _AGENT_POLICY_ON).reason, REASON_DIFF_TOO_LARGE)

    def test_hand_written_lines_over_the_cap_still_decline(self):
        repo = _Repo("**/Migrations/*.Designer.cs linguist-generated=true\n")
        files = [dict(_FILES[0]), {"path": MIGRATION, "additions": 151, "deletions": 0},
                 dict(_FILES[2])]

        self.assertEqual(self._run(repo, _AGENT_POLICY_ON, files).reason,
                         REASON_DIFF_TOO_LARGE)

    def test_an_unfetched_base_ref_counts_every_file(self):
        repo = _Repo("**/Migrations/*.Designer.cs linguist-generated=true\n")
        _git(repo.root, "update-ref", "-d", "refs/remotes/origin/main")

        self.assertEqual(self._run(repo, _AGENT_POLICY_ON).reason, REASON_DIFF_TOO_LARGE)

    def test_decline_evidence_names_the_generated_lines(self):
        evidence = " ".join(_evidence_for(
            REASON_DIFF_TOO_LARGE, [MIGRATION, DESIGNER], 160,
            {"max_diff_lines": 150, "test_paths": ["tests/"]},
            test_lines=10, generated_lines=19953,
        ))

        self.assertIn("19953", evidence)
        self.assertIn("linguist-generated", evidence)


if __name__ == "__main__":
    unittest.main()
