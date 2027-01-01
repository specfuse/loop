#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A close session is told each unit's recorded cost and every partial attempt
(FEAT-LOOP-2026-0271/T04)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import cost
from tests._loop_loader import load_loop

loop = load_loop()

FEATURE = "FEAT-2026-9272"
T01 = f"{FEATURE}/T01"
T02 = f"{FEATURE}/T02"
CLOSE = f"{FEATURE}/G1-CLOSE"


def _outcome(wu_id: str, attempt: int, spent: float, stamp: str,
             reason: "str | None" = None) -> dict:
    payload = {"attempt": attempt, "outcome": "passed", "cost_usd": spent}
    if reason:
        payload["usage_partial"] = True
        payload["usage_partial_reason"] = reason
    return {"timestamp": stamp, "correlation_id": wu_id,
            "event_type": "attempt_outcome", "payload": payload}


def _write_gate(fdir: Path) -> None:
    """One gate: T01 with a recovered dead attempt, T02 with a `no_envelope`
    attempt, and the close."""
    units = [(T01, "WU-01.md", "implementation", "2.0"),
             (T02, "WU-02.md", "implementation", "3.0"),
             (CLOSE, "WU-90.md", "close", "5.0")]
    rows = "".join(
        f"      - id: {wu_id}\n        file: {name}\n        depends_on: []\n"
        for wu_id, name, _, _ in units)
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: {FEATURE}\n---\n\n# Plan\n\n```yaml\ngates:\n"
        f"  - gate: 1\n    file: GATE-01.md\n    work_units:\n{rows}```\n")
    for wu_id, name, wu_type, planned in units:
        (fdir / name).write_text(
            f"---\nid: {wu_id}\ntype: {wu_type}\n"
            f"planned_cost_usd: {planned}\n---\n\n# unit\n")
    events = [
        _outcome(T01, 1, 0.72, "2027-01-01T10:00:00+00:00"),
        _outcome(T01, 1, 1.03, "2027-01-01T11:00:00+00:00"),
        _outcome(T02, 1, 0.0, "2027-01-01T12:00:00+00:00", "no_envelope"),
        _outcome(T02, 2, 0.40, "2027-01-01T13:00:00+00:00"),
    ]
    (fdir / "events.jsonl").write_text(
        "".join(json.dumps(e) + "\n" for e in events))


def _wu(wu_id: str, wu_type: str, fdir: Path) -> "loop.WorkUnit":
    return loop.WorkUnit(
        wu_id=wu_id, type=wu_type, model="sonnet", effort="high",
        status="pending", attempts=0, file=fdir / "WU-90.md", depends_on=[],
        title="close", body="body")


class RecordedCostSectionTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fdir = Path(tmp.name)
        _write_gate(self.fdir)

    def _section(self, wu_type: str) -> str:
        return loop.format_recorded_cost_section(
            _wu(CLOSE, wu_type, self.fdir), self.fdir)

    def test_close_prompt_names_partial_attempt(self):
        wu = _wu(CLOSE, "close", self.fdir)
        loop.prepare_unit_dispatch(wu, self.fdir, {})
        self.assertIn("## Recorded cost", wu.body)
        self.assertIn(f"{T02} attempt 1", wu.body)
        self.assertIn("no_envelope", wu.body)

    def test_lists_units_counts_costs_and_instruction(self):
        section = self._section("close")
        self.assertIn(f"- {T01}: 2 attempts, recorded $1.75, planned $2.00",
                      section)
        self.assertIn(f"- {T02}: 2 attempts, recorded $0.40, planned $3.00",
                      section)
        self.assertNotIn(f"- {CLOSE}:", section)
        self.assertIn("1 attempt is marked `usage_partial`", section)
        self.assertIn(f"- {T02} attempt 1 (2027-01-01T12:00:00+00:00): "
                      "`no_envelope`, the spend is unknown (recorded $0)",
                      section)
        self.assertIn(
            "In `## Cost analysis`, state how many attempts are partial, name "
            "each, and do not present an unread figure as the spend.", section)

    def test_intermediate_close_is_the_same_and_implementation_is_empty(self):
        self.assertEqual(self._section("close-intermediate"),
                         self._section("close"))
        self.assertEqual(self._section("implementation"), "")

    def test_unreadable_gate_or_plan_is_empty(self):
        self.assertEqual(loop.format_recorded_cost_section(
            _wu(T01, "close", self.fdir), self.fdir), "")
        (self.fdir / "PLAN.md").unlink()
        self.assertEqual(self._section("close"), "")

    def test_each_reason_says_what_is_untrusted(self):
        (self.fdir / "events.jsonl").write_text("".join(
            json.dumps(_outcome(T01, n, 0.5, "2027-01-01T10:00:00+00:00",
                                reason)) + "\n"
            for n, reason in ((1, "no_total_cost"),
                              (2, "tokens_not_running_total"))))
        section = self._section("close")
        self.assertIn("2 attempts are marked `usage_partial`", section)
        self.assertIn("`no_total_cost`, the spend is unknown (recorded $0)",
                      section)
        self.assertIn("`tokens_not_running_total`, the token counts are low "
                      "and the cost stands", section)

    def test_unit_cost_rows_returns_the_same_figures(self):
        rows = cost.unit_cost_rows(self.fdir / "events.jsonl", [T01, T02])
        self.assertEqual(rows[T01]["attempts"], 2)
        self.assertAlmostEqual(rows[T01]["cost_usd"], 1.75, places=6)
        self.assertEqual(rows[T01]["partial"], [])
        self.assertEqual(rows[T02]["attempts"], 2)
        self.assertAlmostEqual(rows[T02]["cost_usd"], 0.40, places=6)
        self.assertEqual(rows[T02]["partial"], [
            {"attempt": 1, "timestamp": "2027-01-01T12:00:00+00:00",
             "reason": "no_envelope"}])

    def test_unit_cost_rows_never_raises(self):
        empty = {"attempts": 0, "cost_usd": 0.0, "partial": []}
        self.assertEqual(cost.unit_cost_rows(self.fdir / "absent", [T01]),
                         {T01: empty})
        (self.fdir / "events.jsonl").write_bytes(b"\xff\xfe\n")
        self.assertEqual(
            cost.unit_cost_rows(self.fdir / "events.jsonl", [T01]),
            {T01: empty})


if __name__ == "__main__":
    unittest.main()
