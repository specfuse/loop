#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Which attempts are already in a unit's recorded cost (FEAT-LOOP-2026-0271/T02).

An attempt is unsettled only when it is newer than the latest of the unit's
`cost_settled_through`, its latest `task_completed` and its latest
`re_arm_dispatched`. Everything older is in `cost_usd` or, after a re-arm fold,
in `cumulative_cost_usd`.
"""

from __future__ import annotations

import datetime as dt
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests.test_driver_integration import integration_workspace
from tests.test_unit_cost_oracle import (
    WU,
    _CycleCase,
    _dead_attempt,
    _event,
    _seed_events,
    loop,
)

_NOW = dt.datetime.now(dt.timezone.utc)


def _ago(minutes: int) -> dt.datetime:
    return _NOW - dt.timedelta(minutes=minutes)


def _set_frontmatter(path: Path, fields: str) -> None:
    """Add `fields` to a fixture unit's frontmatter and commit it."""
    text = path.read_text()
    assert text.startswith("---\n")
    path.write_text("---\n" + fields + text[4:])
    subprocess.run(["git", "add", str(path)], check=True)
    subprocess.run(["git", "commit", "-q", "-m", "fixture unit"], check=True)


class _RecordingBackend:
    def __init__(self):
        self.fields = {}

    def set_wu(self, wu, key, value):
        self.fields[key] = value


class MarkerAbsentRuleTest(_CycleCase):

    def _recovered_costs(self, events: list[dict]) -> list[float]:
        with tempfile.TemporaryDirectory() as tmp:
            unit = Path(tmp) / "WU-T01.md"
            unit.write_text(f"---\nid: {WU}\nre_arm_count: 1\n---\n\nbody\n")
            log = Path(tmp) / "events.jsonl"
            log.write_text("".join(json.dumps(e) + "\n" for e in events))
            wu = type("Unit", (), {"file": unit, "wu_id": WU})()
            _usage, recovered = loop.seed_recovered_usage(wu, log)
        return [r["cost_usd"] for r in recovered]

    def test_rearmed_unit_recovers_only_after_re_arm_dispatched(self):
        with integration_workspace() as root:
            fdir = self._build(root)
            _set_frontmatter(
                fdir / "WU-T01.md",
                "re_arm_count: 1\nfolded_through_re_arm: 1\n"
                "cumulative_cost_usd: 0.5\n")
            _seed_events(root, fdir, [
                _dead_attempt(0.50, _ago(30)),
                _event("re_arm_dispatched", {"re_arm_count": 1}, _ago(20)),
                _dead_attempt(0.30, _ago(10)),
            ])
            self._process([("pass", 0.40)])
            payload = self._assert_nothing_counted_twice(1.20)
        self.assertAlmostEqual(payload["recovered_cost_usd"], 0.30, places=6)

    def test_attempts_before_latest_task_completed_are_not_recovered(self):
        self.assertEqual(self._recovered_costs([
            _dead_attempt(0.10, _ago(40)),
            _event("task_completed", {}, _ago(30)),
            _dead_attempt(0.20, _ago(10)),
        ]), [0.20])

    def test_the_later_of_the_two_floors_wins(self):
        self.assertEqual(self._recovered_costs([
            _event("re_arm_dispatched", {}, _ago(50)),
            _dead_attempt(0.10, _ago(40)),
            _event("task_completed", {}, _ago(30)),
            _dead_attempt(0.20, _ago(20)),
            _event("re_arm_dispatched", {}, _ago(15)),
            _dead_attempt(0.30, _ago(10)),
        ]), [0.30])

    def test_unit_with_neither_event_recovers_every_attempt(self):
        self.assertEqual(self._recovered_costs([
            _dead_attempt(0.10, _ago(20)),
            _dead_attempt(0.20, _ago(10)),
        ]), [0.10, 0.20])

    def test_old_driver_block_rearm_then_death_before_any_attempt(self):
        with integration_workspace() as root:
            fdir = self._build(root)
            _set_frontmatter(
                fdir / "WU-T01.md", "re_arm_count: 1\ncost_usd: 0.5\n"
                "input_tokens: 1\noutput_tokens: 1\n")
            _seed_events(root, fdir, [_dead_attempt(0.50, _ago(30))])
            self._process([("die", 0.0)])
            self._process([("pass", 0.40)])
            self._assert_nothing_counted_twice(0.90)

    def test_zero_cost_outcome_still_stamps_the_marker(self):
        backend = _RecordingBackend()
        loop.write_cost_to_wu(backend, None, {
            "cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0,
            "duration_seconds": 1.0})
        self.assertIn("cost_settled_through", backend.fields)
        self.assertNotIn("cost_usd", backend.fields)


class InFlightWriteCarriedTest(_CycleCase):

    def test_committed_cost_of_a_unit_still_in_flight_is_not_overwritten(self):
        with integration_workspace() as root:
            fdir = self._build(root)
            _set_frontmatter(
                fdir / "WU-T01.md",
                "cost_usd: 0.3\ninput_tokens: 1000\noutput_tokens: 500\n"
                "duration_seconds: 30.0\n"
                f"cost_settled_through: {_ago(10).isoformat()}\n")
            _seed_events(root, fdir, [_dead_attempt(0.30, _ago(20))])
            self._process([("pass", 0.40)])
            payload = self._assert_nothing_counted_twice(0.70)
        self.assertAlmostEqual(payload["cost_usd"], 0.70, places=6)


class LateOutcomeNotRecountedTest(_CycleCase):
    """A write stamped before its `attempt_outcome`, then re-arm and death."""

    def _late_then_rearm_then_death(self, floor_events: list[dict]) -> dict:
        with integration_workspace() as root:
            fdir = self._build(root)
            _set_frontmatter(
                fdir / "WU-T01.md",
                "re_arm_count: 1\nfolded_through_re_arm: 1\n"
                "cumulative_cost_usd: 0.5\ncost_usd: 0.0\n"
                f"cost_settled_through: {_ago(50).isoformat()}\n")
            _seed_events(root, fdir, [
                _dead_attempt(0.50, _ago(40)),
                *floor_events,
                _dead_attempt(0.30, _ago(10)),
            ])
            self._process([("pass", 0.40)])
            payload = self._events("task_completed")[-1]["payload"]
        self.assertAlmostEqual(payload["cumulative_cost_usd"], 1.20, places=6)
        return payload

    def test_late_passed_outcome(self):
        payload = self._late_then_rearm_then_death([
            _event("task_completed", {}, _ago(30)),
            _event("re_arm_dispatched", {"re_arm_count": 1}, _ago(20)),
        ])
        self.assertAlmostEqual(payload["recovered_cost_usd"], 0.30, places=6)

    def test_late_blocked_outcome(self):
        payload = self._late_then_rearm_then_death([
            _event("re_arm_dispatched", {"re_arm_count": 1}, _ago(20)),
        ])
        self.assertAlmostEqual(payload["recovered_cost_usd"], 0.30, places=6)


if __name__ == "__main__":
    unittest.main()
