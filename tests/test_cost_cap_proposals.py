# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Dollar cap proposal + review (FEAT-LOOP-2026-0223/T04, gate 1 clause 6)."""

from __future__ import annotations

import json
import tempfile
import textwrap
import unittest
from pathlib import Path

from tests._loop_loader import REPO_ROOT

from specfuse.loop.policy_proposals import propose_policy_defaults
from specfuse.loop.policy_review import review_agent_policy

_EXAMPLE = textwrap.dedent("""\
    version: 1
    queue: []
    budgets:
      max_cost_usd_per_run: 10.0
      max_tokens_per_run: 2000000
      max_open_prs: 3
      max_items_per_day: 10
    """)


def _write_events(root: Path, costs: list) -> None:
    d = root / ".specfuse" / "features" / "FEAT-2026-0001-x"
    d.mkdir(parents=True, exist_ok=True)
    lines = []
    for i, c in enumerate(costs):
        lines.append(json.dumps({
            "timestamp": f"2026-01-01T00:{i:02d}:00Z",
            "correlation_id": f"FEAT-2026-0001/T{i:02d}",
            "event_type": "attempt_outcome",
            "payload": {"outcome": "passed", "cost_usd": c, "attempt": 1},
        }))
    (d / "events.jsonl").write_text("\n".join(lines) + "\n")


def _write(root: Path, rel: str, text: str) -> None:
    p = root / ".specfuse" / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text)


# 12 attempts; p90 is $3.60.
_COSTS = [1.0] * 6 + [2.0] * 3 + [3.6] * 3


class CostProposalTest(unittest.TestCase):
    def test_value_and_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_events(root, _COSTS)
            prop = propose_policy_defaults(root)["max_cost_usd_per_run"]
        self.assertEqual(prop["value"], 5.4)
        for token in ("$3.60", "12", "1.5"):
            self.assertIn(token, prop["evidence"])

    def test_floor(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_events(root, [0.001] * 3)
            prop = propose_policy_defaults(root)["max_cost_usd_per_run"]
        self.assertEqual(prop["value"], 0.01)


class NoHistoryNoProposalTest(unittest.TestCase):
    def test_no_events(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertNotIn("max_cost_usd_per_run", propose_policy_defaults(tmp))

    def test_no_passing_attempts(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            d = root / ".specfuse" / "features" / "FEAT-2026-0001-x"
            d.mkdir(parents=True)
            (d / "events.jsonl").write_text(json.dumps({
                "timestamp": "2026-01-01T00:00:00Z",
                "correlation_id": "FEAT-2026-0001/T01",
                "event_type": "attempt_outcome",
                "payload": {"outcome": "fail", "cost_usd": 1.0, "attempt": 1},
            }) + "\n")
            self.assertNotIn("max_cost_usd_per_run", propose_policy_defaults(root))


class TokenProposalUnchangedTest(unittest.TestCase):
    def test_tokens_same(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_events(root, _COSTS)
            prop = propose_policy_defaults(root)["max_tokens_per_run"]
        self.assertEqual(prop["value"], round(3.6 * 200_000 * 1.5))
        self.assertIn("200,000 tokens/$ blended rate with 1.5x headroom", prop["evidence"])
        self.assertIn("p90 cost of $3.60", prop["evidence"])


class CostReviewEntryTest(unittest.TestCase):
    def _entry(self, policy: str) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            _write_events(root, _COSTS)
            _write(root, "agent-policy.yml.example", _EXAMPLE)
            _write(root, "agent-policy.yml", policy)
            return review_agent_policy(root)["budgets.max_cost_usd_per_run"]

    def test_differs(self):
        e = self._entry("version: 1\nqueue: []\nbudgets:\n  max_cost_usd_per_run: 2.5\n")
        self.assertEqual(e["proposal"]["kind"], "measured")
        self.assertEqual(e["proposal"]["value"], 5.4)
        self.assertEqual(e["classification"], "differs_from_baseline")

    def test_absent(self):
        e = self._entry("version: 1\nqueue: []\nbudgets:\n  max_open_prs: 3\n")
        self.assertEqual(e["proposal"]["kind"], "measured")
        self.assertEqual(e["classification"], "absent_from_file")


class SkillMentionsCostCapTest(unittest.TestCase):
    _DIRS = (
        REPO_ROOT / "plugins" / "specfuse" / "skills" / "derive-agent-policy",
        REPO_ROOT / ".specfuse" / "skills" / "derive-agent-policy",
    )

    def test_both_files_name_key(self):
        for d in self._DIRS:
            for name in ("SKILL.md", "PROMPT.md"):
                self.assertIn("max_cost_usd_per_run", (d / name).read_text(), f"{d}/{name}")

    def test_skill_names_migration(self):
        for d in self._DIRS:
            text = (d / "SKILL.md").read_text()
            self.assertIn("Migration from a token cap", text)
            self.assertIn("max_tokens_per_run", text)
