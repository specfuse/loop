#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The driver reports its state to Herdr (OSC 7501) inside a Herdr terminal."""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import herdr, progress

IN_HERDR = {"HC_TERMINAL_ID": "t3"}


class _Tty(io.StringIO):
    """A terminal that keeps what was written after it is closed."""

    def __init__(self, sink: list):
        super().__init__()
        self._sink = sink

    def close(self) -> None:
        self._sink.append(self.getvalue())
        super().close()


def _tty(sink: list):
    return lambda: _Tty(sink)


class EnabledTest(unittest.TestCase):
    def test_on_inside_a_herdr_terminal(self):
        self.assertTrue(herdr.enabled({"HC_TERMINAL_ID": "t3"}))

    def test_off_outside_one(self):
        self.assertFalse(herdr.enabled({}))
        self.assertFalse(herdr.enabled({"HC_TERMINAL_ID": "  "}))

    def test_switch_forces_on_and_off(self):
        self.assertTrue(herdr.enabled({"SPECFUSE_HERDR": "1"}))
        self.assertTrue(herdr.enabled({"SPECFUSE_HERDR": "on"}))
        self.assertFalse(herdr.enabled({"SPECFUSE_HERDR": "0", **IN_HERDR}))
        self.assertFalse(herdr.enabled({"SPECFUSE_HERDR": "off", **IN_HERDR}))

    def test_a_child_of_the_reporter_stays_quiet(self):
        other = str(os.getpid() + 1)
        self.assertFalse(herdr.enabled({**IN_HERDR, "SPECFUSE_HERDR_OWNER": other}))
        # Forcing on does not override the owner: the child inherits the switch.
        self.assertFalse(herdr.enabled({"SPECFUSE_HERDR": "1",
                                        "SPECFUSE_HERDR_OWNER": other}))
        self.assertTrue(herdr.enabled({**IN_HERDR,
                                       "SPECFUSE_HERDR_OWNER": str(os.getpid())}))

    def test_unknown_switch_value_falls_back_to_detection(self):
        self.assertTrue(herdr.enabled({"SPECFUSE_HERDR": "maybe", **IN_HERDR}))
        self.assertFalse(herdr.enabled({"SPECFUSE_HERDR": "maybe"}))


class SequenceTest(unittest.TestCase):
    def test_osc_7501_shape(self):
        self.assertEqual(herdr.sequence("blocked"),
                         "\x1b]7501;state=blocked:app=specfuse-loop\x1b\\")

    def test_unknown_state_is_refused(self):
        with self.assertRaises(ValueError):
            herdr.sequence("sleeping")

    def test_stop_reasons(self):
        self.assertEqual(herdr.state_for_stop("complete"), herdr.DONE)
        for reason in ("awaiting_review", "halted", "error", "stopped", "?"):
            self.assertEqual(herdr.state_for_stop(reason), herdr.BLOCKED)


class ReportTest(unittest.TestCase):
    def setUp(self):
        herdr.reset()
        self.addCleanup(herdr.reset)

    def test_writes_the_sequence_to_the_terminal_not_stdout(self):
        sink: list = []
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertTrue(herdr.report("working", env=IN_HERDR,
                                         opener=_tty(sink)))
        self.assertEqual(sink, [herdr.sequence("working")])
        self.assertEqual(out.getvalue(), "")

    def test_a_repeat_writes_nothing(self):
        sink: list = []
        herdr.report("working", env=IN_HERDR, opener=_tty(sink))
        self.assertFalse(herdr.report("working", env=IN_HERDR,
                                      opener=_tty(sink)))
        herdr.report("blocked", env=IN_HERDR, opener=_tty(sink))
        self.assertEqual(sink, [herdr.sequence("working"),
                                herdr.sequence("blocked")])

    def test_disabled_writes_nothing(self):
        opener = mock.Mock()
        self.assertFalse(herdr.report("working", env={}, opener=opener))
        opener.assert_not_called()

    def test_no_terminal_never_raises(self):
        def no_tty():
            raise OSError("no controlling terminal")
        self.assertFalse(herdr.report("working", env=IN_HERDR, opener=no_tty))
        # A failed write is not remembered: the next one tries again.
        sink: list = []
        self.assertTrue(herdr.report("working", env=IN_HERDR,
                                     opener=_tty(sink)))

    def test_the_reporter_claims_the_terminal_for_its_children(self):
        sink: list = []
        with mock.patch.dict(os.environ, {"SPECFUSE_HERDR": "1"}, clear=False):
            os.environ.pop("SPECFUSE_HERDR_OWNER", None)
            self.assertTrue(herdr.report("working", opener=_tty(sink)))
            self.assertEqual(os.environ["SPECFUSE_HERDR_OWNER"], str(os.getpid()))
            # Still the owner: its own next report goes through.
            self.assertTrue(herdr.report("blocked", opener=_tty(sink)))
        self.assertNotIn("SPECFUSE_HERDR_OWNER", os.environ)

    def test_bad_state_never_raises(self):
        self.assertFalse(herdr.report("sleeping", env=IN_HERDR,
                                      opener=mock.Mock()))

    def test_stop_reports_then_forgets(self):
        sink: list = []
        herdr.report("working", env=IN_HERDR, opener=_tty(sink))
        self.assertTrue(herdr.report_stop("awaiting_review", env=IN_HERDR,
                                          opener=_tty(sink)))
        # The next run in the same process starts from scratch.
        self.assertTrue(herdr.report("working", env=IN_HERDR,
                                     opener=_tty(sink)))
        self.assertEqual(sink, [herdr.sequence("working"),
                                herdr.sequence("blocked"),
                                herdr.sequence("working")])


class HoldTest(unittest.TestCase):
    def setUp(self):
        herdr.reset()
        self.addCleanup(herdr.reset)

    def test_requested_by_flag_or_env(self):
        self.assertTrue(herdr.hold_requested(True, env={}))
        self.assertTrue(herdr.hold_requested(False, env={"SPECFUSE_HERDR_HOLD": "1"}))
        self.assertFalse(herdr.hold_requested(False, env={}))
        self.assertFalse(herdr.hold_requested(False, env={"SPECFUSE_HERDR_HOLD": "0"}))

    def test_holds_a_reported_stop_until_enter(self):
        herdr.report_stop("awaiting_review", env=IN_HERDR, opener=_tty([]))
        said: list = []
        self.assertTrue(herdr.hold(writer=_tty(said), reader=lambda: io.StringIO("\n")))
        self.assertIn("blocked", "".join(said))
        self.assertIn("Press Enter", "".join(said))
        # Once only.
        self.assertFalse(herdr.hold(writer=_tty([]), reader=lambda: io.StringIO("\n")))

    def test_nothing_to_hold_when_the_stop_was_not_reported(self):
        herdr.report_stop("awaiting_review", env={}, opener=_tty([]))
        writer, reader = mock.Mock(), mock.Mock()
        self.assertFalse(herdr.hold(writer=writer, reader=reader))
        writer.assert_not_called()
        reader.assert_not_called()

    def test_ctrl_c_ends_the_hold_quietly(self):
        herdr.report_stop("halted", env=IN_HERDR, opener=_tty([]))

        def interrupted():
            raise KeyboardInterrupt
        self.assertFalse(herdr.hold(writer=_tty([]), reader=interrupted))


class ProgressHooksTest(unittest.TestCase):
    """`progress` reports at the start of a run, at each phase, and at the stop."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.feature_dir = Path(tmp.name)
        # A stop record another test's direct `run()` left behind would
        # otherwise be the one these stops write to (#3784).
        progress.forget_run()
        self.addCleanup(progress.end_run)
        self.addCleanup(progress.forget_run)

    def _begin(self):
        progress.begin_run(
            "FEAT-LOOP-2026-9999", self.feature_dir,
            self.feature_dir / "events.jsonl",
            build_event=lambda *a: {}, flush_events=lambda *a: None)

    def test_run_and_phases_report_working(self):
        with mock.patch.object(herdr, "report") as report, \
                contextlib.redirect_stdout(io.StringIO()):
            self._begin()
            progress.agent_session_started()
            progress.gate_started("tests")
        self.assertEqual([c.args for c in report.call_args_list],
                         [(herdr.WORKING,)] * 3)

    def test_stop_reports_its_reason(self):
        with mock.patch.object(herdr, "report_stop") as report_stop, \
                mock.patch.object(progress.notify, "post_notification"), \
                mock.patch.object(progress, "_run_notify_command"):
            progress.notify_stop(raised=True, feature_arg="FEAT-LOOP-2026-9999")
        report_stop.assert_called_once_with("error")

    def test_a_stop_that_cannot_be_worked_out_still_reports(self):
        with mock.patch.object(herdr, "report_stop") as report_stop, \
                mock.patch.object(progress, "_stop_reason",
                                  side_effect=RuntimeError), \
                mock.patch.object(progress.notify, "post_notification"), \
                mock.patch.object(progress, "_run_notify_command"):
            progress.notify_stop(raised=False, feature_arg="FEAT-LOOP-2026-9999")
        report_stop.assert_called_once_with("error")

    def test_a_failed_report_does_not_stop_the_webhook(self):
        with mock.patch.object(herdr, "_open_tty", side_effect=OSError), \
                mock.patch.dict("os.environ", {"SPECFUSE_HERDR": "1"}), \
                mock.patch.object(progress.notify,
                                  "post_notification") as post, \
                mock.patch.object(progress, "_run_notify_command"):
            progress.notify_stop(raised=False, feature_arg="FEAT-LOOP-2026-9999")
        post.assert_called_once()


if __name__ == "__main__":
    unittest.main()
