#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0262/T05 — `specfuse/loop/stop_rules.py`, the one copy of
the stop and arm decisions T04 pinned (P1-P8).

Two halves:

* `TestDriverCallsStopRules` scans `loop.py`'s AST: each pinned decision's
  function is called inside `run()`, so the driver decides through the module
  rather than through a second inline copy. A positive control proves the scan
  can tell a snippet that does not call a function from one that does.
* The rest unit-tests each function on plain data (dicts shaped like front
  matter and the plan graph), the way a caller that is not mid-run asks it,
  and `next_stop` on every stop it predicts.

Behaviour through `loop.run()` is pinned by `tests/test_halt_decisions_pinned.py`
(unchanged by T05); this module does not re-run the driver.
"""

from __future__ import annotations

import ast
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import stop_rules as sr

REPO = Path(__file__).resolve().parents[1]
LOOP_PY = REPO / "specfuse" / "loop" / "loop.py"

# The functions `run()` must call, one per pinned site (T04's table).
SITE_FUNCTIONS = (
    "select_gate",        # P1
    "gate_entry_stop",    # P2
    "pre_dispatch_stop",  # P3, P4
    "blocked_stop",       # P5
    "gate_end_arms",      # P6, P7
    "terminal_gate",      # P8
)


def stop_rules_calls_in(source: str, func_name: str = "run") -> set:
    """Names of `stop_rules.<name>(...)` calls inside `def <func_name>`."""
    tree = ast.parse(source)
    called = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.FunctionDef) and node.name == func_name:
            for sub in ast.walk(node):
                if (isinstance(sub, ast.Call)
                        and isinstance(sub.func, ast.Attribute)
                        and isinstance(sub.func.value, ast.Name)
                        and sub.func.value.id == "stop_rules"):
                    called.add(sub.func.attr)
    return called


class TestDriverCallsStopRules(unittest.TestCase):

    def test_run_calls_each_site_function(self):
        called = stop_rules_calls_in(LOOP_PY.read_text(encoding="utf-8"))
        for name in SITE_FUNCTIONS:
            self.assertIn(name, called, f"run() does not call stop_rules.{name}")

    def test_positive_control_snippet_without_the_call(self):
        snippet = (
            "def run(gates):\n"
            "    gate = next((g for g in gates if g.status != 'passed'), None)\n"
            "    stop_rules.terminal_gate(gate, gates)\n"
            "def other(gates):\n"
            "    stop_rules.select_gate(gates)\n"
        )
        called = stop_rules_calls_in(snippet)
        self.assertNotIn("select_gate", called)   # called, but not in run
        self.assertIn("terminal_gate", called)

    def test_loop_imports_the_module(self):
        tree = ast.parse(LOOP_PY.read_text(encoding="utf-8"))
        imported = {a.name for n in ast.walk(tree)
                    if isinstance(n, ast.ImportFrom) and n.module is None
                    for a in n.names}
        self.assertIn("stop_rules", imported)

    def test_report_only_scan_covers_the_module(self):
        """`TestReportOnly` (tests/test_status_contract.py) scans every
        VERDICT_MODULES entry for a progress import or a status-file read."""
        tree = ast.parse((REPO / "tests" / "test_status_contract.py")
                         .read_text(encoding="utf-8"))
        modules = next(
            ast.literal_eval(n.value) for n in tree.body
            if isinstance(n, ast.Assign)
            and any(isinstance(t, ast.Name) and t.id == "VERDICT_MODULES"
                    for t in n.targets))
        self.assertIn("stop_rules", modules)

    def test_vocabulary_matches_the_driver(self):
        from tests._loop_loader import load_loop
        loop = load_loop()
        self.assertEqual(sr.DONE, loop.DONE)
        self.assertEqual(sr.HUMAN_WU_TYPE, loop.HUMAN_WU_TYPE)
        self.assertEqual(set(sr.DISPATCHABLE), set(loop.DISPATCHABLE))


def g(number, status="open"):
    return {"gate": number, "status": status}


def u(tid, status="pending", wu_type="implementation", deps=()):
    return {"id": tid, "status": status, "type": wu_type,
            "depends_on": list(deps)}


CLEAN = {"would_arm": True}
DIRTY = {"would_arm": False,
         "classes": {"judge_editing": {"status": "fired"}}}


class TestSelectGate(unittest.TestCase):

    def test_first_gate_not_passed(self):
        gates = [g(1, "passed"), g(2, "awaiting_review"), g(3)]
        self.assertEqual(sr.select_gate(gates)["gate"], 2)

    def test_none_when_all_passed(self):
        self.assertIsNone(sr.select_gate([g(1, "passed"), g(2, "passed")]))

    def test_missing_status_reads_open(self):
        self.assertEqual(sr.select_gate([{"gate": 1}])["gate"], 1)


class TestTerminalGate(unittest.TestCase):

    def test_last_gate_is_terminal(self):
        gates = [g(1), g(2)]
        self.assertTrue(sr.terminal_gate(gates[1], gates))
        self.assertFalse(sr.terminal_gate(gates[0], gates))

    def test_equal_number_copy_is_terminal(self):
        self.assertTrue(sr.terminal_gate(g(2), [g(1), g(2)]))

    def test_no_gates(self):
        self.assertFalse(sr.terminal_gate(g(1), []))


class TestGateEntryStop(unittest.TestCase):

    def test_drafts_stop_rc_2(self):
        stop = sr.gate_entry_stop([u("T01"), u("T02", "draft")], gate_number=1)
        self.assertEqual((stop.kind, stop.rc, stop.wu_ids),
                         (sr.STOP_DRAFTS, 2, ("T02",)))

    def test_no_drafts_no_stop(self):
        self.assertIsNone(sr.gate_entry_stop([u("T01"), u("T02", "done")]))


class TestPreDispatchStop(unittest.TestCase):

    def test_human_unit(self):
        stop = sr.pre_dispatch_stop("human", wu_id="T02")
        self.assertEqual((stop.kind, stop.rc, stop.wu_ids),
                         (sr.STOP_HUMAN_UNIT, 1, ("T02",)))

    def test_ordinary_unit_no_budget(self):
        self.assertIsNone(sr.pre_dispatch_stop("implementation"))

    def test_budget_reached(self):
        stop = sr.pre_dispatch_stop("implementation", budget_usd=1.0,
                                    spent_usd=1.0, gate_status="open")
        self.assertEqual((stop.kind, stop.rc), (sr.STOP_BUDGET, 1))

    def test_budget_below(self):
        self.assertIsNone(sr.pre_dispatch_stop(
            "implementation", budget_usd=1.0, spent_usd=0.99))

    def test_budget_skipped_when_awaiting_review(self):
        self.assertIsNone(sr.pre_dispatch_stop(
            "implementation", budget_usd=0.0, spent_usd=5.0,
            gate_status="awaiting_review"))

    def test_budget_precedes_human(self):
        stop = sr.pre_dispatch_stop("human", budget_usd=0.0, spent_usd=0.0)
        self.assertEqual(stop.kind, sr.STOP_BUDGET)

    def test_budget_exceeded(self):
        self.assertTrue(sr.budget_exceeded(0.0, 0.0))
        self.assertFalse(sr.budget_exceeded(None, 100.0))
        self.assertFalse(sr.budget_exceeded(2.0, 1.0))


class TestBlockedStop(unittest.TestCase):

    def test_all_done_no_stop(self):
        self.assertIsNone(sr.blocked_stop(
            [u("T01", "done"), u("T02", "abandoned")], {"T01"}))

    def test_blocked_unit_strands_its_dependent(self):
        units = [u("T01", "blocked_human"), u("T02", deps=["T01"])]
        stop = sr.blocked_stop(units, set())
        self.assertEqual((stop.kind, stop.rc, stop.wu_ids),
                         (sr.STOP_BLOCKED, 1, ("T01", "T02")))

    def test_independent_unit_would_run_blocked_still_stops(self):
        units = [u("T01", "blocked_human"), u("T02")]
        stop = sr.blocked_stop(units, set())
        self.assertEqual(stop.wu_ids, ("T01",))

    def test_runnable_units_assumed_to_pass(self):
        units = [u("T01", "done"), u("T02", deps=["T01"]),
                 u("T03", deps=["T02"])]
        self.assertIsNone(sr.blocked_stop(units, {"T01"}))

    def test_blocked_human_unit_named(self):
        units = [u("T01", "done"), u("T02", "blocked_human", "human")]
        stop = sr.blocked_stop(units, {"T01"})
        self.assertEqual(stop.human_wu_ids, ("T02",))

    def test_ready_units(self):
        units = [u("T01", "done"), u("T02", deps=["T01"]),
                 u("T03", deps=["T09"]), u("T04", "ready")]
        self.assertEqual([x["id"] for x in sr.ready_units(units, {"T01"})],
                         ["T02", "T04"])


class TestGateEndArms(unittest.TestCase):

    def test_auto_clean_arms(self):
        self.assertTrue(sr.gate_end_arms({"autonomy_default": "auto"}, CLEAN))

    def test_auto_dirty_does_not_arm(self):
        self.assertFalse(sr.gate_end_arms({"autonomy_default": "auto"}, DIRTY))

    def test_auto_evaluation_error_does_not_arm(self):
        self.assertFalse(sr.gate_end_arms({"autonomy_default": "auto"},
                                          {"would_arm": None}))

    def test_other_dials_do_not_arm(self):
        for fm in ({"autonomy_default": "review"},
                   {"autonomy_default": "supervised"}, {}):
            self.assertFalse(sr.gate_end_arms(fm, CLEAN), fm)


class TestNextStop(unittest.TestCase):
    """`next_stop` on the shapes T04 pinned, in plain data."""

    TWO = [g(1), g(2)]

    def test_all_gates_passed(self):
        stop = sr.next_stop([g(1, "passed"), g(2, "passed")], {}, {})
        self.assertEqual((stop.kind, stop.rc, stop.needs_person),
                         (sr.STOP_FEATURE_COMPLETE, 0, False))

    def test_drafts_in_entered_gate(self):
        stop = sr.next_stop(
            [g(1, "passed"), g(2)],
            {1: [u("T01", "done")], 2: [u("T11", "draft"), u("T12", "draft")]},
            {"autonomy_default": "auto"}, arm_payload=CLEAN)
        self.assertEqual((stop.kind, stop.rc, stop.gate, stop.wu_ids),
                         (sr.STOP_DRAFTS, 2, 2, ("T11", "T12")))

    def test_human_unit(self):
        units = {1: [u("T01", "done"), u("T02", wu_type="human", deps=["T01"]),
                     u("T03", deps=["T02"])], 2: [u("T11", "draft")]}
        stop = sr.next_stop(self.TWO, units, {"autonomy_default": "auto"},
                            arm_payload=CLEAN)
        self.assertEqual((stop.kind, stop.rc, stop.wu_ids),
                         (sr.STOP_HUMAN_UNIT, 1, ("T02",)))

    def test_human_unit_after_ordinary_units(self):
        units = {1: [u("T01"), u("T02", wu_type="human", deps=["T01"])]}
        stop = sr.next_stop([g(1)], units, {})
        self.assertEqual((stop.kind, stop.wu_ids),
                         (sr.STOP_HUMAN_UNIT, ("T02",)))

    def test_budget_brake(self):
        units = {1: [u("T01", "done"), u("T02", deps=["T01"])]}
        stop = sr.next_stop(self.TWO, units, {"autonomy_default": "auto"},
                            arm_payload=CLEAN, budget_usd=0.0, spent_usd=0.0)
        self.assertEqual((stop.kind, stop.rc, stop.wu_ids, stop.gate),
                         (sr.STOP_BUDGET, 1, ("T02",), 1))

    def test_budget_not_reached_runs_to_gate_end(self):
        units = {1: [u("T01", "done"), u("T02", deps=["T01"])]}
        stop = sr.next_stop(self.TWO, units, {}, budget_usd=10.0,
                            spent_usd=1.0)
        self.assertEqual(stop.kind, sr.STOP_GATE_END)

    def test_blocked_human_unit(self):
        units = {1: [u("T01", "blocked_human"), u("T02", deps=["T01"])]}
        stop = sr.next_stop(self.TWO, units, {"autonomy_default": "auto"},
                            arm_payload=CLEAN)
        self.assertEqual((stop.kind, stop.rc, stop.wu_ids),
                         (sr.STOP_BLOCKED, 1, ("T01", "T02")))

    def test_blocked_human_unit_independent_sibling(self):
        units = {1: [u("T01", "blocked_human"), u("T02")]}
        stop = sr.next_stop(self.TWO, units, {"autonomy_default": "auto"},
                            arm_payload=CLEAN)
        self.assertEqual((stop.kind, stop.wu_ids), (sr.STOP_BLOCKED, ("T01",)))

    def _gate_end(self, plan_fm, payload):
        units = {1: [u("T01", "done"), u("T02", deps=["T01"])],
                 2: [u("T11", "draft")]}
        return sr.next_stop(self.TWO, units, plan_fm, arm_payload=payload)

    def test_autonomy_review_parks(self):
        stop = self._gate_end({"autonomy_default": "review"}, CLEAN)
        self.assertEqual(
            (stop.kind, stop.rc, stop.gate, stop.arms_next, stop.needs_person),
            (sr.STOP_GATE_END, 0, 1, False, True))

    def test_autonomy_supervised_parks(self):
        stop = self._gate_end({"autonomy_default": "supervised"}, CLEAN)
        self.assertEqual((stop.kind, stop.arms_next, stop.needs_person),
                         (sr.STOP_GATE_END, False, True))

    def test_autonomy_absent_parks(self):
        stop = self._gate_end({}, CLEAN)
        self.assertEqual((stop.kind, stop.arms_next, stop.needs_person),
                         (sr.STOP_GATE_END, False, True))

    def test_autonomy_auto_clean_arms(self):
        stop = self._gate_end({"autonomy_default": "auto"}, CLEAN)
        self.assertEqual((stop.kind, stop.arms_next, stop.needs_person),
                         (sr.STOP_GATE_END, True, False))

    def test_autonomy_auto_dirty_parks(self):
        stop = self._gate_end({"autonomy_default": "auto"}, DIRTY)
        self.assertEqual((stop.kind, stop.arms_next, stop.needs_person),
                         (sr.STOP_GATE_END, False, True))

    def test_autonomy_auto_no_payload_parks(self):
        stop = self._gate_end({"autonomy_default": "auto"}, None)
        self.assertFalse(stop.arms_next)

    def test_gate_awaiting_review(self):
        """P8 re-run: the gate is entered again, nothing to dispatch, the
        budget brake does not apply, and it parks again (or arms under auto)."""
        gates = [g(1, "awaiting_review"), g(2)]
        units = {1: [u("T01", "done")], 2: [u("T11", "draft")]}
        review = sr.next_stop(gates, units, {"autonomy_default": "review"},
                              arm_payload=CLEAN, budget_usd=0.0, spent_usd=9.0)
        self.assertEqual((review.kind, review.gate, review.arms_next),
                         (sr.STOP_GATE_END, 1, False))
        auto = sr.next_stop(gates, units, {"autonomy_default": "auto"},
                            arm_payload=CLEAN)
        self.assertTrue(auto.arms_next)

    def test_terminal_gate_never_arms(self):
        gates = [g(1, "passed"), g(2)]
        units = {2: [u("T11", "done"), u("T17", deps=["T11"])]}
        stop = sr.next_stop(gates, units, {"autonomy_default": "auto"},
                            arm_payload=CLEAN, done_ids={"T01"})
        self.assertEqual((stop.kind, stop.gate, stop.terminal, stop.arms_next,
                          stop.needs_person),
                         (sr.STOP_GATE_END, 2, True, False, True))

    def test_cross_gate_dependency_counts_as_done(self):
        gates = [g(1, "passed"), g(2), g(3)]
        units = {2: [u("T11", deps=["T01"])]}
        stop = sr.next_stop(gates, units, {}, done_ids={"T01"})
        self.assertEqual((stop.kind, stop.gate), (sr.STOP_GATE_END, 2))
        stranded = sr.next_stop(gates, units, {})
        self.assertEqual(stranded.kind, sr.STOP_BLOCKED)

    def test_does_not_mutate_inputs(self):
        units = {1: [u("T01"), u("T02", deps=["T01"])]}
        sr.next_stop([g(1)], units, {})
        self.assertEqual([x["status"] for x in units[1]],
                         ["pending", "pending"])

    def test_composes_the_site_functions(self):
        """Positive control: next_stop asks the site functions, so moving one
        moves its answer (the property T06's report relies on)."""
        with mock.patch.object(sr, "gate_end_arms", return_value=True):
            stop = self._gate_end({"autonomy_default": "review"}, DIRTY)
        self.assertTrue(stop.arms_next)
        with mock.patch.object(sr, "select_gate", return_value=None):
            stop = self._gate_end({}, CLEAN)
        self.assertEqual(stop.kind, sr.STOP_FEATURE_COMPLETE)



class TestNextStopWithRunningUnits(unittest.TestCase):
    """T08: `next_stop` (the report's composer) treats an `in_progress` unit
    as dispatched and passing; the driver's own view does not move."""

    TWO = [g(1), g(2)]
    REVIEW = {"autonomy_default": "review"}

    def test_running_unit_is_counted_and_passes(self):
        units = {1: [u("T01", "done"), u("T02", "in_progress", deps=["T01"]),
                     u("T03", deps=["T02"])],
                 2: [u("T11", "draft")]}
        stop = sr.next_stop(self.TWO, units, self.REVIEW, arm_payload=CLEAN)
        self.assertEqual(
            (stop.kind, stop.gate, stop.arms_next, stop.needs_person),
            (sr.STOP_GATE_END, 1, False, True))
        self.assertEqual(stop.extra["dispatched"], ("T02", "T03"))

    def test_running_unit_does_not_hide_a_real_block(self):
        units = {1: [u("T01", "in_progress"),
                     u("T02", "blocked_human", deps=["T01"])]}
        stop = sr.next_stop(self.TWO, units, self.REVIEW, arm_payload=CLEAN)
        self.assertEqual((stop.kind, stop.wu_ids),
                         (sr.STOP_BLOCKED, ("T02",)))
        self.assertEqual(stop.extra["dispatched"], ("T01",))

    def test_parallel_batch_of_running_units(self):
        units = {1: [u("T01", "in_progress"), u("T02", "in_progress"),
                     u("T03", deps=["T01", "T02"])],
                 2: [u("T11", "draft")]}
        stop = sr.next_stop(self.TWO, units, self.REVIEW, arm_payload=CLEAN)
        self.assertEqual((stop.kind, stop.gate), (sr.STOP_GATE_END, 1))
        self.assertEqual(set(stop.extra["dispatched"][:2]), {"T01", "T02"})
        self.assertEqual(len(stop.extra["dispatched"]), 3)

    def test_only_running_units_left(self):
        units = {1: [u("T01", "in_progress"), u("T02", "in_progress")],
                 2: [u("T11", "draft")]}
        stop = sr.next_stop(self.TWO, units, self.REVIEW, arm_payload=CLEAN)
        self.assertEqual(stop.kind, sr.STOP_GATE_END)
        self.assertEqual(set(stop.extra["dispatched"]), {"T01", "T02"})

    def test_running_unit_skips_the_budget_brake_it_already_passed(self):
        units = {1: [u("T01", "in_progress"), u("T02", deps=["T01"])]}
        stop = sr.next_stop(self.TWO, units, self.REVIEW, arm_payload=CLEAN,
                            budget_usd=1.0, spent_usd=2.0)
        self.assertEqual((stop.kind, stop.wu_ids), (sr.STOP_BUDGET, ("T02",)))
        self.assertEqual(stop.extra["dispatched"], ("T01",))

    def test_does_not_mutate_running_inputs(self):
        units = {1: [u("T01", "in_progress")]}
        sr.next_stop([g(1)], units, {})
        self.assertEqual(units[1][0]["status"], "in_progress")

    def test_driver_view_still_excludes_running_units(self):
        self.assertNotIn("in_progress", sr.DISPATCHABLE)
        units = [u("T01", "in_progress"), u("T02", deps=["T01"])]
        self.assertEqual(sr.ready_units(units, set()), [])
        stop = sr.blocked_stop(units, set(), gate_number=1)
        self.assertIsNotNone(stop)
        self.assertEqual((stop.kind, stop.wu_ids),
                         (sr.STOP_BLOCKED, ("T01", "T02")))


if __name__ == "__main__":
    unittest.main()
