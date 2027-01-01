#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Flag-scope rows of FEAT-LOOP-2026-0271's GATE-01.md that no test pinned (#3991).

The feature made a unit's frontmatter `cost_usd` include the attempts a dead
driver process flushed (decision 5). Its flag-scope table says three readers of
that figure change only through their input:

- `gate_eval` per-unit cost ratio, "input only": it reads the corrected
  `cost_usd`, so a unit whose recovered attempt pushes it past
  `PER_WU_COST_RATIO_CEILING` x `planned_cost_usd` turns auto-close off, where
  the same unit's final attempt alone would not.
- `cost.wu_lifetime_cost_usd`, "not affected": it already sums every
  `attempt_outcome`, so the recovered attempt is counted exactly once.
- `fold_cumulative_on_rearm` (direct), "not affected": it moves the frontmatter
  `cost_usd`, recovered attempt included, into `cumulative_cost_usd` as today.

Each test drives a real `loop.run` over the oracle's fixture (one dead attempt of
$0.72, then a passing dispatch of $1.03) and then reads the result with the
production reader, so the figure under test is the one the driver wrote.
"""

from __future__ import annotations

import datetime as dt
import unittest
from pathlib import Path

from specfuse.loop import cost as _cost
from specfuse.loop.gate_eval import PER_WU_COST_RATIO_CEILING, evaluate_auto_close
from tests.test_unit_cost_oracle import (
    FEATURE,
    WU,
    _dead_attempt,
    _OracleCase,
    loop,
)
from tests.test_driver_integration import integration_workspace

DEAD_COST = 0.72
PASS_COST = 1.03
# 1.75 / 1.00 = 1.75x is over the 1.5x auto-close ceiling (and under the 2.0x
# hard overrun); 1.03 / 1.00 alone is not.
PLANNED = 1.00


def _feature_dir(root: Path) -> Path:
    return root / f".specfuse/features/{FEATURE}-cost-oracle"


def _wu_file(root: Path) -> Path:
    return _feature_dir(root) / "WU-T01.md"


def _per_wu_reasons(decision) -> list[str]:
    return [r for r in decision.reasons
            if r.startswith(("per_wu_cost_overrun: T01 ",
                             "per_wu_hard_overrun: T01 "))]


class _FlagScopeCase(_OracleCase):
    def _run(self, root: Path, with_dead: bool) -> None:
        past = dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)
        dead = [_dead_attempt(DEAD_COST, past)] if with_dead else []
        _payload, fm = self._run_unit(root, [PASS_COST], dead)
        expected = DEAD_COST + PASS_COST if with_dead else PASS_COST
        self.assertAlmostEqual(float(fm["cost_usd"]), expected, places=6)

    def _plan_cost(self, root: Path) -> None:
        # `planned_cost_usd` is human-authored; set after the run so the
        # driver's own dispatch-time handling of it is out of the picture.
        loop.write_frontmatter_field(_wu_file(root), "planned_cost_usd", PLANNED)


class GateEvalReadsRecoveredCostTest(_FlagScopeCase):
    """Row `gate_eval` per-unit cost ratio: input only (decision 5)."""

    def test_recovered_attempt_turns_auto_close_off(self):
        with integration_workspace() as root:
            self._run(root, with_dead=True)
            self._plan_cost(root)
            decision = evaluate_auto_close(_feature_dir(root), 1)
        self.assertAlmostEqual(
            decision.metrics["per_wu_cost"][WU], DEAD_COST + PASS_COST, places=6)
        self.assertGreater((DEAD_COST + PASS_COST) / PLANNED,
                           PER_WU_COST_RATIO_CEILING)
        self.assertFalse(decision.auto)
        self.assertEqual(len(_per_wu_reasons(decision)), 1, decision.reasons)
        self.assertTrue(
            _per_wu_reasons(decision)[0].startswith(
                "per_wu_cost_overrun: T01 actual=$1.75 planned=$1.00"),
            decision.reasons)

    def test_same_unit_without_dead_attempt_is_under_ceiling(self):
        """Control: the final attempt alone does not trip the ratio, so the
        overrun above comes from the recovered attempt."""
        with integration_workspace() as root:
            self._run(root, with_dead=False)
            self._plan_cost(root)
            decision = evaluate_auto_close(_feature_dir(root), 1)
        self.assertAlmostEqual(
            decision.metrics["per_wu_cost"][WU], PASS_COST, places=6)
        self.assertEqual(_per_wu_reasons(decision), [], decision.reasons)


class LifetimeCostCountsRecoveredOnceTest(_FlagScopeCase):
    """Row `cost.wu_lifetime_cost_usd`: not affected."""

    def test_recovered_attempt_counted_once(self):
        with integration_workspace() as root:
            self._run(root, with_dead=True)
            total = _cost.wu_lifetime_cost_usd(
                _wu_file(root), _feature_dir(root) / "events.jsonl")
        self.assertAlmostEqual(total, DEAD_COST + PASS_COST, places=6)


class FoldMovesRecoveredCostTest(_FlagScopeCase):
    """Row `fold_cumulative_on_rearm` (direct): not affected."""

    def test_fold_moves_cost_including_recovered_attempt(self):
        with integration_workspace() as root:
            self._run(root, with_dead=True)
            wu_file = _wu_file(root)
            wu = loop.WorkUnit(
                wu_id=WU, file=wu_file, depends_on=[],
                type="implementation", model="sonnet", status="done",
                attempts=1, title="T01", body="")
            loop.fold_cumulative_on_rearm(wu, loop.Backend())
            fm, _ = loop.read_frontmatter(wu_file)
        self.assertAlmostEqual(
            float(fm["cumulative_cost_usd"]), DEAD_COST + PASS_COST, places=6)
        self.assertEqual(float(fm["cost_usd"]), 0.0)


if __name__ == "__main__":
    unittest.main()
