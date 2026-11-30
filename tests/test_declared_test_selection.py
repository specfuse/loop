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
from unittest import mock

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


def _yaml_lines(value, indent):
    """*value* as block YAML. Keys are written bare and strings quoted, so the
    loop's own parser decides what a real file can hold.
    """
    pad = " " * indent
    if isinstance(value, dict):
        lines = []
        for key, item in value.items():
            if _is_block(item):
                lines.append(f"{pad}{key}:")
                lines.extend(_yaml_lines(item, indent + 2))
            else:
                lines.append(f"{pad}{key}: {json.dumps(item)}")
        return lines
    lines = []
    for item in value:
        first, *rest = _yaml_lines(item, indent + 2)
        lines += [f"{pad}- {first.lstrip()}", *rest]
    return lines


def _is_block(value):
    """A non-empty mapping, or a list holding mappings. Anything else fits on
    its key's line as JSON.
    """
    if isinstance(value, dict):
        return bool(value)
    return isinstance(value, list) and any(isinstance(v, dict) for v in value)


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
        # `_run` rewrites it per gate; it is never one of an attempt's changes.
        (self.root / ".git" / "info").mkdir(exist_ok=True)
        (self.root / ".git" / "info" / "exclude").write_text(
            ".specfuse/verification.yml\n", encoding="utf-8")
        self.config_path = self.root / ".specfuse" / "verification.yml"
        patcher = mock.patch.object(loop, "VERIFICATION_PATH", self.config_path)
        patcher.start()
        self.addCleanup(patcher.stop)
        (self.root / "runner.py").write_text(_STUB_RUNNER, encoding="utf-8")
        self.feature_dir = self.root / "feature"
        self.feature_dir.mkdir()
        previous = os.getcwd()
        os.chdir(self.root)
        self.addCleanup(os.chdir, previous)

    def _write_config(self, *gates):
        self.config_path.parent.mkdir(exist_ok=True)
        self.config_path.write_text(
            "\n".join(_yaml_lines({"code": list(gates)}, 0)) + "\n",
            encoding="utf-8")

    def _run(self, wu, *gates):
        """Write *gates* to the repo's `verification.yml`, then `verify()`."""
        self._write_config(*gates)
        return loop.verify(wu, self.feature_dir)

    def _verify(self, wu, gate):
        """Run one attempt's verification; return (runner args, report, stderr)."""
        recorded = self.root / "runner-args.json"
        recorded.unlink(missing_ok=True)
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            ok, report = self._run(wu, gate)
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
        ok, report = self._run(wu, _gate())
        self.assertFalse(ok)
        self.assertIn("CONFIGURATION ERROR", report)


class TestRunsTestsConfigErrors(_RepoCase):
    """Clause 6, the `runs_tests:` half."""

    def test_missing_path_is_refused_before_any_gate_runs(self):
        _touch(self.root, "tests/test_a.py")
        wu = _unit(self.root, produces=["tests/test_a.py"],
                   runs_tests=["tests/test_missing.py"])
        other = {"name": "first", "command": f"{_RUNNER} OTHER"}
        ok, report = self._run(wu, other, _gate())
        self.assertFalse(ok)
        self.assertTrue(report.startswith("CONFIGURATION ERROR: "), report)
        for named in ("WU-01.md", "'tests'", "tests/test_missing.py"):
            self.assertIn(named, report)
        self.assertFalse((self.root / "runner-args.json").exists())

    def test_missing_path_under_configured_roots_is_refused(self):
        wu = _unit(self.root,
                   runs_tests=["src/test/java/com/acme/GoneTest.java"])
        ok, report = self._run(wu, _gate(selection=_MAVEN))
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

    def test_non_string_runs_tests_item_fails_lint_and_parse(self):
        cases = {
            "int": ("runs_tests: [3]\n", "3"),
            "bool": ("runs_tests: [true]\n", "True"),
            "mapping": ("runs_tests:\n  - a: b\n", "{'a': 'b'}"),
        }
        for name, (extra, item) in cases.items():
            with self.subTest(name):
                path = self.root / "WU-03.md"
                path.write_text(
                    "---\ntype: implementation\nstatus: pending\n"
                    f"model: sonnet\n{extra}---\n\n# T03\n",
                    encoding="utf-8")
                expected = f"list item {item} is not a string"
                with self.assertRaises(ValueError) as caught:
                    loop.load_wu(
                        self.root, {"id": "X/T03", "file": "WU-03.md"})
                self.assertIn("`runs_tests`", str(caught.exception))
                self.assertIn(expected, str(caught.exception))
                frontmatter, _body = lint_plan.read_frontmatter(path)
                errors = lint_plan.wu_frontmatter_errors(frontmatter, path.name)
                self.assertEqual(len(errors), 1, errors)
                self.assertIn("`runs_tests`", errors[0])
                self.assertIn(expected, errors[0])
                self.assertNotIn("got 'list'", errors[0])

    def test_string_and_string_list_runs_tests_lint_and_parse_clean(self):
        for value, parsed in (
            ("tests/test_a.py", ["tests/test_a.py"]),
            ("[tests/test_a.py, tests/test_b.py]",
             ["tests/test_a.py", "tests/test_b.py"]),
        ):
            with self.subTest(value):
                path = self.root / "WU-03.md"
                path.write_text(
                    "---\ntype: implementation\nstatus: pending\n"
                    f"model: sonnet\nruns_tests: {value}\n---\n\n# T03\n",
                    encoding="utf-8")
                wu = loop.load_wu(
                    self.root, {"id": "X/T03", "file": "WU-03.md"})
                self.assertEqual(wu.runs_tests, parsed)
                frontmatter, _body = lint_plan.read_frontmatter(path)
                self.assertEqual(
                    lint_plan.wu_frontmatter_errors(frontmatter, path.name), [])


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
        "changed_path_map": [
            {"paths": ["src/app.py"], "tests": ["tests/test_app.py"]},
            {"paths": ["src/family/**"], "tests": ["tests/test_fam_*.py"]},
            {"paths": ["docs/**"], "tests": []},
        ],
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

    def test_a_deleted_source_file_still_matches_its_entry(self):
        self._reset()
        (self.root / "src/app.py").unlink()
        wu = _unit(self.feature_dir)
        args = self._verify(wu, _gate(selection=self.MAP))[0]
        self.assertEqual(args, ["tests.test_app"])

    def test_a_deleted_test_file_with_no_entry_falls_back(self):
        self._reset()
        (self.root / "tests/test_changed.py").unlink()
        wu = _unit(self.feature_dir, runs_tests=self.OWN)
        args = self._verify(wu, _gate(selection=self.MAP))[0]
        self.assertEqual(args, ["FULL"])

    def test_non_test_under_test_roots_with_no_entry_falls_back(self):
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
    CSHARP_PATHS = [TEMPLATES + "**"]
    MAP = [
        {"paths": CSHARP_PATHS,
         "tests": [ROOT + "**/CSharp*Test.java",
                   ROOT + "**/CSharp*ExecutionTest.java"]},
        {"paths": ["src/main/java/**/models/async/**"],
         "tests": [ROOT + "**/*Event*Test.java",
                   ROOT + "**/Async*Test.java"]},
        {"paths": ["src/test/java/**"],
         "tests": [ROOT + "**/*ContractTest.java"]},
        {"paths": ["docs/**"], "tests": []},
    ]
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

    def test_with_one_entry_removed_its_row_falls_back(self):
        mapping = [e for e in self.MAP if e["paths"] != self.CSHARP_PATHS]
        self.assertEqual(len(mapping), len(self.MAP) - 1)
        for label, changed, _caught_by in self.ROWS[:4]:
            with self.subTest(label):
                self.assertEqual(self._replay(changed, mapping), ["FULL"])


class TestSelectionRecorded(_ChangedTreeCase):
    """Clause 5."""

    SELECTION = {
        "changed_path_map": [
            {"paths": ["src/app.py"], "tests": ["tests/test_app.py"]}],
        "always": ["tests/test_smoke.py"],
    }

    def setUp(self):
        super().setUp()
        _touch(self.root, "src/app.py", "tests/test_own.py",
               "tests/test_run.py", "tests/test_app.py", "tests/test_smoke.py")
        _commit(self.root)

    def _record(self, changed, gate):
        """One attempt's `gate_result` payload, report and stderr."""
        self._reset()
        self._change(*changed)
        wu = _unit(self.feature_dir, produces=["tests/test_own.py"],
                   runs_tests=["tests/test_run.py"])
        _args, report, stderr = self._verify(wu, gate)
        [event] = loop.build_attempt_gate_events(wu, 1)
        return event["payload"], report, stderr

    def test_a_narrowed_attempt_records_each_sources_items(self):
        payload, _report, _stderr = self._record(
            ["src/app.py"], _gate(selection=self.SELECTION))
        self.assertEqual(payload["selection"], {
            "narrowed": True,
            "produces": ["tests.test_own"],
            "runs_tests": ["tests.test_run"],
            "changed_path_map": ["tests.test_app"],
            "always": ["tests.test_smoke"],
            "unmapped": [],
        })

    def test_an_unmapped_change_records_the_paths_sorted_and_names_them(self):
        payload, report, stderr = self._record(
            ["src/zeta.py", "src/alpha.py", "src/app.py"],
            _gate(selection=self.SELECTION))
        self.assertIs(payload["selection"]["narrowed"], False)
        self.assertEqual(payload["selection"]["unmapped"],
                         ["src/alpha.py", "src/zeta.py"])
        for text in (report, stderr):
            self.assertIn("src/alpha.py, src/zeta.py", text)
        self.assertNotIn("more;", report)
        self.assertNotRegex(report, loop._FAILURE_KEYWORD_RE)

    def test_the_note_names_ten_unmapped_paths_and_counts_the_rest(self):
        paths = [f"src/new_{n:02}.py" for n in range(12)]
        payload, report, _stderr = self._record(
            paths, _gate(selection=self.SELECTION))
        self.assertEqual(payload["selection"]["unmapped"], paths)
        self.assertIn(f"{', '.join(paths[:10])} and 2 more", report)
        self.assertNotIn(paths[10], report)

    def test_a_gate_without_narrow_command_records_no_selection(self):
        gate = {"name": "lint", "command": _FULL_COMMAND}
        payload, _report, _stderr = self._record(["src/app.py"], gate)
        self.assertNotIn("selection", payload)


class TestConfigErrors(_RepoCase):
    """Clause 6, the map and `always` half."""

    GOOD = {"paths": ["docs/**"], "tests": []}
    CASES = (
        ("mapping in place of the list", {"changed_path_map": {"docs": []}},
         ("entry 0", "- paths: [", "tests: []")),
        ("entry missing paths",
         {"changed_path_map": [GOOD, {"tests": []}]}, ("entry 1", "`paths`")),
        ("entry with an unknown key",
         {"changed_path_map": [GOOD, {**GOOD, "extra": "x"}]},
         ("entry 1", "extra")),
        ("empty paths list",
         {"changed_path_map": [GOOD, {"paths": [], "tests": []}]},
         ("entry 1", "`paths`")),
        ("non-list tests",
         {"changed_path_map": [
             GOOD, {"paths": ["src/**"], "tests": "tests/test_a.py"}]},
         ("entry 1", "`tests`")),
        ("empty string in paths",
         {"changed_path_map": [{"paths": [""], "tests": []}]},
         ("entry 0", "`paths`")),
        ("entry that is not a mapping", {"changed_path_map": ["src"]},
         ("entry 0", "src")),
        ("non-list always", {"always": "tests/test_a.py"},
         ("tests/test_a.py",)),
        ("map test matching nothing",
         {"changed_path_map": [
             {"paths": ["src/**"], "tests": ["tests/test_gone*.py"]}]},
         ("changed_path_map[0]", "tests/test_gone*.py")),
        ("map test matching only a non-test",
         {"changed_path_map": [
             {"paths": ["src/**"], "tests": ["runner.py"]}]},
         ("changed_path_map[0]", "runner.py")),
        ("always entry matching nothing",
         {"always": ["tests/test_gone.py"]}, ("tests/test_gone.py",)),
    )

    def test_each_is_refused_before_any_gate_runs(self):
        _touch(self.root, "tests/test_a.py")
        wu = _unit(self.root, produces=["tests/test_a.py"])
        other = {"name": "first", "command": f"{_RUNNER} OTHER"}
        for label, selection, expected in self.CASES:
            with self.subTest(label):
                ok, report = self._run(wu, other, _gate(selection=selection))
                self.assertFalse(ok)
                self.assertTrue(
                    report.startswith("CONFIGURATION ERROR: "), report)
                for named in (".specfuse/verification.yml", "'tests'",
                              *expected):
                    self.assertIn(named, report)
                self.assertFalse((self.root / "runner-args.json").exists())


class TestShowNarrow(_ChangedTreeCase):
    """Clause 7."""

    FEATURE_ID = "FEAT-ACME-2026-0001"

    def setUp(self):
        super().setUp()
        self.specfuse = self.root / ".specfuse"
        self.feature_dir = self.specfuse / "features" / f"{self.FEATURE_ID}-x"
        self.feature_dir.mkdir(parents=True)
        (self.feature_dir / "PLAN.md").write_text(
            f"---\nfeature_id: {self.FEATURE_ID}\nstatus: active\n---\n\n"
            "```yaml\ngates:\n  - gate: 1\n    file: GATE-01.md\n"
            "    work_units:\n"
            f"      - id: {self.FEATURE_ID}/T01\n        file: WU-01.md\n"
            "```\n", encoding="utf-8")
        _unit(self.feature_dir, runs_tests=["tests/test_own.py"])
        _touch(self.root, "src/app.py", "lib/other.py", "tests/test_own.py",
               "tests/test_app.py")
        _commit(self.root)
        for name, value in (
                ("SPECFUSE_DIR", self.specfuse),
                ("FEATURES_DIR", self.specfuse / "features"),
                ("REPO_ROOT", self.root)):
            patcher = mock.patch.object(loop, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    GATES = (
        {"name": "lint", "command": f"{_RUNNER} LINT"},
        _gate(selection={"changed_path_map": [
            {"paths": ["src"], "tests": ["tests/test_app.py"]}]}),
    )

    def _snapshot(self):
        """Every byte `--show-narrow` must leave alone."""
        status = subprocess.run(
            ["git", "--no-optional-locks", "status", "--porcelain"],
            capture_output=True, text=True, check=True).stdout
        files = {
            str(p.relative_to(self.root)): p.read_bytes()
            for p in self.specfuse.rglob("*") if p.is_file()
        }
        return status, files, (self.root / ".git" / "index").read_bytes()

    def _show(self):
        out = io.StringIO()
        argv = ["specfuse", "--show-narrow", f"{self.FEATURE_ID}/T01"]
        with mock.patch.object(sys, "argv", argv), \
                contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(loop.main(), 0)
        return out.getvalue()

    def _assert_preview_matches_verify(self, changed, expected, gates=GATES):
        self._change(changed)
        # The preview reads the file `_run` writes, so write it first.
        self._write_config(*gates)
        # Stat-dirty but unchanged: what makes `git diff` rewrite the index.
        os.utime(self.root / "tests/test_app.py", (1, 1))
        work = self.feature_dir / "work"
        work.mkdir(exist_ok=True)
        (work / "STATUS.json").write_text("{}\n", encoding="utf-8")
        before = self._snapshot()
        printed = self._show()
        self.assertEqual(self._snapshot(), before)
        self.assertFalse((self.specfuse / ".loop.lock").exists())
        self.assertFalse((self.root / "runner-args.json").exists())
        self.assertNotIn("GIT_INDEX_FILE", os.environ)

        wu = loop.load_wu(
            self.feature_dir,
            {"id": f"{self.FEATURE_ID}/T01", "file": "WU-01.md"})
        ok, report = self._run(wu, *gates)
        self.assertTrue(ok, report)
        ran = json.loads(
            (self.root / "runner-args.json").read_text(encoding="utf-8"))
        self.assertEqual(ran, expected)
        self.assertEqual(printed, f"tests: {_RUNNER} {' '.join(ran)}\n")

    def test_preview_of_a_narrowed_tree(self):
        self._assert_preview_matches_verify(
            "src/app.py", ["tests.test_app", "tests.test_own"])

    def test_preview_of_a_fallback_tree(self):
        self._assert_preview_matches_verify("lib/other.py", ["FULL"])

    def test_preview_substitutes_the_feature_dir(self):
        lint, tests = self.GATES
        tests = {**tests, "narrow_command":
                 f"{_RUNNER} --report {{feature_dir}}/r {{selected_test_modules}}"}
        self._assert_preview_matches_verify(
            "src/app.py",
            ["--report", f"{self.feature_dir}/r",
             "tests.test_app", "tests.test_own"],
            gates=(lint, tests))


class TestUnparsableMapIsAConfigError(_RepoCase):
    """A file the parser rejects is reported, never raised."""

    FEATURE_ID = "FEAT-ACME-2026-0001"
    SHAPE = ("- paths: [", "tests: []")

    def setUp(self):
        super().setUp()
        specfuse = self.root / ".specfuse"
        self.feature_dir = specfuse / "features" / f"{self.FEATURE_ID}-x"
        self.feature_dir.mkdir(parents=True)
        (self.feature_dir / "PLAN.md").write_text(
            f"---\nfeature_id: {self.FEATURE_ID}\nstatus: active\n---\n\n"
            "```yaml\ngates:\n  - gate: 1\n    file: GATE-01.md\n"
            "    work_units:\n"
            f"      - id: {self.FEATURE_ID}/T01\n        file: WU-01.md\n"
            "```\n", encoding="utf-8")
        self.wu = _unit(self.feature_dir)
        for name, value in (
                ("SPECFUSE_DIR", specfuse),
                ("FEATURES_DIR", specfuse / "features"),
                ("REPO_ROOT", self.root)):
            patcher = mock.patch.object(loop, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _write_text(self, *lines):
        self.config_path.parent.mkdir(exist_ok=True)
        self.config_path.write_text("\n".join([*lines, ""]), encoding="utf-8")

    def _write_path_keyed_map(self):
        self._write_text(
            "code:",
            "  - name: tests",
            f"    command: {json.dumps(_FULL_COMMAND)}",
            f"    narrow_command: {json.dumps(_FULL_COMMAND)}",
            "    narrow_selection:",
            "      changed_path_map:",
            '        "docs/**": []')

    def _assert_config_error(self, message, lineno):
        self.assertTrue(message.startswith("CONFIGURATION ERROR"), message)
        self.assertIn(".specfuse/verification.yml", message)
        self.assertIn(f"line {lineno}:", message)

    def test_verify_reports_it_and_runs_no_gate(self):
        self._write_path_keyed_map()
        ok, report = loop.verify(self.wu, self.feature_dir)
        self.assertFalse(ok)
        self._assert_config_error(report, 7)
        for part in self.SHAPE:
            self.assertIn(part, report)
        self.assertFalse((self.root / "runner-args.json").exists())

    def test_show_narrow_prints_it_to_stderr(self):
        self._write_path_keyed_map()
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = loop.show_narrow(f"{self.FEATURE_ID}/T01")
        self.assertNotEqual(code, 0)
        self.assertEqual(out.getvalue(), "")
        self._assert_config_error(err.getvalue(), 7)
        for part in self.SHAPE:
            self.assertIn(part, err.getvalue())
        self.assertNotIn("Traceback", err.getvalue())

    def test_shape_is_shown_only_under_the_map_key(self):
        self._write_text(
            "code:",
            "  - name: tests",
            "    narrow_selection:",
            "      changed_path_map:",
            "        - paths: []",
            "          tests: []",
            '    "bad": 1')
        ok, report = loop.verify(self.wu, self.feature_dir)
        self.assertFalse(ok)
        self._assert_config_error(report, 7)
        for part in self.SHAPE:
            self.assertNotIn(part, report)


class TestShippedExampleLoads(unittest.TestCase):
    """Clause 8: the shipped `changed_path_map` example loads once uncommented."""

    _EXAMPLE = (Path(__file__).resolve().parents[1]
                / ".specfuse" / "verification.yml.example")

    def _commented_gate_block(self):
        """The one run of comment lines that opens with `- name:` and holds a
        `changed_path_map`, with the comment marker removed.
        """
        blocks, current = [], None
        for line in self._EXAMPLE.read_text(encoding="utf-8").splitlines():
            if not line.startswith("#"):
                current = None
            elif line.startswith("#   - name:"):
                current = [line[2:]]
                blocks.append(current)
            elif current is not None:
                current.append(line[2:])
        found = [b for b in blocks
                 if any(x.lstrip().startswith("changed_path_map:") for x in b)]
        self.assertEqual(len(found), 1)
        return found[0]

    def test_uncommented_example_loads_with_a_list_of_entries(self):
        block = self._commented_gate_block()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / ".specfuse" / "verification.yml"
            path.parent.mkdir()
            path.write_text("\n".join(["code:", *block, ""]), encoding="utf-8")
            with mock.patch.object(loop, "VERIFICATION_PATH", path):
                config = loop.load_verification()
        (gate,) = config["code"]
        entries = gate["narrow_selection"]["changed_path_map"]
        self.assertIsInstance(entries, list)
        for entry in entries:
            self.assertEqual(set(entry), {"paths", "tests"})
        self.assertIn({"paths": ["docs/**"], "tests": []}, entries)
        loop.resolve_narrow_selection_config(gate)


if __name__ == "__main__":
    unittest.main()
