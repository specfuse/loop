# Copyright 2026 Specfuse contributors.
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0262/T07: the estimator and its backtest."""

from __future__ import annotations

import datetime as dt
import sys
import unittest
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "scripts"))

import eta_backtest  # noqa: E402

from specfuse.loop import eta, progress  # noqa: E402

T0 = dt.datetime(2026, 1, 1, tzinfo=dt.timezone.utc)


def at(seconds: float) -> dt.datetime:
    return T0 + dt.timedelta(seconds=seconds)


def times(*offsets: float) -> list:
    return [at(o) for o in offsets]


def events(*offsets: float) -> list:
    return [{"event_type": "task_completed",
             "timestamp": at(o).isoformat()} for o in offsets]


def halt(kind="gate_end", units_left=3, gate=2):
    return {"kind": kind, "units_left": units_left, "gate": gate}


class TestSamples(unittest.TestCase):

    def test_pause_gaps_are_dropped(self):
        got = eta.intervals(times(0, 600, 600 + 3 * 3600, 600 + 3 * 3600 + 60))
        self.assertEqual(got, [600.0, 60.0])

    def test_just_under_three_hours_is_kept(self):
        self.assertEqual(eta.intervals(times(0, 3 * 3600 - 1)), [3 * 3600 - 1])

    def test_only_task_completed_counts(self):
        evs = events(0, 100) + [{"event_type": "gate_passed",
                                 "timestamp": at(50).isoformat()}]
        self.assertEqual(eta.intervals(eta.completion_times(evs)), [100.0])


class TestBasis(unittest.TestCase):

    def test_four_own_samples_stay_on_the_feature(self):
        own = times(0, 100, 200, 300, 400)
        got = eta.base(halt(), own, [9999.0] * 50)
        self.assertEqual(got["basis"], "feature")
        self.assertEqual(got["samples"], 4)
        self.assertEqual(got["mean"], 100.0)

    def test_under_four_falls_back_to_repo_history(self):
        own = times(0, 100, 200)
        got = eta.base(halt(), own, [400.0, 400.0])
        self.assertEqual(got["basis"], "repo")
        self.assertEqual(got["samples"], 4)
        self.assertEqual(got["mean"], 250.0)

    def test_repo_history_is_the_eight_most_recent_features_40_each(self):
        fts = {}
        for n in range(10):
            fts[f"F{n}"] = [at(n * 100000 + 60 * i) for i in range(60)]
        got = eta.repo_samples(fts, exclude="F9")
        # F9 is excluded, F1..F8 are the eight most recent, 40 intervals each.
        self.assertEqual(len(got), 8 * 40)

    def test_fewer_than_three_samples_is_none(self):
        self.assertIsNone(eta.base(halt(), times(0, 100, 200), []))

    def test_no_eta_where_nothing_is_to_estimate(self):
        own = times(0, 100, 200, 300, 400)
        for kind in ("arm", "human", "budget", "blocked"):
            self.assertIsNone(eta.base(halt(kind), own, []), kind)
        self.assertIsNone(eta.base(halt(units_left=0), own, []))
        self.assertIsNone(eta.base(None, own, []))

    def test_to(self):
        own = times(0, 100, 200, 300, 400)
        self.assertEqual(eta.base(halt(gate=2), own, [], last_gate=3)["to"],
                         "gate 2")
        self.assertEqual(eta.base(halt(gate=3), own, [], last_gate=3)["to"],
                         "done")
        self.assertEqual(eta.base(halt("done", gate=None), own, [])["to"],
                         "done")


class TestRender(unittest.TestCase):

    def fixed(self, units_left=3, last=400):
        own = times(0, 100, 200, 300, last)
        return eta.base(halt(units_left=units_left), own, [])

    def test_mid_is_units_times_mean_minus_since(self):
        fixed = self.fixed()
        mean = fixed["mean"]
        now = fixed["last_completion"] + dt.timedelta(seconds=50)
        got = eta.render(fixed, at(0), now, live=True)
        self.assertEqual(got["mid_seconds"], round(3 * mean - 50, 1))
        self.assertEqual(got["lo_seconds"],
                         round((3 * mean - 50) * eta.ETA_LOW, 1))
        self.assertEqual(got["hi_seconds"],
                         round((3 * mean - 50) * eta.ETA_HIGH, 1))

    def test_floor_is_a_fifth_of_the_mean(self):
        fixed = self.fixed()
        now = fixed["last_completion"] + dt.timedelta(seconds=10000)
        got = eta.render(fixed, at(0), now, live=True)
        self.assertEqual(got["mid_seconds"], round(0.2 * fixed["mean"], 1))

    def test_since_only_while_live(self):
        fixed = self.fixed()
        now = fixed["last_completion"] + dt.timedelta(seconds=50)
        live = eta.render(fixed, at(0), now, live=True)
        stopped = eta.render(fixed, at(0), now, live=False)
        self.assertEqual(stopped["mid_seconds"], round(3 * fixed["mean"], 1))
        self.assertLess(live["mid_seconds"], stopped["mid_seconds"])

    def test_since_starts_at_the_later_of_run_start_and_last_completion(self):
        last = at(400)
        now = at(1000)
        self.assertEqual(eta.since_seconds(last, at(900), now, True), 100.0)
        self.assertEqual(eta.since_seconds(last, at(100), now, True), 600.0)

    def test_none_stays_none(self):
        self.assertIsNone(eta.render(None, None, at(0), True))

    def test_watch_text(self):
        got = eta.format_eta({"mid_seconds": 2520, "lo_seconds": 1680,
                              "hi_seconds": 3600, "to": "gate 2"})
        self.assertEqual(got, "~42m (28m–60m) to gate 2")
        self.assertEqual(eta.format_eta(None), "")
        self.assertEqual(progress._watch_line(
            {"feature": "F", "phase": "agent",
             "eta": {"mid_seconds": 2520, "lo_seconds": 1680,
                     "hi_seconds": 3600, "to": "gate 2"}}, None).split("  ")[-1],
            "~42m (28m–60m) to gate 2")


class TestBacktest(unittest.TestCase):
    """A two-feature event set with a known answer.

    A: completions at 0, 100, 200, 300, 400, 500, 600, then a pause, then 1e5.
    B: 0, 10, 20, 30 on its own clock, a day after A.
    """

    def features(self):
        a = times(0, 100, 200, 300, 400, 500, 600)
        a_late = [at(100000)]
        b = times(1000000, 1000010, 1000020, 1000030)
        return {"A": a + a_late, "B": b}

    def test_replay_with_a_known_answer(self):
        points = eta_backtest.replay(self.features())
        # A: own samples at index i is i intervals; repo history (B, as of
        # A's time) is empty, so A needs i >= 3: points at 300, 400, 500.
        # 600 is the stretch end (remaining 0); 1e5 follows a pause.
        # B: repo history as of 1e6 is A's six 100 s intervals (the pause
        # dropped); B's own samples at i=0..2 are 0..2, so total >= 3 always.
        a_points = [p for p in points if p[0] % 100 == 0 and p[0] >= 100
                    and p[0] <= 300]
        self.assertTrue(a_points)
        by_estimate = sorted((round(e), round(a), round(r, 3))
                             for e, a, r in points)
        # A at 300: 3 intervals of 100, remaining 3 -> estimate 300, actual 300
        # A at 400: remaining 2 -> 200 / 200; A at 500: remaining 1 -> 100/100
        self.assertIn((300, 300, 1.0), by_estimate)
        self.assertIn((200, 200, 1.0), by_estimate)
        self.assertIn((100, 100, 1.0), by_estimate)
        # B at 1000000: samples are A's 6 x 100 s; remaining 3 -> 300; actual 30.
        self.assertIn((300, 30, 0.1), by_estimate)
        summary = eta_backtest.summarize(points)
        self.assertEqual(summary["n"], len(points))
        self.assertEqual(summary["n"], 3 + 3)

    def test_no_look_ahead(self):
        """A replay that peeks at the whole feature gives a different number."""
        feats = {"A": times(0, 10, 20, 30, 40, 5000, 5010)}
        honest = eta_backtest.summarize(eta_backtest.replay(feats))
        peeking = eta_backtest.summarize(
            eta_backtest.replay(feats, peek=True))
        self.assertNotEqual(honest["median"], peeking["median"])

    def test_future_history_of_another_feature_is_not_used(self):
        feats = {"A": times(0, 10, 20, 30),
                 "B": times(10 ** 6, 10 ** 6 + 5000)}
        got = eta_backtest.replay(feats)
        # A's completions have no earlier samples, and B's history lies in
        # A's future: A gives no point. B's first completion sees A's three
        # intervals, a point whose estimate is 1 x 10 s.
        self.assertEqual([(round(e), round(a)) for e, a, _r in got],
                         [(10, 5000)])

    def test_percentile(self):
        self.assertEqual(eta_backtest.percentile([1, 2, 3, 4, 5], 0.5), 3)
        self.assertEqual(eta_backtest.percentile([1, 2, 3, 4, 5], 0.25), 2)
        self.assertEqual(eta_backtest.percentile([1, 2, 3, 4, 5], 0.75), 4)

    def test_wall_seconds_below_30_points_is_insufficient(self):
        import contextlib
        import io
        import json
        import tempfile
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            for name in ("A", "B"):
                folder = Path(tmp) / name
                folder.mkdir()
                with (folder / "events.jsonl").open("w") as handle:
                    for i in range(8):
                        handle.write(json.dumps({
                            "event_type": "task_completed",
                            "timestamp": at(i * 60).isoformat(),
                            "payload": {"wall_seconds": 50.0}}) + "\n")
            with contextlib.redirect_stdout(out):
                self.assertEqual(eta_backtest.main([tmp]), 0)
        text = out.getvalue()
        self.assertIn("insufficient (n=", text)
        self.assertIn("Interval basis", text)
        self.assertIn("wall_seconds basis", text)


if __name__ == "__main__":
    unittest.main()
