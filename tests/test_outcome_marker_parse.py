#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3771: an outcome the session names explicitly wins over outcome words in its prose.

`classify_outcome` counted every outcome word anywhere in the session output. A
session that recorded `blocked_reason: refused: ...` and also mentioned
`could_not_proceed` in its prose matched two outcomes, failed closed to
`could_not_proceed`, and `outcome_was_named` said it named none, so the
escalation told the operator the session may never have started.
"""

from __future__ import annotations

import unittest

from specfuse.agent.providers.bugs import _fix_bug_stopped_payload
from specfuse.monitor.autofix_invoke import (
    build_invocation,
    classify_outcome,
    outcome_naming,
    outcome_was_named,
)

# Shape of the Backend#2232 session's closing output: a marker line, and prose
# that also names another outcome word.
REFUSED_WITH_PROSE = """\
Triage found this is feature-scoped, so I stopped rather than could_not_proceed
or forcing a bug-sized fix.

status: blocked
blocked_reason: refused: Step 2 feature indicator (>= 3 files modified) fired at triage, before any branch or code change.
"""


class OutcomeMarkerParseTest(unittest.TestCase):
    def test_a_marker_line_wins_over_outcome_words_in_prose(self):
        self.assertEqual(classify_outcome(REFUSED_WITH_PROSE), "refused")
        self.assertTrue(outcome_was_named(REFUSED_WITH_PROSE))

    def test_an_outcome_label_line_is_a_marker(self):
        text = "I considered refused but the fix was small.\n\n**Outcome:** `completed`\npr_number: 12"
        self.assertEqual(classify_outcome(text), "completed")

    def test_a_bare_outcome_line_is_a_marker(self):
        text = "Not completed: the regression test cannot run without the database.\n\ncould_not_proceed"
        self.assertEqual(classify_outcome(text), "could_not_proceed")
        self.assertEqual(outcome_naming(text), "one")

    def test_markers_that_disagree_fail_closed_and_read_as_several(self):
        text = "outcome: completed\noutcome: refused"
        self.assertEqual(classify_outcome(text), "could_not_proceed")
        self.assertEqual(outcome_naming(text), "several")
        self.assertFalse(outcome_was_named(text))

    def test_several_words_with_no_marker_read_as_several_not_none(self):
        text = "completed and also refused"
        self.assertEqual(classify_outcome(text), "could_not_proceed")
        self.assertEqual(outcome_naming(text), "several")

    def test_no_outcome_word_reads_as_none(self):
        self.assertEqual(outcome_naming("Unknown command: /fix-bug"), "none")
        self.assertEqual(outcome_naming(""), "none")

    def test_prose_starting_with_an_outcome_word_is_not_a_marker(self):
        # "completed" opens the line but is not the line's whole claim.
        text = "completed the triage, then refused"
        self.assertEqual(classify_outcome(text), "could_not_proceed")

    def test_the_prompt_asks_for_a_final_outcome_line(self):
        _, prompt = build_invocation(42, "acme-widget/example", "/tmp/scratch")
        self.assertIn("outcome: <word>", prompt)

    def test_the_unnamed_escalation_does_not_claim_there_was_no_marker(self):
        payload = _fix_bug_stopped_payload(
            2232, "could_not_proceed", "outcome: completed / outcome: refused",
            outcome_named=False)
        self.assertNotIn("no outcome marker at all", payload.why_not_auto)
        self.assertIn("several", payload.why_not_auto)


if __name__ == "__main__":
    unittest.main()
