#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0272/T05: an adopted feature's `plan-next` auto-closes on plan.

`AdoptedPlanNextTest` drives `loop.maybe_auto_close_plan_next` on a two-gate
fixture whose gate 1 closed intermediate and whose gate 2 is already drafted.
Nothing dispatches an agent session; "never dispatches it" is the unit ending
`done` on disk with `auto_close: true`, which is what keeps `ready()` from
returning it.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests.test_gate_eval import _write_event

loop = load_loop()

FEATURE = "FEAT-9998"
_BODY = (
    "\n\n**Context.** test\n\n**Acceptance criteria.** test\n\n"
    "**Do not touch.** test\n\n**Verification.** test\n\n"
    "**Escalation triggers.** test\n"
)


def _events(fdir: Path, event_type: str = "auto_close_decision") -> list[dict]:
    path = fdir / "events.jsonl"
    if not path.exists():
        return []
    rows = [json.loads(ln) for ln in path.read_text().splitlines() if ln.strip()]
    return [e for e in rows if e.get("event_type") == event_type]


class AdoptedPlanNextTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.fdir = Path(self._tmp.name)

    def _build(self, *, initiative: str | None = "INIT-2026-0001",
               close_profile: str | None = None,
               next_gate_units: str = "impl", replan: bool = False,
               plan_next_extra: str = "") -> None:
        fdir = self.fdir
        extra = ""
        if initiative:
            extra += f"initiative: {initiative}\n"
        if close_profile:
            extra += f"close_profile: {close_profile}\n"
        if next_gate_units == "impl":
            g2 = (
                f"      - id: {FEATURE}/T02\n"
                f"        file: WU-02.md\n"
                f"        depends_on: []\n"
                f"      - id: {FEATURE}/G2-CLOSE\n"
                f"        file: WU-close.md\n"
                f"        depends_on: [{FEATURE}/T02]\n"
            )
        else:
            g2 = (
                f"      - id: {FEATURE}/G2-CLOSE\n"
                f"        file: WU-close.md\n"
                f"        depends_on: []\n"
            )
        (fdir / "PLAN.md").write_text(
            f"---\nfeature_id: {FEATURE}\ntitle: Test\nbranch: feat/test\n"
            f"roadmap_goal: test\nstatus: active\n{extra}---\n\n# Plan\n\n```yaml\n"
            f"gates:\n"
            f"  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
            f"      - id: {FEATURE}/T01\n        file: WU-01.md\n        depends_on: []\n"
            f"      - id: {FEATURE}/G1-CI\n        file: WU-ci.md\n"
            f"        depends_on: [{FEATURE}/T01]\n"
            f"      - id: {FEATURE}/G1-PLAN\n        file: WU-plan.md\n"
            f"        depends_on: [{FEATURE}/G1-CI]\n"
            f"  - gate: 2\n    file: GATE-02.md\n    work_units:\n{g2}"
            f"```\n"
        )
        (fdir / "WU-01.md").write_text(
            f"---\nid: {FEATURE}/T01\ntype: implementation\nmodel: sonnet\n"
            f"status: done\nattempts: 1\ncost_usd: 0.5\nplanned_cost_usd: 0.5\n"
            f"---\n\n# T01{_BODY}"
        )
        (fdir / "WU-ci.md").write_text(
            f"---\nid: {FEATURE}/G1-CI\ntype: close-intermediate\nmodel: opus\n"
            f"status: done\nattempts: 1\nauto_close: true\n---\n\n# CI{_BODY}"
        )
        (fdir / "WU-plan.md").write_text(
            f"---\nid: {FEATURE}/G1-PLAN\ntype: plan-next\nmodel: opus\n"
            f"status: pending\nattempts: 0\n{plan_next_extra}---\n\n# Plan{_BODY}"
        )
        (fdir / "WU-02.md").write_text(
            f"---\nid: {FEATURE}/T02\ntype: implementation\nmodel: sonnet\n"
            f"status: draft\nattempts: 0\n---\n\n# T02{_BODY}"
        )
        (fdir / "WU-close.md").write_text(
            f"---\nid: {FEATURE}/G2-CLOSE\ntype: close\nmodel: opus\n"
            f"status: draft\nattempts: 0\n---\n\n# Close{_BODY}"
        )
        for n in (1, 2):
            (fdir / f"GATE-{n:02d}.md").write_text(
                f"---\ngate: {n}\nstatus: awaiting_review\n---\n\n# Gate {n}\n"
            )
        _write_event(fdir, f"{FEATURE}/T01", "task_completed")
        if replan:
            _write_event(fdir, f"{FEATURE}/T01", "replan")

        self.events_path = fdir / "events.jsonl"
        self.plan_file = fdir / "WU-plan.md"
        _, self.gates = loop.load_graph(fdir)
        self.gate1 = self.gates[0]
        self.plan_next = loop.load_wu(
            fdir, next(r for r in self.gate1.refs if r["file"] == "WU-plan.md"))

    def _call(self, **kw):
        return loop.maybe_auto_close_plan_next(
            self.fdir, FEATURE, self.gate1, self.gates, self.events_path,
            self.fdir, self.plan_next, **kw,
        )

    def _assert_dispatched(self, fired: bool):
        self.assertFalse(fired)
        fm, _ = loop.read_frontmatter(self.plan_file)
        self.assertEqual(fm.get("status"), "pending")
        self.assertNotIn("auto_close", fm)
        self.assertFalse((self.fdir / "GATE-02-REVIEW.md").exists())
        self.assertEqual(_events(self.fdir), [])

    def test_on_plan_drafted_next_gate_auto_closes(self):
        self._build()
        fired, decision = self._call()
        self.assertTrue(fired)
        self.assertTrue(decision.auto)

        review = (self.fdir / "GATE-02-REVIEW.md").read_text()
        self.assertIn("# Gate 2 review", review)
        self.assertIn("specfuse:skeleton-stub", review)
        self.assertIn("predicate=v1", review)

        fm, _ = loop.read_frontmatter(self.plan_file)
        self.assertEqual(fm.get("status"), "done")
        self.assertIs(fm.get("auto_close"), True)
        self.assertEqual(fm.get("auto_close_reasons"), [])

        events = _events(self.fdir)
        self.assertEqual(len(events), 1)
        self.assertEqual(events[0]["payload"]["gate_type"], "plan-next")
        self.assertIs(events[0]["payload"]["auto"], True)
        self.assertEqual(events[0]["payload"]["gate"], 1)

    def test_never_dispatched_after_auto_close(self):
        self._build()
        self._call()
        units = [loop.load_wu(self.fdir, r) for r in self.gate1.refs]
        done = {u.wu_id for u in units if u.status == loop.DONE}
        self.assertEqual(
            [u.wu_id for u in loop.ready(units, done)], [],
            "an auto-closed plan-next must not be ready again",
        )

    def test_second_call_emits_nothing(self):
        self._build()
        self.assertTrue(self._call()[0])
        fired, _ = self._call()
        self.assertFalse(fired)
        self.assertEqual(len(_events(self.fdir)), 1)

    def test_never_overwrites_a_drafted_review(self):
        self._build()
        drafted = "---\nopen_questions: []\n---\n\n# Gate 2 review\n\nDrafted.\n"
        (self.fdir / "GATE-02-REVIEW.md").write_text(drafted)
        self.assertTrue(self._call()[0])
        self.assertEqual((self.fdir / "GATE-02-REVIEW.md").read_text(), drafted)

    def test_replan_in_gate_dispatches(self):
        self._build(replan=True)
        self._assert_dispatched(self._call()[0])

    def test_next_gate_listing_only_its_close_dispatches(self):
        self._build(next_gate_units="close-only")
        self._assert_dispatched(self._call()[0])

    def test_no_initiative_dispatches(self):
        self._build(initiative=None)
        self._assert_dispatched(self._call()[0])

    def test_full_profile_with_initiative_dispatches(self):
        self._build(close_profile="full")
        self._assert_dispatched(self._call()[0])

    def test_unit_auto_close_disabled_dispatches(self):
        self._build(plan_next_extra="auto_close_disabled: true\n")
        self._assert_dispatched(self._call()[0])

    def test_force_full_close_dispatches(self):
        self._build()
        self._assert_dispatched(self._call(override_active=True)[0])

    def test_run_wires_plan_next_branch_with_override(self):
        """`loop.run` calls the helper for plan-next and passes `_override_active`."""
        import inspect
        src = inspect.getsource(loop.run)
        self.assertIn("maybe_auto_close_plan_next(", src)
        self.assertIn("override_active=_override_active", src)


if __name__ == "__main__":
    unittest.main()
