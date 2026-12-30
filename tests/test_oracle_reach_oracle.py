#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0265 gate-1 oracle: `specfuse lint` names an oracle file a
later unit would create.

Runs the user-visible path end to end: writes a fixture feature under a
temporary `<root>/.specfuse/features/` and runs
`python3 -m specfuse.loop.lint_plan <folder>` in a subprocess, asserting on
stdout and the exit code. Imports only `tests._loop_loader` and the standard
library at module level, so this module passes after the unit that creates it
whatever the later units add (PLAN.md decision 24).
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import REPO_ROOT

FID = "FEAT-2026-9265"
ORACLE_0262 = (
    "python3 -m unittest tests.test_halt_decisions_pinned "
    "tests.test_status_plan_contract tests.test_status_contract"
)


def _unit(uid: str, kind: str, status: str, produces=(), *, slug: str = "x") -> str:
    fm = [f"id: {FID}/{uid}", f"type: {kind}", f"status: {status}"]
    if produces:
        fm.append("produces:")
        fm.extend(f"  - {p}" for p in produces)
    if kind == "close":
        fm.append("attempts: 0")
    return (
        "---\n" + "\n".join(fm) + "\n---\n\n"
        f"# {uid} {slug}\n\n"
        "**Objective.** Do the thing.\n\n"
        "**Context.** x\n\n"
        "**Acceptance criteria.** The thing works as described.\n\n"
        "**Do not touch.** Nothing else.\n\n"
        "**Verification.** Run the tests.\n\n"
        "**Escalation triggers.** None.\n"
    )


def build_feature(
    root: Path,
    *,
    oracle: str | None = ORACLE_0262,
    units: list | None = None,
    feature_status: str = "active",
    gate_status: str = "open",
    existing: tuple = (),
    folder: str = "FEAT-2026-9265-fixture",
) -> Path:
    """Write a fixture feature under `<root>/.specfuse/features/<folder>`.

    `units` is a list of `(id, type, status, produces)` in plan order; each
    depends on the one before it. A fifth element, a list of unit ids, replaces
    that default `depends_on`. Files in `existing` are created under `root`.
    """
    feature = root / ".specfuse" / "features" / folder
    feature.mkdir(parents=True)
    units = units if units is not None else [
        ("T04", "implementation", "draft", ["tests/test_halt_decisions_pinned.py"]),
        ("T05", "implementation", "draft", []),
        ("T06", "implementation", "draft", ["tests/test_status_plan_contract.py"]),
        ("G1-CLOSE", "close", "draft", []),
    ]
    graph = ["gates:", "  - gate: 1", "    file: GATE-01.md", "    work_units:"]
    prev = None
    for i, (uid, kind, status, produces, *rest) in enumerate(units, start=1):
        name = f"WU-{i:02d}-x.md"
        deps = ([f"{FID}/{d}" for d in rest[0]] if rest
                else ([f"{FID}/{prev}"] if prev else []))
        graph += [f"      - id: {FID}/{uid}", f"        file: {name}",
                  f"        depends_on: [{', '.join(deps)}]"]
        (feature / name).write_text(_unit(uid, kind, status, produces))
        prev = uid
    (feature / "PLAN.md").write_text(
        f"---\nfeature_id: {FID}\ntitle: Fixture\nslug: fixture\n"
        f"branch: feat/{FID}-fixture\nroadmap_goal: x\nstatus: {feature_status}\n"
        "---\n\n# Plan\n\n```yaml\n" + "\n".join(graph) + "\n```\n")
    gate = f"---\ngate: 1\nstatus: {gate_status}\n"
    if oracle is not None:
        gate += f'feature_oracle: "{oracle}"\n'
    (feature / "GATE-01.md").write_text(gate + "---\n\n# Gate 1\n")
    for rel in existing:
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("")
    return feature


def run_lint(feature: Path) -> tuple[int, list[str], str]:
    """Run the CLI; return (exit code, oracle-reach lines, full stdout)."""
    proc = subprocess.run(
        [sys.executable, "-m", "specfuse.loop.lint_plan", str(feature)],
        capture_output=True, text=True, check=False, cwd=str(REPO_ROOT))
    lines = [ln for ln in proc.stdout.splitlines() if "oracle-reach" in ln]
    return proc.returncode, lines, proc.stdout


class OracleReachEndToEndTest(unittest.TestCase):
    def _lint(self, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp), **kw)
            return run_lint(feature)

    def test_oracle_naming_a_later_units_module_warns(self):
        code, lines, out = self._lint(existing=("tests/test_status_contract.py",))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 1, out)
        line = lines[0]
        self.assertTrue(line.startswith("WARN: "), line)
        for needle in ("tests/test_status_plan_contract.py",
                       "tests.test_status_plan_contract", "/T06", "/T04", "/T05",
                       "skipped skeleton", "produces:", f"{FID}/GATE-01"):
            self.assertIn(needle, line)
        self.assertNotIn("test_halt_decisions_pinned", line)

    def test_fix_applied_prints_nothing(self):
        units = [
            ("T04", "implementation", "draft",
             ["tests/test_halt_decisions_pinned.py", "tests/test_status_plan_contract.py"]),
            ("T05", "implementation", "draft", []),
            ("T06", "implementation", "draft", ["tests/test_status_plan_contract.py"]),
            ("G1-CLOSE", "close", "draft", []),
        ]
        code, lines, out = self._lint(units=units, existing=("tests/test_status_contract.py",))
        self.assertEqual(code, 0, out)
        self.assertEqual(lines, [], out)

    def test_path_form_oracle_is_red_after_the_units_before_the_producer(self):
        units = [
            ("T01", "implementation", "draft", []),
            ("T02", "implementation", "draft", []),
            ("T03", "implementation", "draft", ["tests/functional/test_flow.py"]),
            ("G1-CLOSE", "close", "draft", []),
        ]
        code, lines, out = self._lint(
            units=units, oracle="python3 -m pytest tests/functional/test_flow.py::test_a")
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 1, out)
        self.assertIn(f"red after {FID}/T01, {FID}/T02.", lines[0])
        self.assertNotIn("T03,", lines[0].split("red after")[1])

    def test_passed_gate_prints_nothing(self):
        _, lines, out = self._lint(gate_status="passed")
        self.assertEqual(lines, [], out)

    def test_done_feature_prints_nothing(self):
        for status in ("done", "abandoned"):
            _, lines, out = self._lint(feature_status=status)
            self.assertEqual(lines, [], out)

    def test_existing_needed_file_prints_nothing(self):
        _, lines, out = self._lint(existing=("tests/test_status_plan_contract.py",))
        self.assertEqual(lines, [], out)

    def test_gate_without_oracle_prints_nothing(self):
        _, lines, out = self._lint(oracle=None)
        self.assertEqual(lines, [], out)


class ArmingEndToEndTest(unittest.TestCase):
    """`--arming` through the CLI: the same fixture is WARN + exit 0 without
    the flag and ERROR + exit 1 with it (FEAT-LOOP-2026-0265/T04)."""

    def _run(self, *flags: str, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp), **kw)
            proc = subprocess.run(
                [sys.executable, "-m", "specfuse.loop.lint_plan", str(feature), *flags],
                capture_output=True, text=True, check=False, cwd=str(REPO_ROOT))
        lines = [ln for ln in proc.stdout.splitlines() if "oracle-reach" in ln]
        return proc.returncode, lines, proc.stdout

    def test_arming_refuses_a_definite_finding(self):
        code, lines, out = self._run(
            "--arming", existing=("tests/test_status_contract.py",))
        self.assertEqual(code, 1, out)
        self.assertEqual(len(lines), 1, out)
        self.assertIn("ERROR: ", lines[0])
        self.assertIn("tests/test_status_plan_contract.py", lines[0])

    def test_without_the_flag_the_same_fixture_warns_and_exits_0(self):
        code, lines, out = self._run(existing=("tests/test_status_contract.py",))
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 1, out)
        self.assertTrue(lines[0].startswith("WARN: "), lines[0])

    def test_arming_is_clean_when_the_oracle_is_reachable(self):
        code, lines, out = self._run(
            "--arming", existing=("tests/test_status_plan_contract.py",
                                  "tests/test_status_contract.py"))
        self.assertEqual(code, 0, out)
        self.assertEqual(lines, [], out)


class TwoFirstUnitsEndToEndTest(unittest.TestCase):
    def test_second_root_producer_is_red_after_the_first_root(self):
        # T01 and T02 are both roots (no `depends_on`): the driver runs T01 first,
        # so an oracle naming B's module is red after T01 (clause 2).
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(
                Path(tmp),
                units=[("T01", "implementation", "draft", [], []),
                       ("T02", "implementation", "draft", ["tests/test_b_contract.py"], []),
                       ("G1-CLOSE", "close", "draft", [], ["T01", "T02"])],
                oracle="python3 -m unittest tests.test_b_contract")
            code, lines, out = run_lint(feature)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 1, out)
        line = lines[0]
        self.assertIn(f"{FID}/T02 produces it", line)
        self.assertIn(f"red after {FID}/T01.", line)
        self.assertNotIn(f"{FID}/T02,", line.split("red after")[1])


class ConsumerShapeEndToEndTest(unittest.TestCase):
    def test_existing_oracle_file_reports_its_import_and_its_string_literal(self):
        # The oracle file exists and needs `app/flow.py` (module-level import,
        # definite) and `docs/guide.md` (string literal, probable); T03 produces
        # both, so the oracle is red after T01 and T02 (clause 3).
        units = [
            ("T01", "implementation", "draft", []),
            ("T02", "implementation", "draft", []),
            ("T03", "implementation", "draft", ["app/flow.py", "docs/guide.md"]),
            ("G1-CLOSE", "close", "draft", []),
        ]
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature = build_feature(
                root, units=units, oracle="python3 -m unittest tests.test_consumer_flow")
            oracle_file = root / "tests" / "test_consumer_flow.py"
            oracle_file.parent.mkdir(parents=True, exist_ok=True)
            oracle_file.write_text(
                "import unittest\n"
                "from pathlib import Path\n"
                "import app.flow\n\n\n"
                "class FlowTest(unittest.TestCase):\n"
                "    def test_guide(self):\n"
                "        self.assertTrue(Path(\"docs/guide.md\").exists())\n")
            code, lines, out = run_lint(feature)
        self.assertEqual(code, 0, out)
        self.assertEqual(len(lines), 2, out)
        flow = next(ln for ln in lines if "`app/flow.py`" in ln)
        guide = next(ln for ln in lines if "`docs/guide.md`" in ln)
        self.assertNotIn("(probable)", flow)
        self.assertIn("tests/test_consumer_flow.py:3 imports app.flow", flow)
        self.assertIn("oracle-reach (probable)", guide)
        for line in lines:
            self.assertIn(f"red after {FID}/T01, {FID}/T02.", line)
            self.assertIn(f"{FID}/T03 produces it", line)


if __name__ == "__main__":
    unittest.main()
