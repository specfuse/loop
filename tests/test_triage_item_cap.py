# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Triage items do not count against the run's item cap (#3670).

A run with `max_items: 3` met three untriaged issues, triaged all three as
`bug`, and stopped on the item cap before dispatching any of them: a full inbox
starved the bug lane. Triage opens no branch or PR and only feeds the other
lanes, so, like `max_open_prs`, the item cap leaves it alone. The token and
time caps still bound it, and the summary counts it on its own line.
"""

from __future__ import annotations

import sys
import unittest

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.run import (  # noqa: E402
    STOP_CAP,
    _format_summary,
)
from tests.test_agent_snapshot_refresh import (  # noqa: E402
    _BugsDouble,
    _IssueListRunner,
    _run,
    _TriageDouble,
)


def _issue(number):
    return {"number": number, "title": f"issue {number}", "labels": [], "body": "no marker"}


class TriageDoesNotUseTheItemCap(unittest.TestCase):

    def test_an_issue_triaged_under_max_items_1_is_still_dispatched(self):
        runner = _IssueListRunner([_issue(11)])
        triage, bugs = _TriageDouble(runner), _BugsDouble()

        summary = _run(runner, (bugs, triage), max_items=1)

        self.assertEqual(triage.executed, [11])
        self.assertEqual(bugs.executed, [11], "the triaged bug must be dispatched")
        self.assertEqual(summary.items_attempted, 1)
        self.assertEqual(summary.items_triaged, 1)
        self.assertEqual(summary.newly_triaged_bugs_undispatched, ())

    def test_a_full_inbox_still_reaches_the_bug_lane(self):
        runner = _IssueListRunner([_issue(n) for n in (11, 12, 13)])
        triage, bugs = _TriageDouble(runner), _BugsDouble()

        summary = _run(runner, (bugs, triage), max_items=3)

        self.assertEqual(sorted(bugs.executed), [11, 12, 13])
        self.assertEqual(summary.items_attempted, 3)
        self.assertEqual(summary.items_triaged, 3)

    def test_the_summary_reports_triage_apart_from_attempted(self):
        runner = _IssueListRunner([_issue(11)])
        summary = _run(runner, (_BugsDouble(), _TriageDouble(runner)), max_items=1)

        text = _format_summary(summary)

        self.assertIn("items triaged:    1", text)
        self.assertIn("items attempted:  1", text)


class TriageStillCountsAgainstTokens(unittest.TestCase):

    def test_a_token_cap_spent_on_triage_still_stops_the_run(self):
        runner = _IssueListRunner([_issue(11), _issue(12)])
        triage, bugs = _TriageDouble(runner, spend=500), _BugsDouble()

        summary = _run(runner, (triage, bugs), max_items=5, max_tokens=500)

        self.assertEqual(summary.stop_reason, STOP_CAP)
        self.assertEqual(len(triage.executed), 1, "one triage spent the whole token cap")
        self.assertEqual(bugs.executed, [])


if __name__ == "__main__":
    unittest.main()
