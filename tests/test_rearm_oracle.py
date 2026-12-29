#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`python3 -m specfuse.loop.rearm` re-arms a blocked unit in one write."""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import REPO_ROOT, load_loop

loop = load_loop()

PLAN = (
    "---\nfeature_id: {fid}\ntitle: t\nbranch: feat/t\nroadmap_goal: t\n"
    "status: active\n---\n\n# Plan\n\n```yaml\ngates:\n"
    "  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
    "      - id: {fid}/T01\n        file: WU-01.md\n        depends_on: []\n"
    "```\n"
)
BODY = (
    "\n# T01 — thing\n\nBody text: keep me.\n\n- item\n\n"
    "**Context.** c\n\n**Acceptance criteria.**\n\n1. a\n\n"
    "**Do not touch.** n\n\n**Verification.** v\n\n"
    "**Escalation triggers.** e\n"
)
CLOSE_WU = (
    "---\nid: {fid}/T02\ntype: close\nstatus: pending\nattempts: 0\n"
    "depends_on: [{fid}/T01]\n---\n" + BODY.replace("T01", "T02")
)
BLOCKED = (
    "---\nid: {fid}/T01\ntype: implementation\nstatus: blocked_human\n"
    "attempts: 3\ncost_usd: 1.25\nduration_seconds: 42.5\n---\n" + BODY
)
REARMED_ONCE = (
    "---\nid: {fid}/T01\ntype: close\nstatus: done\nattempts: 1\n"
    "re_arm_count: 1\nre_arm_history:\n  -\n"
    "    timestamp: 2026-12-02T10:00:00+00:00\n"
    "    prior_status: done\n    prior_attempts: 1\n"
    "    prior_cost_usd: 0.5\n    prior_duration_seconds: 3.0\n"
    "    reason: \"status: done\"\n---\n" + BODY
)


class Base(unittest.TestCase):
    fid = "FEAT-2099-0001"
    folder = "FEAT-2099-0001-fixture"

    def make(self, wu_text: str) -> Path:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        feat = self.root / ".specfuse" / "features" / self.folder
        feat.mkdir(parents=True)
        plan = PLAN.format(fid=self.fid)
        if "type: close\n" not in wu_text:
            plan = plan.replace("```\n", (
                f"      - id: {self.fid}/T02\n        file: WU-02.md\n"
                f"        depends_on: [{self.fid}/T01]\n```\n"), 1) \
                if plan.endswith("```\n") else plan
            follow = CLOSE_WU
            if "type: close-intermediate" in wu_text:
                follow = CLOSE_WU.replace("type: close", "type: plan-next")
            (feat / "WU-02.md").write_text(follow.format(fid=self.fid))
        (feat / "PLAN.md").write_text(plan)
        (feat / "GATE-01.md").write_text(
            "---\ngate: 1\nstatus: open\nfeature_oracle: \"true\"\n---\n\n# G\n")
        (feat / "WU-01.md").write_text(wu_text.format(fid=self.fid))
        return feat / "WU-01.md"

    def run_rearm(self, *args):
        env = dict(os.environ, PYTHONPATH=str(REPO_ROOT))
        return subprocess.run(
            [sys.executable, "-m", "specfuse.loop.rearm", *args],
            cwd=self.root, env=env, capture_output=True, text=True,
            check=False)


class RearmEndToEnd(Base):
    def test_blocked_unit_is_rearmed(self):
        wu = self.make(BLOCKED)
        reason = "fixed the thing: now ok"
        r = self.run_rearm(f"{self.fid}/T01", "--reason", reason)
        self.assertEqual(r.returncode, 0, r.stderr)
        fm, body = loop.read_frontmatter(wu)
        self.assertEqual(fm["status"], "pending")
        self.assertEqual(fm["attempts"], 0)
        self.assertEqual(fm["re_arm_count"], 1)
        (entry,) = fm["re_arm_history"]
        self.assertEqual(entry["prior_status"], "blocked_human")
        self.assertEqual(entry["prior_attempts"], 3)
        self.assertEqual(float(entry["prior_cost_usd"]), 1.25)
        self.assertEqual(float(entry["prior_duration_seconds"]), 42.5)
        self.assertEqual(entry["reason"], reason)
        self.assertTrue(entry["timestamp"])
        self.assertEqual(body, "\n".join(BODY.splitlines()))
        last = r.stdout.strip().splitlines()[-1]
        env_cwd = os.getcwd()
        os.chdir(self.root)
        try:
            expected = loop.resume_command_for(self.fid)
        finally:
            os.chdir(env_cwd)
        self.assertEqual(last, expected)

    def test_second_rearm_appends(self):
        wu = self.make(REARMED_ONCE)
        before = wu.read_text().splitlines()
        hist_start = before.index("re_arm_history:")
        hist_lines = before[hist_start:before.index("---", 1)]
        r = self.run_rearm("T01", "--feature", self.fid, "--reason", "again")
        self.assertEqual(r.returncode, 0, r.stderr)
        text = wu.read_text()
        for line in hist_lines:
            self.assertIn(line + "\n", text)
        fm, _ = loop.read_frontmatter(wu)
        self.assertEqual(fm["re_arm_count"], 2)
        self.assertEqual(fm["status"], "pending")
        self.assertEqual(len(fm["re_arm_history"]), 2)
        self.assertEqual(fm["re_arm_history"][0]["reason"], "status: done")
        self.assertEqual(fm["re_arm_history"][1]["reason"], "again")
        self.assertEqual(fm["re_arm_history"][1]["prior_status"], "done")


class RearmResolvesIds(Base):
    def test_bare_id_with_feature(self):
        self.make(BLOCKED)
        r = self.run_rearm("T01", "--feature", self.fid, "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_initiative_id(self):
        self.fid = "INIT-2099-0001/F01"
        self.folder = "INIT-2099-0001-F01-x"
        wu = self.make(BLOCKED)
        r = self.run_rearm("INIT-2099-0001/F01/T01", "--reason", "x")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(loop.read_frontmatter(wu)[0]["status"], "pending")

    def test_unknown_id_exits_1(self):
        self.make(BLOCKED)
        r = self.run_rearm(f"{self.fid}/T99", "--reason", "x")
        self.assertEqual(r.returncode, 1)
        self.assertIn("T99", r.stderr)


if __name__ == "__main__":
    unittest.main()
