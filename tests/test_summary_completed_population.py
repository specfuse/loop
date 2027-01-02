# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`items completed` counts the same items `items attempted` counts (#3967).

`run_agent` incremented `items_completed` for every completed outcome, triage
items included, while `items_attempted` counts only the items that take the
item cap -- and triage does not (#3670). A run with 12 triage items and 7 bug
items, every bug escalated, printed `items attempted: 7` and `items completed:
12`, which reads as twelve successes when the bug lane completed none.

These tests drive a real `run_agent` with a provider double that advertises
triage and bug items, and read both the `RunSummary` and the printed summary.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.run import (
    ActionItem,
    ActionOutcome,
    KIND_BUG,
    KIND_TRIAGE,
    STATUS_COMPLETED,
    STATUS_ESCALATED,
    _format_summary,
    run_agent,
)


class _FakeClock:
    def __call__(self) -> float:
        return 0.0


def _runner(argv, check=False):
    return SimpleNamespace(returncode=0, stdout="[]", stderr="")


class _ScriptedProvider:
    """Advertises a fixed list of items, each with a fixed outcome status."""

    def __init__(self, items_with_status):
        self._pending = {item.item_id: (item, status) for item, status in items_with_status}

    def advertise(self, snapshot):
        return tuple(item for item, _ in self._pending.values())

    def execute(self, item):
        _, status = self._pending.pop(item.item_id)
        return ActionOutcome(status=status, detail=f"{item.item_id} {status}")

    def reconcile(self, item, outcome):
        return None


def _run(items_with_status):
    with tempfile.TemporaryDirectory() as tmp:
        specfuse_dir = Path(tmp) / ".specfuse"
        specfuse_dir.mkdir()
        features_root = specfuse_dir / "features"
        features_root.mkdir()
        return run_agent(
            specfuse_dir=specfuse_dir,
            repo="acme/widget",
            runner=_runner,
            providers=(_ScriptedProvider(items_with_status),),
            policy_path=str(specfuse_dir / "agent-policy.yml"),
            features_root=features_root,
            clock=_FakeClock(),
        )


def _triage(n):
    return ActionItem(item_id=f"triage-{n}", kind=KIND_TRIAGE)


def _bug(n):
    return ActionItem(item_id=f"bug-{n}", kind=KIND_BUG)


class CompletedCountsOnlyAttemptedItems(unittest.TestCase):

    def test_completed_triage_does_not_count_as_a_completed_item(self):
        # The reported run, scaled down: triage all completed, every bug escalated.
        summary = _run(
            [(_triage(n), STATUS_COMPLETED) for n in (1, 2, 3)]
            + [(_bug(n), STATUS_ESCALATED) for n in (11, 12)]
        )

        self.assertEqual(summary.items_attempted, 2)
        self.assertEqual(summary.items_triaged, 3)
        self.assertEqual(
            summary.items_completed, 0,
            "no attempted item completed, so the summary must say 0 of 2 -- "
            "completed triage items belong to the triage count",
        )
        self.assertLessEqual(summary.items_completed, summary.items_attempted)
        self.assertEqual(summary.triage_completed, 3)

        printed = _format_summary(summary)
        self.assertIn("items completed:  0", printed)
        self.assertIn("items triaged:    3 (3 completed)", printed)

    def test_each_lane_counts_only_its_own_completions(self):
        summary = _run([
            (_triage(1), STATUS_COMPLETED),
            (_triage(2), STATUS_ESCALATED),
            (_bug(11), STATUS_COMPLETED),
        ])

        self.assertEqual(summary.items_attempted, 1)
        self.assertEqual(summary.items_completed, 1)
        self.assertEqual(summary.items_triaged, 2)
        self.assertEqual(summary.triage_completed, 1)


if __name__ == "__main__":
    unittest.main()
