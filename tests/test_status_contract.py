#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0262 gate 1 oracle: STATUS.json is a documented, versioned
contract. One class per Definition-of-done clause. Clauses 3 and 4 land with
T02 and T03.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import re
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import progress
from tests._loop_loader import load_loop
from tests._workspace import integration_workspace, write_stub_deliverable
from tests.test_run_progress import _scaffold

loop = load_loop()

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "docs" / "status-file.md"
# Modules whose output decides a gate, arm, close, merge or judgement.
VERDICT_MODULES = (
    "judge", "gate_eval", "arm_eval", "arm_sweep", "arm_txn",
    "closing_requirements", "lint_closing", "lint_plan",
    "upgrade_merge_gate", "red_on_base", "promotion",
)


def documented_keys() -> set:
    keys = set()
    for line in DOC.read_text(encoding="utf-8").splitlines():
        m = re.match(r"\|\s*`([a-z_]+)`\s*\|", line)
        if m:
            keys.add(m.group(1))
    return keys


def undocumented(statuses: list) -> set:
    seen = set()
    for status in statuses:
        seen |= set(status)
    return seen - documented_keys()


def run_collecting(extra_key: "str | None" = None) -> list:
    """One `loop.run()` in a temporary repository; every STATUS.json write
    that reaches `write_status`, in order."""
    writes: list = []
    real = progress.write_status

    def spy(feature_dir, status):
        if extra_key:
            status = {**status, extra_key: 1}
        writes.append(dict(status))
        real(feature_dir, status)

    with integration_workspace() as root, \
            tempfile.TemporaryDirectory() as snapshots:
        cwd = os.getcwd()
        os.chdir(root)
        try:
            _scaffold(root, Path(snapshots))

            def session(wu, failure_note, cost_tracking=True):
                write_stub_deliverable(wu)
                return "```result\nstatus: complete\n```\n"

            with mock.patch.object(loop, "dispatch", session), \
                    mock.patch.object(progress, "write_status", spy), \
                    contextlib.redirect_stdout(io.StringIO()):
                loop.run(None, dry_run=False)
        finally:
            os.chdir(cwd)
    return writes


class TestDocumentedKeys(unittest.TestCase):
    """Clause 1: every key a write carries is in docs/status-file.md."""

    @classmethod
    def setUpClass(cls):
        cls.writes = run_collecting()

    def test_writes_were_seen(self):
        self.assertGreater(len(self.writes), 2)

    def test_every_key_is_documented(self):
        self.assertEqual(undocumented(self.writes), set())

    def test_schema_version_is_an_integer_on_every_write(self):
        for status in self.writes:
            self.assertIs(type(status["schema_version"]), int)

    def test_positive_control_reports_an_added_key(self):
        extra = run_collecting(extra_key="surprise_key")
        self.assertEqual(undocumented(extra), {"surprise_key"})

    def test_packaged_copy_exists(self):
        self.assertTrue(
            (REPO / "specfuse/loop/data/docs/status-file.md").is_file())


class TestIdentity(unittest.TestCase):
    """Clause 2: identity fields, one run_id per run."""

    @classmethod
    def setUpClass(cls):
        cls.first = run_collecting()
        cls.second = run_collecting()

    def test_identity_fields_on_every_write(self):
        for status in self.first:
            self.assertEqual(status["pid"], os.getpid())
            self.assertTrue(status["host"])
            self.assertEqual(status["heartbeat_seconds"], 30)
            self.assertTrue(status["branch"])
            self.assertTrue(status["repo_root"])

    def test_one_run_id_per_run(self):
        ids = {s["run_id"] for s in self.first}
        self.assertEqual(len(ids), 1)
        self.assertTrue(ids.pop())

    def test_two_runs_differ(self):
        self.assertNotEqual(self.first[0]["run_id"], self.second[0]["run_id"])

    def test_stop_write_without_begin_run_has_null_unknowns(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp) / "feat"
            progress.remember_run("F-1", fdir, fdir / "events.jsonl",
                                  load_graph=lambda d: ({}, []))
            progress.notify_stop(raised=True)
            status = json.loads(progress.status_path(fdir).read_text())
        self.assertEqual(status["pid"], os.getpid())
        for key in ("heartbeat_seconds", "branch", "repo_root", "run_id"):
            self.assertIsNone(status[key])
        self.assertEqual(undocumented([status]), set())


class TestReportOnly(unittest.TestCase):
    """Clause 5: no verdict module reads progress or STATUS.json."""

    def test_no_verdict_module_reads_progress(self):
        for name in VERDICT_MODULES:
            path = REPO / "specfuse" / "loop" / f"{name}.py"
            if not path.is_file():
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    mods = [a.name for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    mods = [node.module or ""] + [a.name for a in node.names]
                else:
                    if (isinstance(node, ast.Constant)
                            and isinstance(node.value, str)):
                        self.assertNotIn("STATUS.json", node.value, name)
                    continue
                for mod in mods:
                    self.assertNotEqual(mod.split(".")[-1], "progress", name)

    def test_positive_control_detects_an_import(self):
        tree = ast.parse("from . import progress")
        node = tree.body[0]
        self.assertIn("progress", [a.name for a in node.names])


@unittest.skip("T02 adds the run-wide heartbeat and `activity`")
class TestRunWideHeartbeat(unittest.TestCase):
    pass


@unittest.skip("T03 adds event durations")
class TestEventDurations(unittest.TestCase):
    pass


if __name__ == "__main__":
    unittest.main()
