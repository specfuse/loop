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

    def _run(self, wait_limit_seconds: int = 0) -> int:
        # Sleeping is off unless a test asks for it: nothing here sleeps.
        with contextlib.redirect_stdout(io.StringIO()):
            return loop.run(None, dry_run=False,
                            wait_limit_seconds=wait_limit_seconds)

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


CHECK_NAME = "soak-ready"
CHECK_COMMAND = "./scripts/soak-ready.sh --strict"


def _set_wait_checks(root: Path, entries: str) -> None:
    """Append a top-level `wait_checks:` list to the workspace's
    verification.yml. Call before `_write_feature`, which commits the tree."""
    path = root / ".specfuse/verification.yml"
    path.write_text(path.read_text() + "wait_checks:\n" + entries)


def _entry(name=CHECK_NAME, command=CHECK_COMMAND, timeout=None) -> str:
    out = f"  - name: {name}\n    command: \"{command}\"\n"
    if timeout is not None:
        out += f"    timeout_seconds: {timeout}\n"
    return out


def _check_block(name=CHECK_NAME, every=None, not_before=None) -> str:
    out = "waits:\n"
    if not_before is not None:
        out += f"  not_before: {not_before.isoformat()}\n"
    out += f"  check: {name}\n"
    if every is not None:
        out += f"  every: {every}\n"
    return out


class _CheckHarness(_RunHarness):
    """`_RunHarness` with the wait-check runner replaced: no real command."""

    def setUp(self):
        super().setUp()
        self.check_calls = []     # (command, cwd, timeout) per run
        self.check_results = []   # next results, last one repeats; an
                                  # exception instance is raised

    def _stub_runner(self, *results):
        self.check_results = list(results) or [1]

        def fake_runner(command, cwd, timeout):
            self.check_calls.append((command, Path(cwd).resolve(), timeout))
            result = (self.check_results.pop(0)
                      if len(self.check_results) > 1 else self.check_results[0])
            if isinstance(result, BaseException):
                raise result
            return result

        self._patch("_run_wait_check", fake_runner)

    def _run(self, wait_limit_seconds: int = 0) -> int:
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            rc = loop.run(None, dry_run=False,
                          wait_limit_seconds=wait_limit_seconds)
        self.output = out.getvalue()
        return rc


class CheckSatisfiesTest(_CheckHarness):
    def _setup(self, root, entries=None, block=None):
        os.chdir(root)
        _set_wait_checks(root, entries or _entry())
        fdir = _write_feature(root, block or _check_block())
        self._stub_driver()
        self._clock(EARLY)
        return fdir

    def test_exit_zero_satisfies_the_wait_and_the_unit_runs_in_this_run(self):
        with integration_workspace() as root:
            fdir = self._setup(root)
            self._stub_runner(0)

            self._run()

            self.assertIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertLess(self.dispatched.index(f"{FEATURE_ID}/T02"),
                            self.dispatched.index(f"{FEATURE_ID}/T03"))
            self.assertEqual(self._fm(fdir, "T02")["status"], "done")

    def test_non_zero_exit_leaves_the_unit_waiting(self):
        with integration_workspace() as root:
            fdir = self._setup(root)
            self._stub_runner(1)

            rc = self._run()

            self.assertEqual(rc, loop.EXIT_WAITING)
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")
            self.assertNotIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertNotIn(f"{FEATURE_ID}/T03", self.dispatched)

    def test_timeout_leaves_the_unit_waiting(self):
        with integration_workspace() as root:
            fdir = self._setup(root)
            self._stub_runner(subprocess.TimeoutExpired(CHECK_COMMAND, 300))

            rc = self._run()

            self.assertEqual(rc, loop.EXIT_WAITING)
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")

    def test_runs_the_configured_command_from_the_repo_root_with_its_timeout(self):
        with integration_workspace() as root:
            self._setup(root, entries=_entry(timeout=45))
            self._stub_runner(1)

            self._run()

            self.assertEqual(self.check_calls,
                             [(CHECK_COMMAND, root.resolve(), 45)])

    def test_timeout_defaults_to_300_seconds(self):
        with integration_workspace() as root:
            self._setup(root)
            self._stub_runner(1)

            self._run()

            self.assertEqual([c[2] for c in self.check_calls], [300])

    def test_default_runner_reports_the_exit_code_and_the_timeout(self):
        # The one real-subprocess case: `true` and `false`, no sleeping.
        self.assertEqual(loop._run_wait_check("true", Path("."), 30), 0)
        self.assertNotEqual(loop._run_wait_check("false", Path("."), 30), 0)
        with self.assertRaises(subprocess.TimeoutExpired):
            loop._run_wait_check("sleep 5", Path("."), 0.2)


class CheckCadenceTest(_CheckHarness):
    def _setup(self, root, block=None):
        os.chdir(root)
        _set_wait_checks(root, _entry())
        fdir = _write_feature(root, block or _check_block())
        self._stub_driver()
        self._stub_runner(1)
        return fdir

    def test_check_runs_once_per_run_however_many_times_the_loop_looks(self):
        with integration_workspace() as root:
            self._setup(root)
            self._clock(EARLY)

            self._run()

            self.assertEqual(len(self.check_calls), 1)

    def test_not_rerun_before_every_has_passed_across_runs(self):
        with integration_workspace() as root:
            fdir = self._setup(root)
            self._clock(EARLY)
            self._run()
            self.assertEqual(
                self._fm(fdir, "T02")["wait_checked_at"], EARLY.isoformat())

            self._clock(EARLY + dt.timedelta(minutes=14))
            self.assertEqual(self._run(), loop.EXIT_WAITING)
            self.assertEqual(len(self.check_calls), 1)

            self._clock(EARLY + dt.timedelta(minutes=15))
            self._run()
            self.assertEqual(len(self.check_calls), 2)

    def test_every_is_taken_from_the_unit(self):
        with integration_workspace() as root:
            self._setup(root, _check_block(every=30))
            self._clock(EARLY)
            self._run()
            self._clock(EARLY + dt.timedelta(minutes=29))
            self._run()
            self.assertEqual(len(self.check_calls), 1)
            self._clock(EARLY + dt.timedelta(minutes=30))
            self._run()
            self.assertEqual(len(self.check_calls), 2)

    def test_no_check_runs_before_not_before(self):
        with integration_workspace() as root:
            fdir = self._setup(root, _check_block(not_before=NOT_BEFORE))
            self._clock(EARLY)

            rc = self._run()

            self.assertEqual(rc, loop.EXIT_WAITING)
            self.assertEqual(self.check_calls, [])
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")
            self.assertNotIn("wait_checked_at", self._fm(fdir, "T02"))

    def test_check_starts_at_not_before(self):
        with integration_workspace() as root:
            self._setup(root, _check_block(not_before=NOT_BEFORE))
            self._clock(NOT_BEFORE)

            self._run()

            self.assertEqual(len(self.check_calls), 1)


class CheckResolutionTest(_CheckHarness):
    def test_unknown_check_name_blocks_the_unit_naming_it(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block(name="no-such-check"))
            self._stub_driver()
            self._stub_runner(0)
            self._clock(EARLY)

            rc = self._run()

            self.assertEqual(self._fm(fdir, "T02")["status"], "blocked_human")
            self.assertIn("no-such-check", self.output)
            self.assertIn("wait_checks", self.output)
            self.assertNotEqual(rc, loop.EXIT_WAITING)
            self.assertEqual(self.check_calls, [])
            self.assertNotIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertNotIn(f"{FEATURE_ID}/T03", self.dispatched)

    def test_no_wait_checks_section_at_all_blocks_the_unit(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _check_block())
            self._stub_driver()
            self._stub_runner(0)
            self._clock(EARLY)

            self._run()

            self.assertEqual(self._fm(fdir, "T02")["status"], "blocked_human")
            self.assertIn(CHECK_NAME, self.output)
            self.assertEqual(self.check_calls, [])

    def test_a_units_own_text_never_reaches_the_runner(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            block = (_check_block()
                     + "  command: touch /tmp/from-the-unit\n"
                     + "  run: touch /tmp/from-the-unit-too\n")
            fdir = _write_feature(root, block)
            t02 = fdir / "WU-T02.md"
            t02.write_text(t02.read_text() + "\nRun `touch /tmp/from-the-body`.\n")
            subprocess.run(["git", "-C", str(root), "commit", "-qam", "body"],
                           check=True)
            self._stub_driver()
            self._stub_runner(1)
            self._clock(EARLY)

            self._run()

            self.assertEqual([c[0] for c in self.check_calls], [CHECK_COMMAND])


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


DEFAULT_LIMIT = 3600  # `--wait-limit` default: 60m


class _FakeTime:
    """A clock the fake sleeper advances: nothing sleeps for real."""

    def __init__(self, start: dt.datetime):
        self.now = start
        self.sleeps = []

    def clock(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += dt.timedelta(seconds=seconds)


class SleepWithinLimitTest(_CheckHarness):
    def _install(self, start):
        fake = _FakeTime(start)
        self._patch("_now", fake.clock)
        self._patch("_wait_sleep", fake.sleep)
        return fake

    def test_near_tick_sleeps_once_then_dispatches_the_unit(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            fake = self._install(NOT_BEFORE - dt.timedelta(minutes=20))

            rc = self._run(DEFAULT_LIMIT)

            self.assertEqual(len(fake.sleeps), 1)
            self.assertAlmostEqual(fake.sleeps[0], 20 * 60, delta=5)
            self.assertEqual(rc, 0)
            self.assertIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertLess(self.dispatched.index(f"{FEATURE_ID}/T02"),
                            self.dispatched.index(f"{FEATURE_ID}/T03"))
            self.assertEqual(self._fm(fdir, "T02")["status"], "done")

    def test_a_runnable_unit_runs_before_the_run_sleeps(self):
        with integration_workspace() as root:
            os.chdir(root)
            _write_feature(root, _not_before_block())
            self._stub_driver()
            fake = self._install(NOT_BEFORE - dt.timedelta(minutes=20))

            def sleeper(seconds):
                self.assertIn(f"{FEATURE_ID}/T04", self.dispatched)
                fake.sleep(seconds)

            self._patch("_wait_sleep", sleeper)
            self._run(DEFAULT_LIMIT)
            self.assertEqual(len(fake.sleeps), 1)

    def test_check_still_failing_after_the_sleep_leads_to_the_next_tick(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block(every=15))
            self._stub_driver()
            self._stub_runner(1, 1, 0)
            fake = self._install(NOT_BEFORE)

            rc = self._run(DEFAULT_LIMIT)

            self.assertEqual(rc, 0)
            self.assertEqual(len(self.check_calls), 3)
            self.assertEqual(len(fake.sleeps), 2)
            for seconds in fake.sleeps:
                self.assertAlmostEqual(seconds, 15 * 60, delta=5)
            self.assertEqual(self._fm(fdir, "T02")["status"], "done")

    def test_check_failing_with_a_far_next_tick_exits_4(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block(every=90))
            self._stub_driver()
            self._stub_runner(1)
            fake = self._install(NOT_BEFORE)

            rc = self._run(DEFAULT_LIMIT)

            self.assertEqual(rc, 4)
            self.assertEqual(fake.sleeps, [])
            self.assertEqual(len(self.check_calls), 1)
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")

    def test_default_limit_is_sixty_minutes(self):
        self.assertEqual(loop.parse_wait_limit(loop.WAIT_LIMIT_DEFAULT), 3600)
        self.assertEqual(loop.parse_wait_limit("0"), 0)
        self.assertEqual(loop.parse_wait_limit("2h"), 7200)
        with self.assertRaises(ValueError):
            loop.parse_wait_limit("soon")


class ExitBeyondLimitTest(_RunHarness):
    def _install(self, start):
        fake = _FakeTime(start)
        self._patch("_now", fake.clock)
        self._patch("_wait_sleep", fake.sleep)
        return fake

    def test_tick_three_hours_ahead_exits_4_without_sleeping(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            fake = self._install(NOT_BEFORE - dt.timedelta(hours=3))

            rc = self._run(DEFAULT_LIMIT)

            self.assertEqual(rc, 4)
            self.assertEqual(fake.sleeps, [])
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")

    def test_wait_limit_zero_never_sleeps(self):
        with integration_workspace() as root:
            os.chdir(root)
            _write_feature(root, _not_before_block())
            self._stub_driver()
            fake = self._install(NOT_BEFORE - dt.timedelta(minutes=1))

            rc = self._run(0)

            self.assertEqual(rc, 4)
            self.assertEqual(fake.sleeps, [])

    def test_a_runnable_unit_is_dispatched_before_the_wait_is_considered(self):
        with integration_workspace() as root:
            os.chdir(root)
            _write_feature(root, _not_before_block())
            self._stub_driver()
            self._install(NOT_BEFORE - dt.timedelta(hours=3))

            rc = self._run(DEFAULT_LIMIT)

            self.assertEqual(rc, 4)
            self.assertEqual(self.dispatched, [f"{FEATURE_ID}/T04"])


class GiveUpTest(_CheckHarness):
    def _park(self, root, since, block):
        fdir = _write_feature(root, block)
        loop.write_frontmatter_field(fdir / "WU-T02.md", "status", "waiting")
        loop.write_frontmatter_field(
            fdir / "WU-T02.md", "waiting_since", since.isoformat())
        subprocess.run(["git", "-C", str(root), "commit", "-qam", "parked"],
                       check=True)
        return fdir

    def test_wait_older_than_the_default_seven_days_is_given_up(self):
        with integration_workspace() as root:
            os.chdir(root)
            since = NOT_BEFORE - dt.timedelta(days=8)
            fdir = self._park(root, since, _not_before_block(
                NOT_BEFORE + dt.timedelta(days=30)))
            self._stub_driver()
            self._clock(NOT_BEFORE)

            rc = self._run(DEFAULT_LIMIT)

            self.assertEqual(rc, 1)
            self.assertEqual(self._fm(fdir, "T02")["status"], "blocked_human")
            self.assertNotIn(f"{FEATURE_ID}/T02", self.dispatched)
            self.assertIn(f"{FEATURE_ID}/T02", self.output_text)
            self.assertIn("a time", self.output_text)

    def test_wait_younger_than_seven_days_is_not_given_up(self):
        with integration_workspace() as root:
            os.chdir(root)
            since = NOT_BEFORE - dt.timedelta(days=6)
            fdir = self._park(root, since, _not_before_block(
                NOT_BEFORE + dt.timedelta(days=30)))
            self._stub_driver()
            self._clock(NOT_BEFORE)

            self.assertEqual(self._run(0), 4)
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")

    def test_configured_give_up_after_is_honoured(self):
        with integration_workspace() as root:
            os.chdir(root)
            since = NOT_BEFORE - dt.timedelta(hours=3)
            block = (_not_before_block(NOT_BEFORE + dt.timedelta(days=30))
                     + "  give_up_after: 2h\n")
            fdir = self._park(root, since, block)
            self._stub_driver()
            self._clock(NOT_BEFORE)

            self.assertEqual(self._run(0), 1)
            self.assertEqual(self._fm(fdir, "T02")["status"], "blocked_human")

    def test_brief_names_the_check_and_its_last_result(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            since = NOT_BEFORE - dt.timedelta(days=9)
            fdir = self._park(root, since, _check_block(every=15))
            self._stub_driver()
            self._stub_runner(3)
            self._clock(NOT_BEFORE)

            rc = self._run(0)

            self.assertEqual(rc, 1)
            self.assertEqual(self._fm(fdir, "T02")["status"], "blocked_human")
            self.assertIn(CHECK_NAME, self.output_text)
            self.assertIn("exited 3", self.output_text)
            self.assertIn(NOT_BEFORE.isoformat(), self.output_text)

    def test_a_wait_satisfied_this_run_is_not_given_up(self):
        with integration_workspace() as root:
            os.chdir(root)
            since = NOT_BEFORE - dt.timedelta(days=9)
            fdir = self._park(root, since, _not_before_block(
                NOT_BEFORE - dt.timedelta(minutes=1)))
            self._stub_driver()
            self._clock(NOT_BEFORE)

            self._run(0)

            self.assertEqual(self._fm(fdir, "T02")["status"], "done")

    def test_re_arming_starts_a_fresh_clock(self):
        with integration_workspace() as root:
            os.chdir(root)
            since = NOT_BEFORE - dt.timedelta(days=9)
            fdir = self._park(root, since, _not_before_block(
                NOT_BEFORE + dt.timedelta(days=30)))
            self._stub_driver()
            self._clock(NOT_BEFORE)
            self.assertEqual(self._run(0), 1)

            loop.write_frontmatter_field(fdir / "WU-T02.md", "status", "pending")
            subprocess.run(["git", "-C", str(root), "commit", "-qam", "re-arm"],
                           check=True)

            self.assertEqual(self._run(0), 4)
            self.assertEqual(self._fm(fdir, "T02")["status"], "waiting")

    @property
    def output_text(self):
        return self.output
