#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0262/T04 — characterization of where a run stops and whether
it arms the next gate. Every test passes on the tree as it stands and asserts
observable outcomes only: `run()`'s return code, which units were dispatched in
what order, gate and unit statuses on disk, and event types. T05's extraction
must keep these green without edits.

Fixtures: `write_armable_feature` (tests/test_arm_wiring.py) builds a two-gate
feature; units are `T01`.. in gate 1 and `T11`..`T17` (draft) in gate 2. Each
test's docstring names its pin (P1-P8, see the T04 work unit) and its fixture.
"""

from __future__ import annotations

import contextlib
import io
import os
import re
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop.plan_baseline import load_plan_graph, write_baseline_if_absent

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace, write_stub_deliverable
from tests.test_arm_wiring import (
    _git, _read_events, _read_frontmatter, write_armable_feature,
)

loop = load_loop()

FID = "FEAT-2026-9100"
G2 = [f"T{n:02d}" for n in range(11, 18)]


def _wu(tnn, wu_type="implementation", status="done"):
    return (f"{FID}/{tnn}", wu_type, status)


def _set_fm(path: Path, key: str, value: str):
    text = path.read_text()
    if re.search(rf"^{key}: .*$", text, flags=re.MULTILINE):
        text = re.sub(rf"^{key}: .*$", f"{key}: {value}", text,
                      count=1, flags=re.MULTILINE)
    else:
        text = text.replace("\n---\n", f"\n{key}: {value}\n---\n", 1)
    path.write_text(text)


def _commit(root: Path, msg="fixture tweak"):
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "--allow-empty",
                    "-m", msg], check=True)


class _Base(unittest.TestCase):

    def setUp(self):
        self._cwd = os.getcwd()
        self.dispatched = []

    def tearDown(self):
        os.chdir(self._cwd)

    def _session(self, wu, failure_note="", cost_tracking=True):
        self.dispatched.append(wu.wu_id.split("/")[-1])
        write_stub_deliverable(wu)
        return "```result\nstatus: complete\n```\n"

    def run_loop(self, root):
        os.chdir(root)
        with mock.patch.object(loop, "dispatch", self._session), \
                contextlib.redirect_stdout(io.StringIO()):
            return loop.run(None, dry_run=False, no_baseline_probe=True)

    def feature(self, root, autonomy, gate1, **kw):
        return write_armable_feature(root, FID, "halts", autonomy, gate1, **kw)

    @staticmethod
    def status(fdir, name):
        return _read_frontmatter(fdir / name).get("status")

    @staticmethod
    def events(fdir, event_type):
        return [e for e in _read_events(fdir / "events.jsonl")
                if e["event_type"] == event_type]

    def assert_gate2_drafts(self, fdir):
        for tnn in G2:
            self.assertEqual(self.status(fdir, f"WU-{tnn}.md"), "draft", tnn)

    def pass_gate1(self, root, fdir):
        _set_fm(fdir / "GATE-01.md", "status", "passed")
        _commit(root, "gate 1 passed")


class TestP1GateEntered(_Base):

    def test_first_gate_not_passed_is_entered(self):
        """P1. Fixture: write_armable_feature, gate 1 `passed`, gate 2's T11
        `pending` (rest draft is impossible: the gate has drafts, see P2) —
        all seven gate-2 units `pending`. Only gate 2's units dispatch."""
        with integration_workspace() as root:
            fdir = self.feature(root, "review", [_wu("T01")])
            for tnn in G2:
                _set_fm(fdir / f"WU-{tnn}.md", "status", "pending")
            self.pass_gate1(root, fdir)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched[0], "T11")
            self.assertNotIn("T01", self.dispatched)
            self.assertEqual(self.status(fdir, "GATE-01.md"), "passed")

    def test_all_gates_passed_dispatches_nothing(self):
        """P1. Fixture: write_armable_feature, both gates `passed`, every unit
        `done`. 'Feature complete': rc 0, nothing dispatched, no gate event."""
        with integration_workspace() as root:
            fdir = self.feature(root, "review", [_wu("T01")])
            for tnn in G2:
                _set_fm(fdir / f"WU-{tnn}.md", "status", "done")
            _set_fm(fdir / "GATE-01.md", "status", "passed")
            _set_fm(fdir / "GATE-02.md", "status", "passed")
            _commit(root)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.events(fdir, "gate_reached"), [])
            self.assertEqual(self.status(fdir, "GATE-02.md"), "passed")


class TestP2DraftUnits(_Base):

    def test_entered_gate_with_drafts_dispatches_nothing_rc_2(self):
        """P2. Fixture: write_armable_feature, gate 1 `passed` and gate 2 left
        all-`draft`: the run enters gate 2, refuses, rc 2."""
        with integration_workspace() as root:
            fdir = self.feature(root, "auto", [_wu("T01")])
            self.pass_gate1(root, fdir)
            rc = self.run_loop(root)
            self.assertEqual(rc, 2)
            self.assertEqual(self.dispatched, [])
            self.assert_gate2_drafts(fdir)
            self.assertEqual(self.events(fdir, "gate_reached"), [])
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])

    def test_drafts_in_gate_one_with_pending_sibling_dispatch_nothing(self):
        """P2. Fixture: write_armable_feature with gate 1 = T01 `pending`,
        T02 `draft`: the draft check precedes any dispatch, rc 2."""
        with integration_workspace() as root:
            fdir = self.feature(root, "review", [
                _wu("T01", status="pending"), _wu("T02", status="draft")])
            rc = self.run_loop(root)
            self.assertEqual(rc, 2)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "WU-T01.md"), "pending")


class TestP3HumanUnit(_Base):

    def test_human_unit_halts_without_a_session(self):
        """P3. Fixture: write_armable_feature, gate 1 = T01 `done`, T02 type
        `human` `pending`, T03 `pending` after it. No session spawned for T02
        or T03; T02 -> `blocked_human`, `human_escalation` written, rc 1."""
        with integration_workspace() as root:
            fdir = self.feature(root, "auto", [
                _wu("T01"), _wu("T02", "human", "pending"),
                _wu("T03", status="pending")])
            rc = self.run_loop(root)
            self.assertEqual(rc, 1)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "WU-T02.md"), "blocked_human")
            self.assertEqual(self.status(fdir, "WU-T03.md"), "pending")
            self.assertEqual(len(self.events(fdir, "human_escalation")), 1)
            self.assertEqual(self.events(fdir, "gate_reached"), [])
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
            self.assertNotEqual(self.status(fdir, "GATE-01.md"), "passed")

    def test_rerun_on_blocked_human_unit_still_halts_rc_1(self):
        """P3. Fixture: as above, run twice. The second run finds T02 already
        `blocked_human` (never ready), re-prints the brief, rc 1, no session."""
        with integration_workspace() as root:
            fdir = self.feature(root, "review", [
                _wu("T01"), _wu("T02", "human", "pending")])
            self.assertEqual(self.run_loop(root), 1)
            escalations = len(self.events(fdir, "human_escalation"))
            self.assertEqual(self.run_loop(root), 1)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "WU-T02.md"), "blocked_human")
            self.assertEqual(
                len(self.events(fdir, "human_escalation")), escalations)


class TestP4Budget(_Base):

    def test_spent_budget_before_next_unit_parks_gate_rc_1(self):
        """P4. Fixture: write_armable_feature (auto), gate 1 = T01 `done`,
        T02 `pending`, GATE-01 `cost_budget_usd: 0`. Brake fires before T02:
        gate `awaiting_review`, `human_escalation` reason
        `gate_budget_exceeded`, rc 1, T02 not dispatched, gate 2 not armed."""
        with integration_workspace() as root:
            fdir = self.feature(
                root, "auto", [_wu("T01"), _wu("T02", status="pending")],
                gate1_gate_extra="cost_budget_usd: 0\n")
            rc = self.run_loop(root)
            self.assertEqual(rc, 1)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "GATE-01.md"),
                             "awaiting_review")
            self.assertEqual(self.status(fdir, "WU-T02.md"), "pending")
            reasons = [e["payload"]["reason"]
                       for e in self.events(fdir, "human_escalation")]
            self.assertEqual(reasons, ["gate_budget_exceeded"])
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
            self.assert_gate2_drafts(fdir)

    def test_no_budget_set_dispatches(self):
        """P4 control. Fixture: as above without `cost_budget_usd`: T02 runs."""
        with integration_workspace() as root:
            fdir = self.feature(
                root, "review", [_wu("T01"), _wu("T02", status="pending")])
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, ["T02"])
            self.assertEqual(self.events(fdir, "human_escalation"), [])


class TestP5BlockedHumanUnit(_Base):

    def _fixture(self, root, depends_on_blocked):
        fdir = self.feature(root, "auto", [
            _wu("T01", status="blocked_human"),
            _wu("T02", status="pending")])
        if not depends_on_blocked:
            plan = fdir / "PLAN.md"
            plan.write_text(plan.read_text().replace(
                f"depends_on: [{FID}/T01]", "depends_on: []", 1))
            (fdir / "PLAN.baseline.json").unlink()
            write_baseline_if_absent(fdir, load_plan_graph(fdir))
        _commit(root)
        return fdir

    def test_dependent_of_blocked_unit_is_not_dispatched_rc_1(self):
        """P5. Fixture: write_armable_feature (auto), gate 1 = T01
        `blocked_human`, T02 `pending` depending on T01 (the fixture's chain).
        Nothing ready; stranded halt, rc 1, gate not closed, nothing armed."""
        with integration_workspace() as root:
            fdir = self._fixture(root, depends_on_blocked=True)
            rc = self.run_loop(root)
            self.assertEqual(rc, 1)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "WU-T01.md"), "blocked_human")
            self.assertEqual(self.status(fdir, "WU-T02.md"), "pending")
            self.assertNotIn(self.status(fdir, "GATE-01.md"),
                             ("awaiting_review", "passed"))
            self.assertEqual(self.events(fdir, "gate_reached"), [])
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])

    def test_independent_unit_runs_then_gate_still_halts_rc_1(self):
        """P5. Fixture: as above but T02 `depends_on: []`. T02 dispatches and
        lands `done`; the blocked T01 still strands the gate: rc 1, no
        `gate_reached`, no arm, even under `auto`."""
        with integration_workspace() as root:
            fdir = self._fixture(root, depends_on_blocked=False)
            rc = self.run_loop(root)
            self.assertEqual(rc, 1)
            self.assertEqual(self.dispatched, ["T02"])
            self.assertEqual(self.status(fdir, "WU-T02.md"), "done")
            self.assertEqual(self.status(fdir, "WU-T01.md"), "blocked_human")
            self.assertNotIn(self.status(fdir, "GATE-01.md"),
                             ("awaiting_review", "passed"))
            self.assertEqual(self.events(fdir, "gate_reached"), [])
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
            self.assert_gate2_drafts(fdir)


class TestP6AutonomyNotAuto(_Base):

    def _assert_parks(self, autonomy):
        with integration_workspace() as root:
            fdir = self.feature(root, autonomy, [
                _wu("T01"), _wu("T02", status="pending")])
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, ["T02"])
            self.assertEqual(self.status(fdir, "GATE-01.md"),
                             "awaiting_review")
            self.assert_gate2_drafts(fdir)
            self.assertEqual(len(self.events(fdir, "gate_reached")), 1)
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
            self.assertEqual(_git(root, "tag", "--list", "pre-arm/*"), "")

    def test_review_parks_at_gate_end(self):
        """P6. Fixture: write_armable_feature autonomy `review`, T01 done,
        T02 pending, clean predicate."""
        self._assert_parks("review")

    def test_supervised_parks_at_gate_end(self):
        """P6. Fixture: write_armable_feature autonomy `supervised`."""
        self._assert_parks("supervised")

    def test_absent_autonomy_parks_at_gate_end(self):
        """P6. Fixture: write_armable_feature, then the `autonomy_default`
        line removed from PLAN.md front matter."""
        with integration_workspace() as root:
            fdir = self.feature(root, "review", [
                _wu("T01"), _wu("T02", status="pending")])
            plan = fdir / "PLAN.md"
            plan.write_text(plan.read_text().replace(
                "autonomy_default: review\n", "", 1))
            self.assertNotIn("autonomy_default", plan.read_text())
            _commit(root)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, ["T02"])
            self.assertEqual(self.status(fdir, "GATE-01.md"),
                             "awaiting_review")
            self.assert_gate2_drafts(fdir)
            self.assertEqual(len(self.events(fdir, "gate_reached")), 1)
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])


class TestP7AutoArm(_Base):

    def test_auto_clean_predicate_arms_next_gate_without_dispatching_it(self):
        """P7 (positive control, clean). Fixture: write_armable_feature auto,
        T01 done, T02 pending, gate 2 review file clean. Gate 1 -> `passed`,
        gate 2 units -> `pending`, one `gate_auto_armed`, rc 0, and none of
        gate 2's units dispatched in this process."""
        with integration_workspace() as root:
            fdir = self.feature(root, "auto", [
                _wu("T01"), _wu("T02", status="pending")])
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, ["T02"])
            self.assertEqual(self.status(fdir, "GATE-01.md"), "passed")
            for tnn in G2:
                self.assertEqual(self.status(fdir, f"WU-{tnn}.md"),
                                 "pending", tnn)
            self.assertEqual(len(self.events(fdir, "gate_reached")), 1)
            armed = self.events(fdir, "gate_auto_armed")
            self.assertEqual(len(armed), 1)
            self.assertEqual(sorted(armed[0]["payload"]["armed_wu_ids"]),
                             sorted(f"{FID}/{t}" for t in G2))
            predicate = self.events(fdir, "arm_predicate_evaluated")[0]
            self.assertTrue(predicate["payload"]["would_arm"])

    def test_auto_judge_editing_hit_arms_nothing(self):
        """P7 (positive control, dirty). Fixture: as above, but gate 2's T11
        has `produces: [specfuse/loop/gate_eval.py]`, which fires the `judge_editing`
        class. Gate 1 -> `awaiting_review`, gate 2 stays `draft`, no arm, rc 0."""
        with integration_workspace() as root:
            fdir = self.feature(root, "auto", [
                _wu("T01"), _wu("T02", status="pending")])
            t11 = fdir / "WU-T11.md"
            t11.write_text(t11.read_text().replace(
                "attempts: 0\n",
                "attempts: 0\nproduces:\n  - specfuse/loop/gate_eval.py\n", 1))
            _commit(root)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, ["T02"])
            self.assertEqual(self.status(fdir, "GATE-01.md"),
                             "awaiting_review")
            self.assert_gate2_drafts(fdir)
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
            predicate = self.events(fdir, "arm_predicate_evaluated")[0]
            self.assertFalse(predicate["payload"]["would_arm"])
            self.assertEqual(
                predicate["payload"]["classes"]["judge_editing"]["status"],
                "fired")
            self.assertEqual(self.events(fdir, "human_escalation"), [])


class TestP8TerminalAndRerun(_Base):

    def test_terminal_gate_end_parks_awaiting_review_rc_0(self):
        """P8. Fixture: write_armable_feature (auto), gate 1 `passed`, gate 2
        all seven units `done` except T17 `pending` (the last gate). The gate
        ends `awaiting_review`, `gate_reached`, nothing armed, rc 0."""
        with integration_workspace() as root:
            fdir = self.feature(root, "auto", [_wu("T01")])
            for tnn in G2:
                _set_fm(fdir / f"WU-{tnn}.md", "status", "done")
            _set_fm(fdir / "WU-T17.md", "status", "pending")
            self.pass_gate1(root, fdir)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, ["T17"])
            self.assertEqual(self.status(fdir, "GATE-02.md"),
                             "awaiting_review")
            self.assertEqual(len(self.events(fdir, "gate_reached")), 1)
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])

    def test_rerun_on_awaiting_review_gate_review_dial_parks_again(self):
        """P8. Fixture: write_armable_feature (review), gate 1
        `awaiting_review`, T01 done. Entered again (first gate not `passed`),
        nothing to dispatch, rc 0, gate stays `awaiting_review`, drafts stay."""
        with integration_workspace() as root:
            fdir = self.feature(root, "review", [_wu("T01")])
            _set_fm(fdir / "GATE-01.md", "status", "awaiting_review")
            _commit(root)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "GATE-01.md"),
                             "awaiting_review")
            self.assert_gate2_drafts(fdir)
            self.assertEqual(self.events(fdir, "gate_auto_armed"), [])
            self.assertEqual(len(self.events(fdir, "gate_reached")), 1)

    def test_rerun_on_awaiting_review_gate_auto_dial_arms(self):
        """P8. Fixture: write_armable_feature (auto), gate 1
        `awaiting_review`, T01 done, clean predicate. The re-run reaches the
        gate-end code again and arms gate 2, rc 0, nothing dispatched."""
        with integration_workspace() as root:
            fdir = self.feature(root, "auto", [_wu("T01")])
            _set_fm(fdir / "GATE-01.md", "status", "awaiting_review")
            _commit(root)
            rc = self.run_loop(root)
            self.assertEqual(rc, 0)
            self.assertEqual(self.dispatched, [])
            self.assertEqual(self.status(fdir, "GATE-01.md"), "passed")
            self.assertEqual(len(self.events(fdir, "gate_auto_armed")), 1)
            for tnn in G2:
                self.assertEqual(self.status(fdir, f"WU-{tnn}.md"), "pending")


if __name__ == "__main__":
    unittest.main()
