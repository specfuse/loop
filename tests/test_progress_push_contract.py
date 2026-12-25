#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Gate 3 oracle for FEAT-LOOP-2026-0262: a coordinator hears about a run as
it happens.

One class per clause owner. `TestHaltAtDuringAttempt` (T08) samples
STATUS.json from inside a running attempt; `TestEventCommand` (T09) runs the
project's event command through `loop.main()`; the other classes are
placeholders skipped by owner until their unit removes the skip (a skip surviving to the
gate close is a hollow oracle).
"""

from __future__ import annotations

import ast
import contextlib
import io
import json
import os
import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import progress, progress_events, stop_rules

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace, write_stub_deliverable
from tests.test_run_progress import _blocked_session
from tests.test_status_plan_contract import (
    FID, _commit, _literal_comparisons, seed_completions,
    write_three_gate_feature,
)

loop = load_loop()

GATE2 = ("T11", "T12")


class TestHaltAtDuringAttempt(unittest.TestCase):
    """Clause 1 (T08): while an attempt runs, `halt_at` says where the run
    stops if every remaining unit passes, and `eta` is not null."""

    def setUp(self):
        self._cwd = os.getcwd()
        self.samples = []   # (running unit, STATUS.json read in-session)

    def tearDown(self):
        os.chdir(self._cwd)

    def _session(self, wu, failure_note="", cost_tracking=True):
        """A stub agent session: reads `work/STATUS.json` while its unit is
        `in_progress`, then returns a passing result."""
        tnn = wu.wu_id.split("/")[-1]
        status_path = progress.status_path(self.fdir)
        self.samples.append(
            (tnn, json.loads(status_path.read_text(encoding="utf-8"))))
        write_stub_deliverable(wu)
        return "```result\nstatus: complete\n```\n"

    def test_halt_at_and_eta_sampled_inside_each_attempt(self):
        with integration_workspace() as root:
            self.fdir = write_three_gate_feature(root, "review")
            seed_completions(self.fdir, 5)
            _commit(root, "history")
            os.chdir(root)
            with mock.patch.object(loop, "dispatch", self._session), \
                    contextlib.redirect_stdout(io.StringIO()):
                rc = loop.run(None, dry_run=False, no_baseline_probe=True)
            self.assertEqual(rc, 0)
            self.assertEqual([t for t, _ in self.samples], list(GATE2))
            done_before = set()
            for tnn, status in self.samples:
                halt = status["halt_at"]
                self.assertEqual(
                    {k: halt[k] for k in ("gate", "kind", "arms_next",
                                          "needs_person")},
                    {"gate": 2, "kind": "gate_end", "arms_next": False,
                     "needs_person": True},
                    f"sampled during {tnn}")
                # Units not yet done, the running one included.
                not_done = [t for t in GATE2 if t not in done_before]
                self.assertEqual(halt["units_left"], len(not_done),
                                 f"sampled during {tnn}")
                eta = status["eta"]
                self.assertIsNotNone(eta, f"sampled during {tnn}")
                self.assertEqual(eta["to"], "gate 2")
                units = {u["id"]: u["status"]
                         for u in status["plan"]["gates"][1]["units"]}
                self.assertEqual(units[f"{FID}/{tnn}"], "in_progress")
                done_before.add(tnn)


# Appends its argv and `SPECFUSE_*` environment as one JSON line to argv[1].
_EVENT_STUB = (
    "import json, os, sys\n"
    "seen = {k: v for k, v in os.environ.items() "
    "if k.startswith('SPECFUSE_')}\n"
    "with open(sys.argv[1], 'a') as fh:\n"
    "    fh.write(json.dumps({'argv': sys.argv[1:], 'env': seen}) + '\\n')\n"
)
_HALT_ENV = {"SPECFUSE_HALT_GATE": "gate", "SPECFUSE_HALT_KIND": "kind",
             "SPECFUSE_UNITS_LEFT": "units_left",
             "SPECFUSE_NEEDS_PERSON": "needs_person"}


def _env_value(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


class _EventRun:
    """One `loop.main()` over the real `run()` on `write_three_gate_feature`
    (`review`), with `escalation.event_command` set to `_EVENT_STUB`.
    `notify_stop` (and so `stop`) is called from `main()`, as in
    `tests/test_run_progress.py`'s `_Notified`."""

    def __init__(self, session, *, patches=()):
        self.session_status = []   # (unit, attempt, halt_at read in-session)
        self.gate_status = []      # halt_at read right after each gate write
        with integration_workspace() as root, \
                tempfile.TemporaryDirectory() as outside:
            cwd = os.getcwd()
            os.chdir(root)
            try:
                self._run(root, Path(outside), session, patches)
            finally:
                os.chdir(cwd)

    def _run(self, root, outside, session, patches):
        self.fdir = write_three_gate_feature(root, "review")
        stub = outside / "event_stub.py"
        stub.write_text(_EVENT_STUB)
        calls = outside / "events.jsonl"
        command = shlex.join([sys.executable, str(stub), str(calls)])
        (root / ".specfuse/agent-policy.yml").write_text(
            f"escalation:\n  event_command: {json.dumps(command)}\n")
        _commit(root, "policy")
        status_path = progress.status_path(self.fdir)
        attempts = {}

        def in_session(wu, failure_note="", cost_tracking=True):
            attempts[wu.wu_id] = attempts.get(wu.wu_id, 0) + 1
            status = json.loads(status_path.read_text(encoding="utf-8"))
            self.session_status.append(
                (wu.wu_id, attempts[wu.wu_id], status.get("halt_at")))
            return session(wu, attempts[wu.wu_id])

        real_set_gate = loop.Backend.set_gate

        def set_gate(backend, gate, status):
            real_set_gate(backend, gate, status)
            self.gate_status.append((gate.number, json.loads(
                status_path.read_text(encoding="utf-8")).get("halt_at")))

        out = io.StringIO()
        with contextlib.ExitStack() as stack:
            for patch in (
                mock.patch.object(sys, "argv",
                                  ["specfuse-loop", "--no-baseline-probe"]),
                mock.patch.object(loop, "_reexec_pinned", lambda _a: None),
                mock.patch.object(loop, "auto_sync"),
                mock.patch.object(loop, "dispatch", in_session),
                mock.patch.object(loop.Backend, "set_gate", set_gate),
                contextlib.redirect_stdout(out),
                contextlib.redirect_stderr(out),
                *patches,
            ):
                stack.enter_context(patch)
            self.rc = loop.main()
        self.output = out.getvalue()
        self.calls = ([json.loads(ln) for ln in
                       calls.read_text().splitlines()]
                      if calls.exists() else [])

    def sequence(self):
        return [(c["env"]["SPECFUSE_EVENT"],
                 c["env"]["SPECFUSE_WORK_UNIT"].split("/")[-1])
                for c in self.calls]

    def named(self, event):
        return [c["env"] for c in self.calls
                if c["env"]["SPECFUSE_EVENT"] == event]


def _passing(wu, attempt):
    write_stub_deliverable(wu)
    return "```result\nstatus: complete\n```\n"


def _fails_first_attempt(wu, attempt):
    if attempt == 1:
        return "no result block this time\n"
    return _passing(wu, attempt)


class TestEventCommand(unittest.TestCase):
    """Clause 2 (T09): `escalation.event_command` runs on each run event,
    through the real driver, with `halt_at` copied, not re-derived."""

    def setUp(self):
        self._cwd = os.getcwd()

    def tearDown(self):
        os.chdir(self._cwd)

    def _assert_halt_equal(self, env, halt, label):
        for name, key in _HALT_ENV.items():
            self.assertEqual(env[name], _env_value(halt[key]),
                             f"{label}: {name}")

    def test_passing_gate_sequence_and_halt_at(self):
        seen = _EventRun(_passing)
        self.assertEqual(seen.rc, 0, seen.output)
        self.assertEqual(seen.sequence(), [
            ("unit_started", "T11"), ("unit_completed", "T11"),
            ("unit_started", "T12"), ("unit_completed", "T12"),
            ("gate_reached", ""), ("stop", "T12"),
        ], seen.output)
        for call in seen.calls:
            env = call["env"]
            self.assertEqual(call["argv"][-1], env["SPECFUSE_EVENT"])
            self.assertEqual(env["SPECFUSE_FEATURE"], FID)
            self.assertTrue(env["SPECFUSE_RUN_ID"].startswith(FID + "@"))
            self.assertTrue(os.path.isabs(env["SPECFUSE_STATUS_FILE"]))
            self.assertTrue(env["SPECFUSE_STATUS_FILE"].endswith(
                "work/STATUS.json"))
            self.assertNotIn("None", env.values())
            self.assertNotIn("\n", env["SPECFUSE_MESSAGE"])
        self.assertEqual(len({c["env"]["SPECFUSE_RUN_ID"]
                              for c in seen.calls}), 1)
        gate_reached = seen.named("gate_reached")
        self.assertEqual(gate_reached[0]["SPECFUSE_GATE"], "2")
        stop = seen.named("stop")
        self.assertEqual(stop[0]["SPECFUSE_STOP_REASON"], "awaiting_review")
        for started in seen.named("unit_started"):
            self.assertEqual(started["SPECFUSE_ATTEMPT"], "1")
            self.assertEqual(started["SPECFUSE_GATE"], "2")
            self.assertNotIn("SPECFUSE_STOP_REASON", started)
        # AC2: on unit_started, what the stub session reads in STATUS.json.
        self.assertEqual([u for u, _, _ in seen.session_status],
                         [f"{FID}/T11", f"{FID}/T12"])
        for env, (unit, _, halt) in zip(seen.named("unit_started"),
                                        seen.session_status, strict=True):
            self.assertEqual(env["SPECFUSE_WORK_UNIT"], unit)
            self._assert_halt_equal(env, halt, f"unit_started {unit}")
        # AC2: on gate_reached, STATUS.json right after the gate write.
        gate_halt = [h for g, h in seen.gate_status if g == 2]
        self.assertTrue(gate_halt, seen.output)
        self._assert_halt_equal(gate_reached[0], gate_halt[0], "gate_reached")
        self.assertEqual(gate_reached[0]["SPECFUSE_HALT_KIND"], "gate_end")

    def test_retry_carries_attempt_two(self):
        seen = _EventRun(_fails_first_attempt)
        retries = seen.named("retry")
        self.assertTrue(retries, seen.output)
        self.assertEqual(retries[0]["SPECFUSE_WORK_UNIT"], f"{FID}/T11")
        self.assertEqual(retries[0]["SPECFUSE_ATTEMPT"], "2")
        self.assertEqual(seen.sequence()[:3], [
            ("unit_started", "T11"), ("retry", "T11"),
            ("unit_completed", "T11")], seen.output)

    def test_blocked_unit_then_halted_stop(self):
        seen = _EventRun(lambda wu, attempt: _blocked_session(wu, ""))
        self.assertEqual(seen.sequence(), [
            ("unit_started", "T11"), ("unit_blocked", "T11"),
            ("stop", "T11"),
        ], seen.output)
        self.assertEqual(seen.named("unit_blocked")[0]["SPECFUSE_WORK_UNIT"],
                         f"{FID}/T11")
        self.assertEqual(seen.named("stop")[0]["SPECFUSE_STOP_REASON"],
                         "halted")

    def test_halt_kind_follows_a_patched_next_stop(self):
        """Positive control: the env follows `stop_rules.next_stop`, so it is
        a copy of `halt_at`, not a second derivation."""
        decided = stop_rules.Stop(
            kind=stop_rules.STOP_BUDGET, rc=1, gate=2,
            wu_ids=(f"{FID}/T12",),
            extra={"dispatched": ("a", "b", "c", "d", "e")})
        seen = _EventRun(_passing, patches=(mock.patch.object(
            stop_rules, "next_stop", lambda *a, **k: decided),))
        started = seen.named("unit_started")
        self.assertTrue(started, seen.output)
        for env in started:
            self.assertEqual(env["SPECFUSE_HALT_KIND"], "budget")
            self.assertEqual(env["SPECFUSE_UNITS_LEFT"], "5")
        self.assertEqual(seen.named("gate_reached")[0]["SPECFUSE_HALT_KIND"],
                         "budget")

    def test_no_stop_rules_import_and_no_status_literal(self):
        source = Path(progress_events.__file__).read_text(encoding="utf-8")
        tree = ast.parse(source)
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom):
                names = [node.module or ""] + [a.name for a in node.names]
            else:
                continue
            for name in names:
                self.assertNotEqual(name.split(".")[-1], "stop_rules")
        self.assertEqual(_literal_comparisons(tree, _STATUS_LITERALS), [])

    def test_the_scans_flag_a_planted_import_and_comparison(self):
        planted = ast.parse(
            "from . import stop_rules\n"
            "def f(u):\n    return u.status == 'blocked_human'\n")
        self.assertEqual(_literal_comparisons(planted, _STATUS_LITERALS),
                         ["blocked_human"])
        self.assertIn("stop_rules", [a.name for a in planted.body[0].names])


_STATUS_LITERALS = {
    "draft", "pending", "in_progress", "done", "blocked", "blocked_human",
    "abandoned", "open", "passed", "awaiting_review", "active", "auto",
    "review",
}


class _Out(io.StringIO):
    def isatty(self):
        return False


def _status(**over):
    base = {"feature": FID, "wu_id": f"{FID}/T11", "attempt": 1,
            "phase": "running", "activity": "agent", "gate": None,
            "gates_running": [], "stop_reason": None,
            "halt_at": {"gate": 2}, "plan": {"gates": []},
            "updated_at": "", "elapsed_seconds": 0,
            "eta": {"mid_seconds": 10}}
    base.update(over)
    return base


def _now():
    import datetime as dt
    return dt.datetime.now(dt.timezone.utc).isoformat()


class TestWatchJson(unittest.TestCase):
    """Clause 3 (T10): `--watch --json` prints one JSON line per change."""

    def _watch_during(self, fdir, driver, hb=30.0):
        """Run `progress.watch(json_lines=True)` in a thread, `driver()` in
        this one; returns (rc, stdout lines)."""
        import threading
        buf = _Out()
        result = {}

        def target():
            result["rc"] = progress.watch(fdir, hb, json_lines=True)

        with mock.patch.object(sys, "stdout", buf), \
                mock.patch.object(progress, "_WATCH_POLL_SECONDS", 0.01):
            thread = threading.Thread(target=target)
            thread.start()
            try:
                driver()
            finally:
                thread.join(timeout=30)
        self.assertFalse(thread.is_alive())
        return result["rc"], buf.getvalue().splitlines()

    def test_live_through_a_real_run(self):
        cwd = os.getcwd()
        try:
            with integration_workspace() as root:
                fdir = write_three_gate_feature(root, "review")
                os.chdir(root)
                dispatched = []

                def session(wu, failure_note="", cost_tracking=True):
                    dispatched.append(wu.wu_id)
                    write_stub_deliverable(wu)
                    return "```result\nstatus: complete\n```\n"

                def drive():
                    quiet = io.StringIO()
                    with mock.patch.object(loop, "dispatch", session), \
                            mock.patch.object(
                                sys, "argv",
                                ["specfuse-loop", "--no-baseline-probe"]), \
                            mock.patch.object(
                                loop, "_reexec_pinned", lambda _a: None), \
                            mock.patch.object(loop, "auto_sync"), \
                            contextlib.redirect_stdout(quiet), \
                            contextlib.redirect_stderr(quiet):
                        loop.main()

                # The watcher needs the file to exist when it first looks.
                progress.write_status(fdir, _status(phase="starting"))
                rc, lines = self._watch_during(fdir, drive)
        finally:
            os.chdir(cwd)
        self.assertEqual(rc, 0)
        objs = [json.loads(line) for line in lines]
        for obj in objs:
            self.assertEqual(set(obj), {"status", "stale", "age_seconds"})
        seen = []
        for obj in objs:
            wu = obj["status"].get("wu_id")
            if wu and wu in dispatched and wu not in seen:
                seen.append(wu)
        self.assertEqual(seen, dispatched)
        self.assertTrue(dispatched)
        self.assertEqual(objs[-1]["status"]["phase"], "stopped")
        self.assertTrue(objs[-1]["status"]["stop_reason"])

    def test_no_line_per_beat(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp)

            def drive():
                import time
                time.sleep(0.1)
                for i in range(10):
                    progress.write_status(fdir, _status(
                        updated_at=_now(), elapsed_seconds=i + 1,
                        eta={"mid_seconds": 10 - i}))
                    time.sleep(0.05)
                progress.write_status(fdir, _status(
                    updated_at=_now(), halt_at={"gate": 3}))
                time.sleep(0.1)
                progress.write_status(fdir, _status(
                    phase="stopped", updated_at=_now(), halt_at={"gate": 3},
                    stop_reason="gate_end"))

            (fdir / "work").mkdir()
            progress.write_status(fdir, _status(updated_at=_now()))
            rc, lines = self._watch_during(fdir, drive)
        self.assertEqual(rc, 0)
        halts = [json.loads(ln)["status"]["halt_at"]["gate"] for ln in lines]
        # first status, halt_at change (positive control), stopped
        self.assertEqual(halts, [2, 3, 3])
        self.assertEqual(len(lines), 3)

    def test_stale_then_fresh(self):
        import datetime as dt
        import time
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp)
            (fdir / "work").mkdir()
            old = (dt.datetime.now(dt.timezone.utc)
                   - dt.timedelta(seconds=100)).isoformat()
            progress.write_status(fdir, _status(updated_at=old))

            def drive():
                time.sleep(0.2)
                progress.write_status(fdir, _status(updated_at=_now()))
                time.sleep(0.2)
                progress.write_status(fdir, _status(
                    phase="stopped", updated_at=_now(), stop_reason="x"))

            rc, lines = self._watch_during(fdir, drive, hb=1.0)
        self.assertEqual(rc, 0)
        objs = [json.loads(ln) for ln in lines]
        self.assertEqual([o["stale"] for o in objs], [True, False, False])
        self.assertGreater(objs[0]["age_seconds"], 3)

    def test_no_status_file_exits_1_with_empty_stdout(self):
        buf, err = _Out(), io.StringIO()
        with tempfile.TemporaryDirectory() as tmp, \
                mock.patch.object(sys, "stdout", buf), \
                mock.patch.object(sys, "stderr", err):
            rc = progress.watch(Path(tmp), 30.0, json_lines=True)
        self.assertEqual(rc, 1)
        self.assertEqual(buf.getvalue(), "")
        self.assertIn("No status file", err.getvalue())

    def test_json_without_watch_exits_2(self):
        err = io.StringIO()
        with mock.patch.object(sys, "argv", ["specfuse-loop", "--json"]), \
                mock.patch.object(sys, "stderr", err), \
                self.assertRaises(SystemExit) as ctx:
            loop.main()
        self.assertEqual(ctx.exception.code, 2)
        self.assertIn("--watch", err.getvalue())


class TestHerdrWithoutTty(unittest.TestCase):
    """T11: a driver with no terminal says so once, and writes nothing else."""

    def setUp(self):
        from specfuse.loop import herdr
        self.herdr = herdr
        herdr.reset()
        self.addCleanup(herdr.reset)

    @staticmethod
    def _raise():
        raise OSError("no tty")

    def _report(self, env, opener=None):
        err = io.StringIO()
        with mock.patch.object(sys, "stderr", err):
            first = self.herdr.report("working", env=env,
                                      opener=opener or self._raise)
            second = self.herdr.report("working", env=env,
                                       opener=opener or self._raise)
        return first, second, err.getvalue()

    def test_hint_once_when_terminal_id_set(self):
        first, second, err = self._report({"HC_TERMINAL_ID": "t1"})
        self.assertFalse(first)
        self.assertFalse(second)
        self.assertEqual(err, self.herdr.NO_TTY_HINT + "\n")
        self.assertEqual(err.count("no terminal"), 1)

    def test_working_tty_no_hint_and_bytes_unchanged(self):
        sink = []

        class _T(io.StringIO):
            def close(inner):
                sink.append(inner.getvalue())
                super().close()

        first, _second, err = self._report(
            {"HC_TERMINAL_ID": "t1"}, opener=lambda: _T())
        self.assertTrue(first)
        self.assertEqual(err, "")
        self.assertEqual(sink, [self.herdr.sequence("working")])

    def test_forced_without_terminal_id_no_hint(self):
        _f, _s, err = self._report({"SPECFUSE_HERDR": "1"})
        self.assertEqual(err, "")

    def test_other_owner_no_hint(self):
        other = str(os.getpid() + 1)
        _f, _s, err = self._report(
            {"HC_TERMINAL_ID": "t1", "SPECFUSE_HERDR_OWNER": other})
        self.assertEqual(err, "")


if __name__ == "__main__":
    unittest.main()
