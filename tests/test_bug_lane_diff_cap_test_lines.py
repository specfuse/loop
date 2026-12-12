"""The bug lane's size cap counts production lines, not test lines (#3731).

`rules.bugs.max_diff_lines` summed additions and deletions over every changed
file, so the red-test-first PR the lane asks for paid for its own test: a fix
with 90 production lines and 141 test lines was declined `diff_too_large`
against a cap of 150, while an under-tested 140-line fix would have passed.
Files under `rules.bugs.test_paths` no longer count toward the cap; the decline
evidence names both figures.
"""

from __future__ import annotations

import unittest

from specfuse.loop.bug_lane import REASON_DIFF_TOO_LARGE, REASON_ELIGIBLE
from specfuse.loop.bug_lane_run import _evidence_for, run_bug_lane
from tests.test_bug_lane_run import (
    _AGENT_POLICY_OFF,
    _AGENT_POLICY_ON,
    _ISSUE_NUMBER,
    _REPO,
    _StubRunner,
    _dump,
)


def _files(production: int, tests: int) -> list:
    return [
        {"path": "specfuse/monitor/thing.py", "additions": production, "deletions": 0},
        {"path": "tests/test_thing.py", "additions": tests, "deletions": 0},
    ]


class TestLinesDoNotCount(unittest.TestCase):

    def test_reported_fix_is_not_declined_for_its_tests(self):
        # The issue's numbers: 90 production + 141 test lines, default cap 150.
        runner = _StubRunner(pr_files=_files(90, 141))
        result = run_bug_lane(runner, _REPO, _ISSUE_NUMBER, ci_deadline_seconds=0,
                              policy_path=_dump(_AGENT_POLICY_OFF))

        self.assertEqual(result.reason, REASON_ELIGIBLE)

    def test_production_lines_over_the_cap_still_decline(self):
        runner = _StubRunner(pr_files=_files(151, 10))
        result = run_bug_lane(runner, _REPO, _ISSUE_NUMBER, ci_deadline_seconds=0,
                              policy_path=_dump(_AGENT_POLICY_ON))

        self.assertEqual(result.reason, REASON_DIFF_TOO_LARGE)
        self.assertEqual(runner.calls_matching(["gh", "pr", "merge"]), [])

    def test_decline_evidence_names_both_figures(self):
        evidence = " ".join(_evidence_for(
            REASON_DIFF_TOO_LARGE,
            ["specfuse/monitor/thing.py", "tests/test_thing.py"],
            160,
            {"max_diff_lines": 150, "test_paths": ["tests/"]},
            test_lines=141,
        ))

        self.assertIn("160 production lines", evidence)
        self.assertIn("141 test lines", evidence)
        self.assertIn("150", evidence)


if __name__ == "__main__":
    unittest.main()
