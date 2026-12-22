# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""A bug whose fix already merged starts no `/fix-bug` session (#3772)."""

from __future__ import annotations

import json
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.run import KIND_BUG, STATUS_ESCALATED, ActionItem
from specfuse.loop.bug_lane_run import BugLaneResult, OUTCOME_MERGED

REPO = "o/r"


def _label(created_at, name="triage:bug"):
    return {"event": "labeled", "created_at": created_at, "label": {"name": name}}


def _xref(number, merged_at, *, repo=REPO, pr=True, state="closed"):
    issue = {"number": number, "state": state, "repository": {"full_name": repo}}
    if pr:
        issue["pull_request"] = {"merged_at": merged_at}
    return {"event": "cross-referenced", "source": {"issue": issue}}


class _Harness:
    def __init__(self, events=None, fail=False):
        self.events = events
        self.fail = fail
        self.timeline_calls = 0
        self.claude_calls = 0
        self.reports = []

    def runner(self, argv, check=False, **kwargs):
        if argv[0] == "claude":
            self.claude_calls += 1
        if argv[:2] == ["gh", "api"] and "timeline" in " ".join(argv):
            self.timeline_calls += 1
            if self.fail:
                return SimpleNamespace(returncode=1, stdout="", stderr="boom")
            return SimpleNamespace(
                returncode=0, stdout=json.dumps(self.events), stderr=""
            )
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def provider(self):
        return BugsProvider(repo=REPO, runner=self.runner, report=self.reports.append)

    def execute(self, provider=None):
        provider = provider or self.provider()
        item = ActionItem(item_id="bug-5", kind=KIND_BUG, summary="s", queue_key=None)
        merged = BugLaneResult(outcome=OUTCOME_MERGED, reason="ok", pr_number=1)
        with patch(
            "specfuse.agent.providers.bugs.run_bug_lane", return_value=merged
        ) as lane:
            outcome = provider.execute(item)
        return outcome, lane


class MergedFixEscalatesTest(unittest.TestCase):
    def _assert_escalates(self, events):
        h = _Harness(events)
        outcome, lane = h.execute()
        self.assertEqual(outcome.status, STATUS_ESCALATED)
        self.assertEqual(outcome.escalation.target_issue, 5)
        self.assertIn("#77", outcome.detail)
        self.assertIn("2026-11-05", outcome.detail)
        self.assertIn("#77", outcome.escalation.done_so_far)
        self.assertIn("2026-11-05", outcome.escalation.done_so_far)
        self.assertEqual(outcome.spend, 0)
        self.assertEqual(h.claude_calls, 0)
        lane.assert_not_called()

    def test_merged_after_labelling(self):
        self._assert_escalates(
            [_label("2026-11-01T00:00:00Z"), _xref(77, "2026-11-05T10:00:00Z")]
        )

    def test_no_labelled_event(self):
        self._assert_escalates([_xref(77, "2026-11-05T10:00:00Z")])

    def test_repository_name_differs_only_in_case(self):
        # GitHub reports the canonical `Owner/Repo`; the run may be given `o/r`.
        self._assert_escalates([_xref(77, "2026-11-05T10:00:00Z", repo="O/R")])


class NotAFixTest(unittest.TestCase):
    def _assert_dispatches(self, events):
        h = _Harness([_label("2026-11-01T00:00:00Z")] + events)
        outcome, lane = h.execute()
        lane.assert_called_once()
        self.assertNotEqual(outcome.status, STATUS_ESCALATED)

    def test_open_pr(self):
        self._assert_dispatches([_xref(77, None, state="open")])

    def test_closed_unmerged_pr(self):
        self._assert_dispatches([_xref(77, None)])

    def test_issue_not_pr(self):
        self._assert_dispatches([_xref(77, None, pr=False)])

    def test_other_repository(self):
        self._assert_dispatches([_xref(77, "2026-11-05T10:00:00Z", repo="x/y")])

    def test_merged_before_labelling(self):
        self._assert_dispatches([_xref(77, "2026-10-30T10:00:00Z")])


class TimelineUnreadableTest(unittest.TestCase):
    def test_failure_dispatches_and_reports(self):
        h = _Harness(fail=True)
        outcome, lane = h.execute()
        lane.assert_called_once()
        self.assertEqual(len(h.reports), 1)
        self.assertIn("could not", h.reports[0])


class TimelineCachedTest(unittest.TestCase):
    def test_two_executes_one_call(self):
        h = _Harness([])
        provider = h.provider()
        h.execute(provider)
        h.execute(provider)
        self.assertEqual(h.timeline_calls, 1)


if __name__ == "__main__":
    unittest.main()
