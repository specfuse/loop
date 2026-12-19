# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""A session that named several outcomes is not an environmental stop (#3781).

The run-level breaker (#3372) counts only *environmental* escalations, the
kind a broken runner produces for every issue in the queue. The bugs provider
set `environmental=not result.outcome_named`. Since #3771 `outcome_named` is
true only for exactly one named outcome, so a session that ran, read the
issue, and named two outcomes that disagree was counted the same as one that
never started -- and three of those in a row would stop a healthy run.
"""

from __future__ import annotations

import unittest
from types import SimpleNamespace

from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.run import ActionItem, KIND_BUG, STATUS_ESCALATED
from specfuse.loop.bug_lane_run import run_bug_lane

_REPO = "acme-widget/example"


def _stub_runner(session_output: str):
    """Fake `gh`/`git`/`claude` runner: the session prints `session_output`,
    everything else returns empty, so no unpushed work or PR is in play."""

    def runner(argv, check: bool = False, **_kwargs):
        if argv[:2] == ["claude", "-p"]:
            return SimpleNamespace(returncode=0, stdout=session_output, stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    return runner


_SEVERAL = (
    "I could not decide.\n\n"
    "```result\n"
    "status: blocked\n"
    "outcome: refused\n"
    "outcome: could_not_proceed\n"
    "```\n"
)
_ONE = "```result\nstatus: blocked\noutcome: could_not_proceed\n```\n"
_NONE = "Unknown command: /fix-bug\n"


def _execute(session_output: str):
    provider = BugsProvider(repo=_REPO, runner=_stub_runner(session_output))
    return provider.execute(ActionItem(item_id="bug-3781", kind=KIND_BUG))


class TestTheLaneSaysWhichKindOfUnnamedItWas(unittest.TestCase):
    def test_several_outcomes_are_flagged_as_conflicting(self):
        result = run_bug_lane(_stub_runner(_SEVERAL), _REPO, 3781)

        self.assertFalse(result.outcome_named)
        self.assertTrue(result.outcomes_conflicting)

    def test_no_outcome_is_not_flagged_as_conflicting(self):
        result = run_bug_lane(_stub_runner(_NONE), _REPO, 3781)

        self.assertFalse(result.outcome_named)
        self.assertFalse(result.outcomes_conflicting)


class TestTheBreakerCountsOnlyTheSessionThatNamedNone(unittest.TestCase):
    def test_a_session_that_named_several_outcomes_is_not_environmental(self):
        outcome = _execute(_SEVERAL)

        self.assertEqual(outcome.status, STATUS_ESCALATED)
        self.assertFalse(outcome.environmental)

    def test_a_session_that_named_none_is_still_environmental(self):
        outcome = _execute(_NONE)

        self.assertEqual(outcome.status, STATUS_ESCALATED)
        self.assertTrue(outcome.environmental)

    def test_a_session_that_named_one_is_not_environmental(self):
        self.assertFalse(_execute(_ONE).environmental)


if __name__ == "__main__":
    unittest.main()
