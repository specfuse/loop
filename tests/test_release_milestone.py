#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`specfuse.loop.release_milestone`, one class per Definition-of-done clause.

Every test runs against a temporary git repository and a stub `gh` runner.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import tempfile
import unittest

from specfuse.loop import release_milestone

REPO = "acme/widget"


class StubRunner:
    """Canned JSON per `gh api` path; records every call."""

    def __init__(self, responses: dict):
        self.responses = responses
        self.calls: list[list[str]] = []

    def __call__(self, args, check=True):
        self.calls.append(list(args))
        path = args[2]
        if path not in self.responses:
            return subprocess.CompletedProcess(args, 1, "", "gh: Not Found (HTTP 404)")
        return subprocess.CompletedProcess(args, 0, json.dumps(self.responses[path]), "")


def issues(*numbers: int) -> dict:
    return {
        f"repos/{REPO}/issues/{n}": {"number": n, "title": f"issue {n}", "state": "closed"}
        for n in numbers
    }


class GitRepoCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.git("init", "-q")
        self.git("remote", "add", "origin", f"git@github.com:{REPO}.git")

    def git(self, *args: str) -> None:
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args],
            check=True, capture_output=True,
        )

    def commit(self, subject: str) -> None:
        self.git("commit", "-q", "--allow-empty", "-m", subject)

    def run_main(self, argv: list[str], runner: StubRunner) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = release_milestone.main(argv, runner=runner)
        return code, out.getvalue(), err.getvalue()


class TestDryRun(GitRepoCase):
    def history(self):
        self.commit("fix: before the previous release (#7) (#8)")
        self.commit("chore(release): 0.1.0")
        self.commit("fix(scope): x (#12) (#40)")
        self.commit("docs(roadmap): y (#13)")
        self.commit("chore(release): widget 0.2.0 (#41)")
        self.commit("fix: after the release (#14) (#42)")

    def test_both_release_subject_shapes_are_found(self):
        self.history()
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], StubRunner(issues(12)))
        self.assertEqual(code, 0)
        self.assertRegex(out, r"release 0\.2\.0 \([0-9a-f]{9}\), since [0-9a-f]{9}")

    def test_lists_fix_issues_and_only_reads(self):
        self.history()
        runner = StubRunner(issues(7, 12, 13, 14, 40))
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], runner)
        self.assertEqual(code, 0)
        self.assertIn("would tag v0.2.0: #12 issue 12 (fix #40 names it)", out)
        self.assertIn("v0.2.0: 1 candidate(s), 1 would be tagged", out)
        for absent in ("#7 ", "#13", "#14", "#40 issue"):
            self.assertNotIn(absent, out)
        self.assertEqual(runner.calls, [["gh", "api", f"repos/{REPO}/issues/12"]])
        for call in runner.calls:
            self.assertEqual(call[:2], ["gh", "api"])
            for flag in ("-X", "--method", "-f", "-F"):
                self.assertNotIn(flag, call)

    def test_failed_read_exits_1_and_names_the_issue(self):
        self.history()
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], StubRunner({}))
        self.assertEqual(code, 1)
        self.assertIn("FAILED #12:", out)

    def assert_setup_error(self, version: str, message: str):
        runner = StubRunner({})
        code, _, err = self.run_main([version, "--dry-run"], runner)
        self.assertEqual(code, 2)
        self.assertEqual(len(err.strip().splitlines()), 1)
        self.assertIn(message, err)
        self.assertEqual(runner.calls, [])

    def test_malformed_version_exits_2(self):
        self.history()
        self.assert_setup_error("1.2", "is not X.Y.Z")

    def test_missing_release_commit_exits_2(self):
        self.history()
        self.assert_setup_error("9.9.9", "no release commit for 9.9.9")

    def test_missing_previous_release_commit_exits_2(self):
        self.history()
        self.assert_setup_error("0.1.0", "no previous release commit")


@unittest.skip("owned by FEAT-LOOP-2026-0255/T02")
class TestCandidates(GitRepoCase):
    def test_pending(self):
        self.fail("not implemented")


@unittest.skip("owned by FEAT-LOOP-2026-0255/T03")
class TestWrites(GitRepoCase):
    def test_pending(self):
        self.fail("not implemented")


@unittest.skip("owned by FEAT-LOOP-2026-0255/T03")
class TestWording(GitRepoCase):
    def test_pending(self):
        self.fail("not implemented")


@unittest.skip("owned by FEAT-LOOP-2026-0255/T04")
class TestReleaseWorkflow(unittest.TestCase):
    def test_pending(self):
        self.fail("not implemented")


if __name__ == "__main__":
    unittest.main()
