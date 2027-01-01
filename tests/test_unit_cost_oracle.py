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

Only T01's class is live. T02–T04 each un-skip their own class.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import unittest
from pathlib import Path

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


@unittest.skip("FEAT-LOOP-2026-0271/T02 fills this")
class RecoveryIsIdempotentTest(unittest.TestCase):
    """Clause 2 — nothing is counted twice (T02)."""


@unittest.skip("FEAT-LOOP-2026-0271/T03 fills this")
class PartialUsageMarkedTest(unittest.TestCase):
    """Clause 3 — an under-read session says so (T03)."""


@unittest.skip("FEAT-LOOP-2026-0271/T04 fills this")
class CloseToldRecordedCostTest(unittest.TestCase):
    """Clause 4 — the close counts and names them (T04)."""


if __name__ == "__main__":
    unittest.main()
