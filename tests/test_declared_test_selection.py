#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Project-declared test selection — FEAT-LOOP-2026-0254, gate 1's
`feature_oracle`.

One class per Definition-of-done clause 1-7. Each builds a temporary
repository and a `verification.yml` whose `tests` gate declares a
`narrow_command` running a stub runner that records its arguments, then calls
`verify()` -- the path an attempt takes -- not the resolver.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import lint_plan
from tests._loop_loader import load_loop

loop = load_loop()

_STUB_RUNNER = """\
import json, sys
with open("runner-args.json", "w") as fh:
    json.dump(sys.argv[1:], fh)
"""

_RUNNER = f"{shlex.quote(sys.executable)} runner.py"
_FULL_COMMAND = f"{_RUNNER} FULL"

_MAVEN = {
    "test_roots": ["src/test/java/"],
    "format": "class_name",
    "separator": ",",
}
_GRADLE = {
    "test_roots": ["src/test/java/"],
    "format": "class_name",
    "item_template": "--tests {module}",
    "separator": " ",
}


def _gate(narrow_args="{selected_test_modules}", selection=None):
    gate = {
        "name": "tests",
        "command": _FULL_COMMAND,
        "narrow_command": f"{_RUNNER} {narrow_args}",
    }
    if selection is not None:
        gate["narrow_selection"] = selection
    return gate


def _unit(root, produces=(), runs_tests=()):
    """A unit loaded through `load_wu`, so frontmatter parsing is covered."""
    lines = ["---", "id: FEAT-X-2026-0001/T01", "type: implementation",
             "status: pending", "attempts: 0", "model: sonnet"]
    for key, values in (("produces", produces), ("runs_tests", runs_tests)):
        if values:
            lines.append(f"{key}:")
            lines.extend(f"  - {v}" for v in values)
    lines += ["---", "", "# T01", "", "body", ""]
    (root / "WU-01.md").write_text("\n".join(lines), encoding="utf-8")
    return loop.load_wu(root, {"id": "FEAT-X-2026-0001/T01", "file": "WU-01.md"})


def _touch(root, *paths):
    for rel in paths:
        target = root / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text("# test\n", encoding="utf-8")


class _RepoCase(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        (self.root / "runner.py").write_text(_STUB_RUNNER, encoding="utf-8")
        self.feature_dir = self.root / "feature"
        self.feature_dir.mkdir()
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def _verify(self, wu, gate):
        """Run one attempt's verification; return (runner args, report, stderr)."""
        recorded = self.root / "runner-args.json"
        recorded.unlink(missing_ok=True)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            ok, report = loop.verify(wu, self.feature_dir, cfg={"code": [gate]})
        self.assertTrue(ok, report)
        return (json.loads(recorded.read_text(encoding="utf-8")),
                report, err.getvalue())


class TestDefaultsUnchanged(_RepoCase):
    """Clause 1: every expected string below is what the pre-feature driver
    produced."""

    SHAPES = (
        ("default", None,
         ["tests/test_b.py", "tests/test_a.py", "src/app.py"],
         "tests.test_b tests.test_a", ["tests/"]),
        ("maven", _MAVEN,
         ["src/test/java/com/acme/FooTest.java",
          "src/test/java/com/acme/BarTest.java"],
         "FooTest,BarTest", ["src/test/java/"]),
        ("gradle", _GRADLE,
         ["src/test/java/com/acme/FooTest.java",
          "src/test/java/com/acme/BarTest.java"],
         "--tests FooTest --tests BarTest", ["src/test/java/"]),
    )

    def test_resolved_command_is_unchanged(self):
        for label, selection, produces, rendered, _roots in self.SHAPES:
            with self.subTest(label):
                wu = _unit(self.root, produces=produces)
                gate = _gate(selection=selection)
                self.assertEqual(loop.resolve_narrow_command(gate, wu),
                                 f"{_RUNNER} {rendered}")
                self.assertIsNone(loop.narrow_fallback_note(gate, wu))
                args, report, stderr = self._verify(wu, gate)
                self.assertEqual(args, shlex.split(rendered))
                self.assertNotIn("narrow_command", report)
                self.assertNotIn("narrow_command", stderr)

    def test_empty_selection_runs_the_full_command_with_the_same_note(self):
        for label, selection, _produces, _rendered, roots in self.SHAPES:
            with self.subTest(label):
                wu = _unit(self.root, produces=["docs/readme.md"])
                gate = _gate(selection=selection)
                note = (
                    "narrow_command declared on gate 'tests' did not fire this "
                    "attempt: the selection resolved to nothing under "
                    f"narrow_selection.test_roots {roots} "
                    "(produces: offered docs/readme.md); ran the full command "
                    "instead. Set `narrow_selection.test_roots` (and `format`) "
                    "on that gate in .specfuse/verification.yml if this repo's "
                    "tests live elsewhere."
                )
                self.assertEqual(loop.resolve_narrow_command(gate, wu),
                                 _FULL_COMMAND)
                self.assertEqual(loop.narrow_fallback_note(gate, wu), note)
                args, report, stderr = self._verify(wu, gate)
                self.assertEqual(args, ["FULL"])
                self.assertTrue(report.endswith(f"\n\nNOTE: {note}"), report)
                self.assertIn(f"  {note}\n", stderr)


class TestRunsTests(_RepoCase):
    """Clause 2, apart from its deliverable-check sentence."""

    def setUp(self):
        super().setUp()
        _touch(self.root, "tests/test_a.py", "tests/test_shared.py",
               "src/test/java/com/acme/BarTest.java",
               "src/test/java/com/acme/FooTest.java")

    def test_produces_and_runs_tests_are_both_selected_once_and_sorted(self):
        wu = _unit(
            self.root,
            produces=["tests/test_c.py", "tests/test_shared.py"],
            runs_tests=["tests/test_shared.py", "tests/test_a.py"],
        )
        args, _report, _stderr = self._verify(wu, _gate())
        self.assertEqual(
            args, ["tests.test_a", "tests.test_c", "tests.test_shared"])

    def test_path_outside_test_roots_is_not_selected(self):
        wu = _unit(
            self.root,
            produces=["tests/test_a.py"],
            runs_tests=["integration/test_outside.py"],
        )
        args, _report, _stderr = self._verify(wu, _gate())
        self.assertEqual(args, ["tests.test_a"])

    def test_only_runs_tests_narrows(self):
        wu = _unit(self.root, runs_tests=["tests/test_a.py"])
        args, report, _stderr = self._verify(wu, _gate())
        self.assertEqual(args, ["tests.test_a"])
        self.assertNotIn("narrow_command", report)

    def test_rendered_by_the_gates_narrow_selection(self):
        wu = _unit(
            self.root,
            produces=["src/test/java/com/acme/FooTest.java"],
            runs_tests=["src/test/java/com/acme/BarTest.java",
                        "src/test/java/com/acme/FooTest.java"],
        )
        args, _report, _stderr = self._verify(wu, _gate(selection=_MAVEN))
        self.assertEqual(args, ["BarTest,FooTest"])

    def test_a_string_is_read_as_a_one_item_list(self):
        (self.root / "WU-02.md").write_text(
            "---\ntype: implementation\nstatus: pending\nmodel: sonnet\n"
            "runs_tests: tests/test_a.py\n---\n\n# T02\n",
            encoding="utf-8")
        wu = loop.load_wu(self.root, {"id": "X/T02", "file": "WU-02.md"})
        self.assertEqual(wu.runs_tests, ["tests/test_a.py"])


class TestRunsTestsDeliverableChecks(_RepoCase):
    """Clause 2's deliverable-check sentence."""

    def setUp(self):
        super().setUp()
        _touch(self.root, "src/app.py", "tests/test_a.py")
        self._git("add", "-A")
        self._git("commit", "-q", "--no-verify", "-m", "base")
        self.head = self._git("rev-parse", "HEAD")
        (self.root / "src/app.py").write_text("changed\n", encoding="utf-8")

    def _git(self, *args):
        return subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-c", "commit.gpgsign=false", *args],
            capture_output=True, text=True, check=True).stdout.strip()

    def _refusal(self, wu):
        # The unit file `_unit` writes is untracked before the attempt.
        return loop.early_produces_refusal(
            wu, self.head, {wu.file.name}, None, {})

    def test_unchanged_runs_tests_path_raises_no_deliverable_refusal(self):
        wu = _unit(self.root, produces=["src/app.py"],
                   runs_tests=["tests/test_a.py"])
        self.assertIsNone(self._refusal(wu))

    def test_the_same_path_in_produces_is_refused(self):
        wu = _unit(self.root, produces=["src/app.py", "tests/test_a.py"])
        refusal = self._refusal(wu)
        self.assertEqual(refusal["outcome"], "produces_not_in_diff")
        self.assertEqual(refusal["remaining"], ["tests/test_a.py"])

    def test_missing_runs_tests_path_is_a_config_error_not_a_deliverable(self):
        wu = _unit(self.root, produces=["src/app.py"],
                   runs_tests=["tests/test_missing.py"])
        self.assertIsNone(self._refusal(wu))
        ok, report = loop.verify(wu, self.feature_dir,
                                 cfg={"code": [_gate()]})
        self.assertFalse(ok)
        self.assertIn("CONFIGURATION ERROR", report)


class TestRunsTestsConfigErrors(_RepoCase):
    """Clause 6, the `runs_tests:` half."""

    def test_missing_path_is_refused_before_any_gate_runs(self):
        _touch(self.root, "tests/test_a.py")
        wu = _unit(self.root, produces=["tests/test_a.py"],
                   runs_tests=["tests/test_missing.py"])
        other = {"name": "first", "command": f"{_RUNNER} OTHER"}
        ok, report = loop.verify(wu, self.feature_dir,
                                 cfg={"code": [other, _gate()]})
        self.assertFalse(ok)
        self.assertTrue(report.startswith("CONFIGURATION ERROR: "), report)
        for named in ("WU-01.md", "'tests'", "tests/test_missing.py"):
            self.assertIn(named, report)
        self.assertFalse((self.root / "runner-args.json").exists())

    def test_missing_path_under_configured_roots_is_refused(self):
        wu = _unit(self.root,
                   runs_tests=["src/test/java/com/acme/GoneTest.java"])
        ok, report = loop.verify(wu, self.feature_dir,
                                 cfg={"code": [_gate(selection=_MAVEN)]})
        self.assertFalse(ok)
        self.assertIn("src/test/java/com/acme/GoneTest.java", report)
        self.assertFalse((self.root / "runner-args.json").exists())

    def test_gate_without_narrow_command_does_not_check_paths(self):
        wu = _unit(self.root, runs_tests=["tests/test_missing.py"])
        gate = {"name": "lint", "command": f"{_RUNNER} FULL"}
        args, _report, _stderr = self._verify(wu, gate)
        self.assertEqual(args, ["FULL"])

    def test_non_list_runs_tests_fails_lint_and_parse(self):
        path = self.root / "WU-03.md"
        path.write_text(
            "---\ntype: implementation\nstatus: pending\nmodel: sonnet\n"
            "runs_tests: 3\n---\n\n# T03\n", encoding="utf-8")
        frontmatter, _body = lint_plan.read_frontmatter(path)
        errors = lint_plan.wu_frontmatter_errors(frontmatter, path.name)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("WU-03.md", errors[0])
        self.assertIn("`runs_tests`", errors[0])
        with self.assertRaisesRegex(ValueError, "runs_tests"):
            loop.load_wu(self.root, {"id": "X/T03", "file": "WU-03.md"})


def _commit(root):
    """Commit the tree, so only what a test writes next counts as changed."""
    (root / ".gitignore").write_text("runner-args.json\n", encoding="utf-8")
    for args in (["add", "-A"], ["commit", "-q", "--no-verify", "-m", "base"]):
        subprocess.run(
            ["git", "-c", "user.name=t", "-c", "user.email=t@example.com",
             "-c", "commit.gpgsign=false", *args],
            capture_output=True, check=True)


class _ChangedTreeCase(_RepoCase):

    def _change(self, *paths):
        for rel in paths:
            target = self.root / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text("changed\n", encoding="utf-8")

    def _reset(self):
        """Restore the committed tree."""
        for args in (["checkout", "-q", "--", "."], ["clean", "-qfd"]):
            subprocess.run(["git", *args], capture_output=True, check=True)
        self.feature_dir.mkdir(exist_ok=True)

    def _attempt(self, changed, gate, runs_tests=()):
        """The runner's arguments for one attempt that changed *changed*."""
        self._reset()
        self._change(*changed)
        wu = _unit(self.feature_dir, runs_tests=runs_tests)
        return self._verify(wu, gate)[0]


class TestChangedPathMap(_ChangedTreeCase):
    """Clause 3."""

    OWN = ("tests/test_own.py",)
    MAP = {
        "changed_path_map": {
            "src/app.py": ["tests/test_app.py"],
            "src/family/**": ["tests/test_fam_*.py"],
            "docs/**": [],
        },
    }

    def setUp(self):
        super().setUp()
        _touch(self.root, "src/app.py", "src/other.py", "src/family/a.py",
               "docs/readme.md", "tests/test_own.py", "tests/test_app.py",
               "tests/test_changed.py", "tests/test_fam_one.py",
               "tests/test_fam_two.py", "tests/test_smoke.py")
        _commit(self.root)

    def _args(self, changed, selection=None):
        return self._attempt(
            changed, _gate(selection=selection or self.MAP), self.OWN)

    def _assert_narrows_then_falls_back(self, changed, expected, selection=None):
        self.assertEqual(self._args(changed, selection), expected)
        self.assertEqual(
            self._args([*changed, "src/other.py"], selection), ["FULL"])

    def test_mapped_source_change_selects_its_tests(self):
        self._assert_narrows_then_falls_back(
            ["src/app.py"], ["tests.test_app", "tests.test_own"])

    def test_changed_test_file_selects_itself(self):
        self._assert_narrows_then_falls_back(
            ["tests/test_changed.py"],
            ["tests.test_changed", "tests.test_own"])

    def test_untracked_test_file_selects_itself(self):
        self._assert_narrows_then_falls_back(
            ["tests/test_new.py"], ["tests.test_new", "tests.test_own"])

    def test_empty_entry_adds_nothing_and_narrows(self):
        self._assert_narrows_then_falls_back(
            ["docs/readme.md"], ["tests.test_own"])

    def test_feature_folder_change_adds_nothing_and_narrows(self):
        self._assert_narrows_then_falls_back(
            ["feature/notes.md"], ["tests.test_own"])

    def test_pathspec_entry_expands_to_matching_test_files(self):
        self._assert_narrows_then_falls_back(
            ["src/family/a.py"],
            ["tests.test_fam_one", "tests.test_fam_two", "tests.test_own"])

    def test_always_joins_a_narrowing_selection_only(self):
        self._assert_narrows_then_falls_back(
            ["docs/readme.md"], ["tests.test_own", "tests.test_smoke"],
            {**self.MAP, "always": ["tests/test_smoke.py"]})

    def test_always_does_not_make_an_empty_selection_narrow(self):
        gate = _gate(selection={**self.MAP, "always": ["tests/test_smoke.py"]})
        self.assertEqual(self._attempt(["docs/readme.md"], gate), ["FULL"])

    def test_a_deleted_source_file_still_matches_its_key(self):
        self._reset()
        (self.root / "src/app.py").unlink()
        wu = _unit(self.feature_dir)
        args = self._verify(wu, _gate(selection=self.MAP))[0]
        self.assertEqual(args, ["tests.test_app"])

    def test_a_deleted_test_file_with_no_key_falls_back(self):
        self._reset()
        (self.root / "tests/test_changed.py").unlink()
        wu = _unit(self.feature_dir, runs_tests=self.OWN)
        args = self._verify(wu, _gate(selection=self.MAP))[0]
        self.assertEqual(args, ["FULL"])

    def test_non_test_under_test_roots_with_no_key_falls_back(self):
        self.assertEqual(self._args(["tests/fixture.json"]), ["FULL"])

    def test_unlistable_changed_paths_fall_back(self):
        # No HEAD to diff against is not "nothing changed".
        subprocess.run(["git", "update-ref", "-d", "HEAD"], check=True)
        wu = _unit(self.feature_dir, runs_tests=self.OWN)
        args = self._verify(wu, _gate(selection=self.MAP))[0]
        self.assertEqual(args, ["FULL"])


class TestFiringRateReplay(_ChangedTreeCase):
    """Clause 4: the five failed attempts #3562 reports (tabulated in its
    comment on #3304), under #3562's changed-path map in pathspec form, plus a
    docs-only attempt. Each unit runs one test of its own.
    """

    ROOT = "src/test/java/"
    JAVA = ROOT + "com/acme/"
    TEMPLATES = "src/main/resources/specfuse-generator/csharp/"
    CSHARP_KEY = TEMPLATES + "**"
    MAP = {
        CSHARP_KEY: [ROOT + "**/CSharp*Test.java",
                     ROOT + "**/CSharp*ExecutionTest.java"],
        "src/main/java/**/models/async/**": [
            ROOT + "**/*Event*Test.java",
            ROOT + "**/Async*Test.java"],
        "src/test/java/**": [ROOT + "**/*ContractTest.java"],
        "docs/**": [],
    }
    OWN = (JAVA + "OwnUnitTest.java",)
    EVENT_MESSAGE = "src/main/java/com/acme/models/async/EventMessage.java"
    NEW_CLASS = JAVA + "NewThingTest.java"
    CORE = TEMPLATES + "MessageDecisionCore.mustache"
    #: (attempt, changed paths, tests the selection must include). The issue
    #: names no path for T04's artifact class; only its templates are replayed.
    ROWS = (
        ("T04#1", [TEMPLATES + "EventRuntime.mustache"],
         ["CSharpTypeNameCollisionsTest"]),
        ("T06#1", [CORE], ["CSharpEnvelopeExecutionTest"]),
        ("T06#2", [CORE], ["CSharpEnvelopeEventIdRequiredRegressionTest"]),
        ("T07#1", [EVENT_MESSAGE, TEMPLATES + "EventMessage.mustache",
                   TEMPLATES + "EventEnvelope.mustache"],
         ["EventWireNullabilityRoundTripTest"]),
        # The new class must run too, not only the contract test over it.
        ("T09#1", [NEW_CLASS], ["TestParallelismContractTest", "NewThingTest"]),
        ("docs-only", ["docs/guide.md"], []),
    )

    def setUp(self):
        super().setUp()
        _touch(self.root, *self.OWN, *(
            f"{self.JAVA}{name}.java" for name in (
                "CSharpTypeNameCollisionsTest", "CSharpEnvelopeExecutionTest",
                "CSharpEnvelopeEventIdRequiredRegressionTest",
                "EventWireNullabilityRoundTripTest",
                "TestParallelismContractTest", "AsyncChannelTest",
                "UnrelatedTest")))
        _touch(self.root, self.CORE, self.EVENT_MESSAGE, "docs/guide.md")
        _commit(self.root)

    def _replay(self, changed, mapping):
        # The loop writes into the feature folder during every attempt.
        gate = _gate(selection={**_MAVEN, "changed_path_map": mapping})
        return self._attempt(
            [*changed, "feature/events.jsonl"], gate, self.OWN)

    def test_every_attempt_narrows_and_selects_the_test_that_caught_it(self):
        for label, changed, caught_by in self.ROWS:
            with self.subTest(label):
                args = self._replay(changed, self.MAP)
                self.assertNotEqual(args, ["FULL"])
                selected = args[0].split(",")
                self.assertLessEqual({"OwnUnitTest", *caught_by}, set(selected))
                self.assertNotIn("UnrelatedTest", selected)

    def test_with_one_key_removed_its_row_falls_back(self):
        mapping = {k: v for k, v in self.MAP.items() if k != self.CSHARP_KEY}
        for label, changed, _caught_by in self.ROWS[:4]:
            with self.subTest(label):
                self.assertEqual(self._replay(changed, mapping), ["FULL"])


@unittest.skip("owned by FEAT-LOOP-2026-0254/T04")
class TestSelectionRecorded(_RepoCase):
    """Clause 5."""


class TestConfigErrors(_RepoCase):
    """Clause 6, the map and `always` half."""

    CASES = (
        ("non-mapping map", {"changed_path_map": ["src/**"]}, "src/**"),
        ("non-list value", {"changed_path_map": {"src/**": "tests/test_a.py"}},
         "src/**"),
        ("non-string key", {"changed_path_map": {3: []}}, "3"),
        ("non-list always", {"always": "tests/test_a.py"}, "tests/test_a.py"),
        ("map entry matching nothing",
         {"changed_path_map": {"src/**": ["tests/test_gone*.py"]}},
         "tests/test_gone*.py"),
        ("map entry matching only a non-test",
         {"changed_path_map": {"src/**": ["runner.py"]}}, "runner.py"),
        ("always entry matching nothing",
         {"always": ["tests/test_gone.py"]}, "tests/test_gone.py"),
    )

    def test_each_is_refused_before_any_gate_runs(self):
        _touch(self.root, "tests/test_a.py")
        wu = _unit(self.root, produces=["tests/test_a.py"])
        other = {"name": "first", "command": f"{_RUNNER} OTHER"}
        for label, selection, entry in self.CASES:
            with self.subTest(label):
                ok, report = loop.verify(
                    wu, self.feature_dir,
                    cfg={"code": [other, _gate(selection=selection)]})
                self.assertFalse(ok)
                self.assertTrue(
                    report.startswith("CONFIGURATION ERROR: "), report)
                for named in (".specfuse/verification.yml", "'tests'", entry):
                    self.assertIn(named, report)
                self.assertFalse((self.root / "runner-args.json").exists())


@unittest.skip("owned by FEAT-LOOP-2026-0254/T04")
class TestShowNarrow(_RepoCase):
    """Clause 7."""


if __name__ == "__main__":
    unittest.main()
