#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Readers of the effective close profile — FEAT-LOOP-2026-0272/T03.

The dispatch skeleton, the close's session prompt and the close-intermediate
requirements all take the profile from `close_profile.effective_close_profile`.
Every fixture is a feature folder in a temporary directory or git repository;
nothing dispatches an agent session.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_close_profile_oracle import _BODY, _git
from tests.test_gate_eval import _write_event

from specfuse.loop import lint_closing as lc

loop = load_loop()

FEATURE = "FEAT-9999"
MEASUREMENTS = "## Measurements"
CONTRACT = "## Consumer-visible contract changes"
FAILURE_CLASS = "### Failure-class breakdown"


def _plan(initiative: str | None, close_type: str) -> str:
    extra = f"initiative: {initiative}\n" if initiative else ""
    return (
        f"---\nfeature_id: {FEATURE}\ntitle: Test\nbranch: feat/test\n"
        f"roadmap_goal: test\nstatus: active\n{extra}---\n\n# Plan\n\n"
        "```yaml\ngates:\n  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
        f"      - id: {FEATURE}/T01\n        file: WU-01.md\n        depends_on: []\n"
        f"      - id: {FEATURE}/G1-CLOSE\n        file: WU-90.md\n"
        f"        depends_on: [{FEATURE}/T01]\n```\n"
    )


def _write_feature(fdir: Path, *, initiative: str | None, close_type: str = "close",
                   replan: bool = False, failed_attempt: bool = False) -> None:
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / "PLAN.md").write_text(_plan(initiative, close_type))
    (fdir / "GATE-01.md").write_text(
        "---\ngate: 1\nstatus: open\nfeature_oracle: \"true\"\n---\n\n# Gate 1\n"
    )
    (fdir / "WU-01.md").write_text(
        f"---\nid: {FEATURE}/T01\ntype: implementation\nstatus: done\nattempts: 1\n"
        f"---\n{_BODY}"
    )
    (fdir / "WU-90.md").write_text(
        f"---\nid: {FEATURE}/G1-CLOSE\ntype: {close_type}\nstatus: in-progress\n"
        f"attempts: 1\n---\n{_BODY}"
    )
    _write_event(fdir, f"{FEATURE}/T01", "task_completed")
    if replan:
        _write_event(fdir, f"{FEATURE}/T01", "replan")
    if failed_attempt:
        with (fdir / "events.jsonl").open("a") as fh:
            fh.write(json.dumps({
                "event_type": "attempt_outcome",
                "correlation_id": f"{FEATURE}/G1-IMPL",
                "timestamp": "2026-01-01T00:00:00Z",
                "payload": {"outcome": "failed", "failure_class": "gate_failed",
                            "failure_signature": "sig"},
            }) + "\n")


def _close_wu(fdir: Path, wu_type: str = "close") -> "loop.WorkUnit":
    return loop.WorkUnit(
        wu_id=f"{FEATURE}/G1-CLOSE", file=fdir / "WU-90.md", depends_on=[],
        type=wu_type, model="opus", status="pending", attempts=0,
        title="close", body=_BODY,
    )


class LightSkeletonTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fdir = Path(self._tmp.name) / "feature"

    def _retro(self) -> str:
        return (self.fdir / "RETROSPECTIVE.md").read_text()

    def test_light_close_skeleton_has_measurements_and_contract_headings(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001")
        wu = _close_wu(self.fdir)
        loop._precreate_retrospective_stub(wu, self.fdir, 1)
        loop._precreate_retrospective_stub(wu, self.fdir, 1)
        text = self._retro()
        self.assertEqual(text.count(MEASUREMENTS), 1, text)
        self.assertEqual(text.count(CONTRACT), 1, text)

    def test_light_skeleton_skips_failure_class_summary(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001", failed_attempt=True)
        loop._precreate_retrospective_stub(_close_wu(self.fdir), self.fdir, 1)
        self.assertNotIn(FAILURE_CLASS, self._retro())

    def test_light_skeleton_keeps_an_existing_heading(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001")
        (self.fdir / "RETROSPECTIVE.md").write_text(
            "# R\n\n### measurements\n\nkept\n"
        )
        loop._precreate_retrospective_stub(_close_wu(self.fdir), self.fdir, 1)
        text = self._retro()
        self.assertNotIn(MEASUREMENTS, text)
        self.assertEqual(text.count(CONTRACT), 1, text)

    def test_standalone_close_skeleton_is_the_full_skeleton(self):
        _write_feature(self.fdir, initiative=None, failed_attempt=True)
        loop._precreate_retrospective_stub(_close_wu(self.fdir), self.fdir, 1)
        text = self._retro()
        self.assertIn(FAILURE_CLASS, text)
        self.assertNotIn(MEASUREMENTS, text)
        self.assertNotIn(CONTRACT, text)
        self.assertEqual(
            text, loop.summarize_attempt_failure_classes(
                self.fdir, 1, exclude_correlation_id=f"{FEATURE}/G1-CLOSE") + "\n",
        )

    def test_off_plan_adopted_close_skeleton_is_the_full_skeleton(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001", replan=True,
                       failed_attempt=True)
        loop._precreate_retrospective_stub(_close_wu(self.fdir), self.fdir, 1)
        text = self._retro()
        self.assertIn(FAILURE_CLASS, text)
        self.assertNotIn(MEASUREMENTS, text)


class PromptSectionTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fdir = Path(self._tmp.name) / "feature"

    def _prepare(self, wu) -> str:
        outcome = {"halted": False, "oracle_results": []}
        with mock.patch("specfuse.loop.prerun.run_pre_dispatch", return_value=outcome), \
                mock.patch("specfuse.loop.prerun_capture.format_oracle_capture",
                           return_value=""):
            loop.prepare_unit_dispatch(wu, self.fdir, {})
        return wu.body

    def test_light_close_body_names_light_and_optional_artifacts(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001")
        body = self._prepare(_close_wu(self.fdir))
        self.assertIn("## Close profile", body)
        section = body.split("## Close profile", 1)[1]
        self.assertIn("light", section)
        self.assertIn("LEARNINGS-pending.md", section)
        self.assertIn("optional", section)

    def test_light_close_intermediate_body_has_the_section(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001",
                       close_type="close-intermediate")
        body = self._prepare(_close_wu(self.fdir, "close-intermediate"))
        self.assertIn("## Close profile", body)

    def test_full_close_body_names_full_in_one_line(self):
        _write_feature(self.fdir, initiative=None)
        body = self._prepare(_close_wu(self.fdir))
        # Up to the next section: a close also gets the driver's
        # verification record (FEAT-LOOP-2026-0266/T04) after the profile.
        section = body.split("## Close profile", 1)[1].split("\n## ", 1)[0].strip()
        self.assertIn("full", section)
        self.assertEqual(len(section.splitlines()), 1, section)
        self.assertNotIn("LEARNINGS-pending.md", section)

    def test_implementation_body_has_no_section(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001")
        wu = _close_wu(self.fdir, "implementation")
        wu.wu_id = f"{FEATURE}/T01"
        self.assertNotIn("## Close profile", self._prepare(wu))


class IntermediateLightTest(unittest.TestCase):

    def _build(self, root: Path, initiative: str | None) -> tuple[Path, str]:
        fdir = root / ".specfuse" / "features" / f"{FEATURE}-test"
        _write_feature(fdir, initiative=initiative, close_type="close-intermediate")
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "base")
        head_before = _git(root, "rev-parse", "HEAD")
        (fdir / "RETROSPECTIVE.md").write_text(
            "# Retrospective\n\n## Gate 1\n\nbody\n\n"
            "## Measurements\n\n### feature_oracle: PASS\n\n"
            "## Consumer-visible contract changes\n\n"
            "n/a — no consumer-visible contract change\n"
        )
        # A docs deliverable so close-intermediate-c is met either way.
        (fdir / "WU-90.md").write_text(
            f"---\nid: {FEATURE}/G1-CLOSE\ntype: close-intermediate\nstatus: done\n"
            f"attempts: 1\nverdict: met\n---\n{_BODY}"
        )
        return fdir, head_before

    def _lint(self, fdir: Path) -> tuple[int, str]:
        (fdir / "WU-90.md").write_text(
            f"---\nid: {FEATURE}/G1-CLOSE\ntype: close-intermediate\n"
            f"status: in-progress\nattempts: 1\nverdict: met\n---\n{_BODY}"
        )
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = lc.main_closing(fdir)
        return rc, buf.getvalue()

    def _guard(self, root: Path, fdir: Path, head_before: str) -> tuple[bool, str]:
        _git(root, "add", "-A")
        _git(root, "commit", "-q", "-m", "squash")
        wu = loop.WorkUnit(
            wu_id=f"{FEATURE}/G1-CLOSE", file=fdir / "WU-90.md", depends_on=[],
            type="close-intermediate", model="opus", status="done", attempts=1,
            title="close", body=_BODY, verdict="met",
        )
        old = os.getcwd()
        try:
            os.chdir(root)
            return loop.assert_closing_deliverables(wu, fdir, root, head_before)
        finally:
            os.chdir(old)

    def test_adopted_on_plan_intermediate_without_lesson_passes(self):
        with integration_workspace() as root:
            fdir, head_before = self._build(root, "INIT-2026-0001")
            rc, out = self._lint(fdir)
            self.assertEqual(rc, 0, out)
            self.assertEqual(self._guard(root, fdir, head_before), (True, ""))

    def test_standalone_intermediate_without_lesson_fails_naming_b(self):
        with integration_workspace() as root:
            fdir, head_before = self._build(root, None)
            rc, out = self._lint(fdir)
            self.assertEqual(rc, 1, out)
            self.assertIn("close-intermediate-b", out)
            ok, reason = self._guard(root, fdir, head_before)
            self.assertFalse(ok)
            self.assertIn("assert_learnings_appended_or_noop", reason)


if __name__ == "__main__":
    unittest.main()
