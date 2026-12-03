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
from unittest import mock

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
        if path == "graphql" and path not in self.responses:
            empty = {"data": {"repository": {"p0": None}}}
            return subprocess.CompletedProcess(args, 0, json.dumps(empty), "")
        if path not in self.responses:
            return subprocess.CompletedProcess(args, 1, "", "gh: Not Found (HTTP 404)")
        return subprocess.CompletedProcess(args, 0, json.dumps(self.responses[path]), "")


def issues(*numbers: int) -> dict:
    return {
        f"repos/{REPO}/issues/{n}": {"number": n, "title": f"issue {n}", "state": "closed"}
        for n in numbers
    }


def closing(**prs: list[int]) -> dict:
    """GraphQL response: `p40=[21]` means PR #40 closes issue #21."""
    return {"graphql": {"data": {"repository": {
        alias: {"closingIssuesReferences": {"nodes": [{"number": n} for n in numbers]}}
        for alias, numbers in prs.items()
    }}}}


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
        self.assertEqual([c[2] for c in runner.calls], ["graphql", f"repos/{REPO}/issues/12"])
        for call in runner.calls:
            self.assertEqual(call[:2], ["gh", "api"])
            for flag in ("-X", "--method", "-F"):
                self.assertNotIn(flag, call)
        query = runner.calls[0][4]
        self.assertTrue(query.startswith("query=query {"))
        self.assertNotIn("mutation", query)
        self.assertNotIn("-f", runner.calls[1])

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


RELEASED_AT = "2026-03-01T12:00:00+00:00"


class TestCandidates(GitRepoCase):
    def release(self, version: str) -> None:
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": RELEASED_AT}):
            self.commit(f"chore(release): {version}")

    def write(self, path: str, **fields) -> None:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n" + "".join(f"{k}: {v}\n" for k, v in fields.items()) + "---\n")
        self.git("add", path)

    def dry_run(self, responses: dict) -> tuple[int, str, StubRunner]:
        runner = StubRunner(responses)
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], runner)
        return code, out, runner

    def test_github_closing_reference(self):
        self.release("0.1.0")
        self.commit("feat: x (#40)")
        self.release("0.2.0")
        code, out, runner = self.dry_run({**closing(p40=[21]), **issues(21)})
        self.assertEqual(code, 0)
        self.assertIn("would tag v0.2.0: #21 issue 21 (#40 closes it (GitHub))", out)
        self.assertEqual(runner.calls[0][:4], ["gh", "api", "graphql", "-f"])
        self.assertIn('repository(owner: "acme", name: "widget")', runner.calls[0][4])
        self.assertIn("p40: pullRequest(number: 40)", runner.calls[0][4])
        self.assertIn("closingIssuesReferences(first: 50)", runner.calls[0][4])

    def test_one_query_per_40_pull_requests(self):
        self.release("0.1.0")
        for n in range(100, 141):
            self.commit(f"feat: x (#{n})")
        self.release("0.2.0")
        code, _, runner = self.dry_run(closing(p100=[]))
        self.assertEqual(code, 0)
        self.assertEqual([c[4].count("pullRequest(") for c in runner.calls], [40, 1])

    def test_failed_graphql_exits_1_and_still_lists_other_links(self):
        self.release("0.1.0")
        self.commit("fix: x (#12) (#40)")
        self.release("0.2.0")
        code, out, _ = self.dry_run({"graphql": {"errors": []}, **issues(12)})
        self.assertEqual(code, 1)
        self.assertIn("would tag v0.2.0: #12 ", out)
        self.assertIn("FAILED gh api graphql", out)

    def test_closing_keyword_in_body(self):
        self.release("0.1.0")
        self.commit("docs: y\n\ncloses #22")
        self.release("0.2.0")
        code, out, _ = self.dry_run(issues(22))
        self.assertEqual(code, 0)
        self.assertRegex(out, r"would tag v0\.2\.0: #22 issue 22 \([0-9a-f]{9} closes it\)")

    def test_feature_reaching_done(self):
        folder = ".specfuse/features/FEAT-LOOP-2026-0001-x"
        self.write(f"{folder}/PLAN.md", feature_id="FEAT-LOOP-2026-0001", status="active",
                   github_issue=23)
        self.release("0.1.0")
        self.write(f"{folder}/PLAN.md", feature_id="FEAT-LOOP-2026-0001",
                   status="done   # terminal", github_issue=23)
        self.write(f"{folder}/WU-01-a.md", github_issue="'#24'")
        self.commit("feat: ship")
        self.release("0.2.0")
        code, out, _ = self.dry_run(issues(23, 24))
        self.assertEqual(code, 0)
        for n in (23, 24):
            self.assertIn(f"#{n} issue {n} (FEAT-LOOP-2026-0001 done)", out)

    def test_feature_done_before_under_another_key_yields_nothing(self):
        old = ".specfuse/features/FEAT-2026-0002-y"
        new = ".specfuse/features/FEAT-LOOP-2026-0002-y"
        self.write(f"{old}/PLAN.md", feature_id="FEAT-2026-0002", status="done",
                   github_issue=25)
        self.release("0.1.0")
        self.git("rm", "-q", f"{old}/PLAN.md")
        self.write(f"{new}/PLAN.md", feature_id="FEAT-LOOP-2026-0002", status="done",
                   github_issue=25)
        self.commit("chore: re-key")
        self.release("0.2.0")
        code, out, runner = self.dry_run(issues(25))
        self.assertEqual(code, 0)
        self.assertIn("v0.2.0: 0 candidate(s), 0 would be tagged", out)
        self.assertEqual(runner.calls, [])

    def assert_eligibility(self, fields: dict, skip_reason: str | None):
        self.release("0.1.0")
        self.commit("docs: y\n\ncloses #30")
        self.release("0.2.0")
        responses = issues(30)
        responses[f"repos/{REPO}/issues/30"].update(fields)
        code, out, _ = self.dry_run(responses)
        self.assertEqual(code, 0)
        if skip_reason is None:
            self.assertIn("would tag v0.2.0: #30 ", out)
            self.assertNotIn("skip #30", out)
        else:
            self.assertIn(f"skip #30: {skip_reason}", out)
            self.assertNotIn("would tag v0.2.0: #30", out)
            self.assertIn("1 candidate(s), 0 would be tagged", out)

    def test_pull_request_is_skipped(self):
        self.assert_eligibility({"pull_request": {}}, "a pull request")

    def test_open_issue_is_skipped(self):
        self.assert_eligibility({"state": "open"}, "still open")

    def test_not_planned_is_skipped(self):
        self.assert_eligibility({"state_reason": "not_planned"}, "closed as not_planned")

    def test_closed_61_minutes_after_is_skipped(self):
        self.assert_eligibility(
            {"state_reason": "completed", "closed_at": "2026-03-01T13:01:00Z"},
            "closed 2026-03-01T13:01:00Z, after the release")

    def test_closed_59_minutes_after_is_listed(self):
        self.assert_eligibility(
            {"state_reason": "completed", "closed_at": "2026-03-01T12:59:00Z"}, None)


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
