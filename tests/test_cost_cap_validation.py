#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Policy validation of budgets.max_cost_usd_per_run."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop import _miniyaml
from specfuse.loop.agent_policy import validate_agent_policy

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / ".specfuse" / "agent-policy.yml.example"
REPO_POLICY = ROOT / ".specfuse" / "agent-policy.yml"

_HEAD = """\
version: 1
queue: []
rules:
  bugs:
    preempt: true
    min_severity: low
    automerge: "off"
  features:
    gate_review: human
    wip_limit: 1
  triage:
    auto: false
budgets:
"""
_TAIL = """\
escalation:
  webhook_env: ""
  provider: none
  assignee: ""
  quiet_hours: ""
  sla_hours: 24
"""
_BASE = "  max_open_prs: 3\n  max_items_per_day: 10\n"


def _validate(budget_lines: str) -> list[str]:
    with tempfile.TemporaryDirectory() as d:
        p = Path(d) / "agent-policy.yml"
        p.write_text(_HEAD + budget_lines + _TAIL)
        return validate_agent_policy(str(p))


def _budget_findings(lines: str) -> list[str]:
    return [f for f in _validate(lines) if "budgets" in f]


class CostOnlyPolicyValidTest(unittest.TestCase):
    def test_cost_only_has_no_budgets_finding(self):
        self.assertEqual(
            _budget_findings("  max_cost_usd_per_run: 7.5\n" + _BASE), []
        )

    def test_cost_only_validates_clean(self):
        self.assertEqual(_validate("  max_cost_usd_per_run: 7.5\n" + _BASE), [])


class NeitherCapErrorTest(unittest.TestCase):
    def test_one_error_naming_both_keys(self):
        findings = _validate(_BASE)
        self.assertEqual(len(findings), 1, findings)
        self.assertTrue(findings[0].startswith("ERROR:"))
        self.assertIn("max_tokens_per_run", findings[0])
        self.assertIn("max_cost_usd_per_run", findings[0])


class CostValueRuleTest(unittest.TestCase):
    def test_bad_values_error(self):
        for raw in ('"5"', "0", "-1", "0.0", "true", ".nan", ".inf", "nan", "inf"):
            with self.subTest(value=raw):
                findings = _validate(f"  max_cost_usd_per_run: {raw}\n" + _BASE)
                self.assertTrue(
                    any(
                        f.startswith("ERROR:") and "budgets.max_cost_usd_per_run" in f
                        for f in findings
                    ),
                    findings,
                )

    def test_good_values_clean(self):
        for raw in ("5", "0.25"):
            with self.subTest(value=raw):
                self.assertEqual(
                    _validate(f"  max_cost_usd_per_run: {raw}\n" + _BASE), []
                )


class ExistingPoliciesUnchangedTest(unittest.TestCase):
    def test_repo_policy_clean(self):
        # Errors and budgets findings only: the live queue warns, by design,
        # when a feature it lists reaches `done`, which every close does.
        findings = validate_agent_policy(str(REPO_POLICY))
        self.assertEqual(
            [f for f in findings if f.startswith("ERROR:") or "budgets" in f], []
        )

    def test_example_clean(self):
        self.assertEqual(validate_agent_policy(str(EXAMPLE)), [])

    def test_zero_token_cap_still_errors(self):
        findings = _validate("  max_tokens_per_run: 0\n" + _BASE)
        self.assertEqual(
            findings,
            ["ERROR: 'budgets.max_tokens_per_run' must be an int > 0 (got 0)"],
        )


class ExampleFileTest(unittest.TestCase):
    def test_example_cost_value_is_positive_number(self):
        parsed = _miniyaml.parse(EXAMPLE.read_text())
        value = parsed["budgets"]["max_cost_usd_per_run"]
        self.assertIsInstance(value, (int, float))
        self.assertNotIsInstance(value, bool)
        self.assertGreater(value, 0)

    def test_example_comment_mentions_migration(self):
        lines = EXAMPLE.read_text().splitlines()
        i = next(n for n, ln in enumerate(lines) if "max_cost_usd_per_run:" in ln)
        block = [lines[i]]
        for ln in lines[i + 1 :]:
            if ln.strip().startswith("#"):
                block.append(ln)
            else:
                break
        self.assertIn("max_tokens_per_run", "\n".join(block))


if __name__ == "__main__":
    unittest.main()
