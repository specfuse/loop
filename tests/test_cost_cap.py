# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Dollar spend cap (FEAT-LOOP-2026-0223/T01, gate 1 clauses 1-4).

`budgets.max_cost_usd_per_run` / `--max-cost-usd` cap a run on the summed
`ActionOutcome.cost_usd`. No test runs a real `claude` session: sessions are
stub runners returning a CLI JSON envelope.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent import run as run_module
from specfuse.agent.budget import STOP_CAP, STOP_DRAINED, RunBudget
from specfuse.agent.invoke import run_claude, usage_cost_usd, usage_spend
from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.run import (
    KIND_BUG,
    STATUS_COMPLETED,
    ActionItem,
    ActionOutcome,
    run_agent,
)
from specfuse.loop import agent_policy
from specfuse.loop.bug_lane_run import BugLaneResult, OUTCOME_MERGED


class _Provider:
    """Reports a fixed `cost_usd` and `spend` per item."""

    def __init__(self, n, cost=0.0, spend=0):
        self._items = {
            f"triage-{i}": ActionItem(
                item_id=f"triage-{i}", kind="triage", queue_key=None)
            for i in range(n)
        }
        self._cost = cost
        self._spend = spend
        self.executed = []

    def advertise(self, snapshot):
        return tuple(self._items.values())

    def execute(self, item):
        self.executed.append(item.item_id)
        del self._items[item.item_id]
        return ActionOutcome(
            status=STATUS_COMPLETED, detail="ok",
            spend=self._spend, cost_usd=self._cost)

    def reconcile(self, item, outcome):
        return None


def _runner(argv, check=False):
    return SimpleNamespace(returncode=0, stdout="[]", stderr="")


def _drive(provider, policy_body=None, **kwargs):
    with tempfile.TemporaryDirectory() as tmp:
        specfuse_dir = Path(tmp) / ".specfuse"
        specfuse_dir.mkdir()
        features_root = specfuse_dir / "features"
        features_root.mkdir()
        policy = specfuse_dir / "agent-policy.yml"
        if policy_body is not None:
            policy.write_text(policy_body, encoding="utf-8")
        lines: list = []
        summary = run_agent(
            specfuse_dir=specfuse_dir,
            repo="o/r",
            runner=_runner,
            providers=(provider,),
            policy_path=str(policy),
            features_root=features_root,
            reporter=lines.append,
            **kwargs,
        )
    return summary, lines


def _policy(**budgets):
    body = "version: 1\nbudgets:\n"
    for key, value in budgets.items():
        body += f"  {key}: {value}\n"
    return body


class UsageCostTest(unittest.TestCase):
    def test_reads_total_cost_usd_from_envelope(self):
        envelope = {"result": "x", "total_cost_usd": 1.25, "usage": {}}

        def runner(argv, check=False):
            return SimpleNamespace(
                returncode=0, stdout=json.dumps(envelope), stderr="")

        result = run_claude(["claude", "-p"], "go", runner=runner)
        self.assertEqual(usage_cost_usd(result.usage), 1.25)

    def test_none_and_missing_are_zero(self):
        self.assertEqual(usage_cost_usd(None), 0.0)
        self.assertEqual(usage_cost_usd({"input_tokens": 5}), 0.0)


class RunBudgetCostCapTest(unittest.TestCase):
    def test_three_items_then_cap(self):
        summary, _ = _drive(_Provider(5, cost=2.0), max_cost_usd=5)
        self.assertEqual(summary.items_triaged, 3)
        self.assertEqual(summary.stop_reason, STOP_CAP)

    def test_below_cap_drains(self):
        summary, _ = _drive(_Provider(3, cost=1.0), max_cost_usd=5)
        self.assertEqual(summary.items_triaged, 3)
        self.assertEqual(summary.stop_reason, STOP_DRAINED)

    def test_no_cap_never_stops(self):
        summary, _ = _drive(_Provider(5, cost=100.0))
        self.assertEqual(summary.items_triaged, 5)
        self.assertEqual(summary.stop_reason, STOP_DRAINED)

    def test_budget_predicate(self):
        budget = RunBudget(clock=lambda: 0.0, max_cost_usd=5)
        budget.record_cost(4.99)
        self.assertTrue(budget.may_start_next_item())
        budget.record_cost(0.01)
        self.assertFalse(budget.may_start_next_item())
        self.assertAlmostEqual(budget.cost_spent_usd, 5.0)


class PolicyCostCapTest(unittest.TestCase):
    def test_policy_value_caps_run(self):
        summary, _ = _drive(
            _Provider(5, cost=2.0), _policy(max_cost_usd_per_run=5))
        self.assertEqual(summary.items_triaged, 3)
        self.assertEqual(summary.stop_reason, STOP_CAP)

    def test_float_policy_value_is_a_cap(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "p.yml"
            path.write_text(_policy(max_cost_usd_per_run=2.5), encoding="utf-8")
            self.assertEqual(agent_policy.resolve_max_cost_usd(None, path), 2.5)

    def test_unusable_values_are_no_cap(self):
        for raw in ("0", "-1", "true", '"5"', ".nan", ".inf", "nan", "inf"):
            with self.subTest(raw=raw), tempfile.TemporaryDirectory() as t:
                path = Path(t) / "p.yml"
                path.write_text(
                    _policy(max_cost_usd_per_run=raw), encoding="utf-8")
                self.assertIsNone(agent_policy.resolve_max_cost_usd(None, path))

    def test_absent_key_is_no_cap(self):
        with tempfile.TemporaryDirectory() as t:
            path = Path(t) / "p.yml"
            path.write_text("version: 1\n", encoding="utf-8")
            self.assertIsNone(agent_policy.resolve_max_cost_usd(None, path))


class FlagWinsTest(unittest.TestCase):
    def test_flag_beats_policy(self):
        summary, _ = _drive(
            _Provider(5, cost=2.0), _policy(max_cost_usd_per_run=100),
            max_cost_usd=1)
        self.assertEqual(summary.items_triaged, 1)
        self.assertEqual(summary.stop_reason, STOP_CAP)


class FlagValueRuleTest(unittest.TestCase):
    """`--max-cost-usd` takes only a finite number > 0: `nan` or `inf` would
    silently disable the cap, `0` or a negative would stop after one item."""

    def test_unusable_flag_values_are_refused(self):
        parser = run_module._build_arg_parser()
        for raw in ("nan", "NaN", "inf", "-inf", "0", "-1", "abc"):
            with self.subTest(raw=raw), patch("sys.stderr"):
                with self.assertRaises(SystemExit):
                    parser.parse_args(["--max-cost-usd", raw])

    def test_usable_flag_values_parse(self):
        parser = run_module._build_arg_parser()
        for raw, want in (("5", 5.0), ("0.25", 0.25)):
            with self.subTest(raw=raw):
                args = parser.parse_args(["--max-cost-usd", raw])
                self.assertEqual(args.max_cost_usd, want)


class TokenCapUnchangedTest(unittest.TestCase):
    def test_token_cap_still_stops(self):
        summary, _ = _drive(_Provider(5, spend=1200), max_tokens=1000)
        self.assertEqual(summary.items_triaged, 1)
        self.assertEqual(summary.stop_reason, STOP_CAP)
        self.assertEqual(summary.tokens_spent, 1200)

    def test_both_caps_token_first(self):
        summary, _ = _drive(
            _Provider(5, cost=1.0, spend=1200),
            max_tokens=1000, max_cost_usd=100)
        self.assertEqual(summary.items_triaged, 1)
        self.assertEqual(summary.stop_reason, STOP_CAP)

    def test_both_caps_cost_first(self):
        summary, _ = _drive(
            _Provider(5, cost=2.0, spend=10),
            max_tokens=1000000, max_cost_usd=3)
        self.assertEqual(summary.items_triaged, 2)
        self.assertEqual(summary.stop_reason, STOP_CAP)


class SummaryCostTest(unittest.TestCase):
    def test_summed_cost_and_overshoot(self):
        summary, _ = _drive(_Provider(5, cost=2.0), max_cost_usd=5)
        self.assertAlmostEqual(summary.cost_spent_usd, 6.0)
        rendered = run_module._format_summary(summary)
        self.assertIn("cost spent:       $6.00", rendered)
        self.assertIn("tokens spent:     0", rendered)

    def test_budgets_line_sources(self):
        _, lines = _drive(_Provider(1), max_cost_usd=5)
        self.assertTrue(any("max_cost_usd=5 (flag)" in line for line in lines), lines)
        _, lines = _drive(_Provider(1), _policy(max_cost_usd_per_run=5))
        self.assertTrue(any("max_cost_usd=5 (policy)" in line for line in lines), lines)
        _, lines = _drive(_Provider(1))
        self.assertTrue(
            any("max_cost_usd=unbounded (none)" in line for line in lines), lines)


class BugProviderCostTest(unittest.TestCase):
    def test_bug_outcome_carries_cost(self):
        usage = {
            "input_tokens": 100, "output_tokens": 50,
            "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0,
            "cost_usd": 0.42,
        }
        provider = BugsProvider(repo="o/r", runner=_runner)
        item = ActionItem(item_id="bug-3", kind=KIND_BUG)
        with patch(
            "specfuse.agent.providers.bugs.run_bug_lane",
            return_value=BugLaneResult(
                outcome=OUTCOME_MERGED, reason="eligible", pr_number=5,
                usage=usage),
        ):
            outcome = provider.execute(item)
        self.assertEqual(outcome.cost_usd, 0.42)
        self.assertEqual(outcome.spend, usage_spend(usage))
        self.assertEqual(outcome.spend, 150)


if __name__ == "__main__":
    unittest.main()
