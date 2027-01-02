#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""An attempt whose usage was not read in full says so (FEAT-LOOP-2026-0271/T03).

`attempt_outcome` carries `usage_partial` and `usage_partial_reason` for the
three conditions of PLAN.md decision 3, and `events_stats.collect` keeps the
attempts whose cost was never read out of the calibration figures.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import events_stats
from tests._loop_loader import load_loop

loop = load_loop()


def _wu():
    return loop.WorkUnit(
        wu_id="FEAT-2026-9271/T01", file=Path("WU-T01.md"),
        type="implementation", model="sonnet", effort="high",
        depends_on=[], status="pending", attempts=0, title="t", body="body",
    )


def _envelope(**overrides) -> dict:
    data = {
        "type": "result",
        "result": "(agent text)",
        "total_cost_usd": 1.0,
        "usage": {"input_tokens": 100, "output_tokens": 300},
    }
    data.update(overrides)
    return {k: v for k, v in data.items() if v is not None}


def _model_usage(*outputs) -> dict:
    return {f"model-{i}": {"outputTokens": n} for i, n in enumerate(outputs)}


class UsagePartialReasonTest(unittest.TestCase):
    def _payload(self, stdout: str, *, cost_tracking: bool = True) -> dict:
        """The `attempt_outcome` payload for a session that printed *stdout*."""
        proc = mock.MagicMock(stdout=stdout, returncode=0)
        with mock.patch.object(loop.subprocess, "run", return_value=proc), \
                mock.patch.object(loop, "claude_supports_flag",
                                  return_value=False):
            _, usage = loop.dispatch(_wu(), None, cost_tracking,
                                     dispatch_skills=False)
        return loop.emit_attempt_outcome(
            _wu(), 1, "passed", dict(usage or {}))["payload"]

    def _assert_reason(self, payload: dict, reason: str) -> None:
        self.assertIs(payload.get("usage_partial"), True)
        self.assertEqual(payload.get("usage_partial_reason"), reason)

    def _assert_unmarked(self, payload: dict) -> None:
        self.assertNotIn("usage_partial", payload)
        self.assertNotIn("usage_partial_reason", payload)

    def test_non_json_session_output_marks_no_envelope(self):
        self._assert_reason(self._payload("not json at all"), "no_envelope")

    def test_non_object_or_empty_envelope_marks_no_envelope(self):
        for stdout in ("", '["x"]', json.dumps({"result": "(text)"})):
            with self.subTest(stdout=stdout):
                self._assert_reason(self._payload(stdout), "no_envelope")

    def test_no_envelope_usage_is_not_a_zero_token_attempt(self):
        proc = mock.MagicMock(stdout="not json", returncode=0)
        with mock.patch.object(loop.subprocess, "run", return_value=proc), \
                mock.patch.object(loop, "claude_supports_flag",
                                  return_value=False):
            _, usage = loop.dispatch(_wu(), None, dispatch_skills=False)
        self.assertEqual(set(usage),
                         {"usage_partial", "usage_partial_reason"})
        self.assertFalse(loop.is_zero_token_attempt(usage))

    def test_envelope_without_numeric_cost_marks_no_total_cost(self):
        for cost in (None, "1.0"):
            with self.subTest(cost=cost):
                stdout = json.dumps(_envelope(total_cost_usd=cost))
                self._assert_reason(self._payload(stdout), "no_total_cost")

    def test_model_usage_over_twice_usage_marks_tokens(self):
        for outputs in ((601,), (400, 201)):
            with self.subTest(outputs=outputs):
                stdout = json.dumps(
                    _envelope(modelUsage=_model_usage(*outputs)))
                payload = self._payload(stdout)
                self._assert_reason(payload, "tokens_not_running_total")
                self.assertEqual(payload["cost_usd"], 1.0)
                self.assertEqual(payload["output_tokens"], 300)

    def test_complete_envelope_is_unmarked(self):
        self._assert_unmarked(self._payload(json.dumps(_envelope())))

    def test_model_usage_at_most_twice_usage_is_unmarked(self):
        for outputs in ((300,), (600,), (400, 200)):
            with self.subTest(outputs=outputs):
                stdout = json.dumps(
                    _envelope(modelUsage=_model_usage(*outputs)))
                self._assert_unmarked(self._payload(stdout))

    def test_unexpected_model_usage_shape_is_treated_as_absent(self):
        shapes = ([{"outputTokens": 9000}], "9000", {"m": 9000},
                  {"m": {"outputTokens": "9000"}}, {"m": {}}, {})
        for shape in shapes:
            with self.subTest(shape=shape):
                stdout = json.dumps(_envelope(modelUsage=shape))
                self._assert_unmarked(self._payload(stdout))

    def test_cost_tracking_off_is_unmarked(self):
        self._assert_unmarked(
            self._payload("not json at all", cost_tracking=False))


def _event(wu: str, second: int, outcome: str, cost: float,
           reason: "str | None" = None) -> str:
    payload = {"outcome": outcome, "cost_usd": cost, "attempt": 1}
    if reason:
        payload.update(usage_partial=True, usage_partial_reason=reason)
    return json.dumps({
        "timestamp": f"2026-07-01T10:00:{second:02d}Z",
        "correlation_id": wu,
        "event_type": "attempt_outcome",
        "payload": payload,
    })


class EventsStatsCostUnreadTest(unittest.TestCase):
    def _bucket(self, lines: list[str]) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp) / ".specfuse/features/FEAT-2026-9271-x"
            fdir.mkdir(parents=True)
            (fdir / "events.jsonl").write_text("\n".join(lines) + "\n")
            stats = events_stats.collect([tmp])
        (bucket,) = stats["by_type"].values()
        return bucket

    def test_passed_no_envelope_attempt_is_left_out_of_the_median(self):
        for reason in ("no_envelope", "no_total_cost"):
            with self.subTest(reason=reason):
                bucket = self._bucket([
                    _event("FEAT-2026-9271/T01", 1, "passed", 2.0),
                    _event("FEAT-2026-9271/T02", 2, "passed", 0.0, reason),
                ])
                self.assertEqual(bucket["passing_costs"], [2.0])
                self.assertEqual(bucket["median"], 2.0)
                self.assertEqual(bucket["cost_unread"], 1)

    def test_failed_unread_attempt_is_left_out_of_waste(self):
        # A judge's cost folded onto an unread session does not make it read.
        bucket = self._bucket([
            _event("FEAT-2026-9271/T01", 1, "failed", 0.5, "no_envelope"),
        ])
        self.assertEqual(bucket["waste"], 0.0)
        self.assertEqual(bucket["cost_unread"], 1)

    def test_passed_tokens_not_running_total_attempt_is_kept(self):
        bucket = self._bucket([
            _event("FEAT-2026-9271/T01", 1, "passed", 2.0,
                   "tokens_not_running_total"),
        ])
        self.assertEqual(bucket["passing_costs"], [2.0])
        self.assertEqual(bucket["cost_unread"], 0)


if __name__ == "__main__":
    unittest.main()
