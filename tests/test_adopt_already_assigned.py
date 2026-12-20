#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3703 point 5 — adopting an issue someone else is assigned to warns, never blocks.

Two people could adopt the same `specfuse:feature` issue because adoption
never looked at who the issue is assigned to. `list_features` now carries
each issue's assignees, and `adopt_feature`'s CLI prints a warning naming
them when any is not the user running it, then adopts anyway. No live gh
call: the issue list and the viewer lookup are both injected.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

from specfuse.loop import adopt_feature as adopt_feature_mod
from specfuse.loop import gh_features


def _issue(assignees=None):
    issue = {
        "number": 42,
        "title": "[FEAT-2026-0042] Widget export",
        "labels": [{"name": "specfuse:feature"}],
        "url": "https://github.com/example/repo/issues/42",
        "body": "Export widgets as CSV.",
    }
    if assignees is not None:
        issue["assignees"] = [{"login": login} for login in assignees]
    return issue


class ListFeaturesCarriesAssignees(unittest.TestCase):
    def test_assignee_logins_on_candidate(self):
        [c] = gh_features.list_features(
            "example/repo", runner=lambda repo: [_issue(["alice", "carol"])])
        self.assertEqual(c["assignees"], ["alice", "carol"])

    def test_no_assignees_key_means_empty_list(self):
        [c] = gh_features.list_features("example/repo", runner=lambda repo: [_issue()])
        self.assertEqual(c["assignees"], [])

    def test_default_runner_asks_gh_for_assignees(self):
        done = subprocess.CompletedProcess([], 0, stdout=json.dumps([]), stderr="")
        with mock.patch.object(gh_features.subprocess, "run", return_value=done) as run:
            gh_features._default_runner("example/repo")
        argv = run.call_args.args[0]
        fields = argv[argv.index("--json") + 1].split(",")
        self.assertIn("assignees", fields)


class AdoptWarnsWhenAssignedElsewhere(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _adopt(self, assignees, viewer):
        lookups = []

        def viewer_lookup():
            lookups.append(True)
            return viewer

        out, err = io.StringIO(), io.StringIO()
        saved = sys.argv[:]
        sys.argv = ["adopt_feature.py", "example/repo", "42"]
        try:
            with redirect_stdout(out), redirect_stderr(err):
                adopt_feature_mod.main(
                    _runner=lambda repo: [_issue(assignees)],
                    _root=self.root,
                    _viewer=viewer_lookup,
                )
        finally:
            sys.argv = saved
        return out.getvalue(), err.getvalue(), lookups

    def _assert_adopted(self, out):
        folder = Path(out.strip())
        self.assertTrue(folder.is_dir(), out)
        self.assertTrue((folder / "PLAN.md").is_file())

    def test_assigned_to_someone_else_warns_and_still_adopts(self):
        out, err, _ = self._adopt(["alice"], viewer="bob")
        self.assertIn("WARNING", err)
        self.assertIn("#42", err)
        self.assertIn("alice", err)
        self._assert_adopted(out)

    def test_assigned_to_me_and_someone_else_names_only_the_other(self):
        out, err, _ = self._adopt(["bob", "alice"], viewer="bob")
        self.assertIn("alice", err)
        self.assertNotIn("bob", err)
        self._assert_adopted(out)

    def test_assigned_only_to_me_is_silent(self):
        out, err, _ = self._adopt(["bob"], viewer="bob")
        self.assertEqual(err, "")
        self._assert_adopted(out)

    def test_unassigned_is_silent_and_skips_the_viewer_lookup(self):
        out, err, lookups = self._adopt([], viewer="bob")
        self.assertEqual(err, "")
        self.assertEqual(lookups, [])
        self._assert_adopted(out)

    def test_unknown_viewer_still_warns_with_every_assignee(self):
        out, err, _ = self._adopt(["alice"], viewer=None)
        self.assertIn("WARNING", err)
        self.assertIn("alice", err)
        self._assert_adopted(out)


if __name__ == "__main__":
    unittest.main()
