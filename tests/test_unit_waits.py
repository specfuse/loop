#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A unit that waits on a time or a check instead of a person (FEAT-LOOP-2026-0263).

These tests drive the real outcome path (`loop.run()`) in a temp git repo with a
stubbed dispatcher and an injected clock: no test sleeps for real, and none
reaches the network. The property under test is what a run does with a unit
whose `waits:` is unsatisfied (park it `waiting`, spawn nothing for it or its
dependents, exit 4 when nothing else can run) and what a later run does once
the clock is past it (return it to `pending` and dispatch it).
"""

from __future__ import annotations

import contextlib
import datetime as dt
import io
import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace, with_deliverable

loop = load_loop()

FEATURE_ID = "FEAT-2026-9701"
NOT_BEFORE = dt.datetime(2026, 12, 26, 13, 0, tzinfo=dt.timezone.utc)
EARLY = NOT_BEFORE - dt.timedelta(hours=1)   # an hour before `not_before`
LATE = NOT_BEFORE + dt.timedelta(hours=1)    # two hours after EARLY

_BODY = (
    "\n\n**Objective.** test\n\n**Context.** test\n\n"
    "**Acceptance criteria.** test\n\n**Do not touch.** test\n\n"
    "**Verification.** test\n\n**Escalation triggers.** test\n"
)


def _write_feature(root: Path, waits_block: str) -> Path:
    """One gate: T01 (done) -> T02 (carries `waits_block`) -> T03, and an
    independent T04. No closing unit: the tests stop at the unit level."""
    slug = "unit-waits"
    fdir = root / f".specfuse/features/{FEATURE_ID}-{slug}"
    fdir.mkdir(parents=True)
    ids = {n: f"{FEATURE_ID}/{n}" for n in ("T01", "T02", "T03", "T04")}
    deps = {"T01": "[]", "T02": f"[{ids['T01']}]", "T03": f"[{ids['T02']}]",
            "T04": f"[{ids['T01']}]"}
    rows = "".join(
        f"      - id: {ids[n]}\n        file: WU-{n}.md\n"
        f"        depends_on: {deps[n]}\n" for n in ids)
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: {FEATURE_ID}\ntitle: Fixture\nslug: {slug}\n"
        f"branch: feat/{slug}\nroadmap_goal: test\nstatus: active\n"
        f"auto_close_disabled: true\n---\n\n"
        f"# Plan\n\n```yaml\ngates:\n  - gate: 1\n    file: GATE-01.md\n"
        f"    work_units:\n{rows}```\n")
    (fdir / "GATE-01.md").write_text(
        '---\ngate: 1\nstatus: open\nfeature_oracle: "python3 -m unittest -q"\n'
        '---\n\n# Gate 1\n')
    for n, status, extra in (("T01", "done", ""), ("T02", "pending", waits_block),
                             ("T03", "pending", ""), ("T04", "pending", "")):
        (fdir / f"WU-{n}.md").write_text(
            f"---\nid: {ids[n]}\ntype: implementation\nmodel: sonnet\n"
            f"status: {status}\nattempts: 0\n{extra}---\n\n# {ids[n]}{_BODY}")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "scaffold"],
                   check=True)
    return fdir


def _not_before_block(moment: dt.datetime = NOT_BEFORE) -> str:
    return f"waits:\n  not_before: {moment.isoformat()}\n"


class _RunHarness(unittest.TestCase):
    """loop.run() against a fixture feature, a stub dispatcher, a fake clock."""

    def setUp(self):
        self._cwd = os.getcwd()
        self._patches = []
        self.dispatched = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in reversed(self._patches):
            setattr(loop, name, original)

    def _patch(self, name, replacement):
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def _stub_driver(self):
        def fake_dispatch(wu, fn, ct=True):
            self.dispatched.append(wu.wu_id)
            return "```result\nstatus: complete\n```\n"

        self._patch("dispatch", with_deliverable(fake_dispatch))
        self._patch("verify", lambda wu, fd, cfg=None: (True, "(stub)"))

    def _clock(self, moment: dt.datetime):
        self._patch("_now", lambda: moment)

    def _run(self) -> int:
        with contextlib.redirect_stdout(io.StringIO()):
            return loop.run(None, dry_run=False)

    @staticmethod
    def _fm(fdir: Path, name: str) -> dict:
        fm, _ = loop.read_frontmatter(fdir / f"WU-{name}.md")
        return fm


class ParkOnTimeTest(_RunHarness):
    def test_future_not_before_parks_the_unit_and_exits_4(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            self._clock(EARLY)

            rc = self._run()

            self.assertEqual(rc, loop.EXIT_WAITING)
            self.assertEqual(loop.EXIT_WAITING, 4)
            t02 = self._fm(fdir, "T02")
            self.assertEqual(t02["status"], "waiting")
            self.assertEqual(t02["waiting_since"], EARLY.isoformat())
            # No session for the waiting unit or the one behind it; the
            # independent unit in the same gate still ran in this run.
            self.assertNotIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertNotIn(f"{FEATURE_ID}/T03", self.dispatched)
            self.assertEqual(self.dispatched, [f"{FEATURE_ID}/T04"])
            self.assertEqual(self._fm(fdir, "T03")["status"], "pending")

    def test_parking_is_committed(self):
        # A per-attempt `git reset --hard` must not undo the park.
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            self._clock(EARLY)
            self._run()
            dirty = subprocess.run(
                ["git", "-C", str(root), "status", "--porcelain", "--",
                 str(fdir / "WU-T02.md")],
                capture_output=True, text=True, check=True).stdout
            self.assertEqual(dirty.strip(), "")

    def test_unit_whose_dependency_is_not_done_is_not_parked(self):
        # `waiting` is for a unit whose dependencies are done: T03 is behind
        # the parked T02 and carries its own wait, yet stays `pending`.
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            t03 = fdir / "WU-T03.md"
            t03.write_text(t03.read_text().replace(
                "attempts: 0\n", "attempts: 0\n" + _not_before_block(), 1))
            subprocess.run(["git", "-C", str(root), "commit", "-qam", "waits"],
                           check=True)
            self._stub_driver()
            self._clock(EARLY)

            self.assertEqual(self._run(), loop.EXIT_WAITING)

            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")
            self.assertEqual(self._fm(fdir, "T03")["status"], "pending")
            self.assertNotIn("waiting_since", self._fm(fdir, "T03"))

    def test_feature_without_waits_runs_as_before(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, "")
            self._stub_driver()
            self._clock(EARLY)

            self._run()

            self.assertEqual(
                self.dispatched,
                [f"{FEATURE_ID}/T02", f"{FEATURE_ID}/T04", f"{FEATURE_ID}/T03"])
            self.assertNotIn("waiting_since", self._fm(fdir, "T02"))


class ResumeOnTimeTest(_RunHarness):
    def test_later_run_past_not_before_dispatches_the_unit(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()

            self._clock(EARLY)
            self.assertEqual(self._run(), loop.EXIT_WAITING)
            parked_at = self._fm(fdir, "T02")["waiting_since"]
            self.assertEqual(self.dispatched, [f"{FEATURE_ID}/T04"])

            self._clock(LATE)
            self._run()

            self.assertIn(f"{FEATURE_ID}/T02", self.dispatched)
            # The unit ran ahead of the one behind it, in this run.
            self.assertLess(self.dispatched.index(f"{FEATURE_ID}/T02"),
                            self.dispatched.index(f"{FEATURE_ID}/T03"))
            t02 = self._fm(fdir, "T02")
            self.assertEqual(t02["status"], "done")
            self.assertEqual(t02["waiting_since"], parked_at)

    def test_unit_set_waiting_by_an_earlier_run_returns_to_pending(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            loop.write_frontmatter_field(fdir / "WU-T02.md", "status", "waiting")
            loop.write_frontmatter_field(
                fdir / "WU-T02.md", "waiting_since", EARLY.isoformat())
            subprocess.run(["git", "-C", str(root), "commit", "-qam", "parked"],
                           check=True)
            self._stub_driver()
            self._clock(LATE)

            self._run()

            self.assertIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertEqual(self._fm(fdir, "T02")["waiting_since"],
                             EARLY.isoformat())

    def test_exactly_at_not_before_is_satisfied(self):
        with integration_workspace() as root:
            os.chdir(root)
            _write_feature(root, _not_before_block())
            self._stub_driver()
            self._clock(NOT_BEFORE)

            self._run()

            self.assertIn(f"{FEATURE_ID}/T02", self.dispatched)


class WaitingStopTest(unittest.TestCase):
    """`stop_rules.waiting_stop`: when a stranded gate is waiting, not blocked."""

    def _unit(self, uid, status, deps=(), utype="implementation"):
        return {"id": uid, "status": status, "type": utype,
                "depends_on": list(deps)}

    def test_waiting_unit_and_what_is_behind_it_is_a_waiting_stop(self):
        from specfuse.loop import stop_rules
        units = [self._unit("a", "done"), self._unit("b", "waiting", ["a"]),
                 self._unit("c", "pending", ["b"])]
        stop = stop_rules.waiting_stop(units, {"a"}, gate_number=1)
        self.assertEqual((stop.kind, stop.rc), (stop_rules.STOP_WAITING, 4))
        self.assertEqual(stop.wu_ids, ("b",))
        self.assertFalse(stop.needs_person)

    def test_a_human_block_beside_a_wait_is_not_a_waiting_stop(self):
        from specfuse.loop import stop_rules
        units = [self._unit("a", "done"), self._unit("b", "waiting", ["a"]),
                 self._unit("c", "blocked_human", ["a"])]
        self.assertIsNone(stop_rules.waiting_stop(units, {"a"}))

    def test_no_waiting_unit_is_not_a_waiting_stop(self):
        from specfuse.loop import stop_rules
        units = [self._unit("a", "blocked_human")]
        self.assertIsNone(stop_rules.waiting_stop(units, set()))
        self.assertIsNone(stop_rules.waiting_stop(
            [self._unit("a", "done")], {"a"}))


if __name__ == "__main__":
    unittest.main()
