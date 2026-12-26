#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A waiting unit is reported as waiting, never as a person needed
(FEAT-LOOP-2026-0263/T05, GATE-01 clause 6).

STATUS.json, the driver events, the progress hook, `eta`, `herdr` and the
status-file contract doc all know the `waiting` status, the `waiting` halt kind
and the `waiting` stop reason. Runs go through `loop.run()` in a temp git repo
with the clock and the check runner injected, as in `tests/test_unit_waits.py`.
"""

from __future__ import annotations

import datetime as dt
import filecmp
import json
import os
import re
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import eta, herdr, progress, progress_events
from tests._workspace import integration_workspace
from tests.test_unit_waits import (
    EARLY, FEATURE_ID, NOT_BEFORE, _check_block, _CheckHarness, _entry,
    _not_before_block, _set_wait_checks, _write_feature, loop)

REPO = Path(__file__).resolve().parent.parent
DOC = REPO / "docs" / "status-file.md"
PACKAGED_DOC = REPO / "specfuse/loop/data/docs/status-file.md"
SCHEMA = REPO / "specfuse/loop/data/schemas/driver-event.schema.json"
NEW_EVENTS = ("unit_waiting", "wait_check_ran", "unit_wait_satisfied")
T02 = f"{FEATURE_ID}/T02"


def _status(fdir: Path) -> dict:
    return json.loads((fdir / "work" / "STATUS.json").read_text())


def _events(fdir: Path) -> list:
    return [json.loads(ln) for ln in
            (fdir / "events.jsonl").read_text().splitlines() if ln.strip()]


def _plan_unit(status: dict, wu_id: str) -> dict:
    return next(u for g in status["plan"]["gates"] for u in g["units"]
                if u["id"] == wu_id)


class StatusFileTest(_CheckHarness):
    """Acceptance 2: STATUS.json after a run that parks a unit."""

    def _park_on_time(self, root):
        os.chdir(root)
        fdir = _write_feature(root, _not_before_block())
        self._stub_driver()
        self._clock(EARLY)
        return fdir, self._run()

    def test_parked_unit_shows_waiting_with_waits_on_and_resume_at(self):
        with integration_workspace() as root:
            fdir, rc = self._park_on_time(root)

            self.assertEqual(rc, loop.EXIT_WAITING)
            unit = _plan_unit(_status(fdir), T02)
            self.assertEqual(unit["status"], "waiting")
            self.assertEqual(unit["waits_on"],
                             {"not_before": NOT_BEFORE.isoformat()})
            self.assertEqual(unit["resume_at"], NOT_BEFORE.isoformat())

    def test_other_units_carry_no_wait_keys(self):
        with integration_workspace() as root:
            fdir, _ = self._park_on_time(root)

            unit = _plan_unit(_status(fdir), f"{FEATURE_ID}/T03")
            self.assertNotIn("waits_on", unit)
            self.assertNotIn("resume_at", unit)

    def test_halt_at_is_waiting_and_needs_no_person(self):
        with integration_workspace() as root:
            fdir, _ = self._park_on_time(root)

            halt = _status(fdir)["halt_at"]
            self.assertEqual(halt["kind"], "waiting")
            self.assertIs(halt["needs_person"], False)
            self.assertEqual(halt["unit"], T02)
            self.assertTrue(halt["reason"])

    def test_stop_reason_is_waiting_after_return_code_4(self):
        with integration_workspace() as root:
            fdir, rc = self._park_on_time(root)
            progress.notify_stop(raised=False)  # what `main()` does after `run()`

            self.assertEqual(rc, 4)
            status = _status(fdir)
            self.assertEqual(status["stop_reason"], "waiting")
            self.assertEqual(status["phase"], "stopped")

    def test_check_wait_names_the_check_and_resumes_at_the_next_look(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block(every=30))
            self._stub_driver()
            self._clock(EARLY)
            self._stub_runner(1)

            self._run()

            unit = _plan_unit(_status(fdir), T02)
            self.assertEqual(unit["status"], "waiting")
            self.assertEqual(unit["waits_on"], {"check": "soak-ready"})
            self.assertEqual(unit["resume_at"],
                             (EARLY.replace(minute=30)).isoformat())

    def test_time_and_check_are_both_named(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block(not_before=NOT_BEFORE))
            self._stub_driver()
            self._clock(EARLY)
            self._stub_runner(1)

            self._run()

            self.assertEqual(
                _plan_unit(_status(fdir), T02)["waits_on"],
                {"not_before": NOT_BEFORE.isoformat(), "check": "soak-ready"})

    def test_a_run_with_no_waits_reports_no_waiting_halt(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, "")
            self._stub_driver()
            self._clock(EARLY)

            self._run()
            progress.notify_stop(raised=False)

            halt = _status(fdir)["halt_at"]
            self.assertNotEqual(halt["kind"], "waiting")
            self.assertNotEqual(_status(fdir)["stop_reason"], "waiting")


class EventsTest(_CheckHarness):
    """Acceptance 3: the three driver events at the matching moments."""

    def _of(self, fdir, event_type):
        return [e for e in _events(fdir) if e["event_type"] == event_type]

    def test_unit_waiting_when_the_unit_is_parked(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            self._clock(EARLY)

            self._run()

            [event] = self._of(fdir, "unit_waiting")
            self.assertEqual(event["correlation_id"], T02)
            self.assertEqual(event["payload"]["waits_on"],
                             {"not_before": NOT_BEFORE.isoformat()})
            self.assertEqual(event["payload"]["resume_at"],
                             NOT_BEFORE.isoformat())

    def test_unit_waiting_is_not_repeated_on_a_second_look(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            self._clock(EARLY)

            self._run()
            self._run()

            self.assertEqual(len(self._of(fdir, "unit_waiting")), 1)

    def test_wait_check_ran_carries_exit_code_duration_and_output_tail(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block())
            self._stub_driver()
            self._clock(EARLY)

            def runner(command, cwd, timeout):
                loop._wait_check_output = "soak at 40%\n"
                return 3

            self._patch("_run_wait_check", runner)

            self._run()

            [event] = self._of(fdir, "wait_check_ran")
            payload = event["payload"]
            self.assertEqual(event["correlation_id"], T02)
            self.assertEqual(payload["check"], "soak-ready")
            self.assertEqual(payload["exit_code"], 3)
            self.assertIsInstance(payload["duration_seconds"], (int, float))
            self.assertGreaterEqual(payload["duration_seconds"], 0)
            self.assertIn("soak at 40%", payload["output_tail"])

    def test_a_timed_out_check_reports_no_exit_code(self):
        import subprocess
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block())
            self._stub_driver()
            self._clock(EARLY)
            self._stub_runner(subprocess.TimeoutExpired("x", 1))

            self._run()

            [event] = self._of(fdir, "wait_check_ran")
            self.assertIsNone(event["payload"]["exit_code"])
            self.assertIs(event["payload"]["timed_out"], True)

    def test_unit_wait_satisfied_when_a_waiting_unit_may_run(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_feature(root, _not_before_block())
            self._stub_driver()
            self._clock(EARLY)
            self._run()
            self.assertEqual(self._of(fdir, "unit_wait_satisfied"), [])

            self._clock(NOT_BEFORE.replace(hour=NOT_BEFORE.hour + 1))
            self._run()

            [event] = self._of(fdir, "unit_wait_satisfied")
            self.assertEqual(event["correlation_id"], T02)
            order = [e["event_type"] for e in _events(fdir)
                     if e["event_type"] in NEW_EVENTS]
            self.assertEqual(order, ["unit_waiting", "unit_wait_satisfied"])

    def test_unit_wait_satisfied_when_a_check_passes(self):
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block())
            self._stub_driver()
            self._clock(EARLY)
            self._stub_runner(0)

            self._run()

            self.assertEqual(len(self._of(fdir, "wait_check_ran")), 1)
            self.assertEqual(len(self._of(fdir, "unit_wait_satisfied")), 1)

    def test_events_are_registered_in_the_driver_event_schema(self):
        registered = json.loads(SCHEMA.read_text())["event_types"]
        for name in NEW_EVENTS:
            self.assertIn(name, registered)

    def test_events_validate_against_the_packaged_schemas(self):
        import importlib.resources
        from unittest import mock

        from specfuse.loop import validate_event
        # Pin the validator to the real packaged schemas and clear its module
        # caches, as tests/test_gate_timings.py does: another test in the full
        # suite can leave `_DRIVER_EVENT_TYPES_CACHE` holding an empty set,
        # which drops every driver event type from the enum.
        schemas = importlib.resources.files("specfuse.loop").joinpath("data", "schemas")
        for name, value in (
            ("SCHEMA_ROOT", schemas),
            ("SCHEMA_PATH", schemas / "event.schema.json"),
            ("PER_TYPE_SCHEMA_DIR", schemas / "events"),
            ("DRIVER_SCHEMA_PATH", schemas / "driver-event.schema.json"),
        ):
            patcher = mock.patch.object(validate_event, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        validate_event._PER_TYPE_CACHE.clear()
        validate_event._DRIVER_EVENT_TYPES_CACHE = None
        validate_event._DRIVER_CORRELATION_PATTERNS_CACHE = validate_event._UNSET
        self.addCleanup(validate_event._PER_TYPE_CACHE.clear)
        self.addCleanup(setattr, validate_event, "_DRIVER_EVENT_TYPES_CACHE", None)
        self.addCleanup(setattr, validate_event,
                        "_DRIVER_CORRELATION_PATTERNS_CACHE", validate_event._UNSET)
        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            fdir = _write_feature(root, _check_block())
            self._stub_driver()
            self._clock(EARLY)
            self._stub_runner(1)
            self._run()

            seen = {e["event_type"]: e for e in _events(fdir)
                    if e["event_type"] in NEW_EVENTS}
            self.assertEqual(set(seen), {"unit_waiting", "wait_check_ran"})
            validator = validate_event.load_validator()
            for event in seen.values():
                self.assertEqual(validate_event.validate_line(
                    validator, "events.jsonl", 1, json.dumps(event)), [])


class ProgressHookTest(_CheckHarness):
    """Acceptance 3: the progress hook forwards the new events."""

    def test_events_are_in_the_progress_event_list(self):
        for name in NEW_EVENTS:
            self.assertIn(name, progress_events.EVENTS)

    def test_the_hook_is_sent_each_event_at_its_moment(self):
        sent = []

        def record(event, **fields):
            sent.append((event, fields.get("work_unit")))

        with integration_workspace() as root:
            os.chdir(root)
            _set_wait_checks(root, _entry())
            _write_feature(root, _check_block())
            self._stub_driver()
            self._clock(EARLY)
            self._stub_runner(1)
            with mock.patch.object(progress, "_policy_command",
                                   return_value="notify"), \
                    mock.patch.object(progress_events, "emit", record), \
                    mock.patch.object(progress_events, "drain"):
                self._run()
                self._stub_runner(0)
                self._clock(EARLY + dt.timedelta(minutes=20))
                self._run()

        names = [name for name, _ in sent]
        self.assertIn(("unit_waiting", T02), sent)
        self.assertIn(("wait_check_ran", T02), sent)
        self.assertIn(("unit_wait_satisfied", T02), sent)
        self.assertLess(names.index("unit_waiting"),
                        names.index("unit_wait_satisfied"))


class EtaAndHerdrTest(unittest.TestCase):
    """Acceptance 4."""

    def test_eta_has_no_estimate_for_a_waiting_halt(self):
        halt = {"gate": 1, "kind": "waiting", "unit": T02, "units_left": 2,
                "needs_person": False}
        self.assertIn("waiting", eta.NO_ETA_KINDS)
        self.assertIsNone(eta.base(halt, [], []))

    def test_herdr_does_not_report_a_waiting_run_as_blocked(self):
        state = herdr.state_for_stop("waiting")
        self.assertNotEqual(state, herdr.BLOCKED)
        self.assertIn(state, herdr.STATES)
        herdr.sequence(state)  # a state Herdr accepts

    def test_herdr_still_reports_other_stops_as_blocked(self):
        for reason in ("halted", "awaiting_review", "error", "stopped"):
            self.assertEqual(herdr.state_for_stop(reason), herdr.BLOCKED)


class RunnerOutputTest(unittest.TestCase):
    def test_default_runner_keeps_the_tail_of_the_output(self):
        code = loop._run_wait_check(
            "echo first; echo last-line; exit 3", Path("."), 30)

        self.assertEqual(code, 3)
        self.assertIn("last-line", loop._wait_check_output)

    def test_the_tail_is_bounded(self):
        loop._run_wait_check("yes x | head -c 100000", Path("."), 30)

        self.assertLessEqual(len(loop._wait_check_output), 4096)


class StatusFileDocTest(unittest.TestCase):
    """Acceptance 5."""

    @classmethod
    def setUpClass(cls):
        cls.text = DOC.read_text(encoding="utf-8")

    def test_documents_the_status_and_its_fields(self):
        for word in ("`waiting`", "`waits_on`", "`resume_at`"):
            self.assertIn(word, self.text)

    def test_documents_the_halt_kind_and_stop_reason(self):
        halt = re.search(r"- `kind`: (.*?)\n- `unit`", self.text, re.S)
        self.assertIn("`waiting`", halt.group(1))
        [line] = [ln for ln in self.text.splitlines()
                  if ln.startswith("| `SPECFUSE_STOP_REASON`")]
        self.assertIn("`waiting`", line)

    def test_documents_the_events_and_return_code_4(self):
        for name in NEW_EVENTS:
            self.assertRegex(self.text, rf"\| `{name}` \|")
        self.assertRegex(self.text, r"return code `?4`?|exit(s|ed)? (with )?`?4`?")

    def test_packaged_copy_is_identical(self):
        self.assertTrue(filecmp.cmp(DOC, PACKAGED_DOC, shallow=False))


if __name__ == "__main__":
    unittest.main()
