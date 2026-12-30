#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`lint --arming` and the `auto` arm veto (FEAT-LOOP-2026-0265/T04)."""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from specfuse.loop.arm_eval import evaluate_arm_predicate
from specfuse.loop.lint_plan import lint, lint_plan_next_draft
from tests.test_oracle_reach_oracle import FID, ORACLE_0262, build_feature, run_lint, _unit

import subprocess
import sys
from tests._loop_loader import REPO_ROOT

PROBABLE_ORACLE = "python3 -m unittest tests.test_probable_flow"


def run_arming(feature: Path):
    proc = subprocess.run(
        [sys.executable, "-m", "specfuse.loop.lint_plan", str(feature), "--arming"],
        capture_output=True, text=True, check=False, cwd=str(REPO_ROOT))
    lines = [ln for ln in proc.stdout.splitlines() if "oracle-reach" in ln]
    return proc.returncode, lines, proc.stdout


class ArmingFlagTest(unittest.TestCase):
    def test_arming_flag_turns_a_definite_finding_into_an_error_and_exit_1(self):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp), existing=("tests/test_status_contract.py",))
            code, lines, out = run_arming(feature)
            plain_code, plain_lines, plain_out = run_lint(feature)
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertTrue(lines[0].lstrip(" -").startswith("ERROR: "), lines[0])
        self.assertEqual(plain_code, 0, plain_out)
        self.assertEqual(len(plain_lines), 1, plain_out)
        self.assertTrue(plain_lines[0].startswith("WARN: "), plain_lines[0])

    def test_probable_only_finding_exits_0_under_arming(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            units = [
                ("T01", "implementation", "draft", ["tests/test_oracle_file.py"]),
                ("T02", "implementation", "draft", ["docs/guide.md"]),
                ("G1-CLOSE", "close", "draft", []),
            ]
            feature = build_feature(
                root, oracle="python3 -m unittest tests.test_oracle_file", units=units)
            oracle_file = root / "tests" / "test_oracle_file.py"
            oracle_file.parent.mkdir(parents=True, exist_ok=True)
            oracle_file.write_text(
                "from pathlib import Path\n\n"
                "def test():\n    assert Path('docs/guide.md').exists()\n")
            code, lines, out = run_arming(feature)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 1, out)
        self.assertTrue(lines[0].startswith("WARN: "), lines[0])
        self.assertIn("(probable)", lines[0])

    def test_no_finding_gives_equal_lists(self):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(
                Path(tmp), existing=("tests/test_status_plan_contract.py",
                                     "tests/test_status_contract.py"))
            self.assertEqual(lint(feature), lint(feature, arming=True))


def _two_gate_feature(root: Path, *, gate2_units: list) -> Path:
    """Gate 1 done; gate 2 holds the plan-next drafts in `gate2_units`
    (id, produces)."""
    feature = root / ".specfuse" / "features" / "FEAT-2026-9265-fixture"
    feature.mkdir(parents=True)
    graph = ["gates:", "  - gate: 1", "    file: GATE-01.md", "    work_units:",
             f"      - id: {FID}/T01", "        file: WU-01-x.md",
             "        depends_on: []",
             "  - gate: 2", "    file: GATE-02.md", "    work_units:"]
    (feature / "WU-01-x.md").write_text(_unit("T01", "implementation", "done"))
    prev = None
    for i, (uid, produces) in enumerate(gate2_units, start=2):
        name = f"WU-{i:02d}-x.md"
        graph += [f"      - id: {FID}/{uid}", f"        file: {name}",
                  f"        depends_on: [{prev or ''}]"]
        text = _unit(uid, "implementation", "draft", produces)
        text = text.replace(
            "status: draft\n", "status: draft\nplanned_cost_usd: 1.0\nprovenance: RETRO-1\n", 1)
        (feature / name).write_text(text)
        prev = f"{FID}/{uid}"
    (feature / "PLAN.md").write_text(
        f"---\nfeature_id: {FID}\ntitle: Fixture\nslug: fixture\n"
        f"branch: feat/{FID}-fixture\nroadmap_goal: x\nstatus: active\n"
        "---\n\n# Plan\n\n```yaml\n" + "\n".join(graph) + "\n```\n")
    (feature / "GATE-01.md").write_text("---\ngate: 1\nstatus: passed\n---\n\n# Gate 1\n")
    (feature / "GATE-02-REVIEW.md").write_text("---\nopen_questions: []\n---\n\n# Review\n")
    (feature / "PLAN.baseline.json").write_text(json.dumps({"gates": [
        {"gate": 1, "work_units": [{
            "id": f"{FID}/T01", "type": "implementation", "goal": "T01 x",
            "planned_cost_usd": 2.0}]},
        {"gate": 2, "work_units": []}]}))
    (feature / "GATE-02.md").write_text(
        f'---\ngate: 2\nstatus: open\nfeature_oracle: "{ORACLE_0262}"\n---\n\n# Gate 2\n')
    return feature


BAD_DRAFTS = [("T02", ["tests/test_halt_decisions_pinned.py"]), ("T03", []),
              ("T04", ["tests/test_status_plan_contract.py"])]
FIXED_DRAFTS = [("T02", ["tests/test_halt_decisions_pinned.py",
                         "tests/test_status_plan_contract.py"]),
                ("T03", []), ("T04", ["tests/test_status_plan_contract.py"])]


class AutoArmVetoTest(unittest.TestCase):
    def _existing(self, root: Path):
        path = root / "tests" / "test_status_contract.py"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")

    def test_definite_finding_on_the_next_gate_is_returned_and_vetoes_the_arm(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._existing(root)
            feature = _two_gate_feature(root, gate2_units=BAD_DRAFTS)
            warns = lint_plan_next_draft(feature, 1)
            decision = evaluate_arm_predicate(feature, 1)
        self.assertEqual(len([w for w in warns if "oracle-reach" in w]), 1, warns)
        self.assertIn("tests/test_status_plan_contract.py", warns[-1])
        self.assertEqual(decision.classes["plan_next_lint"].status, "fired")
        self.assertIn("oracle-reach", decision.classes["plan_next_lint"].reason)
        self.assertFalse(decision.would_arm)

    def test_fixed_drafts_give_neither(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._existing(root)
            feature = _two_gate_feature(root, gate2_units=FIXED_DRAFTS)
            warns = lint_plan_next_draft(feature, 1)
            decision = evaluate_arm_predicate(feature, 1)
        self.assertEqual([w for w in warns if "oracle-reach" in w], [], warns)
        self.assertEqual(decision.classes["plan_next_lint"].status, "clean")

    def test_finding_on_gate_1_alone_is_not_returned_for_gate_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            self._existing(root)
            feature = build_feature(root)
            (feature / "GATE-02.md").write_text("---\ngate: 2\nstatus: open\n---\n\n# Gate 2\n")
            plan = (feature / "PLAN.md").read_text()
            plan = plan.replace(
                "\n```\n", "\n  - gate: 2\n    file: GATE-02.md\n    work_units: []\n```\n", 1)
            (feature / "PLAN.md").write_text(plan)
            self.assertEqual(
                [w for w in lint_plan_next_draft(feature, 1) if "oracle-reach" in w], [])


if __name__ == "__main__":
    unittest.main()
