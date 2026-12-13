#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`specfuse.loop.release_milestone`, one class per Definition-of-done clause.

Every test runs against a temporary git repository and a stub `gh` runner.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import release_milestone

REPO = "acme/widget"
MILESTONES = f"repos/{REPO}/milestones?state=all&per_page=100&page=1"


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
        if path == MILESTONES and path not in self.responses:
            return subprocess.CompletedProcess(args, 0, "[]", "")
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

    def head(self) -> str:
        return subprocess.run(
            ["git", "rev-parse", "HEAD"], check=True, capture_output=True, text=True
        ).stdout.strip()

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

    def test_hyphenated_release_name_is_a_release_commit(self):
        self.commit("chore(release): specfuse-loop 0.1.0 (#1)")
        previous = self.head()
        self.commit("chore(release): specfuse-loop 0.2.0 (#4)")
        release = self.head()
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], StubRunner({}))
        self.assertEqual(code, 0, out)
        self.assertIn(f"release 0.2.0 ({release[:9]}), since {previous[:9]}", out)

    def test_since_skips_an_earlier_commit_of_the_same_version(self):
        self.commit("chore(release): 0.1.0")
        previous = self.head()
        self.commit("chore(release): 0.2.0")
        self.commit("docs: y")
        self.commit("chore(release): 0.2.0")
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], StubRunner({}))
        self.assertEqual(code, 0)
        self.assertIn(f"release 0.2.0 ({self.head()[:9]}), since {previous[:9]}", out)

    def test_other_subjects_are_not_release_commits(self):
        self.commit("chore(release): 0.1.0")
        previous = self.head()
        self.commit("chore(release): 0.2.0")
        release = self.head()
        self.commit('Revert "chore(release): 0.2.0"')
        self.commit("chore(release): 0.2.0rc1")
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], StubRunner({}))
        self.assertEqual(code, 0, out)
        self.assertIn(f"release 0.2.0 ({release[:9]}), since {previous[:9]}", out)

    def test_lists_fix_issues_and_only_reads(self):
        self.history()
        runner = StubRunner(issues(7, 12, 13, 14, 40))
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], runner)
        self.assertEqual(code, 0)
        self.assertIn("would tag v0.2.0: #12 issue 12 (fix #40 names it)", out)
        self.assertIn("v0.2.0: 1 candidate(s), 1 would be tagged", out)
        for absent in ("#7 ", "#13", "#14", "#40 issue"):
            self.assertNotIn(absent, out)
        self.assertEqual([c[2] for c in runner.calls],
                         ["graphql", f"repos/{REPO}/issues/12", MILESTONES])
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

    def test_version_with_a_suffix_exits_2(self):
        self.history()
        self.assert_setup_error("0.2.0x", "is not X.Y.Z")

    def test_missing_release_commit_exits_2(self):
        self.history()
        self.assert_setup_error("9.9.9", "no release commit for 9.9.9")

    def test_missing_previous_release_commit_exits_2(self):
        self.history()
        self.assert_setup_error("0.1.0", "no previous release commit")


    def test_running_the_module_exits_with_mains_status(self):
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-m", "specfuse.loop.release_milestone", "1.2"],
            capture_output=True, text=True, check=False,
            env={**os.environ, "PYTHONPATH": str(root)})
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("is not X.Y.Z", result.stderr)

    def test_failed_git_command_exits_2(self):
        self.history()
        runner = StubRunner({})
        code, _, err = self.run_main(["0.2.0", "--dry-run", "--from", "no-such-rev"], runner)
        self.assertEqual(code, 2)
        self.assertIn("git log failed", err)
        self.assertEqual(runner.calls, [])

    def test_unreadable_origin_exits_2(self):
        self.history()
        self.git("remote", "set-url", "origin", "nowhere")
        self.assert_setup_error("0.2.0", "cannot read owner/repo")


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
        self.assertEqual(
            [c[4].count("pullRequest(") for c in runner.calls if c[2] == "graphql"], [40, 1])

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

    def candidates_of(self, message: str, responses: dict) -> str:
        self.release("0.1.0")
        self.commit(message)
        self.release("0.2.0")
        code, out, _ = self.dry_run(responses)
        self.assertEqual(code, 0, out)
        return out

    def test_skip_line_names_why_and_reasons(self):
        responses = issues(30)
        responses[f"repos/{REPO}/issues/30"]["state"] = "open"
        out = self.candidates_of("docs: y\n\ncloses #30", responses)
        self.assertRegex(out, r"(?m)^skip #30: still open \([0-9a-f]{9} closes it\)$")

    def test_closing_keyword_in_subject(self):
        out = self.candidates_of("docs: y, closes #31", issues(31))
        self.assertRegex(out, r"would tag v0\.2\.0: #31 issue 31 \([0-9a-f]{9} closes it\)")

    def test_fix_and_resolve_keywords(self):
        out = self.candidates_of(
            "docs: y\n\nfixes #32\nfixed #33\nresolves #34\nresolved #35",
            issues(32, 33, 34, 35))
        for n in (32, 33, 34, 35):
            self.assertIn(f"would tag v0.2.0: #{n} issue {n} ", out)
        self.assertIn("v0.2.0: 4 candidate(s), 4 would be tagged", out)

    def test_bare_reference_in_non_fix_subject_is_not_a_link(self):
        out = self.candidates_of("feat: x (#7) (#12)", {**closing(p12=[]), **issues(7)})
        self.assertIn("v0.2.0: 0 candidate(s), 0 would be tagged", out)
        self.assertNotIn("#7", out)

    def test_fix_subject_without_trailing_pr_links_its_issue(self):
        out = self.candidates_of("fix(x): y (#7) in z", issues(7))
        self.assertRegex(out, r"would tag v0\.2\.0: #7 issue 7 \(fix [0-9a-f]{9} names it\)")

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
        self.assertEqual([c[2] for c in runner.calls], [MILESTONES])

    def test_issue_linked_several_ways_prints_every_reason(self):
        self.release("0.1.0")
        self.commit("fix(scope): x (#12) (#40)")
        self.commit("docs: y\n\ncloses #12")
        closer = self.head()[:9]
        self.release("0.2.0")
        code, out, _ = self.dry_run({**closing(p40=[12]), **issues(12)})
        self.assertEqual(code, 0, out)
        self.assertIn(
            f"would tag v0.2.0: #12 issue 12 ({closer} closes it, fix #40 names it, "
            "#40 closes it (GitHub))", out.splitlines())

    def test_only_first_parent_commits_are_read(self):
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2026-01-01T12:00:00Z"}):
            self.commit("chore(release): 0.1.0")
        previous = self.head()
        self.git("checkout", "-q", "-b", "main-line")
        self.git("checkout", "-q", "-b", "side")
        self.release("0.1.5")
        self.commit("docs: side\n\ncloses #50")
        self.git("checkout", "-q", "main-line")
        self.commit("docs: main\n\ncloses #51")
        self.git("merge", "-q", "--no-ff", "-m", "merge side", "side")
        self.release("0.2.0")
        code, out, runner = self.dry_run(issues(50, 51))
        self.assertEqual(code, 0, out)
        self.assertIn(f"since {previous[:9]}", out)
        self.assertIn("v0.2.0: 1 candidate(s), 1 would be tagged", out)
        self.assertIn("would tag v0.2.0: #51 ", out)
        self.assertNotIn("#50", out)
        self.assertNotIn(f"repos/{REPO}/issues/50", [c[2] for c in runner.calls])

    def test_every_closing_keyword_form_in_any_case(self):
        words = ("close", "closes", "closed", "fix", "fixes", "fixed",
                 "resolve", "resolves", "resolved", "Closes", "FIXES")
        numbers = range(60, 60 + len(words))
        out = self.candidates_of(
            "docs: y\n\n" + "\n".join(f"{w} #{n}" for w, n in zip(words, numbers, strict=True)),
            issues(*numbers))
        for n in numbers:
            self.assertIn(f"would tag v0.2.0: #{n} issue {n} ", out)

    def test_keyword_needs_a_whole_word_and_a_hash(self):
        out = self.candidates_of("docs: y\n\nprefixes #70\nfixes 71 tests", {})
        self.assertIn("v0.2.0: 0 candidate(s), 0 would be tagged", out)

    def test_fix_subject_links_each_of_its_own_numbers(self):
        out = self.candidates_of("fix: y (#7) (#9) (#40)", issues(7, 9))
        for n in (7, 9):
            self.assertIn(f"would tag v0.2.0: #{n} issue {n} (fix #40 names it)", out)

    def test_every_closing_reference_of_every_pull_request(self):
        self.release("0.1.0")
        self.commit("feat: x (#40)")
        self.commit("feat: z (#41)")
        self.release("0.2.0")
        code, out, _ = self.dry_run({**closing(p40=[21, 22], p41=[23]), **issues(21, 22, 23)})
        self.assertEqual(code, 0, out)
        for n in (21, 22, 23):
            self.assertIn(f"would tag v0.2.0: #{n} issue {n} ", out)

    def test_every_work_unit_of_a_feature_reaching_done(self):
        folder = ".specfuse/features/FEAT-LOOP-2026-0003-z"
        self.release("0.1.0")
        self.write(f"{folder}/PLAN.md", feature_id="FEAT-LOOP-2026-0003", status="done")
        for unit, n in (("01", 26), ("02", 27), ("03", 28)):
            self.write(f"{folder}/WU-{unit}-a.md", github_issue=n)
        self.commit("feat: ship")
        self.release("0.2.0")
        code, out, _ = self.dry_run(issues(26, 27, 28))
        self.assertEqual(code, 0, out)
        for n in (26, 27, 28):
            self.assertIn(f"would tag v0.2.0: #{n} ", out)

    def test_feature_done_before_under_a_key_is_not_new_under_another(self):
        old = ".specfuse/features/FEAT-AAA-2026-0004-w"
        new = ".specfuse/features/FEAT-BBB-2026-0004-w"
        self.write(f"{old}/PLAN.md", feature_id="FEAT-AAA-2026-0004", status="done",
                   github_issue=29)
        self.release("0.1.0")
        self.git("rm", "-q", f"{old}/PLAN.md")
        self.write(f"{new}/PLAN.md", feature_id="FEAT-BBB-2026-0004", status="done",
                   github_issue=29)
        self.commit("chore: re-key")
        self.release("0.2.0")
        code, out, _ = self.dry_run({})
        self.assertEqual(code, 0, out)
        self.assertIn("v0.2.0: 0 candidate(s), 0 would be tagged", out)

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

    def test_duplicate_is_skipped(self):
        self.assert_eligibility({"state_reason": "duplicate"}, "closed as duplicate")

    def test_closed_exactly_an_hour_after_is_listed(self):
        self.assert_eligibility(
            {"state_reason": "completed", "closed_at": "2026-03-01T13:00:00Z"}, None)

    def test_closed_a_second_over_an_hour_after_is_skipped(self):
        self.assert_eligibility(
            {"state_reason": "completed", "closed_at": "2026-03-01T13:00:01Z"},
            "closed 2026-03-01T13:00:01Z, after the release")

    def test_closed_59_minutes_after_is_listed(self):
        self.assert_eligibility(
            {"state_reason": "completed", "closed_at": "2026-03-01T12:59:00Z"}, None)


    def assert_no_candidate(self, responses: dict | None = None) -> None:
        code, out, _ = self.dry_run(responses or {})
        self.assertEqual(code, 0, out)
        self.assertIn("v0.2.0: 0 candidate(s), 0 would be tagged", out)

    def test_only_fix_colon_subjects_link_their_numbers(self):
        self.release("0.1.0")
        self.commit("fixup: y (#7) (#40)")
        self.commit("fix typo (#9) (#41)")
        self.release("0.2.0")
        self.assert_no_candidate()

    def test_number_without_parentheses_in_a_fix_subject_is_not_a_link(self):
        self.release("0.1.0")
        self.commit("fix: y #9 (#40)")
        self.release("0.2.0")
        self.assert_no_candidate()

    FOLDER = ".specfuse/features/FEAT-LOOP-2026-0005-q"
    FEATURE = "FEAT-LOOP-2026-0005"

    def plan(self, status: str, **fields) -> None:
        self.write(f"{self.FOLDER}/PLAN.md", feature_id=self.FEATURE, status=status, **fields)

    def unit(self, name: str, **fields) -> None:
        self.write(f"{self.FOLDER}/{name}", **fields)

    def test_planned_feature_is_not_done(self):
        self.release("0.1.0")
        self.plan("planned", github_issue=9)
        self.release("0.2.0")
        self.assert_no_candidate()

    def test_only_plan_md_is_read_as_a_plan(self):
        self.release("0.1.0")
        self.plan("planned")
        self.unit("WU-01-a.md", status="done", github_issue=9)
        self.release("0.2.0")
        self.assert_no_candidate()

    def test_only_wu_files_are_read_as_work_units(self):
        self.release("0.1.0")
        self.plan("done")
        self.unit("RETROSPECTIVE.md", github_issue=9)
        self.release("0.2.0")
        self.assert_no_candidate()

    def test_nested_wu_files_are_not_work_units(self):
        self.release("0.1.0")
        self.plan("done")
        self.unit("work/WU-01-a.md", github_issue=9)
        self.release("0.2.0")
        self.assert_no_candidate()

    def test_indented_github_issue_is_not_read(self):
        self.release("0.1.0")
        self.plan("done", **{"  github_issue": 9})
        self.release("0.2.0")
        self.assert_no_candidate()

    def test_quoted_done_status_counts(self):
        for folder, n, status in (("FEAT-LOOP-2026-0006-d", 9, '"done"'),
                                  ("FEAT-LOOP-2026-0007-s", 10, "'done'")):
            if n == 9:
                self.release("0.1.0")
            self.write(f".specfuse/features/{folder}/PLAN.md", status=status, github_issue=n)
        self.release("0.2.0")
        code, out, _ = self.dry_run(issues(9, 10))
        self.assertEqual(code, 0, out)
        for n in (9, 10):
            self.assertIn(f"would tag v0.2.0: #{n} ", out)

    def test_plan_without_feature_id_is_named_from_its_folder(self):
        self.release("0.1.0")
        self.write(f"{self.FOLDER}/PLAN.md", status="done", github_issue=9)
        self.release("0.2.0")
        code, out, _ = self.dry_run(issues(9))
        self.assertEqual(code, 0, out)
        self.assertIn(f"would tag v0.2.0: #9 issue 9 ({self.FEATURE} done)", out.splitlines())

    def test_plan_done_only_after_the_release_yields_nothing(self):
        self.release("0.1.0")
        self.plan("active", github_issue=9)
        self.release("0.2.0")
        self.plan("done", github_issue=9)
        self.commit("feat: finish later")
        self.assert_no_candidate()

    def test_plan_reopened_after_the_release_still_shipped(self):
        self.release("0.1.0")
        self.plan("done", github_issue=9)
        self.release("0.2.0")
        self.plan("active", github_issue=9)
        self.commit("chore: reopen")
        code, out, _ = self.dry_run(issues(9))
        self.assertEqual(code, 0, out)
        self.assertIn("would tag v0.2.0: #9 ", out)

    def test_work_units_are_read_at_the_release_commit(self):
        self.release("0.1.0")
        self.plan("done")
        self.unit("WU-01-a.md", github_issue=9)
        self.release("0.2.0")
        self.unit("WU-01-a.md", github_issue=10)
        self.unit("WU-02-b.md", github_issue=11)
        self.commit("chore: later units")
        code, out, _ = self.dry_run(issues(9, 10, 11))
        self.assertEqual(code, 0, out)
        self.assertIn("v0.2.0: 1 candidate(s), 1 would be tagged", out)
        self.assertIn("would tag v0.2.0: #9 ", out)

    def commit_at(self, when: str, subject: str) -> None:
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": when}):
            self.commit(subject)

    def dry_run_closed_at(self, closed_at: str) -> str:
        """Previous release in January, release on 1 March, HEAD in April."""
        self.commit_at("2026-01-01T12:00:00Z", "chore(release): 0.1.0")
        self.commit("docs: y\n\ncloses #30")
        self.release("0.2.0")
        self.commit_at("2026-04-01T12:00:00Z", "docs: later")
        responses = issues(30)
        responses[f"repos/{REPO}/issues/30"]["closed_at"] = closed_at
        code, out, _ = self.dry_run(responses)
        self.assertEqual(code, 0, out)
        return out

    def test_release_time_is_not_the_search_starts(self):
        out = self.dry_run_closed_at("2026-03-02T12:00:00Z")
        self.assertIn("skip #30: closed 2026-03-02T12:00:00Z, after the release", out)

    def test_release_time_is_not_the_previous_releases(self):
        out = self.dry_run_closed_at("2026-02-15T12:00:00Z")
        self.assertIn("would tag v0.2.0: #30 ", out)

    def test_the_hour_is_measured_across_time_zones(self):
        # #3753: a release at 14:00+02:00 is 12:00 UTC, so an issue closed at
        # 13:30 UTC is 1.5 hours after it and did not ship.
        self.release("0.1.0")
        self.commit("docs: y\n\ncloses #30")
        self.commit_at("2026-03-01T14:00:00+02:00", "chore(release): 0.2.0")
        responses = issues(30)
        responses[f"repos/{REPO}/issues/30"]["closed_at"] = "2026-03-01T13:30:00Z"
        code, out, _ = self.dry_run(responses)
        self.assertEqual(code, 0, out)
        self.assertIn("skip #30: closed 2026-03-01T13:30:00Z, after the release", out)

    def test_previous_release_may_be_a_higher_version(self):
        # #3752: a backport 0.2.1 cut after 0.3.0 ranges from 0.3.0, the previous
        # release commit with a different version, not from the last lower one.
        self.release("0.2.0")
        self.commit("docs: a\n\ncloses #6")
        self.release("0.3.0")
        self.commit("docs: b\n\ncloses #7")
        self.release("0.2.1")
        code, out, _ = self.run_main(["0.2.1", "--dry-run"], StubRunner(issues(6, 7)))
        self.assertEqual(code, 0, out)
        self.assertIn("v0.2.1: 1 candidate(s), 1 would be tagged", out)
        self.assertIn("would tag v0.2.1: #7 ", out)
        self.assertNotIn("#6", out)

    def test_a_release_commits_own_links_are_not_read(self):
        self.release("0.1.0")
        self.commit_at(RELEASED_AT, "chore(release): 0.2.0 (#41)\n\ncloses #5")
        code, out, runner = self.dry_run(issues(5))
        self.assertEqual(code, 0, out)
        self.assertIn("v0.2.0: 0 candidate(s), 0 would be tagged", out)
        self.assertEqual([c[2] for c in runner.calls], [MILESTONES])


class FakeGitHub:
    """A stateful `gh api` stub: writes change what later reads return."""

    def __init__(self, issue_numbers=(), milestones=()):
        self.issues = {n: {"number": n, "title": f"issue {n}", "state": "closed",
                           "milestone": None} for n in issue_numbers}
        self.comments = {n: [] for n in issue_numbers}
        self.milestones: list[dict] = []
        for title, state in milestones:
            self.add_milestone(title, state)
        self.calls: list[list[str]] = []
        self.fail: set[tuple[str, str]] = set()  # (method, path)

    def add_milestone(self, title: str, state: str = "open", **fields) -> dict:
        ms = {"number": len(self.milestones) + 1, "title": title, "state": state, **fields}
        self.milestones.append(ms)
        return ms

    def put_issue(self, number: int, milestone: str | None = None, **fields) -> None:
        issue = {"number": number, "title": f"issue {number}", "state": "closed",
                 "milestone": None, **fields}
        if milestone:
            issue["milestone"] = next(m for m in self.milestones if m["title"] == milestone)
        self.issues[number] = issue
        self.comments.setdefault(number, [])

    def writes(self) -> list[tuple[str, str]]:
        return [(c[3], c[4]) for c in self.calls if c[2] == "-X"]

    def __call__(self, args, check=True):
        self.calls.append(list(args))
        rest = list(args[2:])
        method = "GET"
        if rest[0] == "-X":
            method, rest = rest[1], rest[2:]
        path, _, query = rest[0].partition("?")
        fields = dict(v.split("=", 1) for v in rest[2::2])
        if path == "graphql":
            return self.ok(args, {"data": {"repository": {"p0": None}}})
        if (method, path) in self.fail:
            return subprocess.CompletedProcess(args, 1, "", "gh: Server Error (HTTP 502)")
        params = dict(p.split("=", 1) for p in query.split("&") if p)
        parts = path.removeprefix(f"repos/{REPO}/").split("/")
        if parts == ["milestones"]:
            if method == "POST":
                return self.ok(args, self.add_milestone(**fields))
            return self.ok(args, self.page(self.milestones, params))
        if parts[0] == "milestones":
            ms = self.milestones[int(parts[1]) - 1]
            ms.update(fields)
            return self.ok(args, ms)
        if parts == ["issues"]:
            found = [i for i in self.issues.values() if i["state"] == params["state"]
                     and (i["milestone"] or {}).get("number") == int(params["milestone"])]
            return self.ok(args, self.page(found, params))
        number = int(parts[1])
        if parts[2:] == ["comments"]:
            if method == "POST":
                self.comments[number].append({"body": fields["body"]})
                return self.ok(args, {})
            return self.ok(args, self.page(self.comments[number], params))
        if method == "PATCH":
            self.issues[number]["milestone"] = self.milestones[int(fields["milestone"]) - 1]
        return self.ok(args, self.issues[number])

    @staticmethod
    def page(items: list, params: dict) -> list:
        size, page = int(params.get("per_page", 30)), int(params.get("page", 1))
        return items[(page - 1) * size:page * size]

    @staticmethod
    def ok(args, payload):
        return subprocess.CompletedProcess(args, 0, json.dumps(payload), "")


class ReleasedCase(GitRepoCase):
    def released(self, *numbers: int) -> None:
        """0.2.0 after 0.1.0, closing `numbers`."""
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2026-03-01T14:00:00+02:00"}):
            self.commit("chore(release): 0.1.0")
            self.commit("docs: y\n\n" + "\n".join(f"closes #{n}" for n in numbers))
            self.commit("chore(release): 0.2.0")


def posts(number: int) -> tuple[str, str]:
    return ("POST", f"repos/{REPO}/issues/{number}/comments")


def patches(number: int) -> tuple[str, str]:
    return ("PATCH", f"repos/{REPO}/issues/{number}")


NEW_MILESTONE = ("POST", f"repos/{REPO}/milestones")


def close_of(number: int) -> tuple[str, str]:
    return ("PATCH", f"repos/{REPO}/milestones/{number}")


class TestWrites(ReleasedCase):
    def test_writes_in_order(self):
        self.released(21, 22)
        gh = FakeGitHub([21, 22])
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [
            NEW_MILESTONE, posts(21), patches(21), posts(22), patches(22),
            close_of(1), NEW_MILESTONE])
        tag, following = gh.milestones
        self.assertEqual((tag["title"], tag["state"]), ("v0.2.0", "closed"))
        self.assertEqual(tag["due_on"], "2026-03-01T12:00:00Z")
        self.assertEqual((following["title"], following["state"]), ("v0.3.0", "open"))
        self.assertEqual(following["description"], "widget release after 0.2.0.")
        for n in (21, 22):
            self.assertEqual(gh.issues[n]["milestone"]["title"], "v0.2.0")
            self.assertIn("<!-- specfuse-release: v0.2.0 -->", gh.comments[n][0]["body"])
        self.assertIn("v0.2.0: 2 candidate(s), 2 shipped, 2 tagged now", out)

    def test_issue_on_another_release_moves(self):
        self.released(21)
        gh = FakeGitHub(milestones=[("v0.1.0", "closed")])
        gh.put_issue(21, "v0.1.0")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.issues[21]["milestone"]["title"], "v0.2.0")
        self.assertIn("Moved from milestone v0.1.0", gh.comments[21][0]["body"])
        self.assertIn("move from v0.1.0 to v0.2.0: #21", out)

    def test_planned_issue_gets_its_comment_only(self):
        self.released(21)
        gh = FakeGitHub(milestones=[("v0.2.0", "open")])
        gh.put_issue(21, "v0.2.0")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [posts(21), close_of(1), NEW_MILESTONE])
        self.assertNotIn("Moved from", gh.comments[21][0]["body"])

    def test_second_run_writes_nothing(self):
        self.released(21, 22)
        gh = FakeGitHub([21, 22])
        # The marker must be found past the first page of comments.
        gh.comments[22] = [{"body": "noise"}] * 100
        self.assertEqual(self.run_main(["0.2.0"], gh)[0], 0)
        gh.calls.clear()
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual(gh.writes(), [])
        self.assertIn("ok #21: already on v0.2.0", out)
        self.assertIn("v0.2.0: 2 candidate(s), 2 shipped, 0 tagged now", out)

    def test_interrupted_run_does_not_repeat_the_comment(self):
        self.released(21)
        gh = FakeGitHub([21])
        gh.fail.add(patches(21))
        self.assertEqual(self.run_main(["0.2.0"], gh)[0], 1)
        gh.fail.clear()
        self.assertEqual(self.run_main(["0.2.0"], gh)[0], 0)
        self.assertEqual(len(gh.comments[21]), 1)
        self.assertEqual(gh.issues[21]["milestone"]["title"], "v0.2.0")

    def test_open_issue_is_slipped_and_milestone_closed(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.2.0", "open")])
        gh.put_issue(30, "v0.2.0", state="open")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertIn("slipped #30: still open on v0.2.0", out)
        self.assertEqual(gh.milestones[0]["state"], "closed")
        self.assertEqual(gh.comments[30], [])

    def test_no_next_milestone_while_a_release_milestone_is_open(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("backlog", "open"), ("v1.0.0", "open")])
        self.assertEqual(self.run_main(["0.2.0"], gh)[0], 0)
        self.assertEqual([m["title"] for m in gh.milestones], ["backlog", "v1.0.0", "v0.2.0"])

    def test_other_open_milestones_do_not_count(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("backlog", "open")])
        self.assertEqual(self.run_main(["0.2.0"], gh)[0], 0)
        self.assertEqual(gh.milestones[-1]["title"], "v0.3.0")

    def test_existing_closed_next_milestone_is_not_recreated(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.3.0", "closed")])
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual([m["title"] for m in gh.milestones], ["v0.3.0", "v0.2.0"])

    def test_failed_comment_is_named_and_others_are_tagged(self):
        self.released(21, 22, 23)
        gh = FakeGitHub([21, 22, 23])
        gh.fail.add(posts(22))
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 1)
        self.assertIn("FAILED #22:", out)
        self.assertEqual(gh.writes().count(posts(22)), 1)
        self.assertNotIn(patches(22), gh.writes())
        for n in (21, 23):
            self.assertEqual(gh.issues[n]["milestone"]["title"], "v0.2.0")

    def test_every_failed_call_is_named(self):
        self.released(21, 22, 23)
        gh = FakeGitHub([21, 22, 23])
        gh.fail.update({posts(21), posts(22)})
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 1)
        failed = [line for line in out.splitlines() if line.startswith("FAILED ")]
        self.assertEqual(len(failed), 2, out)
        self.assertTrue(failed[0].startswith("FAILED #21:"), out)
        self.assertTrue(failed[1].startswith("FAILED #22:"), out)

    def test_open_pull_request_is_not_slipped(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.2.0", "open")])
        gh.put_issue(30, "v0.2.0", state="open")
        gh.put_issue(31, "v0.2.0", state="open", pull_request={})
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertIn("slipped #30: still open on v0.2.0", out)
        self.assertNotIn("slipped #31", out)

    def test_failed_milestone_creation_comments_nothing(self):
        self.released(21)
        gh = FakeGitHub([21])
        gh.fail.add(NEW_MILESTONE)
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 1)
        self.assertIn("FAILED create milestone v0.2.0:", out)
        self.assertEqual(gh.writes(), [NEW_MILESTONE])

    def test_dry_run_reports_what_is_already_there(self):
        self.released(21, 22, 23)
        gh = FakeGitHub(milestones=[("v0.1.0", "closed"), ("v0.2.0", "closed")])
        gh.put_issue(21, "v0.2.0")
        gh.put_issue(22, "v0.2.0")
        gh.put_issue(23, "v0.1.0")
        gh.comments[21] = [{"body": "<!-- specfuse-release: v0.2.0 -->"}]
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], gh)
        self.assertEqual(code, 0, out)
        self.assertIn("ok #21: already on v0.2.0", out)
        self.assertIn("would comment on #22 ", out)
        self.assertIn("would move from v0.1.0 to v0.2.0: #23 ", out)
        self.assertEqual(gh.writes(), [])

    def test_dry_run_previews_milestone_changes(self):
        self.released(21)
        gh = FakeGitHub([21])
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], gh)
        self.assertEqual(code, 0, out)
        lines = out.splitlines()
        for change in ("create milestone v0.2.0", "close milestone v0.2.0",
                       "create milestone v0.3.0"):
            self.assertIn(f"would {change}", lines)
        self.assertEqual(gh.writes(), [])

    def test_dry_run_already_tagged_line_has_reasons(self):
        self.released(21)
        gh = FakeGitHub(milestones=[("v0.2.0", "closed")])
        gh.put_issue(21, "v0.2.0")
        gh.comments[21] = [{"body": "<!-- specfuse-release: v0.2.0 -->"}]
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], gh)
        self.assertEqual(code, 0, out)
        self.assertRegex(out, r"(?m)^ok #21: already on v0\.2\.0 \([0-9a-f]{9} closes it\)$")

    def test_nothing_shipped_creates_no_release_milestone(self):
        self.released(21)
        gh = FakeGitHub()
        gh.put_issue(21, state="open")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertNotIn("v0.2.0", [m["title"] for m in gh.milestones])
        self.assertEqual(gh.writes(), [NEW_MILESTONE])
        self.assertEqual([m["title"] for m in gh.milestones], ["v0.3.0"])
        self.assertNotIn("closed milestone", out)
        self.assertIn("v0.2.0: 1 candidate(s), 0 shipped, 0 tagged now", out)


    def test_nothing_shipped_still_slips_and_closes_the_release_milestone(self):
        self.released()
        gh = FakeGitHub(milestones=[("v0.2.0", "open")])
        gh.put_issue(30, milestone="v0.2.0", state="open")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertIn("slipped #30: still open on v0.2.0; move it by hand", out.splitlines())
        self.assertEqual(gh.milestones[0]["state"], "closed")
        self.assertIn(close_of(1), gh.writes())

    def preview(self, gh: FakeGitHub) -> list[str]:
        code, out, _ = self.run_main(["0.2.0", "--dry-run"], gh)
        self.assertEqual(code, 0, out)
        return out.splitlines()

    def test_preview_does_not_close_a_closed_milestone(self):
        self.released(21)
        lines = self.preview(FakeGitHub([21], milestones=[("v0.2.0", "closed")]))
        self.assertNotIn("would close milestone v0.2.0", lines)

    def test_preview_does_not_create_an_existing_milestone(self):
        self.released(21)
        lines = self.preview(FakeGitHub([21], milestones=[("v0.2.0", "open")]))
        self.assertNotIn("would create milestone v0.2.0", lines)
        self.assertIn("would close milestone v0.2.0", lines)

    def test_preview_creates_no_milestone_when_nothing_shipped(self):
        self.released(21)
        gh = FakeGitHub()
        gh.put_issue(21, state="open")
        lines = self.preview(gh)
        self.assertNotIn("would create milestone v0.2.0", lines)
        self.assertIn("would create milestone v0.3.0", lines)

    def test_next_minor_keeps_the_major(self):
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2026-03-01T12:00:00Z"}):
            self.commit("chore(release): 1.2.0")
            self.commit("chore(release): 1.3.0")
        gh = FakeGitHub()
        code, out, _ = self.run_main(["1.3.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual([m["title"] for m in gh.milestones], ["v1.4.0"])


class TestFailures(ReleasedCase):
    def run_failing(self, gh: FakeGitHub, *argv: str) -> list[str]:
        code, out, err = self.run_main(["0.2.0", *argv], gh)
        self.assertEqual(code, 1, out + err)
        return [line for line in out.splitlines() if line.startswith("FAILED ")]

    def assert_named(self, failed: list[str], *names: str):
        self.assertEqual(len(failed), len(names), failed)
        for line, name in zip(failed, names, strict=True):
            self.assertIn(name, line)

    def test_failed_read_does_not_stop_later_candidates(self):
        self.released(21, 22)
        gh = FakeGitHub([21, 22])
        gh.fail.add(("GET", f"repos/{REPO}/issues/21"))
        self.assert_named(self.run_failing(gh), "#21:")
        self.assertEqual(gh.issues[22]["milestone"]["title"], "v0.2.0")

    def test_failed_milestone_list_is_named_after_earlier_failures(self):
        self.released(21, 22)
        gh = FakeGitHub([21, 22])
        gh.fail.update({("GET", f"repos/{REPO}/issues/21"),
                        ("GET", f"repos/{REPO}/milestones")})
        for argv in ((), ("--dry-run",)):
            self.assert_named(self.run_failing(gh, *argv), "#21:", "list milestones:")

    def test_failed_milestone_creation_is_named_after_earlier_failures(self):
        self.released(21, 22)
        gh = FakeGitHub([21, 22])
        gh.fail.update({("GET", f"repos/{REPO}/issues/21"), NEW_MILESTONE})
        self.assert_named(self.run_failing(gh), "#21:", "create milestone v0.2.0:")

    def test_failed_open_issue_list_is_named(self):
        self.released(21)
        gh = FakeGitHub([21])
        gh.fail.add(("GET", f"repos/{REPO}/issues"))
        self.assert_named(self.run_failing(gh), "open issues on v0.2.0:")

    def test_failed_close_is_named(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.2.0", "open")])
        gh.fail.add(close_of(1))
        self.assert_named(self.run_failing(gh), "close milestone v0.2.0:")

    def test_failed_next_milestone_is_named(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.2.0", "open")])
        gh.fail.add(NEW_MILESTONE)
        self.assert_named(self.run_failing(gh), "create milestone v0.3.0:")

    def test_no_next_milestone_while_the_release_milestone_stays_open(self):
        self.released(21)
        gh = FakeGitHub([21])
        gh.fail.add(close_of(1))
        self.assert_named(self.run_failing(gh), "close milestone v0.2.0:")
        self.assertEqual([m["title"] for m in gh.milestones], ["v0.2.0"])

    def test_failed_comment_read_in_a_dry_run_is_named(self):
        self.released(21)
        gh = FakeGitHub(milestones=[("v0.2.0", "closed")])
        gh.put_issue(21, "v0.2.0")
        gh.fail.add(("GET", f"repos/{REPO}/issues/21/comments"))
        self.assert_named(self.run_failing(gh, "--dry-run"), "#21:")

    def test_non_zero_gh_with_a_json_body_is_a_failure(self):
        self.released(21)
        gh = FakeGitHub([21])

        def runner(args, check=True):
            if args[2:4] == ["-X", "PATCH"] and args[4] == patches(21)[1]:
                return subprocess.CompletedProcess(args, 1, '{"message": "no"}', "gh: no")
            return gh(args, check=check)

        self.assert_named(self.run_failing(runner), "#21:")

    def test_gh_that_cannot_start_is_named(self):
        self.released(21)

        def runner(args, check=True):
            raise FileNotFoundError("gh")

        failed = self.run_failing(runner)
        self.assertTrue(any("#21:" in line for line in failed), failed)


class TestMilestoneEdges(ReleasedCase):
    def test_every_open_issue_is_slipped(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.2.0", "open")])
        gh.put_issue(30, "v0.2.0", state="open")
        gh.put_issue(31, "v0.2.0", state="open")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        for n in (30, 31):
            self.assertIn(f"slipped #{n}: still open on v0.2.0", out)

    def test_another_releases_marker_does_not_count_as_commented(self):
        self.released(21)
        gh = FakeGitHub(milestones=[("v0.1.0", "closed")])
        gh.put_issue(21, "v0.1.0")
        gh.comments[21] = [{"body": "<!-- specfuse-release: v0.1.0 -->"}]
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertIn(posts(21), gh.writes())
        self.assertIn("<!-- specfuse-release: v0.2.0 -->", gh.comments[21][-1]["body"])

    def test_closing_an_existing_milestone_keeps_its_description(self):
        # #3756: the run closes a milestone it did not create without rewriting it.
        self.released(21)
        gh = FakeGitHub([21])
        gh.add_milestone("v0.2.0", "open", description="hand written")
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        milestone = next(m for m in gh.milestones if m["title"] == "v0.2.0")
        self.assertEqual(milestone["state"], "closed")
        self.assertEqual(milestone["description"], "hand written")

    def test_next_minor_after_a_patch_release_ends_in_zero(self):
        with mock.patch.dict(os.environ, {"GIT_COMMITTER_DATE": "2026-03-01T12:00:00Z"}):
            self.commit("chore(release): 0.2.2")
            self.commit("chore(release): 0.2.3")
        gh = FakeGitHub()
        code, out, _ = self.run_main(["0.2.3"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual([m["title"] for m in gh.milestones], ["v0.3.0"])

    def test_suffixed_title_is_not_an_open_release_milestone(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v1.0.0-rc", "open")])
        self.assertEqual(self.run_main(["0.2.0"], gh)[0], 0)
        self.assertEqual(gh.milestones[-1]["title"], "v0.3.0")


    def test_release_milestone_past_the_first_page_is_reused(self):
        self.released(21)
        gh = FakeGitHub(
            [21], milestones=[(f"backlog-{i}", "closed") for i in range(100)]
            + [("v0.2.0", "open")])
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        self.assertEqual([m["title"] for m in gh.milestones].count("v0.2.0"), 1)
        self.assertEqual(gh.issues[21]["milestone"]["number"], 101)

    def test_slipped_issues_on_every_page_are_named_once(self):
        self.released(21)
        gh = FakeGitHub([21], milestones=[("v0.2.0", "open")])
        for n in range(1000, 1201):
            gh.put_issue(n, "v0.2.0", state="open")

        def runner(args, check=True):
            # A page counter that never advances would loop for ever.
            if len(gh.calls) > 50:
                raise AssertionError("paging does not end")
            return gh(args, check=check)

        code, out, _ = self.run_main(["0.2.0"], runner)
        self.assertEqual(code, 0, out)
        slipped = [line.split(":")[0] for line in out.splitlines()
                   if line.startswith("slipped ")]
        self.assertEqual(slipped, [f"slipped #{n}" for n in range(1000, 1201)])

    def test_unreadable_response_is_a_failure(self):
        self.released(21)
        for broken, name in ((f"repos/{REPO}/issues/21", "#21:"),
                             (MILESTONES, "list milestones:")):
            gh = FakeGitHub([21])

            def runner(args, check=True, gh=gh, broken=broken):
                if args[2] == broken:
                    return subprocess.CompletedProcess(args, 0, "<html>", "")
                return gh(args, check=check)

            code, out, _ = self.run_main(["0.2.0"], runner)
            self.assertEqual(code, 1, out)
            self.assertIn(f"FAILED {name}", out)
            self.assertIn("unreadable response", out)


def load_bump_version():
    path = Path(__file__).resolve().parent.parent / "scripts" / "bump_version.py"
    spec = importlib.util.spec_from_file_location("bump_version_under_test", path)
    module = importlib.util.module_from_spec(spec)
    with mock.patch.dict(sys.modules, {spec.name: module}):
        spec.loader.exec_module(module)
    return module


class TestWording(ReleasedCase):
    CONFIG = (
        "tag_prefix: rel-\n"
        "release_name: gadget\n"
        "release_url: https://example.com/{version}/notes/{tag}\n"
        "version_sources:\n"
        "  - path: VERSION\n"
        "    kind: plain_version_file\n"
    )

    def configure(self, text: str) -> None:
        os.makedirs(".specfuse", exist_ok=True)
        Path(".specfuse/release.yml").write_text(text, encoding="utf-8")

    def tagged(self) -> FakeGitHub:
        self.released(21)
        gh = FakeGitHub([21])
        code, out, _ = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 0, out)
        return gh

    def test_configured_name_and_url(self):
        self.configure(self.CONFIG)
        gh = self.tagged()
        self.assertEqual(
            gh.comments[21][0]["body"],
            "Shipped in gadget [v0.2.0](https://example.com/0.2.0/notes/v0.2.0).\n\n"
            "<!-- specfuse-release: v0.2.0 -->")
        self.assertEqual(gh.milestones[0]["description"], "Issues shipped in gadget 0.2.0.")
        self.assertEqual(gh.milestones[1]["description"], "gadget release after 0.2.0.")

    def test_defaults(self):
        gh = self.tagged()
        self.assertIn(
            f"Shipped in widget [v0.2.0](https://github.com/{REPO}/releases/tag/v0.2.0).",
            gh.comments[21][0]["body"])

    def test_release_url_alone_is_used(self):
        self.configure("release_url: https://example.com/{version}/notes/{version}\n")
        gh = self.tagged()
        self.assertIn(
            "Shipped in widget [v0.2.0](https://example.com/0.2.0/notes/0.2.0).",
            gh.comments[21][0]["body"])
        self.assertEqual(gh.milestones[0]["description"], "Issues shipped in widget 0.2.0.")

    def test_release_name_alone_keeps_the_default_url(self):
        self.configure("release_name: gadget\n")
        gh = self.tagged()
        self.assertIn(
            f"Shipped in gadget [v0.2.0](https://github.com/{REPO}/releases/tag/v0.2.0).",
            gh.comments[21][0]["body"])
        self.assertEqual(gh.milestones[0]["description"], "Issues shipped in gadget 0.2.0.")

    def test_unreadable_config_exits_2_without_calls(self):
        self.released(21)
        self.configure("\tbroken: [\n")
        gh = FakeGitHub([21])
        code, _, err = self.run_main(["0.2.0"], gh)
        self.assertEqual(code, 2)
        self.assertIn("release.yml", err)
        self.assertEqual(gh.calls, [])

    def test_bump_version_reads_the_file_unchanged(self):
        self.configure(self.CONFIG)
        config = load_bump_version().load_release_config(Path.cwd())
        self.assertEqual(config.tag_prefix, "rel-")
        self.assertEqual(config.version_sources,
                         [{"path": "VERSION", "kind": "plain_version_file"}])


class TestReleaseWorkflow(unittest.TestCase):
    ROOT = Path(__file__).resolve().parent.parent

    def job(self) -> str:
        """The `tag-milestone` job's text, comments dropped.

        Read as text: `_miniyaml` has no block scalars, which the workflow uses.
        """
        text = (self.ROOT / ".github/workflows/release.yml").read_text(encoding="utf-8")
        lines = text.splitlines()
        self.assertIn("  tag-milestone:", lines)
        body = []
        for line in lines[lines.index("  tag-milestone:") + 1:]:
            if line.strip() and not line.startswith("    ") \
                    and not line.lstrip().startswith("#"):
                break
            if not line.lstrip().startswith("#"):
                body.append(line)
        return "\n".join(body)

    def test_runs_after_publish_on_tags_only(self):
        job = self.job()
        self.assertRegex(job, r"(?m)^    needs: publish$")
        self.assertRegex(job, r"(?m)^    if: startsWith\(github\.ref, 'refs/tags/v'\)$")

    def test_permissions(self):
        self.assertRegex(
            self.job(),
            r"(?m)^    permissions:\n      contents: read\n      issues: write\n"
            r"      pull-requests: read$")

    def test_checks_out_full_history(self):
        self.assertRegex(
            self.job(),
            r"uses: actions/checkout@v\d+\n        with:\n          fetch-depth: 0\b")

    def test_runs_release_milestone_with_the_tag_version(self):
        job = self.job()
        self.assertIn("GH_TOKEN: ${{ github.token }}", job)
        self.assertRegex(
            job,
            r'(?m)^        run: python3 -m specfuse\.loop\.release_milestone '
            r'"\$\{GITHUB_REF_NAME#v\}"$')

    def test_this_repository_wording(self):
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.ROOT)
        name, url = release_milestone.wording("acme/widget")
        self.assertEqual(name, "specfuse-loop")
        self.assertEqual(url.replace("{version}", "0.36.0"),
                         "https://pypi.org/project/specfuse-loop/0.36.0/")

    def test_bump_version_help_exits_0(self):
        result = subprocess.run(
            [sys.executable, str(self.ROOT / "scripts/bump_version.py"), "--help"],
            capture_output=True, text=True, check=False)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
