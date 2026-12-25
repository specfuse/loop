#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Gate 3 oracle for FEAT-LOOP-2026-0262: a coordinator hears about a run as
it happens.

One class per clause owner. `TestHaltAtDuringAttempt` (T08) samples
STATUS.json from inside a running attempt; the other classes are placeholders
skipped by owner until their unit removes the skip (a skip surviving to the
gate close is a hollow oracle).
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import unittest
from unittest import mock

from specfuse.loop import progress

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace, write_stub_deliverable
from tests.test_status_plan_contract import (
    FID, _commit, seed_completions, write_three_gate_feature,
)

loop = load_loop()

GATE2 = ("T11", "T12")


class TestHaltAtDuringAttempt(unittest.TestCase):
    """Clause 1 (T08): while an attempt runs, `halt_at` says where the run
    stops if every remaining unit passes, and `eta` is not null."""

    def setUp(self):
        self._cwd = os.getcwd()
        self.samples = []   # (running unit, STATUS.json read in-session)

    def tearDown(self):
        os.chdir(self._cwd)

    def _session(self, wu, failure_note="", cost_tracking=True):
        """A stub agent session: reads `work/STATUS.json` while its unit is
        `in_progress`, then returns a passing result."""
        tnn = wu.wu_id.split("/")[-1]
        status_path = progress.status_path(self.fdir)
        self.samples.append(
            (tnn, json.loads(status_path.read_text(encoding="utf-8"))))
        write_stub_deliverable(wu)
        return "```result\nstatus: complete\n```\n"

    def test_halt_at_and_eta_sampled_inside_each_attempt(self):
        with integration_workspace() as root:
            self.fdir = write_three_gate_feature(root, "review")
            seed_completions(self.fdir, 5)
            _commit(root, "history")
            os.chdir(root)
            with mock.patch.object(loop, "dispatch", self._session), \
                    contextlib.redirect_stdout(io.StringIO()):
                rc = loop.run(None, dry_run=False, no_baseline_probe=True)
            self.assertEqual(rc, 0)
            self.assertEqual([t for t, _ in self.samples], list(GATE2))
            done_before = set()
            for tnn, status in self.samples:
                halt = status["halt_at"]
                self.assertEqual(
                    {k: halt[k] for k in ("gate", "kind", "arms_next",
                                          "needs_person")},
                    {"gate": 2, "kind": "gate_end", "arms_next": False,
                     "needs_person": True},
                    f"sampled during {tnn}")
                # Units not yet done, the running one included.
                not_done = [t for t in GATE2 if t not in done_before]
                self.assertEqual(halt["units_left"], len(not_done),
                                 f"sampled during {tnn}")
                eta = status["eta"]
                self.assertIsNotNone(eta, f"sampled during {tnn}")
                self.assertEqual(eta["to"], "gate 2")
                units = {u["id"]: u["status"]
                         for u in status["plan"]["gates"][1]["units"]}
                self.assertEqual(units[f"{FID}/{tnn}"], "in_progress")
                done_before.add(tnn)


class TestEventCommand(unittest.TestCase):
    """Clause owned by T09."""

    @unittest.skip("owned by FEAT-LOOP-2026-0262/T09")
    def test_placeholder(self):
        pass


class TestWatchJson(unittest.TestCase):
    """Clause owned by T10."""

    @unittest.skip("owned by FEAT-LOOP-2026-0262/T10")
    def test_placeholder(self):
        pass


class TestHerdrWithoutTty(unittest.TestCase):
    """Clause owned by T11."""

    @unittest.skip("owned by FEAT-LOOP-2026-0262/T11")
    def test_placeholder(self):
        pass


if __name__ == "__main__":
    unittest.main()
