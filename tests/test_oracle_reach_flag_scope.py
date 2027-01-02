#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Oracle-reach flag scope: the plan-next hook and `lint --closing` (#3971).

FEAT-LOOP-2026-0265's flag-scope table says:

* "driver plan-next hook (`plan_next_draft_lint` event) | definite, gate N+1
  only | printed, event `blocking: false` as today"
* "`specfuse lint --closing` | no | skips the structural lint"

`PlanNextHookTest` drives `loop.run()` through a passing `plan-next` unit on a
two-gate fixture whose gate 2 drafts carry a definite oracle-reach finding, and
asserts the printed `WARN (plan-next-draft lint)` line and the single
non-blocking `plan_next_draft_lint` event. `ClosingFlagTest` runs
`lint_plan <folder> --closing` on the 0262-shaped fixture and asserts no
oracle-reach line.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specfuse.loop.plan_baseline import load_plan_graph, write_baseline_if_absent
from tests._loop_loader import REPO_ROOT, load_loop
from tests._workspace import integration_workspace, with_deliverable
from tests.test_oracle_reach_arming import BAD_DRAFTS
from tests.test_oracle_reach_oracle import FID, ORACLE_0262, _unit, build_feature

loop = load_loop()

FOLDER = "FEAT-2026-9265-fixture"
PLAN_NEXT = f"{FID}/G1-PLAN"
EXISTING_ORACLE_FILE = "tests/test_status_contract.py"


def _write_plan_next_feature(root: Path) -> Path:
    """Gate 1: T01 done, then a pending `plan-next` unit. Gate 2: the
    `BAD_DRAFTS` cohort (a definite oracle-reach finding against the 0262
    oracle). Committed so the driver starts from a clean tree."""
    feature = root / ".specfuse" / "features" / FOLDER
    feature.mkdir(parents=True)
    graph = ["gates:", "  - gate: 1", "    file: GATE-01.md", "    work_units:",
             f"      - id: {FID}/T01", "        file: WU-01-x.md",
             "        depends_on: []",
             f"      - id: {PLAN_NEXT}", "        file: WU-91-plan.md",
             f"        depends_on: [{FID}/T01]",
             "  - gate: 2", "    file: GATE-02.md", "    work_units:"]
    (feature / "WU-01-x.md").write_text(_unit("T01", "implementation", "done"))
    (feature / "WU-91-plan.md").write_text(
        _unit("G1-PLAN", "plan-next", "pending").replace(
            "status: pending\n", "status: pending\nattempts: 0\n", 1))
    prev = None
    for i, (uid, produces) in enumerate(BAD_DRAFTS, start=2):
        name = f"WU-{i:02d}-x.md"
        graph += [f"      - id: {FID}/{uid}", f"        file: {name}",
                  f"        depends_on: [{prev or ''}]"]
        text = _unit(uid, "implementation", "draft", produces).replace(
            "status: draft\n",
            "status: draft\nplanned_cost_usd: 1.0\nprovenance: RETRO-1\n", 1)
        (feature / name).write_text(text)
        prev = f"{FID}/{uid}"
    (feature / "PLAN.md").write_text(
        f"---\nfeature_id: {FID}\ntitle: Fixture\nslug: fixture\n"
        f"branch: feat/{FID}-fixture\nroadmap_goal: x\nstatus: active\n"
        "---\n\n# Plan\n\n```yaml\n" + "\n".join(graph) + "\n```\n")
    (feature / "GATE-01.md").write_text("---\ngate: 1\nstatus: open\n---\n\n# Gate 1\n")
    (feature / "GATE-02.md").write_text(
        f'---\ngate: 2\nstatus: open\nfeature_oracle: "{ORACLE_0262}"\n---\n\n# Gate 2\n')
    (feature / "GATE-02-REVIEW.md").write_text(
        "---\nopen_questions: []\n---\n\n# Review\n")
    write_baseline_if_absent(feature, load_plan_graph(feature))
    existing = root / EXISTING_ORACLE_FILE
    existing.parent.mkdir(parents=True, exist_ok=True)
    existing.write_text("")
    (root / ".gitignore").write_text(
        ".specfuse/.loop.lock\n.specfuse/.scratch-*\n"
        ".specfuse/scripts/__pycache__/\n")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "fixture"],
                   check=True)
    return feature


def _events(feature: Path, event_type: str) -> list[dict]:
    path = feature / "events.jsonl"
    if not path.exists():
        return []
    rows = [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]
    return [e for e in rows if e.get("event_type") == event_type]


class PlanNextHookTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)

    def _patch(self, name: str, replacement):
        original = getattr(loop, name)
        self.addCleanup(setattr, loop, name, original)
        setattr(loop, name, replacement)

    def test_definite_next_gate_finding_is_printed_and_logged_non_blocking(self):
        with integration_workspace() as root:
            os.chdir(root)
            feature = _write_plan_next_feature(root)
            self._patch("dispatch", with_deliverable(
                lambda wu, failure_note, cost_tracking=True:
                "```result\nstatus: complete\n```\n"))
            self._patch("verify", lambda wu, fd, cfg=None: (True, "(stub)"))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                loop.run(None, dry_run=False, no_baseline_probe=True)
            stdout = out.getvalue()
            events = _events(feature, "plan_next_draft_lint")
            completed = [e for e in _events(feature, "task_completed")
                         if e["correlation_id"] == PLAN_NEXT]

        self.assertTrue(completed, stdout)
        printed = [ln for ln in stdout.splitlines()
                   if "WARN (plan-next-draft lint):" in ln and "oracle-reach" in ln]
        self.assertEqual(len(printed), 1, stdout)
        self.assertIn("tests/test_status_plan_contract.py", printed[0])

        self.assertEqual(len(events), 1, events)
        event = events[0]
        self.assertEqual(event["correlation_id"], PLAN_NEXT)
        payload = event["payload"]
        self.assertIs(payload["blocking"], False)
        self.assertEqual(payload["gate"], 1)
        reach = [w for w in payload["warns"] if "oracle-reach" in w]
        self.assertEqual(len(reach), 1, payload["warns"])
        self.assertIn("tests/test_status_plan_contract.py", reach[0])
        self.assertIn(reach[0], printed[0])


class ClosingFlagTest(unittest.TestCase):
    def test_closing_prints_no_oracle_reach_line_on_the_0262_fixture(self):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp), existing=(EXISTING_ORACLE_FILE,))
            plain = subprocess.run(
                [sys.executable, "-m", "specfuse.loop.lint_plan", str(feature)],
                capture_output=True, text=True, check=False, cwd=str(REPO_ROOT))
            closing = subprocess.run(
                [sys.executable, "-m", "specfuse.loop.lint_plan", str(feature),
                 "--closing"],
                capture_output=True, text=True, check=False, cwd=str(REPO_ROOT))
        # Control: the same fixture does carry a finding without the flag.
        self.assertEqual(
            len([ln for ln in plain.stdout.splitlines() if "oracle-reach" in ln]),
            1, plain.stdout)
        both = closing.stdout + closing.stderr
        self.assertNotIn("oracle-reach", both)
        self.assertNotIn("structurally valid", both)


if __name__ == "__main__":
    unittest.main()
