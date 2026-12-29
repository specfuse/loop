#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Gate oracle for FEAT-LOOP-2026-0272 (close profiles).

`LightCloseEndToEndTest` is the walking skeleton (T01): an adopted feature's
terminal close that records the verdict, `## Measurements` and the contract
`n/a` line but no lesson passes `lint --closing` and the driver's closing
guards; the same close on a standalone feature still fails on close-b; the
same close on an adopted feature whose gate went off plan is held to `full`.

Every fixture is a feature folder in a temporary git repository; nothing
dispatches an agent session.
"""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_gate_eval import _write_event

from specfuse.loop import close_profile
from specfuse.loop import lint_closing as lc

loop = load_loop()

FEATURE = "FEAT-9999"
_BODY = (
    "\n\n**Context.** test\n\n**Acceptance criteria.** test\n\n"
    "**Do not touch.** test\n\n**Verification.** test\n\n"
    "**Escalation triggers.** test\n"
)
_RETRO = (
    "# Retrospective\n\n"
    "## Measurements\n\n"
    "### feature_oracle: PASS\n\n"
    "## Consumer-visible contract changes\n\n"
    "n/a — no consumer-visible contract change\n"
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args], check=True, capture_output=True, text=True,
    ).stdout.strip()


class _Fixture:
    """One feature folder: plan, gate, a done implementation unit, a close.

    `build()` leaves the close's deliverables uncommitted (what `lint
    --closing` reads); `commit_squash()` commits them (what the guard reads).
    """

    def __init__(self, root: Path, *, initiative: str | None, replan: bool = False,
                 close_profile_key: str | None = None):
        self.root = root
        self.fdir = root / ".specfuse" / "features" / f"{FEATURE}-test"
        self.initiative = initiative
        self.replan = replan
        self.close_profile_key = close_profile_key
        self.head_before = ""

    def build(self) -> "_Fixture":
        self.fdir.mkdir(parents=True)
        extra = ""
        if self.initiative:
            extra += f"initiative: {self.initiative}\n"
        if self.close_profile_key:
            extra += f"close_profile: {self.close_profile_key}\n"
        (self.fdir / "PLAN.md").write_text(
            f"---\nfeature_id: {FEATURE}\ntitle: Test\nbranch: feat/test\n"
            f"roadmap_goal: test\nstatus: active\n{extra}---\n\n# Plan\n\n"
            "```yaml\ngates:\n  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
            f"      - id: {FEATURE}/T01\n        file: WU-01.md\n        depends_on: []\n"
            f"      - id: {FEATURE}/G1-CLOSE\n        file: WU-90.md\n"
            f"        depends_on: [{FEATURE}/T01]\n```\n"
        )
        (self.fdir / "GATE-01.md").write_text(
            "---\ngate: 1\nstatus: open\nfeature_oracle: \"true\"\n---\n\n# Gate 1\n"
        )
        (self.fdir / "WU-01.md").write_text(
            f"---\nid: {FEATURE}/T01\ntype: implementation\nstatus: done\nattempts: 1\n"
            f"---\n{_BODY}"
        )
        self._write_close(status="in-progress", verdict="met")
        _write_event(self.fdir, f"{FEATURE}/T01", "task_completed")
        if self.replan:
            _write_event(self.fdir, f"{FEATURE}/T01", "replan")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "base")
        self.head_before = _git(self.root, "rev-parse", "HEAD")
        # The close's deliverables: no lesson, no LEARNINGS-pending.md.
        (self.fdir / "RETROSPECTIVE.md").write_text(_RETRO)
        return self

    def _write_close(self, *, status: str, verdict: str) -> None:
        (self.fdir / "WU-90.md").write_text(
            f"---\nid: {FEATURE}/G1-CLOSE\ntype: close\nstatus: {status}\n"
            f"attempts: 1\nverdict: {verdict}\n---\n{_BODY}"
        )

    def lint(self) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = lc.main_closing(self.fdir)
        return rc, buf.getvalue()

    def guard(self) -> tuple[bool, str]:
        self._write_close(status="done", verdict="met")
        _git(self.root, "add", "-A")
        _git(self.root, "commit", "-q", "-m", "squash")
        wu = loop.WorkUnit(
            wu_id=f"{FEATURE}/G1-CLOSE", file=self.fdir / "WU-90.md", depends_on=[],
            type="close", model="opus", status="done", attempts=1,
            title="close", body=_BODY, verdict="met",
        )
        old = os.getcwd()
        try:
            os.chdir(self.root)
            return loop.assert_closing_deliverables(
                wu, self.fdir, self.root, self.head_before,
            )
        finally:
            os.chdir(old)


class LightCloseEndToEndTest(unittest.TestCase):

    def test_adopted_close_without_lesson_passes(self):
        with integration_workspace() as root:
            fx = _Fixture(root, initiative="INIT-2026-0001").build()
            self.assertEqual(
                close_profile.effective_close_profile(fx.fdir, 1).profile, "light",
            )
            rc, out = fx.lint()
            self.assertEqual(rc, 0, out)
            self.assertEqual(fx.guard(), (True, ""))

    def test_standalone_close_without_lesson_fails_naming_close_b(self):
        with integration_workspace() as root:
            fx = _Fixture(root, initiative=None).build()
            self.assertEqual(
                close_profile.effective_close_profile(fx.fdir, 1).profile, "full",
            )
            rc, out = fx.lint()
            self.assertEqual(rc, 1, out)
            self.assertIn("close-b", out)
            ok, reason = fx.guard()
            self.assertFalse(ok)
            self.assertIn("assert_learnings_appended_or_noop", reason)

    def test_adopted_off_plan_close_is_held_to_full(self):
        with integration_workspace() as root:
            fx = _Fixture(root, initiative="INIT-2026-0001", replan=True).build()
            resolved = close_profile.effective_close_profile(fx.fdir, 1)
            self.assertEqual(resolved.profile, "full")
            self.assertIn("off plan", resolved.reason)
            self.assertIn("reflection_required", resolved.reason)
            rc, out = fx.lint()
            self.assertEqual(rc, 1, out)
            self.assertIn("close-b", out)
            ok, reason = fx.guard()
            self.assertFalse(ok)
            self.assertIn("assert_learnings_appended_or_noop", reason)


if __name__ == "__main__":
    unittest.main()
