#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Feature oracle for FEAT-LOOP-2026-0271 — a unit's recorded cost covers every attempt.

Each class asserts one clause of GATE-01.md against a fixture repository built
with `integration_workspace`. Nothing dispatches a real agent session: a "dead
driver process" is simulated by writing the events it would have flushed
(`task_started`, then `attempt_outcome`s and no outcome that records cost) into
the fixture's `events.jsonl` before `loop.run`.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specfuse.loop.rearm import rearm
from tests._loop_loader import load_loop
from tests._workspace import with_deliverable
from tests.test_driver_integration import (
    integration_workspace,
    write_minimal_feature,
    _read_frontmatter,
    _read_events,
)

loop = load_loop()

FEATURE = "FEAT-2026-9271"
WU = f"{FEATURE}/T01"


def _event(event_type: str, payload: dict, when: dt.datetime) -> dict:
    return {
        "timestamp": when.isoformat(),
        "correlation_id": WU,
        "event_type": event_type,
        "source": "driver",
        "source_version": "0.0.0",
        "payload": payload,
    }


def _dead_attempt(cost: float, when: dt.datetime, attempt: int = 1) -> dict:
    """The `attempt_outcome` a driver process flushed before it died."""
    return _event("attempt_outcome", {
        "attempt": attempt,
        "outcome": "verification_failed",
        "duration_seconds": 30.0,
        "cost_usd": cost,
        "input_tokens": 1000,
        "output_tokens": 500,
        "model": "sonnet",
        "effort": "high",
        "re_arm_count": 0,
    }, when)


def _write_verification_yml(root: Path) -> None:
    (root / ".specfuse/verification.yml").write_text(
        "cost_tracking: true\n"
        "code:\n  - name: noop\n    command: \"true\"\n"
        "doc:\n  - name: noop\n    command: \"true\"\n"
        "plannext:\n  - name: noop\n    command: \"true\"\n"
    )
    subprocess.run(["git", "-C", str(root), "add", ".specfuse/verification.yml"],
                   check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m",
                    "cost_tracking config"], check=True)


def _seed_events(root: Path, fdir: Path, events: list[dict]) -> None:
    """Write the dead process's events and commit them, so the tree stays clean."""
    path = fdir / "events.jsonl"
    with path.open("a") as fh:
        for evt in events:
            fh.write(json.dumps(evt) + "\n")
    subprocess.run(["git", "-C", str(root), "add", str(path)], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m",
                    "dead process events"], check=True)


class _OracleCase(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._patches = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._patches:
            setattr(loop, name, original)

    def _patch(self, name: str, replacement):
        self._patches.append((name, getattr(loop, name)))
        if name == "dispatch":
            replacement = with_deliverable(replacement)
        setattr(loop, name, replacement)

    def _run_unit(self, root: Path, dispatch_costs: list[float],
                  dead: list[dict]) -> tuple[dict, dict]:
        """Run T01 to `task_completed`; return (its payload, its frontmatter).

        `dispatch_costs` is what each dispatched attempt costs; every attempt
        but the last fails verification.
        """
        os.chdir(root)
        _write_verification_yml(root)
        fdir = write_minimal_feature(root, FEATURE, "cost-oracle",
                                     "feat/cost-oracle", [(WU, "implementation",
                                                           "pending")])
        if dead:
            _seed_events(root, fdir, dead)
        calls = {"n": 0}

        def fake_dispatch(wu, failure_note, cost_tracking=True):
            cost = dispatch_costs[min(calls["n"], len(dispatch_costs) - 1)]
            calls["n"] += 1
            return ("(stub)\n", {"cost_usd": cost, "input_tokens": 100,
                                 "output_tokens": 50})

        self._patch("dispatch", fake_dispatch)
        self._patch("verify", lambda wu, fd, cfg=None: (
            calls["n"] >= len(dispatch_costs), "(x)"))
        self.assertEqual(loop.run(None, dry_run=False), 0)

        completed = [e for e in _read_events(fdir / "events.jsonl")
                     if e["event_type"] == "task_completed"
                     and e["correlation_id"] == WU]
        self.assertEqual(len(completed), 1)
        return completed[0]["payload"], _read_frontmatter(fdir / "WU-T01.md")


class DeadProcessCostRecoveredTest(_OracleCase):
    """Clause 1 — a dead process's attempts are counted (T01)."""

    def test_dead_attempt_counts_in_task_completed(self):
        past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)
        with integration_workspace() as root:
            payload, fm = self._run_unit(
                root, [1.03], [_dead_attempt(0.72, past)])
        self.assertAlmostEqual(payload["cost_usd"], 1.75, places=6)
        self.assertAlmostEqual(payload["cumulative_cost_usd"], 1.75, places=6)
        self.assertAlmostEqual(payload["last_attempt_cost_usd"], 1.03, places=6)
        self.assertAlmostEqual(payload["recovered_cost_usd"], 0.72, places=6)
        self.assertEqual(len(payload["recovered_attempts"]), 1)
        self.assertAlmostEqual(
            payload["recovered_attempts"][0]["cost_usd"], 0.72, places=6)
        self.assertAlmostEqual(float(fm["cost_usd"]), 1.75, places=6)
        self.assertIn("cost_settled_through", fm)

    def test_unit_without_dead_attempt_recovers_nothing(self):
        with integration_workspace() as root:
            payload, _fm = self._run_unit(root, [0.40, 0.10], [])
        self.assertAlmostEqual(payload["cost_usd"], 0.50, places=6)
        self.assertAlmostEqual(payload["last_attempt_cost_usd"], 0.10, places=6)
        self.assertEqual(payload["recovered_cost_usd"], 0.0)
        self.assertEqual(payload["recovered_attempts"], [])


class _Died(BaseException):
    """Stands in for a driver process ending mid-dispatch."""


_BLOCKED = "```result\nstatus: blocked\nblocked_reason: needs a human\n```\n"


class _CycleCase(_OracleCase):
    """A one-unit feature driven through several `loop.run` processes.

    Each `_process` call is one driver run. Its script says what each dispatch
    does: "pass", "fail", "block" or "die". Only dispatches that reach an
    `attempt_outcome` cost anything.
    """

    def _build(self, root: Path) -> Path:
        os.chdir(root)
        _write_verification_yml(root)
        self.fdir = write_minimal_feature(
            root, FEATURE, "cost-oracle", "feat/cost-oracle",
            [(WU, "implementation", "pending")])
        return self.fdir

    def _process(self, script: list[tuple[str, float]]) -> None:
        steps = list(script)
        state = {"verdict": True}

        def fake_dispatch(wu, failure_note, cost_tracking=True):
            if wu.body.startswith(loop._REPLAN_BRIEF_MARKER):
                return "Re-planned body.\n", None
            if wu.wu_id != WU:
                raise _Died()  # the closing units are not under test
            action, cost = steps.pop(0)
            if action == "die":
                raise _Died()
            state["verdict"] = action == "pass"
            text = _BLOCKED if action == "block" else "(stub)\n"
            return (text, {"cost_usd": cost, "input_tokens": 100,
                           "output_tokens": 50})

        if not self._patches:
            self._patch("dispatch", fake_dispatch)
            self._patch("verify", lambda wu, fd, cfg=None: (
                self._state["verdict"], "(x)"))
        else:
            loop.dispatch = with_deliverable(fake_dispatch)
        self._state = state
        try:
            loop.run(None, dry_run=False)
        except _Died:
            self._restore_after_death()
        self.assertEqual(steps, [], "the process did not dispatch every step")

    def _restore_after_death(self) -> None:
        """What an operator does before the next run accepts the tree: drop
        the dead session's files and uncommitted edits, keeping `events.jsonl`."""
        events = self.fdir / "events.jsonl"
        kept = events.read_text() if events.exists() else ""
        subprocess.run(["git", "checkout", "-q", "--", str(self.fdir)],
                       check=True)
        subprocess.run(["git", "clean", "-qfd", "--", str(self.fdir), "src"],
                       check=True)
        events.write_text(kept)
        subprocess.run(["git", "add", str(events)], check=True)
        subprocess.run(["git", "commit", "-q", "--allow-empty", "-m",
                        "events"], check=True)

    def _rearm(self) -> None:
        path = self.fdir / "WU-T01.md"
        rearm(path, "retry")
        subprocess.run(["git", "add", str(path)], check=True)
        subprocess.run(["git", "commit", "-q", "-m", "re-arm"], check=True)

    def _events(self, event_type: str) -> list[dict]:
        return [e for e in _read_events(self.fdir / "events.jsonl")
                if e["event_type"] == event_type and e["correlation_id"] == WU]

    def _assert_nothing_counted_twice(self, expected: float) -> dict:
        spent = sum(float(e["payload"].get("cost_usd", 0.0))
                    for e in self._events("attempt_outcome"))
        self.assertAlmostEqual(spent, expected, places=6)
        completed = self._events("task_completed")
        self.assertEqual(len(completed), 1)
        payload = completed[0]["payload"]
        self.assertAlmostEqual(payload["cumulative_cost_usd"], spent, places=6)
        return payload


class RecoveryIsIdempotentTest(_CycleCase):
    """Clause 2 — nothing is counted twice (T02)."""

    def test_two_dead_processes_then_a_pass(self):
        with integration_workspace() as root:
            self._build(root)
            self._process([("fail", 0.20), ("die", 0.0)])
            self._process([("fail", 0.30), ("die", 0.0)])
            self._process([("pass", 0.40)])
            self._assert_nothing_counted_twice(0.90)

    def test_block_rearm_then_a_pass(self):
        with integration_workspace() as root:
            self._build(root)
            self._process([("block", 0.20)])
            self._rearm()
            self._process([("pass", 0.40)])
            payload = self._assert_nothing_counted_twice(0.60)
        self.assertEqual(payload["recovered_attempts"], [])

    def test_rearmed_cycle_that_died_then_a_pass(self):
        with integration_workspace() as root:
            self._build(root)
            self._process([("block", 0.20)])
            self._rearm()
            self._process([("fail", 0.30), ("die", 0.0)])
            self._process([("pass", 0.40)])
            payload = self._assert_nothing_counted_twice(0.90)
        self.assertAlmostEqual(payload["recovered_cost_usd"], 0.30, places=6)

    def test_two_restarts_with_no_attempt_between_recover_the_same_set(self):
        with integration_workspace() as root:
            self._build(root)
            self._process([("fail", 0.20), ("die", 0.0)])
            seen = []
            original = loop.seed_recovered_usage

            def recording(wu, events_path):
                usage, recovered = original(wu, events_path)
                if wu.wu_id == WU:
                    seen.append(recovered)
                return usage, recovered

            self._patch("seed_recovered_usage", recording)
            self._process([("die", 0.0)])
            self._process([("die", 0.0)])
            self._process([("pass", 0.40)])
            self._assert_nothing_counted_twice(0.60)
        self.assertEqual(len(seen), 3)
        self.assertEqual(seen[0], seen[1])
        self.assertEqual(seen[1], seen[2])

    def test_in_process_retry(self):
        with integration_workspace() as root:
            self._build(root)
            self._process([("fail", 0.20), ("pass", 0.40)])
            self._assert_nothing_counted_twice(0.60)


class PartialUsageMarkedTest(_OracleCase):
    """Clause 3 — an under-read session says so (T03).

    Drives the real `dispatch`; only the CLI it spawns is replaced.
    """

    def test_non_json_session_is_marked_on_its_attempt_outcome(self):
        with tempfile.TemporaryDirectory() as bin_dir, \
                integration_workspace() as root:
            stub = Path(bin_dir) / "claude_stub.py"
            stub.write_text("import sys\nsys.stdin.read()\n"
                            "print('not a JSON envelope')\n")
            os.chdir(root)
            _write_verification_yml(root)
            fdir = write_minimal_feature(
                root, FEATURE, "cost-oracle", "feat/cost-oracle",
                [(WU, "implementation", "pending")])
            real_dispatch = loop.dispatch

            def only_the_unit(wu, failure_note, cost_tracking=True):
                if wu.wu_id != WU:
                    raise _Died()  # the closing units are not under test
                return real_dispatch(wu, failure_note, cost_tracking)

            self._patch("CLAUDE_CMD", [sys.executable, str(stub)])
            self._patch("claude_supports_flag", lambda flag: False)
            self._patch("dispatch", only_the_unit)  # also writes the deliverable
            self._patch("verify", lambda wu, fd, cfg=None: (True, "(x)"))
            with self.assertRaises(_Died):
                loop.run(None, dry_run=False)
            outcomes = [e["payload"]
                        for e in _read_events(fdir / "events.jsonl")
                        if e["event_type"] == "attempt_outcome"
                        and e["correlation_id"] == WU]
        self.assertEqual(len(outcomes), 1)
        self.assertEqual(outcomes[0]["outcome"], "passed")
        self.assertIs(outcomes[0].get("usage_partial"), True)
        self.assertEqual(outcomes[0].get("usage_partial_reason"), "no_envelope")


class CloseToldRecordedCostTest(_OracleCase):
    """Clause 4 — the close counts and names them (T04)."""

    def test_terminal_close_prompt_carries_recorded_cost(self):
        other = f"{FEATURE}/T02"
        close = f"{FEATURE}/G1-CLOSE"
        past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)
        prompts = []

        def fake_dispatch(wu, failure_note, cost_tracking=True):
            if wu.wu_id == close:
                prompts.append(wu.body)
                raise _Died()  # only the close's prompt is under test
            if wu.wu_id == other:
                return ("(stub)\n", {"usage_partial": True,
                                     "usage_partial_reason": "no_envelope"})
            return ("(stub)\n", {"cost_usd": 1.03, "input_tokens": 100,
                                 "output_tokens": 50})

        with integration_workspace() as root:
            os.chdir(root)
            _write_verification_yml(root)
            fdir = write_minimal_feature(
                root, FEATURE, "cost-oracle", "feat/cost-oracle",
                [(WU, "implementation", "pending"),
                 (other, "implementation", "pending"),
                 (close, "close", "pending")])
            _seed_events(root, fdir, [_dead_attempt(0.72, past)])
            self._patch("dispatch", fake_dispatch)
            self._patch("verify", lambda wu, fd, cfg=None: (True, "(x)"))
            with self.assertRaises(_Died):
                loop.run(None, dry_run=False)

        self.assertEqual(len(prompts), 1)
        section = prompts[0].partition("## Recorded cost")[2]
        self.assertIn(f"- {WU}: 2 attempts, recorded $1.75", section)
        self.assertIn(f"- {other}: 1 attempt, recorded $0.00", section)
        self.assertIn("1 attempt is marked `usage_partial`", section)
        self.assertIn(f"- {other} attempt 1 (", section)
        self.assertIn("`no_envelope`, the spend is unknown", section)


if __name__ == "__main__":
    unittest.main()
