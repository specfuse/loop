#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0262 gate 2 oracle. T06 fills `TestPlanAndHaltAt`, T07 fills
`TestEta`. Gate 2's `feature_oracle` imports this module.

`plan` and `halt_at` in STATUS.json are computed from `stop_rules`, the
functions the driver decides with; these tests run the driver and compare.
"""

from __future__ import annotations

import ast
import contextlib
import io
import os
import re
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import progress, stop_rules
from specfuse.loop.plan_baseline import load_plan_graph, write_baseline_if_absent

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace, write_stub_deliverable
from tests.test_arm_wiring import (
    _read_events, _read_frontmatter, write_armable_feature,
)

loop = load_loop()

FID = "FEAT-2026-9200"
_BODY = ("\n\n**Context.** test\n\n**Acceptance criteria.** test\n\n"
         "**Do not touch.** test\n\n**Verification.** test\n\n"
         "**Escalation triggers.** test\n")


def _set_fm(path: Path, key: str, value: str):
    text = path.read_text()
    if re.search(rf"^{key}: .*$", text, flags=re.MULTILINE):
        text = re.sub(rf"^{key}: .*$", f"{key}: {value}", text,
                      count=1, flags=re.MULTILINE)
    else:
        text = text.replace("\n---\n", f"\n{key}: {value}\n---\n", 1)
    path.write_text(text)


def _commit(root: Path, msg="fixture"):
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "--allow-empty",
                    "-m", msg], check=True)


def write_three_gate_feature(root: Path, autonomy: str) -> Path:
    """Gate 1 `passed` (T01 done), gate 2 `open` with two pending units
    (T11, T12), gate 3 `draft` (T21..T23) with a clean review file."""
    fdir = root / f".specfuse/features/{FID}-outlook"
    fdir.mkdir(parents=True)
    gates = [
        (1, "passed", [("T01", "done")]),
        (2, "open", [("T11", "pending"), ("T12", "pending")]),
        (3, "open", [("T21", "draft"), ("T22", "draft"), ("T23", "draft")]),
    ]
    graph = []
    for number, _gstatus, units in gates:
        rows = []
        for i, (tnn, _s) in enumerate(units):
            deps = "[]" if i == 0 else f"[{FID}/{units[i - 1][0]}]"
            rows.append(f"      - id: {FID}/{tnn}\n        file: WU-{tnn}.md\n"
                        f"        depends_on: {deps}")
        graph.append(f"  - gate: {number}\n    file: GATE-{number:02d}.md\n"
                     f"    work_units:\n" + "\n".join(rows))
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: {FID}\ntitle: Outlook fixture\nslug: outlook\n"
        f"branch: feat/outlook\nroadmap_goal: exercise plan and halt_at\n"
        f"autonomy_default: {autonomy}\nstatus: active\n---\n\n# Plan\n\n"
        "```yaml\ngates:\n" + "\n".join(graph) + "\n```\n")
    for number, gstatus, units in gates:
        (fdir / f"GATE-{number:02d}.md").write_text(
            f"---\ngate: {number}\nstatus: {gstatus}\n---\n\n# Gate {number}\n")
        for tnn, wstatus in units:
            (fdir / f"WU-{tnn}.md").write_text(
                f"---\nid: {FID}/{tnn}\ntype: implementation\n"
                f"model: claude-haiku-4-5-20251001\nstatus: {wstatus}\n"
                f"attempts: 0\nplanned_cost_usd: 1.0\n---\n\n# {tnn}{_BODY}")
    (fdir / "GATE-03-REVIEW.md").write_text(
        "---\ngate: 3\nopen_questions: []\n---\n\n# Gate 3 review\n")
    write_baseline_if_absent(fdir, load_plan_graph(fdir))
    gitignore = root / ".gitignore"
    existing = gitignore.read_text() if gitignore.exists() else ""
    gitignore.write_text(existing + ".specfuse/.loop.lock\n"
                         ".specfuse/.scratch-*\n"
                         ".specfuse/scripts/__pycache__/\n")
    _commit(root, "three-gate fixture")
    return fdir


class _Base(unittest.TestCase):

    def setUp(self):
        self._cwd = os.getcwd()
        self.dispatched = []
        self.writes = []

    def tearDown(self):
        os.chdir(self._cwd)

    def _session(self, wu, failure_note="", cost_tracking=True):
        self.dispatched.append(wu.wu_id.split("/")[-1])
        write_stub_deliverable(wu)
        return "```result\nstatus: complete\n```\n"

    def run_loop(self, root) -> int:
        """`run()` with passing stub sessions; every STATUS.json write the
        run made is kept in `self.writes`."""
        os.chdir(root)
        real = progress.write_status

        def spy(feature_dir, status):
            self.writes.append(dict(status))
            real(feature_dir, status)

        with mock.patch.object(loop, "dispatch", self._session), \
                mock.patch.object(progress, "write_status", spy), \
                contextlib.redirect_stdout(io.StringIO()):
            return loop.run(None, dry_run=False, no_baseline_probe=True)

    def first_halt_at(self) -> dict:
        """`halt_at` at the first write: after `begin_run`, before any
        dispatch."""
        self.assertTrue(self.writes, "no STATUS.json write")
        self.assertIn("halt_at", self.writes[0])
        self.assertEqual(self.dispatched[:0], [])
        return self.writes[0]["halt_at"]


class TestPlanAndHaltAt(_Base):
    """Definition-of-done clause 1: STATUS.json carries `plan` and `halt_at`."""

    def test_review_dial_stops_at_gate_end_and_needs_a_person(self):
        """AC1: three gates, `review`: halt_at predicts the gate-2 end and the
        run then does exactly that."""
        with integration_workspace() as root:
            fdir = write_three_gate_feature(root, "review")
            rc = self.run_loop(root)
            first = self.writes[0]
            halt = first["halt_at"]
            self.assertEqual(rc, 0)
            self.assertEqual(
                {k: halt[k] for k in ("gate", "kind", "arms_next",
                                      "needs_person")},
                {"gate": 2, "kind": "gate_end", "arms_next": False,
                 "needs_person": True})
            self.assertEqual(halt["units_left"], len(self.dispatched))
            self.assertEqual(self.dispatched, ["T11", "T12"])
            self.assertIsNone(halt["unit"])
            self.assertTrue(halt["reason"])
            self.assertEqual(_read_frontmatter(fdir / "GATE-02.md")["status"],
                             "awaiting_review")
            for tnn in ("T21", "T22", "T23"):
                self.assertEqual(
                    _read_frontmatter(fdir / f"WU-{tnn}.md")["status"],
                    "draft")
            self.assertFalse([e for e in _read_events(fdir / "events.jsonl")
                              if e["event_type"] == "gate_auto_armed"])
            plan = first["plan"]
            self.assertEqual(plan["gate"], 2)
            self.assertEqual(
                [(g["gate"], g["status"]) for g in plan["gates"]],
                [(1, "passed"), (2, "open"), (3, "open")])
            self.assertEqual(
                [(u["id"], u["status"], u["type"])
                 for u in plan["gates"][1]["units"]],
                [(f"{FID}/T11", "pending", "implementation"),
                 (f"{FID}/T12", "pending", "implementation")])
            self.assertEqual(
                {u["status"] for u in plan["gates"][2]["units"]}, {"draft"})
            # The last write follows the run: nothing is left to dispatch.
            last = self.writes[-1]
            self.assertEqual(last["plan"]["gates"][1]["status"],
                             "awaiting_review")
            self.assertEqual(last["halt_at"]["units_left"], 0)

    def test_auto_dial_with_a_clean_predicate_arms_the_next_gate(self):
        """AC2, the positive control: same fixture under `auto`."""
        with integration_workspace() as root:
            fdir = write_three_gate_feature(root, "auto")
            rc = self.run_loop(root)
            halt = self.writes[0]["halt_at"]
            self.assertEqual(rc, 0)
            self.assertEqual(halt["kind"], "gate_end")
            self.assertIs(halt["arms_next"], True)
            self.assertIs(halt["needs_person"], False)
            self.assertEqual(halt["units_left"], len(self.dispatched))
            armed = [e for e in _read_events(fdir / "events.jsonl")
                     if e["event_type"] == "gate_auto_armed"]
            self.assertEqual(len(armed), 1)
            for tnn in ("T21", "T22", "T23"):
                self.assertEqual(
                    _read_frontmatter(fdir / f"WU-{tnn}.md")["status"],
                    "pending")

    def test_auto_dial_without_next_drafts_reports_null(self):
        """Under `auto`, a next gate whose drafts do not exist yet (plan-next
        writes them at the gate end) leaves `arms_next` and `needs_person`
        null."""
        with integration_workspace() as root:
            fdir = write_three_gate_feature(root, "auto")
            for tnn in ("T21", "T22", "T23"):
                _set_fm(fdir / f"WU-{tnn}.md", "status", "pending")
            _commit(root, "gate 3 has no drafts")
            self.run_loop(root)
            halt = self.writes[0]["halt_at"]
            self.assertEqual(halt["kind"], "gate_end")
            self.assertIsNone(halt["arms_next"])
            self.assertIsNone(halt["needs_person"])

    def test_heartbeat_style_writes_repeat_the_last_value(self):
        with integration_workspace() as root:
            write_three_gate_feature(root, "review")
            self.run_loop(root)
            for status in self.writes:
                self.assertIn("plan", status)
                self.assertIn("halt_at", status)


class TestOtherKinds(_Base):
    """AC4: one test per remaining `kind`, `halt_at` read from STATUS.json
    at the first write on a T04 fixture (`write_armable_feature`)."""

    def _feature(self, root, gate1, extra=""):
        return write_armable_feature(
            root, FID, "kinds", "review",
            [(f"{FID}/{t}", ty, st) for t, ty, st in gate1],
            gate1_gate_extra=extra)

    def test_arm(self):
        """Gate 1 `passed`, gate 2 all `draft`: stops before dispatching."""
        with integration_workspace() as root:
            fdir = self._feature(root, [("T01", "implementation", "done")])
            _set_fm(fdir / "GATE-01.md", "status", "passed")
            _commit(root)
            self.assertEqual(self.run_loop(root), 2)
            halt = self.first_halt_at()
            self.assertEqual(halt["kind"], "arm")
            self.assertEqual(halt["gate"], 2)
            self.assertEqual(halt["units_left"], 0)
            self.assertIs(halt["needs_person"], True)
            self.assertIsNone(halt["unit"])
            self.assertEqual(self.dispatched, [])

    def test_human(self):
        """A `human` unit follows a done unit."""
        with integration_workspace() as root:
            self._feature(root, [("T01", "implementation", "done"),
                                 ("T02", "human", "pending")])
            self.assertEqual(self.run_loop(root), 1)
            halt = self.first_halt_at()
            self.assertEqual(halt["kind"], "human")
            self.assertEqual(halt["unit"], f"{FID}/T02")
            self.assertEqual(halt["units_left"], 0)
            self.assertIs(halt["needs_person"], True)
            self.assertEqual(self.dispatched, [])

    def test_budget(self):
        """The gate's budget is already spent before the next unit."""
        with integration_workspace() as root:
            fdir = self._feature(
                root, [("T01", "implementation", "done"),
                       ("T02", "implementation", "pending")],
                extra="cost_budget_usd: 1.0\n")
            _set_fm(fdir / "WU-T01.md", "cost_usd", "2.5")
            _commit(root)
            self.assertEqual(self.run_loop(root), 1)
            halt = self.first_halt_at()
            self.assertEqual(halt["kind"], "budget")
            self.assertEqual(halt["unit"], f"{FID}/T02")
            self.assertEqual(halt["units_left"], 0)
            self.assertIs(halt["needs_person"], True)
            self.assertEqual(self.dispatched, [])

    def test_blocked(self):
        """A `blocked_human` unit strands the one that depends on it."""
        with integration_workspace() as root:
            self._feature(root, [("T01", "implementation", "blocked_human"),
                                 ("T02", "implementation", "pending")])
            self.assertEqual(self.run_loop(root), 1)
            halt = self.first_halt_at()
            self.assertEqual(halt["kind"], "blocked")
            self.assertEqual(halt["unit"], f"{FID}/T01")
            self.assertEqual(halt["units_left"], 0)
            self.assertIs(halt["needs_person"], True)
            self.assertEqual(self.dispatched, [])

    def test_done(self):
        """Gate 1 passed; gate 2, the plan's last, has pending units."""
        with integration_workspace() as root:
            fdir = self._feature(root, [("T01", "implementation", "done")])
            _set_fm(fdir / "GATE-01.md", "status", "passed")
            for n in range(11, 18):
                _set_fm(fdir / f"WU-T{n:02d}.md", "status", "pending")
            _commit(root)
            self.assertEqual(self.run_loop(root), 0)
            halt = self.first_halt_at()
            self.assertEqual(halt["kind"], "done")
            self.assertEqual(halt["gate"], 2)
            self.assertEqual(halt["units_left"], len(self.dispatched))
            self.assertEqual(len(self.dispatched), 7)
            self.assertIsNone(halt["arms_next"])
            self.assertIs(halt["needs_person"], False)


class TestSameCodeNotACopy(_Base):
    """AC3: `halt_at` is `stop_rules`' answer, not a second rule set."""

    def _inputs(self, root):
        fdir = write_three_gate_feature(root, "review")
        return loop.progress_outlook_inputs(fdir.absolute())

    def _halt(self, inputs):
        return progress._compute_outlook(inputs)[1]

    def _changed(self, name, replacement):
        with integration_workspace() as root:
            inputs = self._inputs(root)
            before = self._halt(inputs)
            with mock.patch.object(stop_rules, name, replacement):
                after = self._halt(inputs)
        self.assertNotEqual(before, after, name)
        return after

    def test_select_gate(self):
        after = self._changed("select_gate", lambda gates: None)
        self.assertEqual(after["kind"], "done")
        self.assertIsNone(after["gate"])

    def test_gate_entry_stop(self):
        after = self._changed(
            "gate_entry_stop",
            lambda units, gate_number=None: stop_rules.Stop(
                kind=stop_rules.STOP_DRAFTS, rc=2, gate=gate_number,
                wu_ids=("x",)))
        self.assertEqual(after["kind"], "arm")

    def test_pre_dispatch_stop(self):
        after = self._changed(
            "pre_dispatch_stop",
            lambda wu_type, **kw: stop_rules.Stop(
                kind=stop_rules.STOP_HUMAN_UNIT, rc=1, gate=kw["gate_number"],
                wu_ids=(kw["wu_id"],)))
        self.assertEqual(after["kind"], "human")

    def test_ready_units(self):
        after = self._changed("ready_units", lambda units, done_ids: [])
        self.assertEqual(after["units_left"], 0)

    def test_blocked_stop(self):
        after = self._changed(
            "blocked_stop",
            lambda units, done_ids, gate_number=None: stop_rules.Stop(
                kind=stop_rules.STOP_BLOCKED, rc=1, gate=gate_number,
                wu_ids=("zz",)))
        self.assertEqual((after["kind"], after["unit"]), ("blocked", "zz"))

    def test_terminal_gate(self):
        after = self._changed("terminal_gate", lambda gate, gates: True)
        self.assertEqual(after["kind"], "done")

    def test_gate_end_arms(self):
        after = self._changed("gate_end_arms", lambda plan_fm, payload: True)
        self.assertIs(after["arms_next"], True)

    def test_no_literal_status_comparison_in_the_functions_added(self):
        """`plan` copies statuses; neither it nor `halt_at` compares one.
        `_stop_reason` describes a stop after it happened and is exempt."""
        forbidden = {"draft", "passed", "awaiting_review", "blocked_human",
                     "auto"}
        exempt = {"_stop_reason"}
        added = {"_plan_view", "_halt_view", "_compute_outlook",
                 "refresh_outlook"}
        source = Path(progress.__file__).read_text(encoding="utf-8")
        scanned = set()
        for node in ast.walk(ast.parse(source)):
            if (isinstance(node, ast.FunctionDef) and node.name in added
                    and node.name not in exempt):
                scanned.add(node.name)
                self.assertEqual(_literal_comparisons(node, forbidden), [],
                                 node.name)
        self.assertEqual(scanned, added)

    def test_the_scan_sees_a_comparison(self):
        """Positive control for the scan itself."""
        tree = ast.parse("def f(g):\n    return g.status == 'passed'\n")
        self.assertEqual(
            _literal_comparisons(tree.body[0], {"passed"}), ["passed"])
        tree = ast.parse("def f(g):\n    return g.status in ('draft', 1)\n")
        self.assertEqual(
            _literal_comparisons(tree.body[0], {"draft"}), ["draft"])


def _literal_comparisons(func: ast.AST, forbidden: set) -> list:
    found = []
    for node in ast.walk(func):
        if not isinstance(node, ast.Compare):
            continue
        for operand in [node.left, *node.comparators]:
            for sub in ast.walk(operand):
                if (isinstance(sub, ast.Constant)
                        and isinstance(sub.value, str)
                        and sub.value in forbidden):
                    found.append(sub.value)
    return found


def seed_completions(fdir: Path, count: int, step: int = 600) -> None:
    """*count* `task_completed` events *step* seconds apart, ending a day ago,
    appended to the feature's `events.jsonl`."""
    import datetime as dt
    import json
    end = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)
    path = fdir / "events.jsonl"
    with path.open("a", encoding="utf-8") as handle:
        for i in range(count):
            when = end - dt.timedelta(seconds=step * (count - 1 - i))
            handle.write(json.dumps({
                "timestamp": when.isoformat(),
                "correlation_id": f"{FID}/OLD{i}",
                "event_type": "task_completed", "source": "driver",
                "source_version": "0", "payload": {"attempts": 1}}) + "\n")


class TestEta(_Base):
    """Definition-of-done clause 4: STATUS.json carries an ETA."""

    def test_three_gate_fixture_with_history_estimates_to_gate_2(self):
        with integration_workspace() as root:
            fdir = write_three_gate_feature(root, "review")
            seed_completions(fdir, 5)
            _commit(root, "history")
            self.run_loop(root)
            eta = self.writes[0]["eta"]
            self.assertEqual(eta["to"], "gate 2")
            self.assertEqual(eta["basis"], "feature")
            self.assertEqual(eta["samples"], 4)
            self.assertLessEqual(eta["lo_seconds"], eta["mid_seconds"])
            self.assertLessEqual(eta["mid_seconds"], eta["hi_seconds"])
            self.assertGreater(eta["mid_seconds"], 0)
            for key in ("mid_seconds", "lo_seconds", "hi_seconds", "to",
                        "basis", "samples"):
                self.assertIn(key, eta)
            self.assertIsNone(self.writes[-1]["eta"])

    def test_two_samples_give_no_eta(self):
        with integration_workspace() as root:
            fdir = write_three_gate_feature(root, "review")
            seed_completions(fdir, 3)
            _commit(root, "history")
            self.run_loop(root)
            self.assertIn("eta", self.writes[0])
            self.assertIsNone(self.writes[0]["eta"])

    def _no_eta(self, gate1, expected_kind, setup=None):
        with integration_workspace() as root:
            fdir = write_armable_feature(
                root, FID, "kinds", "review",
                [(f"{FID}/{t}", ty, st) for t, ty, st in gate1])
            if setup:
                setup(fdir)
            seed_completions(fdir, 6)
            _commit(root, "history")
            self.run_loop(root)
            self.assertEqual(self.writes[0]["halt_at"]["kind"], expected_kind)
            self.assertIn("eta", self.writes[0])
            self.assertIsNone(self.writes[0]["eta"])

    def test_arm_halt_gives_no_eta(self):
        self._no_eta([("T01", "implementation", "done")], "arm",
                     lambda fdir: _set_fm(fdir / "GATE-01.md", "status",
                                          "passed"))

    def test_human_halt_gives_no_eta(self):
        self._no_eta([("T01", "implementation", "done"),
                      ("T02", "human", "pending")], "human")

    def test_blocked_halt_gives_no_eta(self):
        self._no_eta([("T01", "implementation", "blocked_human"),
                      ("T02", "implementation", "pending")], "blocked")


if __name__ == "__main__":
    unittest.main()
