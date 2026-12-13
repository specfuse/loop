#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Feature tracking issue helper, against a temp roadmap and a stub `gh` runner."""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import feature_tracking

FID = "FEAT-LOOP-2026-0900"

ROADMAP = f"""# Roadmap

<a id="feat-loop-2026-0900"></a>
## {FID} — Widget polish: every widget shines

**Why.** Widgets are dull.

**Goal.** Every widget shines.

**Benefits.** Shine.

**Status: active.**

<a id="feat-loop-2026-0901"></a>
## FEAT-LOOP-2026-0901 — Other

**Status: planned.**

## Notes
"""

PLAN = f"""---
feature_id: {FID}
status: active
---

# Plan
"""


class StubGh:
    def __init__(self, milestones=(), fail=None, garbled=None):
        self.milestones = list(milestones)
        self.fail = fail
        self.garbled = garbled  # verb prefix answered with unreadable output
        self.calls = []

    def __call__(self, args, check=True):
        self.calls.append(list(args))
        verb = " ".join(args[1:3])
        if self.fail and verb.startswith(self.fail):
            return subprocess.CompletedProcess(args, 1, "", "boom")
        out = ""
        if self.garbled and verb.startswith(self.garbled):
            out = "<html>"
        elif verb == "issue create":
            out = "https://github.com/acme/widget/issues/42\n"
        elif args[1] == "api":
            out = json.dumps([{"title": t} for t in self.milestones])
        return subprocess.CompletedProcess(args, 0, out, "")

    def of(self, *prefix):
        return [c for c in self.calls if c[1:1 + len(prefix)] == list(prefix)]


class FeatureTrackingTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(root)
        self.roadmap = root / ".specfuse" / "roadmap.md"
        self.plan = root / ".specfuse" / "features" / f"{FID}-widget" / "PLAN.md"
        self.plan.parent.mkdir(parents=True)
        self.roadmap.write_text(ROADMAP, encoding="utf-8")
        self.plan.write_text(PLAN, encoding="utf-8")

    def run_main(self, runner, fid=FID):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = feature_tracking.main([fid], runner=runner)
        return code, out.getvalue(), err.getvalue()

    def test_creates_issue_when_section_names_none(self):
        gh = StubGh(["v0.36.0"])
        code, _, _ = self.run_main(gh)
        self.assertEqual(code, 0)
        (create,) = gh.of("issue", "create")
        self.assertIn(f"{FID}: Widget polish (tracking)", create)
        body = create[create.index("--body") + 1]
        self.assertIn("Every widget shines.", body)
        self.assertIn("**Status: active.**", body)
        self.assertIn("**Status: active.**\n\n**Tracking issue.** #42\n",
                      self.roadmap.read_text(encoding="utf-8"))
        self.assertIn("github_issue: 42\n---", self.plan.read_text(encoding="utf-8"))

    def test_wrapped_status_paragraph_stays_whole(self):
        paragraph = ("**Status: active.** Picked after the release\n"
                     "work landed, and it waits on nothing\n"
                     "else in this repository.")
        self.roadmap.write_text(
            ROADMAP.replace("**Status: active.**", paragraph), encoding="utf-8")
        code, _, _ = self.run_main(StubGh(["v0.36.0"]))
        self.assertEqual(code, 0)
        self.assertIn(f"{paragraph}\n\n**Tracking issue.** #42\n\n<a id=",
                      self.roadmap.read_text(encoding="utf-8"))

    def test_reuses_issue_named_by_section(self):
        self.roadmap.write_text(
            ROADMAP.replace("**Status: active.**",
                            "**Status: active.**\n\n**Tracking issue.** #7"),
            encoding="utf-8")
        gh = StubGh(["v0.36.0"])
        code, _, _ = self.run_main(gh)
        self.assertEqual(code, 0)
        self.assertEqual(gh.of("issue", "create"), [])
        self.assertEqual(gh.of("issue", "edit")[0][3], "7")
        self.assertIn("github_issue: 7", self.plan.read_text(encoding="utf-8"))

    def test_lowest_open_version_milestone(self):
        gh = StubGh(["backlog", "v0.100.0", "v0.37.0", "v0.36.0"])
        self.run_main(gh)
        self.assertEqual(gh.of("issue", "edit"),
                         [["gh", "issue", "edit", "42", "--milestone", "v0.36.0"]])

    def test_asks_for_open_milestones_only(self):
        gh = StubGh(["v0.36.0"])
        self.run_main(gh)
        self.assertEqual(
            gh.of("api"),
            [["gh", "api", "repos/{owner}/{repo}/milestones?state=open&per_page=100"]])

    def test_suffixed_or_prefixed_titles_are_not_versions(self):
        gh = StubGh(["v0.1.0-rc", "old v0.2.0", "v0.36.0"])
        self.run_main(gh)
        self.assertEqual(gh.of("issue", "edit")[0][-1], "v0.36.0")

    def test_a_later_sections_tracking_line_is_not_reused(self):
        other = "**Status: planned.**\n\n**Tracking issue.** #7"
        anchored = ROADMAP.replace("**Status: planned.**", other)
        bare = anchored.replace('<a id="feat-loop-2026-0901"></a>\n', "")
        last = ROADMAP.replace("## Notes\n", "## Notes\n\n**Tracking issue.** #7\n")
        last = last[:last.index('<a id="feat-loop-2026-0901">')] + last[last.index("## Notes"):]
        for text in (anchored, bare, last):
            self.roadmap.write_text(text, encoding="utf-8")
            self.plan.write_text(PLAN, encoding="utf-8")
            gh = StubGh(["v0.36.0"])
            self.assertEqual(self.run_main(gh)[0], 0)
            self.assertEqual(len(gh.of("issue", "create")), 1, text)
            self.assertIn("github_issue: 42", self.plan.read_text(encoding="utf-8"))

    def test_no_open_milestone(self):
        gh = StubGh(["backlog"])
        code, out, _ = self.run_main(gh)
        self.assertEqual(code, 0)
        self.assertEqual(gh.of("issue", "edit"), [])
        self.assertEqual(len(out.splitlines()), 1)
        self.assertIn("no open vX.Y.Z milestone", out)

    def test_lower_major_milestone_is_chosen(self):
        gh = StubGh(["v1.0.0", "v0.36.0"])
        self.assertEqual(self.run_main(gh)[0], 0)
        self.assertEqual(gh.of("issue", "edit"),
                         [["gh", "issue", "edit", "42", "--milestone", "v0.36.0"]])

    def test_no_open_milestone_still_records_the_issue(self):
        code, _, err = self.run_main(StubGh())
        self.assertEqual(code, 0, err)
        self.assertIn("**Status: active.**\n\n**Tracking issue.** #42\n",
                      self.roadmap.read_text(encoding="utf-8"))
        self.assertIn("github_issue: 42\n---", self.plan.read_text(encoding="utf-8"))

    def test_existing_github_issue_is_left_as_is(self):
        recorded = PLAN.replace("status: active", "status: active\ngithub_issue: 3")
        self.plan.write_text(recorded, encoding="utf-8")
        code, _, err = self.run_main(StubGh(["v0.36.0"]))
        self.assertEqual(code, 0, err)
        self.assertEqual(self.plan.read_text(encoding="utf-8"), recorded)

    def test_two_runs_write_once(self):
        gh = StubGh(["v0.36.0"])
        self.run_main(gh)
        self.run_main(gh)
        self.assertEqual(len(gh.of("issue", "create")), 1)
        self.assertEqual(
            self.roadmap.read_text(encoding="utf-8").count("**Tracking issue.**"), 1)
        self.assertEqual(self.plan.read_text(encoding="utf-8").count("github_issue:"), 1)

    def test_failing_create_writes_nothing(self):
        before = (self.roadmap.read_bytes(), self.plan.read_bytes())
        code, out, err = self.run_main(StubGh(fail="issue create"))
        self.assertEqual(code, 2)
        self.assertIn("gh issue create --title", out + err)
        self.assertEqual((self.roadmap.read_bytes(), self.plan.read_bytes()), before)

    def test_failing_milestone_edit_names_created_issue_and_writes_nothing(self):
        before = (self.roadmap.read_bytes(), self.plan.read_bytes())
        code, _, err = self.run_main(StubGh(["v0.36.0"], fail="issue edit"))
        self.assertEqual(code, 2)
        self.assertIn("gh issue edit 42 --milestone v0.36.0", err)
        self.assertIn("**Tracking issue.** #42", err)
        self.assertEqual((self.roadmap.read_bytes(), self.plan.read_bytes()), before)

    def test_failure_on_a_named_issue_claims_no_creation(self):
        self.roadmap.write_text(
            ROADMAP.replace("**Status: active.**",
                            "**Status: active.**\n\n**Tracking issue.** #7"),
            encoding="utf-8")
        before = (self.roadmap.read_bytes(), self.plan.read_bytes())
        for fail in ("api", "issue edit"):
            gh = StubGh(["v0.36.0"], fail=fail if fail != "api" else "api ")
            code, _, err = self.run_main(gh)
            self.assertEqual(code, 2, fail)
            self.assertIn("run: gh " + fail.strip(), err)
            self.assertNotIn("was created", err)
            self.assertEqual((self.roadmap.read_bytes(), self.plan.read_bytes()), before)

    def test_gh_that_cannot_start_prints_the_command_and_writes_nothing(self):
        def runner(args, check=True):
            raise FileNotFoundError("gh")

        before = (self.roadmap.read_bytes(), self.plan.read_bytes())
        code, _, err = self.run_main(runner)
        self.assertEqual(code, 2)
        self.assertIn("run: gh issue create --title", err)
        self.assertEqual((self.roadmap.read_bytes(), self.plan.read_bytes()), before)

    def test_no_feature_folder_records_the_line_and_writes_no_plan(self):
        self.plan.unlink()
        self.plan.parent.rmdir()
        write_text = Path.write_text
        with mock.patch.object(Path, "write_text", autospec=True,
                               side_effect=write_text) as writes:
            code, _, err = self.run_main(StubGh(["v0.36.0"]))
        self.assertEqual(code, 0, err)
        self.assertIn("**Status: active.**\n\n**Tracking issue.** #42\n",
                      self.roadmap.read_text(encoding="utf-8"))
        self.assertEqual([c.args[0].name for c in writes.call_args_list], ["roadmap.md"])
        self.assertEqual(list(Path().rglob("PLAN.md")), [])

    def test_missing_section_names_id(self):
        gh = StubGh()
        code, _, err = self.run_main(gh, "FEAT-LOOP-2026-0999")
        self.assertEqual(code, 2)
        self.assertIn("FEAT-LOOP-2026-0999", err)
        self.assertEqual(gh.calls, [])


    def test_only_the_features_own_section_and_plan_are_used(self):
        early = ('<a id="feat-loop-2026-0800"></a>\n'
                 "## FEAT-LOOP-2026-0800 — Early\n\n"
                 "**Status: done.**\n\n**Tracking issue.** #7\n\n")
        anchor = '<a id="feat-loop-2026-0900"></a>'
        self.roadmap.write_text(ROADMAP.replace(anchor, early + anchor), encoding="utf-8")
        early_plan = self.plan.parent.parent / "FEAT-LOOP-2026-0800-early" / "PLAN.md"
        early_plan.parent.mkdir()
        early_text = PLAN.replace(FID, "FEAT-LOOP-2026-0800")
        early_plan.write_text(early_text, encoding="utf-8")
        gh = StubGh(["v0.36.0"])
        code, _, err = self.run_main(gh)
        self.assertEqual(code, 0, err)
        self.assertEqual(len(gh.of("issue", "create")), 1)
        self.assertEqual(gh.of("issue", "edit")[0][3], "42")
        roadmap = self.roadmap.read_text(encoding="utf-8")
        self.assertIn(early, roadmap)
        self.assertIn("**Status: active.**\n\n**Tracking issue.** #42\n", roadmap)
        self.assertEqual(early_plan.read_text(encoding="utf-8"), early_text)
        self.assertIn("github_issue: 42\n---", self.plan.read_text(encoding="utf-8"))

    def test_running_the_module_exits_with_mains_status(self):
        # A feature with no detail section: exits before any `gh` call.
        root = Path(__file__).resolve().parents[1]
        result = subprocess.run(
            [sys.executable, "-m", "specfuse.loop.feature_tracking", "FEAT-LOOP-2026-0999"],
            capture_output=True, text=True, check=False,
            env={**os.environ, "PYTHONPATH": str(root)})
        self.assertEqual(result.returncode, 2, result.stderr)
        self.assertIn("FEAT-LOOP-2026-0999", result.stderr)

    def test_tracking_line_mid_sentence_is_not_reused(self):
        self.roadmap.write_text(
            ROADMAP.replace("Widgets are dull.", "See the **Tracking issue.** #7 note."),
            encoding="utf-8")
        gh = StubGh(["v0.36.0"])
        self.assertEqual(self.run_main(gh)[0], 0)
        self.assertEqual(len(gh.of("issue", "create")), 1)

    def test_indented_github_issue_does_not_count_as_recorded(self):
        self.plan.write_text(
            PLAN.replace("status: active", "status: active\nmeta:\n  github_issue: 3"),
            encoding="utf-8")
        self.assertEqual(self.run_main(StubGh(["v0.36.0"]))[0], 0)
        self.assertIn("\ngithub_issue: 42\n---", self.plan.read_text(encoding="utf-8"))

    def assert_unreadable_writes_nothing(self, verb, message):
        before = (self.roadmap.read_bytes(), self.plan.read_bytes())
        gh = StubGh(["v0.36.0"], garbled=verb)
        code, _, err = self.run_main(gh)
        self.assertEqual(code, 2)
        self.assertIn(message, err)
        self.assertEqual((self.roadmap.read_bytes(), self.plan.read_bytes()), before)
        return gh

    def test_unreadable_milestone_list_exits_2(self):
        gh = self.assert_unreadable_writes_nothing("api ", "unreadable milestone list")
        self.assertEqual(gh.of("issue", "edit"), [])

    def test_unreadable_create_output_exits_2(self):
        gh = self.assert_unreadable_writes_nothing(
            "issue create", "cannot read an issue number")
        self.assertEqual(gh.of("issue", "edit"), [])


class SkillStepsTest(unittest.TestCase):
    """The skills that call the helper and carry its issue into PLAN.md."""

    def read_both(self, skill):
        repo = Path(__file__).resolve().parents[1]
        plugin, scaffold = (
            (repo / root / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
            for root in ("plugins/specfuse", ".specfuse"))
        self.assertEqual(plugin, scaffold, f"{skill}: the two copies differ")
        return plugin, scaffold

    def test_pick_feature_runs_the_helper(self):
        for text in self.read_both("pick-feature"):
            self.assertIn("specfuse.loop.feature_tracking", text)

    def test_draft_feature_writes_github_issue_from_tracking_line(self):
        for text in self.read_both("draft-feature"):
            self.assertRegex(
                text, r"\(`\*\*Tracking issue\.\*\* #N`\), write `github_issue: <N>`")


if __name__ == "__main__":
    unittest.main()
