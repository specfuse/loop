#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Every decider treats a `waiting` unit as neither done nor a human block
(FEAT-LOOP-2026-0263/T04, GATE-01 clause 5).

One test class per decider site. A unit waiting on a time or a check is not
finished, so no gate ends or arms on it; and nobody is wrong or needed, so no
decider reports it as stranded, blocked, or an escalation.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import lint_closing as lc
from specfuse.loop import stop_rules as sr
from specfuse.loop.arm_eval import evaluate_arm_predicate
from specfuse.loop.gate_eval import evaluate_auto_close

from tests import test_arm_eval as arm_fx
from tests._loop_loader import load_loop

loop = load_loop()


def _u(wu_id, status="pending", deps=(), type_="implementation"):
    return {"id": wu_id, "status": status, "type": type_,
            "depends_on": list(deps)}


GATE = {"gate": 1, "status": "open"}


class TestStopRulesWaiting(unittest.TestCase):
    """`blocked_stop` / `next_stop`."""

    def test_blocked_stop_does_not_report_a_waiting_unit(self):
        units = [_u("T01", "done"), _u("T02", "waiting", ["T01"])]
        self.assertIsNone(sr.blocked_stop(units, {"T01"}))

    def test_blocked_stop_does_not_report_what_sits_behind_a_waiting_unit(self):
        units = [_u("T01", "done"), _u("T02", "waiting", ["T01"]),
                 _u("T03", "pending", ["T02"])]
        self.assertIsNone(sr.blocked_stop(units, {"T01"}))

    def test_blocked_stop_still_reports_a_blocked_unit_beside_a_waiting_one(self):
        units = [_u("T01", "blocked_human"), _u("T02", "waiting"),
                 _u("T03", "pending", ["T02"])]
        stop = sr.blocked_stop(units, set())
        self.assertIsNotNone(stop)
        self.assertEqual(stop.wu_ids, ("T01",))

    def test_next_stop_is_waiting_when_only_waiting_units_block(self):
        units = [_u("T01", "done"), _u("T02", "waiting", ["T01"]),
                 _u("T03", "pending", ["T02"]), _u("T04", "pending", ["T01"])]
        stop = sr.next_stop([GATE], {1: units}, {})
        self.assertEqual(stop.kind, sr.STOP_WAITING)
        self.assertEqual(stop.rc, 4)
        self.assertEqual(stop.wu_ids, ("T02",))
        self.assertFalse(stop.needs_person)
        # what does not depend on the waiting unit still runs first
        self.assertEqual(stop.extra["dispatched"], ("T04",))

    def test_next_stop_is_not_gate_end_while_a_unit_waits(self):
        units = [_u("T01", "waiting")]
        self.assertNotEqual(sr.next_stop([GATE], {1: units}, {}).kind,
                            sr.STOP_GATE_END)

    def test_next_stop_human_unit_wins_over_waiting(self):
        units = [_u("T01", "waiting"), _u("T02", "pending", type_="human")]
        self.assertEqual(sr.next_stop([GATE], {1: units}, {}).kind,
                         sr.STOP_HUMAN_UNIT)

    def test_next_stop_blocked_wins_over_waiting(self):
        units = [_u("T01", "waiting"), _u("T02", "blocked_human")]
        self.assertEqual(sr.next_stop([GATE], {1: units}, {}).kind,
                         sr.STOP_BLOCKED)

    def test_next_stop_budget_wins_over_waiting(self):
        units = [_u("T01", "waiting"), _u("T02", "pending")]
        stop = sr.next_stop([GATE], {1: units}, {}, budget_usd=1.0,
                            spent_usd=2.0)
        self.assertEqual(stop.kind, sr.STOP_BUDGET)

    def test_waiting_stop_still_none_when_a_person_is_needed(self):
        units = [_u("T01", "waiting"), _u("T02", "blocked_human")]
        self.assertIsNone(sr.waiting_stop(units, set()))


def _wu(tmp: Path, wu_id: str, *, status: str, depends_on=None):
    path = tmp / f"{wu_id.split('/')[-1]}.md"
    path.write_text(
        f"---\nid: {wu_id}\ntype: implementation\nstatus: {status}\n"
        f"attempts: 0\n---\n\n# T\n", encoding="utf-8")
    wu = loop.WorkUnit.__new__(loop.WorkUnit)
    for k, v in dict(wu_id=wu_id, file=path, depends_on=depends_on or [],
                     type="implementation", model="sonnet", status=status,
                     attempts=0, title="T", body="").items():
        object.__setattr__(wu, k, v)
    return wu


class TestDescribeStrandedWaiting(unittest.TestCase):

    def test_a_waiting_dependency_is_named_as_waiting(self):
        with tempfile.TemporaryDirectory() as t:
            tmp = Path(t)
            waiting = _wu(tmp, "F/T02", status="waiting")
            behind = _wu(tmp, "F/T03", status="pending", depends_on=["F/T02"])
            msg = loop.describe_stranded_units(
                [waiting, behind], gate_number=1, abandoned_ids=set())
        self.assertIn("F/T02", msg)
        self.assertIn("waiting", msg)
        self.assertNotIn("no blocked, interrupted or abandoned", msg)
        self.assertNotIn("Check PLAN.md", msg)

    def test_a_waiting_unit_is_not_called_blocked_or_interrupted(self):
        with tempfile.TemporaryDirectory() as t:
            waiting = _wu(Path(t), "F/T02", status="waiting")
            msg = loop.describe_stranded_units(
                [waiting], gate_number=1, abandoned_ids=set())
        self.assertNotIn("blocked_human", msg)
        self.assertNotIn("in_progress", msg)
        self.assertNotIn("abandoned", msg)


class TestSetWuWaiting(unittest.TestCase):

    def test_waiting_status_does_not_fire_unit_blocked(self):
        with tempfile.TemporaryDirectory() as t:
            wu = _wu(Path(t), "F/T02", status="pending")
            with mock.patch.object(loop._progress, "report_event") as ev, \
                    mock.patch.object(loop._progress, "refresh_outlook"):
                loop.Backend().set_wu(wu, "status", "waiting")
            ev.assert_not_called()
            with mock.patch.object(loop._progress, "report_event") as ev, \
                    mock.patch.object(loop._progress, "refresh_outlook"):
                loop.Backend().set_wu(wu, "status", "blocked_human")
            ev.assert_called_once_with("unit_blocked", "F/T02")


def _write_gate_eval_feature(fdir: Path, fid: str) -> None:
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: {fid}\ntitle: t\nbranch: feat/t\nroadmap_goal: t\n"
        f"status: active\n---\n\n# Plan\n\n```yaml\ngates:\n  - gate: 1\n"
        f"    file: GATE-01.md\n    work_units:\n"
        f"      - id: {fid}/T01\n        file: WU-01.md\n        depends_on: []\n"
        f"      - id: {fid}/T02\n        file: WU-02.md\n"
        f"        depends_on: [{fid}/T01]\n```\n")
    for name, wid, status in (("WU-01.md", "T01", "done"),
                              ("WU-02.md", "T02", "waiting")):
        (fdir / name).write_text(
            f"---\nid: {fid}/{wid}\ntype: implementation\nstatus: {status}\n"
            f"attempts: 1\ncost_usd: 1.0\nplanned_cost_usd: 1.0\n---\n\nbody\n")
    (fdir / "events.jsonl").write_text(json.dumps({
        "event_type": "task_completed", "correlation_id": f"{fid}/T01",
        "timestamp": "2026-01-01T00:00:00Z"}) + "\n")


class TestGateEvalWaiting(unittest.TestCase):

    def test_a_waiting_unit_is_not_a_human_escalation(self):
        with tempfile.TemporaryDirectory() as t:
            fdir = Path(t)
            _write_gate_eval_feature(fdir, "FEAT-2026-9930")
            decision = evaluate_auto_close(fdir, 1)
        self.assertFalse(
            any("blocked_human_in_chain" in r for r in decision.reasons),
            decision.reasons)
        self.assertEqual(decision.metrics["blocked_human_events"], [])

    def test_a_waiting_unit_is_not_a_passed_unit(self):
        with tempfile.TemporaryDirectory() as t:
            fdir = Path(t)
            _write_gate_eval_feature(fdir, "FEAT-2026-9931")
            decision = evaluate_auto_close(fdir, 1)
        self.assertFalse(decision.auto)
        self.assertTrue(
            any(r.startswith("final_attempt_not_passed: T02")
                for r in decision.reasons), decision.reasons)


class TestArmEvalWaiting(unittest.TestCase):

    def test_a_waiting_unit_is_remaining_work_not_done(self):
        with tempfile.TemporaryDirectory() as t:
            feature = Path(t) / "feature"
            arm_fx._base_feature(feature)
            arm_fx._wu(feature, "WU-01.md", "Do T01", [
                "type: implementation", "status: waiting",
                "cost_usd: 0.0", "planned_cost_usd: 100.0",
            ])
            decision = evaluate_arm_predicate(feature, 1)
        self.assertFalse(decision.would_arm)
        self.assertEqual(decision.classes["budget_projection"].status, "fired")

    def test_a_waiting_unit_alone_does_not_fire_a_class(self):
        with tempfile.TemporaryDirectory() as t:
            feature = Path(t) / "feature"
            arm_fx._base_feature(feature)
            arm_fx._wu(feature, "WU-05.md", "Do T05", [
                "type: implementation", "status: waiting",
                "cost_usd: 0.0", "planned_cost_usd: 1.0",
                "produces: [some/new/file.py]", "provenance: RETRO-1",
            ])
            decision = evaluate_arm_predicate(feature, 1)
        for name, verdict in decision.classes.items():
            self.assertEqual(verdict.status, "clean", f"{name}: {verdict.reason}")


class TestLintClosingWaiting(unittest.TestCase):

    def test_a_waiting_closing_unit_is_not_finished(self):
        self.assertNotIn("waiting", lc._TERMINAL_WU_STATUSES)
        with tempfile.TemporaryDirectory() as t:
            fdir = Path(t)
            (fdir / "WU-90.md").write_text(
                "---\nid: F/G1-CLOSE\ntype: close\nstatus: waiting\n---\n\nb\n")
            found = lc._find_in_progress_closing_wu(
                fdir, [{"gate": 1, "work_units": [{"file": "WU-90.md"}]}])
        self.assertIsNotNone(found)
        self.assertEqual(found["fm"]["status"], "waiting")


if __name__ == "__main__":
    unittest.main()
