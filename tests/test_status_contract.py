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
import subprocess
import sys
import tempfile
import threading
import time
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
    "stop_rules",  # FEAT-LOOP-2026-0262/T05: a decision module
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

    def test_keys_the_gate_adds_are_written_in_the_collecting_run(self):
        # The reverse direction: a documented key this gate adds is written.
        for key in ("plan", "halt_at", "eta"):
            self.assertTrue(
                any(key in status for status in self.writes), key)
            self.assertIn(key, documented_keys())

    def test_batch_sessions_and_stop_reason_are_documented(self):
        # FEAT-LOOP-2026-0262/T12: the reverse direction for the keys a
        # parallel batch and a stop write.
        for key in ("batch_sessions", "stop_reason"):
            self.assertIn(key, documented_keys())

    def _observed_batch_statuses(self) -> list:
        from tests import test_parallel_dispatch_oracle as oracle
        oracle.OBSERVED_STATUSES = []
        result = unittest.TestResult()
        unittest.defaultTestLoader.loadTestsFromName(
            "tests.test_parallel_dispatch_oracle.TestObservable.test_clause"
        ).run(result)
        self.assertTrue(result.wasSuccessful(), result.errors + result.failures)
        return list(oracle.OBSERVED_STATUSES)

    def test_every_key_of_a_batch_status_is_documented(self):
        statuses = self._observed_batch_statuses()
        self.assertTrue(any("batch_sessions" in s for s in statuses))
        self.assertEqual(undocumented(statuses), set())

    def test_a_status_read_after_the_stop_has_a_documented_stop_reason(self):
        final = self._observed_batch_statuses()[-1]
        text = DOC.read_text(encoding="utf-8")
        [line] = [ln for ln in text.splitlines()
                  if ln.startswith("| `SPECFUSE_STOP_REASON`")]
        listed = set(re.findall(r"`([a-z_]+)`", line.split("|")[2]))
        self.assertIsNotNone(final.get("stop_reason"))
        self.assertIn(final["stop_reason"], listed)

    def test_positive_control_removed_doc_key_fails_the_batch_check(self):
        statuses = self._observed_batch_statuses()
        trimmed = [{k: v for k, v in s.items() if k != "batch_sessions"}
                   for s in statuses]
        fixture = DOC.read_text(encoding="utf-8").replace(
            "| `batch_sessions` |", "| `batch_sessions_x` |")
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp) / "status-file.md"
            copy.write_text(fixture, encoding="utf-8")
            with mock.patch.object(sys.modules[__name__], "DOC", copy):
                self.assertEqual(undocumented(statuses), {"batch_sessions"})
                self.assertEqual(undocumented(trimmed), set())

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


class _Boom(Exception):
    pass


def _sample(root_status: Path, seconds: float) -> list:
    samples = []
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        samples.append(json.loads(root_status.read_text()))
        time.sleep(0.05)
    return samples


class TestRunWideHeartbeat(unittest.TestCase):
    """Clause 3: the beat covers the whole run and reports `activity`."""

    def _run(self, patches, session_body=None):
        before = set(threading.enumerate())
        seen = {}
        with integration_workspace() as root, \
                tempfile.TemporaryDirectory() as snapshots:
            cwd = os.getcwd()
            os.chdir(root)
            try:
                fdir = _scaffold(root, Path(snapshots))
                with (root / ".specfuse/verification.yml").open("a") as fh:
                    fh.write("defaults:\n  heartbeat_seconds: 1\n")
                subprocess.run(["git", "commit", "-q", "-am", "heartbeat"],
                               check=True)
                status = fdir.relative_to(root) / "work" / "STATUS.json"

                def session(wu, failure_note, cost_tracking=True):
                    if session_body:
                        session_body(wu)
                    write_stub_deliverable(wu)
                    return "```result\nstatus: complete\n```\n"

                def hook(name, real):
                    def wrapped(*a, **k):
                        seen[name] = _sample(status, 3.0)
                        return real(*a, **k)
                    return wrapped

                with contextlib.ExitStack() as stack:
                    stack.enter_context(
                        mock.patch.object(loop, "dispatch", session))
                    for name, real in patches(hook):
                        stack.enter_context(mock.patch.object(
                            loop, name, real))
                    stack.enter_context(
                        contextlib.redirect_stdout(io.StringIO()))
                    try:
                        loop.run(None, dry_run=False)
                    except _Boom:
                        pass
            finally:
                os.chdir(cwd)
        self.assertEqual(
            [t for t in set(threading.enumerate()) - before
             if t.name == "specfuse-heartbeat"], [])
        return seen

    def _assert_beats(self, samples, activity):
        self.assertTrue(samples)
        self.assertEqual({s["activity"] for s in samples}, {activity})
        updates = list(dict.fromkeys(s["updated_at"] for s in samples))
        self.assertGreaterEqual(len(updates) - 1, 2, updates)

    def _beats_under(self, activity):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp) / "feat"
            progress.begin_run("F-1", fdir, fdir / "events.jsonl",
                               build_event=lambda *a, **k: {},
                               flush_events=lambda *a, **k: None,
                               heartbeat_seconds=1)
            try:
                with loop.set_run_activity(activity):
                    samples = _sample(progress.status_path(fdir), 3.0)
                after = json.loads(progress.status_path(fdir).read_text())
            finally:
                progress.end_run()
        self._assert_beats(samples, activity)
        self.assertEqual(after["activity"], "between")

    def test_broad_run_beats(self):
        self._beats_under("broad_run")

    def test_judge_beats(self):
        self._beats_under("judge")

    def test_batch_wait_beats(self):
        self._beats_under("batch_wait")

    def test_call_sites_are_wrapped(self):
        """The fixture feature reaches no close, so assert the wiring: each
        call runs inside `with set_run_activity(<activity>)`."""
        tree = ast.parse(
            (REPO / "specfuse/loop/loop.py").read_text(encoding="utf-8"))
        wrapped = {}
        for node in ast.walk(tree):
            if not isinstance(node, ast.With):
                continue
            for item in node.items:
                call = item.context_expr
                if (isinstance(call, ast.Call)
                        and getattr(call.func, "id", "") == "set_run_activity"):
                    inner = {getattr(n.func, "id", getattr(n.func, "attr", ""))
                             for b in node.body for n in ast.walk(b)
                             if isinstance(n, ast.Call)}
                    wrapped.setdefault(call.args[0].value, set()).update(inner)
        self.assertIn("gate_broad_run_check", wrapped["broad_run"])
        self.assertIn("run", wrapped["judge"])
        self.assertIn("wait", wrapped["batch_wait"])

    def test_no_thread_after_a_raising_session(self):
        def body(wu):
            raise _Boom()

        self._run(lambda hook: [], session_body=body)

    def test_attempt_and_close_activity_values(self):
        values = set()

        def body(wu):
            values.add(json.loads(Path(
                loop_status_path(wu)).read_text())["activity"])

        def loop_status_path(wu):
            return progress.status_path(progress._run.feature_dir)

        self._run(lambda hook: [], session_body=body)
        self.assertTrue(values <= {"attempt", "close"}, values)
        self.assertTrue(values)


def _events_of(fdir: Path, event_type: str) -> list:
    out = []
    for raw in (fdir / "events.jsonl").read_text().splitlines():
        if raw.strip():
            evt = json.loads(raw)
            if evt.get("event_type") == event_type:
                out.append(evt)
    return out


class TestEventDurations(unittest.TestCase):
    """Clause 4: `task_completed.wall_seconds`, and `duration_seconds` on
    `broad_run_result` and `judged`."""

    SLEEP = 0.3

    def _pin_validator(self):
        import importlib.resources

        from specfuse.loop import validate_event
        root = importlib.resources.files("specfuse.loop").joinpath(
            "data", "schemas")
        for name, value in (
            ("SCHEMA_ROOT", root),
            ("SCHEMA_PATH", root / "event.schema.json"),
            ("PER_TYPE_SCHEMA_DIR", root / "events"),
            ("DRIVER_SCHEMA_PATH", root / "driver-event.schema.json"),
        ):
            patcher = mock.patch.object(validate_event, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        validate_event._PER_TYPE_CACHE.clear()
        validate_event._DRIVER_EVENT_TYPES_CACHE = None
        validate_event._DRIVER_CORRELATION_PATTERNS_CACHE = validate_event._UNSET
        self.addCleanup(validate_event._PER_TYPE_CACHE.clear)
        self.addCleanup(setattr, validate_event, "_DRIVER_EVENT_TYPES_CACHE",
                        None)
        self.addCleanup(setattr, validate_event,
                        "_DRIVER_CORRELATION_PATTERNS_CACHE",
                        validate_event._UNSET)
        return validate_event, validate_event.load_validator()

    def _assert_valid(self, fdir: Path):
        ve, validator = self._pin_validator()
        for n, raw in enumerate(
                (fdir / "events.jsonl").read_text().splitlines()):
            if raw.strip():
                self.assertEqual(
                    ve.validate_line(validator, "t", n, raw), [], raw)

    def _run_once(self, session):
        with mock.patch.object(loop, "dispatch", session), \
                contextlib.redirect_stdout(io.StringIO()):
            loop.run(None, dry_run=False)

    def test_first_attempt_pass_and_two_run_unit(self):
        with integration_workspace() as root, \
                tempfile.TemporaryDirectory() as snapshots:
            cwd = os.getcwd()
            os.chdir(root)
            try:
                fdir = _scaffold(root, Path(snapshots))

                def good(wu, failure_note, cost_tracking=True):
                    write_stub_deliverable(wu)
                    return "```result\nstatus: complete\n```\n"

                self._run_once(good)
                done = _events_of(fdir, "task_completed")
                self.assertEqual(len(done), 1)
                self.assertGreaterEqual(done[0]["payload"]["wall_seconds"], 0)
                self._assert_valid(fdir)
            finally:
                os.chdir(cwd)

    def test_two_run_unit_spans_both_runs(self):
        with integration_workspace() as root, \
                tempfile.TemporaryDirectory() as snapshots:
            cwd = os.getcwd()
            os.chdir(root)
            try:
                fdir = _scaffold(root, Path(snapshots))

                def bad(wu, failure_note, cost_tracking=True):
                    return "```result\nstatus: complete\n```\n"

                def good(wu, failure_note, cost_tracking=True):
                    write_stub_deliverable(wu)
                    return "```result\nstatus: complete\n```\n"

                self._run_once(bad)
                self.assertTrue(_events_of(fdir, "task_started"))
                self.assertFalse(_events_of(fdir, "task_completed"))
                time.sleep(self.SLEEP)
                wu_file = fdir / "WU-T01.md"
                text = wu_file.read_text()
                text = re.sub(r"(?m)^status: .*$", "status: pending", text, count=1)
                text = re.sub(r"(?m)^attempts: .*$", "attempts: 0", text, count=1)
                wu_file.write_text(text)
                subprocess.run(["git", "-C", str(root), "commit", "-q", "-am",
                                "reset"], check=True)
                self._run_once(good)
                done = _events_of(fdir, "task_completed")
                self.assertEqual(len(done), 1)
                self.assertGreaterEqual(
                    done[0]["payload"]["wall_seconds"], self.SLEEP)
                self._assert_valid(fdir)
            finally:
                os.chdir(cwd)

    def test_helper_never_raises(self):
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "nope.jsonl"
            self.assertEqual(
                loop.unit_wall_seconds(missing, "X/T01", 0, []), 0.0)
            bad = Path(tmp) / "bad.jsonl"
            bad.write_text("not json\n")
            self.assertGreaterEqual(
                loop.unit_wall_seconds(bad, "X/T01", 0, [
                    loop.build_event("task_started", "X/T01",
                                     {"re_arm_count": 0})]), 0.0)

    def test_broad_run_and_judged_durations(self):
        from tests.test_judge_close_path import (
            JudgeClosePathCase, _events, _judge_output)

        sleep = self.SLEEP

        class Case(JudgeClosePathCase):
            def runTest(self):
                with integration_workspace() as root:
                    os.chdir(root)
                    fdir = self._write_feature(
                        root, "FEAT-2026-9911", close_verdict="met")

                    def runner(prompt, *, timeout=None):
                        time.sleep(sleep)
                        return _judge_output("met"), None

                    self._install_stubs(fdir, "met", runner)

                    def broad(gate_file, feature_dir, cfg=None):
                        time.sleep(sleep)
                        return True, [], True

                    self._patch("gate_broad_run_check", broad)
                    self._run()
                    self.fdir = fdir
                    self.judged = _events(fdir, "judged")
                    self.broad = _events(fdir, "broad_run_result")
                    self.done = _events(fdir, "task_completed")
                    self.text = (fdir / "events.jsonl").read_text()
                    self.fdir_name = fdir.name

        case = Case()
        case.setUp()
        try:
            case.runTest()
        finally:
            case.tearDown()
        for evts, key in ((case.judged, "duration_seconds"),
                          (case.broad, "duration_seconds")):
            self.assertEqual(len(evts), 1)
            value = evts[0]["payload"][key]
            self.assertGreaterEqual(value, sleep * 0.9)
            self.assertLess(value, sleep + 5)
        self.assertGreaterEqual(case.done[0]["payload"]["wall_seconds"], 0)
        ve, validator = self._pin_validator()
        for n, raw in enumerate(case.text.splitlines()):
            if raw.strip():
                self.assertEqual(ve.validate_line(validator, "t", n, raw), [],
                                 raw)


if __name__ == "__main__":
    unittest.main()
