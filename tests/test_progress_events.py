#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`progress_events` (FEAT-LOOP-2026-0262/T09): the project's event command
never fails, slows or changes a run.

Unit-level, with a fake runner (and a fake clock where a bound is asserted),
plus `loop.run()` with a failing, missing and hung command compared with a run
that has no `event_command`. The real-driver sequence of events is
`tests/test_progress_push_contract.py`'s `TestEventCommand`.
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import shlex
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import progress_events

from tests._loop_loader import REPO_ROOT, load_loop
from tests._workspace import integration_workspace, write_stub_deliverable
from tests.test_status_contract import VERDICT_MODULES
from tests.test_status_plan_contract import _commit, write_three_gate_feature

loop = load_loop()


class _Runner:
    """Records each delivery; blocks on `gate` while `hold` is set."""

    def __init__(self, hold=False, result=0):
        self.calls = []
        self.started = threading.Event()
        self.gate = threading.Event()
        if not hold:
            self.gate.set()
        self.result = result
        self.lock = threading.Lock()

    def __call__(self, argv, env, timeout):
        with self.lock:
            self.calls.append((list(argv), dict(env), timeout))
        self.started.set()
        self.gate.wait(30)
        if isinstance(self.result, BaseException):
            raise self.result
        return self.result

    def events(self):
        with self.lock:
            return [(env["SPECFUSE_EVENT"], env["SPECFUSE_WORK_UNIT"])
                    for _, env, _ in self.calls]


class _DispatcherCase(unittest.TestCase):
    """Each test gets its own dispatcher in place of the module's."""

    def use(self, runner, clock=None):
        dispatcher = progress_events._Dispatcher(runner=runner, clock=clock)
        patcher = mock.patch.object(progress_events, "_dispatcher", dispatcher)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(runner.gate.set)
        return dispatcher

    def emit(self, event, unit="F/T01", **fields):
        progress_events.emit(event, command="notify --x", work_unit=unit,
                             **fields)

    def wait_calls(self, runner, count, seconds=5.0):
        deadline = time.monotonic() + seconds
        while len(runner.calls) < count and time.monotonic() < deadline:
            time.sleep(0.01)
        self.assertGreaterEqual(len(runner.calls), count, runner.calls)


class TestEnvironment(_DispatcherCase):

    def test_argument_list_and_environment(self):
        runner = _Runner()
        self.use(runner)
        progress_events.emit(
            "unit_started", command="notify-me --flag 'two words'",
            feature="F", run_id="F@1-2", work_unit="F/T01", attempt=1,
            gate=2, status_file="/abs/work/STATUS.json",
            halt_at={"gate": 2, "kind": "gate_end", "units_left": 3,
                     "needs_person": True, "unit": None},
            message="line one\nline two\x1b[0m")
        self.assertTrue(progress_events.drain(5))
        argv, env, timeout = runner.calls[0]
        self.assertEqual(argv, ["notify-me", "--flag", "two words",
                                "unit_started"])
        self.assertEqual(timeout, progress_events.EVENT_TIMEOUT_SECONDS)
        self.assertEqual(env, {
            "SPECFUSE_EVENT": "unit_started", "SPECFUSE_FEATURE": "F",
            "SPECFUSE_RUN_ID": "F@1-2", "SPECFUSE_WORK_UNIT": "F/T01",
            "SPECFUSE_ATTEMPT": "1", "SPECFUSE_GATE": "2",
            "SPECFUSE_STATUS_FILE": "/abs/work/STATUS.json",
            "SPECFUSE_HALT_GATE": "2", "SPECFUSE_HALT_KIND": "gate_end",
            "SPECFUSE_UNITS_LEFT": "3", "SPECFUSE_NEEDS_PERSON": "true",
            "SPECFUSE_MESSAGE": "line one line two [0m",
        })
        self.assertEqual(set(env), set(progress_events.ENV_KEYS))

    def test_absent_values_are_empty_never_none(self):
        runner = _Runner()
        self.use(runner)
        for needs, expected in ((None, ""), (False, "false"), (True, "true")):
            progress_events.emit(
                "gate_reached", command="x", feature="F", work_unit=None,
                halt_at={"gate": None, "kind": "done", "units_left": 0,
                         "needs_person": needs})
            progress_events.drain(5)
            env = runner.calls[-1][1]
            self.assertEqual(env["SPECFUSE_NEEDS_PERSON"], expected)
            self.assertEqual(env["SPECFUSE_HALT_GATE"], "")
            self.assertEqual(env["SPECFUSE_UNITS_LEFT"], "0")
            self.assertEqual(env["SPECFUSE_WORK_UNIT"], "")
            self.assertNotIn("None", env.values())
        progress_events.emit("unit_started", command="x", halt_at=None)
        progress_events.drain(5)
        env = runner.calls[-1][1]
        self.assertEqual(env["SPECFUSE_HALT_KIND"], "")
        self.assertNotIn("SPECFUSE_STOP_REASON", env)

    def test_stop_carries_the_stop_reason(self):
        runner = _Runner()
        self.use(runner)
        progress_events.emit("stop", command="x", stop_reason="halted")
        progress_events.drain(5)
        self.assertEqual(runner.calls[0][1]["SPECFUSE_STOP_REASON"], "halted")

    def test_no_command_queues_nothing(self):
        runner = _Runner()
        dispatcher = self.use(runner)
        for command in (None, "", "   ", 3):
            progress_events.emit("unit_started", command=command)
        self.assertEqual(dispatcher.queue, [])
        self.assertIsNone(dispatcher.worker)

    def test_unbalanced_quote_is_logged_not_raised(self):
        runner = _Runner()
        self.use(runner)
        with self.assertLogs(progress_events.logger, "WARNING") as logs:
            progress_events.emit("unit_started", command="echo 'x tok3n")
        self.assertEqual(runner.calls, [])
        self.assertNotIn("tok3n", "\n".join(logs.output))


class TestNeverSlows(_DispatcherCase):

    def test_emit_returns_fast_while_a_command_runs(self):
        runner = _Runner(hold=True)
        self.use(runner)
        self.emit("unit_started")
        self.assertTrue(runner.started.wait(5))
        for event in ("unit_completed", "gate_reached", "retry"):
            started = time.monotonic()
            self.emit(event)
            self.assertLess(time.monotonic() - started, 0.05, event)
        runner.gate.set()
        self.assertTrue(progress_events.drain(5))
        self.assertEqual([e for e, _ in runner.events()],
                         ["unit_started", "unit_completed", "gate_reached",
                          "retry"])

    def test_emit_starts_no_process_on_the_caller_thread(self):
        caller = threading.current_thread()
        threads = []

        def runner(argv, env, timeout):
            threads.append(threading.current_thread())
            return 0

        runner.gate = threading.Event()
        self.use(runner)
        with mock.patch.object(subprocess, "run",
                               side_effect=AssertionError("ran")), \
                mock.patch.object(subprocess, "Popen",
                                  side_effect=AssertionError("ran")):
            self.emit("unit_started")
        self.assertTrue(progress_events.drain(5))
        self.assertEqual(len(threads), 1)
        self.assertIsNot(threads[0], caller)

    def test_failures_are_logged_with_type_or_code_only(self):
        for result, expected in (
            (3, "exited 3"),
            (FileNotFoundError("secret-token-cmd"), "FileNotFoundError"),
            (subprocess.TimeoutExpired("secret-token-cmd", 10), "timed out"),
        ):
            with self.subTest(expected):
                runner = _Runner(result=result)
                self.use(runner)
                with self.assertLogs(progress_events.logger,
                                     "WARNING") as logs:
                    self.emit("unit_started")
                    self.assertTrue(progress_events.drain(5))
                text = "\n".join(logs.output)
                self.assertIn(expected, text)
                self.assertNotIn("secret-token", text)

    def test_a_hung_command_is_killed_and_the_next_event_runs(self):
        """The real runner: a command sleeping past the timeout is killed."""
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "ran"
            script = Path(tmp) / "cmd.py"
            script.write_text(
                "import sys, time, pathlib\n"
                "if sys.argv[-1] == 'unit_started':\n"
                "    time.sleep(30)\n"
                "pathlib.Path(sys.argv[1]).write_text(sys.argv[-1])\n")
            command = shlex.join([sys.executable, str(script), str(marker)])
            dispatcher = progress_events._Dispatcher()
            with mock.patch.object(progress_events, "_dispatcher",
                                   dispatcher), \
                    mock.patch.object(progress_events,
                                      "EVENT_TIMEOUT_SECONDS", 1), \
                    self.assertLogs(progress_events.logger, "WARNING") as logs:
                started = time.monotonic()
                progress_events.emit("unit_started", command=command)
                progress_events.emit("unit_completed", command=command)
                self.assertTrue(progress_events.drain(10))
                elapsed = time.monotonic() - started
            self.assertLess(elapsed, 8)
            self.assertEqual(marker.read_text(), "unit_completed")
            self.assertIn("timed out on unit_started", "\n".join(logs.output))


class TestCoalescing(_DispatcherCase):

    def _held(self):
        runner = _Runner(hold=True)
        dispatcher = self.use(runner)
        self.emit("unit_started", unit="F/T00")
        self.assertTrue(runner.started.wait(5))
        return runner, dispatcher

    def queued(self, dispatcher):
        with dispatcher.cond:
            return [(q.event, q.unit, q.env["SPECFUSE_MESSAGE"])
                    for q in dispatcher.queue]

    def test_same_type_same_unit_is_replaced_by_the_newer(self):
        runner, dispatcher = self._held()
        self.emit("retry", message="attempt 2")
        self.emit("unit_completed", unit="F/T09")
        self.emit("retry", message="attempt 3")
        self.assertEqual(self.queued(dispatcher), [
            ("unit_completed", "F/T09", ""),
            ("retry", "F/T01", "attempt 3"),
        ])
        runner.gate.set()
        self.assertTrue(progress_events.drain(5))
        self.assertEqual(runner.events(), [
            ("unit_started", "F/T00"), ("unit_completed", "F/T09"),
            ("retry", "F/T01")])

    def test_other_units_and_other_types_are_kept(self):
        _, dispatcher = self._held()
        self.emit("retry", unit="F/T01")
        self.emit("retry", unit="F/T02")
        self.emit("unit_completed", unit="F/T01")
        self.assertEqual([(e, u) for e, u, _ in self.queued(dispatcher)], [
            ("retry", "F/T01"), ("retry", "F/T02"),
            ("unit_completed", "F/T01")])

    def test_blocked_gate_reached_and_stop_are_never_coalesced(self):
        _, dispatcher = self._held()
        for event in ("unit_blocked", "gate_reached", "stop"):
            self.emit(event, unit="F/T01", message="first")
            self.emit(event, unit="F/T01", message="second")
        self.assertEqual(
            [(e, m) for e, _, m in self.queued(dispatcher)], [
                ("unit_blocked", "first"), ("unit_blocked", "second"),
                ("gate_reached", "first"), ("gate_reached", "second"),
                ("stop", "first"), ("stop", "second")])

    def test_past_the_cap_the_oldest_droppable_goes_and_is_counted(self):
        _, dispatcher = self._held()
        self.emit("gate_reached", unit="")
        for i in range(progress_events.MAX_QUEUED - 1):   # the cap, full
            self.emit("unit_started", unit=f"F/T{i:02d}")
        with self.assertLogs(progress_events.logger, "WARNING") as logs:
            self.emit("unit_started", unit="F/T99")
            self.emit("stop", unit="")
        queued = self.queued(dispatcher)
        self.assertEqual(len(queued), progress_events.MAX_QUEUED)
        self.assertEqual(queued[0][:2], ("gate_reached", ""))
        self.assertNotIn(("unit_started", "F/T00"),
                         [q[:2] for q in queued])
        self.assertNotIn(("unit_started", "F/T01"),
                         [q[:2] for q in queued])
        self.assertEqual(queued[-1][:2], ("stop", ""))
        self.assertEqual(dispatcher.dropped, 2)
        self.assertIn("2 event(s) dropped", logs.output[-1])

    def test_kept_events_survive_a_queue_of_only_kept_events(self):
        _, dispatcher = self._held()
        for i in range(progress_events.MAX_QUEUED + 5):
            self.emit("unit_blocked", unit=f"F/T{i:02d}")
        self.assertEqual(len(self.queued(dispatcher)),
                         progress_events.MAX_QUEUED + 5)
        self.assertEqual(dispatcher.dropped, 0)


class _FakeClock:
    """Each reading moves time on by *step* seconds."""

    def __init__(self, step):
        self.now = 0.0
        self.step = step

    def __call__(self):
        self.now += self.step
        return self.now


class TestDrain(_DispatcherCase):

    def test_empty_queue_returns_at_once(self):
        self.use(_Runner())
        started = time.monotonic()
        self.assertTrue(progress_events.drain(5))
        self.assertLess(time.monotonic() - started, 0.05)

    def _hung(self, queued):
        runner = _Runner(hold=True)
        clock = _FakeClock(0.5)
        self.use(runner, clock)
        self.emit("unit_started", unit="F/T00")
        self.assertTrue(runner.started.wait(5))
        for i in range(queued):
            self.emit("unit_blocked", unit=f"F/T{i + 1:02d}")
        return clock

    def test_one_hung_event_waits_its_timeout_plus_one(self):
        clock = self._hung(0)
        start = clock.now
        with self.assertLogs(progress_events.logger, "WARNING"):
            self.assertFalse(progress_events.drain())
        waited = clock.now - start
        bound = progress_events.EVENT_TIMEOUT_SECONDS + 1
        self.assertGreaterEqual(waited, bound)
        self.assertLessEqual(waited, bound + 1.0)

    def test_many_events_never_wait_more_than_twice_the_timeout(self):
        clock = self._hung(5)
        start = clock.now
        with self.assertLogs(progress_events.logger, "WARNING"):
            self.assertFalse(progress_events.drain())
        waited = clock.now - start
        bound = 2 * progress_events.EVENT_TIMEOUT_SECONDS
        self.assertGreaterEqual(waited, bound)
        self.assertLessEqual(waited, bound + 1.0)

    def test_a_shorter_timeout_argument_wins(self):
        clock = self._hung(0)
        start = clock.now
        with self.assertLogs(progress_events.logger, "WARNING"):
            self.assertFalse(progress_events.drain(3))
        self.assertLessEqual(clock.now - start, 4.0)

    def test_real_time_bound_with_a_hung_command(self):
        runner = _Runner(hold=True)
        self.use(runner)
        with mock.patch.object(progress_events, "EVENT_TIMEOUT_SECONDS", 0.2):
            self.emit("unit_started")
            self.emit("stop", unit="")
            self.assertTrue(runner.started.wait(5))
            started = time.monotonic()
            with self.assertLogs(progress_events.logger, "WARNING"):
                self.assertFalse(progress_events.drain())
            self.assertLess(time.monotonic() - started, 1.0)

    def test_a_delivered_queue_drains_true(self):
        runner = _Runner()
        self.use(runner)
        for event in progress_events.EVENTS:
            self.emit(event)
        self.assertTrue(progress_events.drain(5))
        self.assertEqual([e for e, _ in runner.events()],
                         list(progress_events.EVENTS))


def _shape(events_path: Path) -> list:
    """`events.jsonl` without its timestamps and values: types, correlation
    ids and payload keys, in order."""
    return [(e["event_type"], e["correlation_id"], list(e["payload"]))
            for e in (json.loads(ln) for ln in
                      events_path.read_text().splitlines() if ln)]


class TestNeverChangesARun(unittest.TestCase):
    """AC3: a failing, missing or hung command leaves `loop.run()`'s return
    code and `events.jsonl` as with no `event_command`."""

    def setUp(self):
        self._cwd = os.getcwd()

    def tearDown(self):
        os.chdir(self._cwd)

    def _run(self, command):
        with integration_workspace() as root:
            fdir = write_three_gate_feature(root, "review")
            if command is not None:
                (root / ".specfuse/agent-policy.yml").write_text(
                    f"escalation:\n  event_command: {json.dumps(command)}\n")
                _commit(root, "policy")
            before = len((fdir / "events.jsonl").read_text().splitlines()) \
                if (fdir / "events.jsonl").exists() else 0
            os.chdir(root)

            def session(wu, failure_note="", cost_tracking=True):
                write_stub_deliverable(wu)
                return "```result\nstatus: complete\n```\n"

            with mock.patch.object(loop, "dispatch", session), \
                    contextlib.redirect_stdout(io.StringIO()):
                rc = loop.run(None, dry_run=False, no_baseline_probe=True)
            shape = _shape(fdir / "events.jsonl")[before:]
            progress_events.drain()
            os.chdir(self._cwd)
        return rc, shape

    def test_failing_missing_and_hung_commands(self):
        python = shlex.quote(sys.executable)
        baseline = self._run(None)
        self.assertEqual(baseline[0], 0)
        for label, command in (
            ("exits 3", f"{python} -c 'raise SystemExit(3)'"),
            ("missing", "specfuse-no-such-event-program-fixture"),
            ("hung", f"{python} -c 'import time; time.sleep(30)'"),
        ):
            with self.subTest(label), \
                    mock.patch.object(progress_events,
                                      "EVENT_TIMEOUT_SECONDS", 1), \
                    self.assertLogs(progress_events.logger, "WARNING"):
                self.assertEqual(self._run(command), baseline, label)


class TestReportOnly(unittest.TestCase):
    """No verdict module imports `progress_events` (`TestReportOnly` in
    `tests/test_status_contract.py`, extended to the new module)."""

    @staticmethod
    def _imports(tree) -> list:
        found = []
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                found += [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                found += [node.module or ""] + [a.name for a in node.names]
        return [m.split(".")[-1] for m in found]

    def test_no_verdict_module_imports_progress_events(self):
        for name in VERDICT_MODULES:
            path = REPO_ROOT / "specfuse" / "loop" / f"{name}.py"
            if not path.is_file():
                continue
            tree = ast.parse(path.read_text(encoding="utf-8"))
            self.assertNotIn("progress_events", self._imports(tree), name)

    def test_positive_control_detects_an_import(self):
        self.assertIn("progress_events", self._imports(
            ast.parse("from . import progress_events")))
        self.assertIn("progress_events", self._imports(
            ast.parse("from specfuse.loop.progress_events import emit")))

    def test_nothing_is_written_to_the_event_log_or_status(self):
        source = Path(progress_events.__file__).read_text(encoding="utf-8")
        for text in ("write_text", "write_bytes", "open(", "flush_events",
                     "write_status"):
            self.assertNotIn(text, source)


if __name__ == "__main__":
    unittest.main()
