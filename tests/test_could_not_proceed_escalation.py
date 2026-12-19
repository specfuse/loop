# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""A `could_not_proceed` escalation has its own wording and keeps the session's options (#3773).

Observed on a consumer repo, 2026-12-17: a headless `/fix-bug` session ended
`could_not_proceed` with a precise hand-off -- the fix was already on `main`,
what remained was recovering dead-lettered messages, two recovery options with
trade-offs, and a recommendation. The escalation the bug lane posted quoted
only `blocked_reason`, asked "whether a human should fix this bug directly,
promote it to a feature, or close it", recommended promoting because "a
`refused` outcome usually means the fix is feature-scoped", and offered
Fix it by hand / Promote / Close. None of that was the decision the session
had framed.
"""

from __future__ import annotations

import sys
import unittest
from unittest.mock import patch

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.run import KIND_BUG, ActionItem
from specfuse.loop.bug_lane_run import (
    OUTCOME_COULD_NOT_PROCEED,
    OUTCOME_REFUSED,
    BugLaneResult,
)
from specfuse.monitor.autofix_invoke import extract_stop_rationale

# The shape of the observed session's final message: prose with options and a
# recommendation, then the fenced RESULT block the contract requires.
SESSION_OUTPUT = """\
The fix is already on main (#41), so no code change remains. What is left is
recovering the 12 dead-lettered messages.

Options:
1. Re-run the upstream step for each message. Safe, but results may differ.
2. Rewrite the bad fields and resubmit. Exact, but a one-off production write
   that needs approval.

Recommendation: option 1, after checking the deployed version includes the
fix and the messages are still in the queues.

```result
status: blocked
blocked_reason: could_not_proceed: nothing left to code; the remaining work is an operational recovery
outcome: could_not_proceed
```
"""


class TestTheRationaleKeepsTheClosingReport(unittest.TestCase):
    def test_the_report_before_the_result_block_is_kept(self):
        rationale = extract_stop_rationale(SESSION_OUTPUT)

        self.assertIn("nothing left to code", rationale)
        self.assertIn("Re-run the upstream step", rationale)
        self.assertIn("Recommendation: option 1", rationale)

    def test_the_result_block_itself_is_not_repeated(self):
        rationale = extract_stop_rationale(SESSION_OUTPUT)

        self.assertNotIn("```", rationale)
        self.assertNotIn("status: blocked", rationale)

    def test_line_breaks_survive_so_options_stay_readable(self):
        rationale = extract_stop_rationale(SESSION_OUTPUT)

        self.assertIn("\n1. Re-run the upstream step", rationale)

    def test_a_long_report_is_bounded_and_keeps_its_end(self):
        report = "\n".join(f"line {n} of a long analysis" for n in range(400))
        out = (
            f"{report}\nRecommendation: do the safe thing.\n\n"
            "```result\nstatus: blocked\nblocked_reason: could_not_proceed: x\n```\n"
        )

        rationale = extract_stop_rationale(out)

        self.assertLessEqual(len(rationale), 2500)
        self.assertIn("Recommendation: do the safe thing.", rationale)


class TestTheEscalationWording(unittest.TestCase):
    def _execute(self, outcome, rationale):
        provider = BugsProvider(repo="o/r", runner=lambda *a, **k: None)
        item = ActionItem(item_id="bug-3773", kind=KIND_BUG)
        with patch(
            "specfuse.agent.providers.bugs._wip_ref_for_item", return_value=None
        ), patch(
            "specfuse.agent.providers.bugs.run_bug_lane",
            return_value=BugLaneResult(
                outcome=outcome,
                reason=None,
                pr_number=None,
                stop_rationale=rationale,
            ),
        ):
            return provider.execute(item).escalation

    def test_could_not_proceed_does_not_borrow_the_refused_recommendation(self):
        esc = self._execute(OUTCOME_COULD_NOT_PROCEED, extract_stop_rationale(SESSION_OUTPUT))

        self.assertNotIn("`refused`", esc.recommendation)
        self.assertNotIn("feature-scoped", esc.recommendation)
        self.assertNotIn("promote it to a feature", esc.decision_needed)

    def test_could_not_proceed_offers_the_sessions_own_recommendation_first(self):
        esc = self._execute(OUTCOME_COULD_NOT_PROCEED, extract_stop_rationale(SESSION_OUTPUT))

        labels = [option[0] for option in esc.options]
        self.assertIn("recommendation", labels[0])
        self.assertFalse(any("draft-feature" in label for label in labels))

    def test_the_sessions_options_reach_the_escalation_body(self):
        esc = self._execute(OUTCOME_COULD_NOT_PROCEED, extract_stop_rationale(SESSION_OUTPUT))

        self.assertIn("Re-run the upstream step", esc.done_so_far)
        self.assertIn("> 1. Re-run the upstream step", esc.done_so_far)

    def test_refused_keeps_the_promote_wording(self):
        esc = self._execute(OUTCOME_REFUSED, "Step 2 feature indicator fired")

        self.assertIn("`refused`", esc.recommendation)
        labels = [option[0] for option in esc.options]
        self.assertTrue(any("draft-feature" in label for label in labels))


if __name__ == "__main__":
    unittest.main()
