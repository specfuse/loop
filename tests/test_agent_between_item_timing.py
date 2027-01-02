# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""A slow gap between items says what it was spent on (#3968).

A consumer's 34-minute `specfuse agent` run spent about 10 minutes in
sessions and the other 24 between them: every item was preceded by a 60-75 s
silence, the first one included. The log named no phase, so whether the
time went to the snapshot refresh or to one provider's `advertise()` could
not be told from it. A gap long enough to notice now carries one line naming
its parts, printed before the item it delayed.
"""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.run import (
    KIND_BUG,
    STATUS_COMPLETED,
    ActionItem,
    ActionOutcome,
    run_agent,
)


class _Clock:
    """A clock only the fixtures move -- no sleeping, no wall-clock flake."""

    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


class _Runner:
    """Answers every `gh` call with an empty listing; once the run has
    started, each `gh issue list` costs *refresh_seconds* on the clock."""

    def __init__(self, clock, refresh_seconds):
        self._clock = clock
        self._refresh_seconds = refresh_seconds
        self.started = False

    def __call__(self, argv, check=False):
        if self.started and argv[:3] == ["gh", "issue", "list"]:
            self._clock.now += self._refresh_seconds
        return SimpleNamespace(returncode=0, stdout="[]", stderr="")


class SlowAdvertiser:
    """Advertises two bugs, one per pass, and costs *seconds* to do it."""

    def __init__(self, clock, runner, seconds):
        self._clock = clock
        self._runner = runner
        self._seconds = seconds
        self._left = [
            ActionItem(item_id=f"bug-{n}", kind=KIND_BUG, summary="", queue_key=None)
            for n in (1, 2)
        ]

    def advertise(self, snapshot):
        self._runner.started = True
        self._clock.now += self._seconds
        return tuple(self._left[:1])

    def execute(self, item):
        self._left = [i for i in self._left if i.item_id != item.item_id]
        return ActionOutcome(status=STATUS_COMPLETED, detail="merged")

    def reconcile(self, item, outcome):
        return None


class QuickAdvertiser:
    """Advertises nothing, instantly."""

    def advertise(self, snapshot):
        return ()

    def execute(self, item):  # pragma: no cover - never selected
        raise AssertionError("nothing was advertised")

    def reconcile(self, item, outcome):  # pragma: no cover
        return None


def _run(*, advertise_seconds, refresh_seconds):
    clock = _Clock()
    runner = _Runner(clock, refresh_seconds)
    lines = []
    with tempfile.TemporaryDirectory() as tmp:
        run_agent(
            specfuse_dir=Path(tmp),
            repo="o/r",
            runner=runner,
            providers=(
                SlowAdvertiser(clock, runner, advertise_seconds),
                QuickAdvertiser(),
            ),
            features_root=Path(tmp) / "features",
            clock=clock,
            reporter=lines.append,
        )
    return lines


def _line_before(lines, prefix):
    index = next(i for i, ln in enumerate(lines) if ln.startswith(prefix))
    return lines[index - 1]


class TestSlowGapIsAttributed(unittest.TestCase):
    def test_first_item_gap_names_the_slow_provider(self):
        lines = _run(advertise_seconds=52, refresh_seconds=4)

        gap = _line_before(lines, "item 1:")
        self.assertTrue(gap.startswith("before item 1: 52s"), gap)
        self.assertIn("SlowAdvertiser.advertise 52s", gap)

    def test_later_gap_names_the_refresh_and_the_provider(self):
        lines = _run(advertise_seconds=52, refresh_seconds=4)

        gap = _line_before(lines, "item 2:")
        self.assertTrue(gap.startswith("before item 2: 56s"), gap)
        self.assertIn("snapshot refresh 4s", gap)
        self.assertIn("SlowAdvertiser.advertise 52s", gap)

    def test_parts_under_a_second_are_left_out(self):
        lines = _run(advertise_seconds=52, refresh_seconds=4)

        gap = _line_before(lines, "item 1:")
        self.assertTrue(gap.startswith("before item 1:"), gap)
        self.assertNotIn("QuickAdvertiser", gap)

    def test_a_gap_before_a_drained_stop_is_attributed_too(self):
        lines = _run(advertise_seconds=52, refresh_seconds=4)

        gap = _line_before(lines, "run finished")
        self.assertTrue(gap.startswith("before stopping: 56s"), gap)


class TestQuickGapIsSilent(unittest.TestCase):
    def test_no_timing_line_when_the_gap_is_short(self):
        lines = _run(advertise_seconds=1, refresh_seconds=1)

        self.assertFalse(
            [ln for ln in lines if ln.startswith("before ")], lines
        )


if __name__ == "__main__":
    unittest.main()
