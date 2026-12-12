#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3684 (lint half): an acceptance criterion whose only evidence is the unit's
RESULT block is flagged at lint time.

A passing attempt's RESULT block is not retained anywhere the terminal judge
can read it (not in the commit, not in events.jsonl, not under work/), so a
criterion such as "each re-baselined expectation is listed with its reason in
the RESULT" is unverifiable at close by construction and turns an honest close
of a correct feature into `not_met`. The lint warns and points the author at a
committed deliverable instead. It warns only: nothing is refused.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout

from tests._loop_loader import load_lint
from tests.test_lint_ac_observable import _make_feature

lint_plan = load_lint()


class DetectResultEvidence(unittest.TestCase):

    def test_listed_in_the_result_is_found(self):
        hits = lint_plan.detect_result_evidence_ac_bullets(
            "- Each re-baselined expectation is listed with its reason in the RESULT.\n")
        self.assertEqual(len(hits), 1)

    def test_result_block_and_result_notes_are_found(self):
        hits = lint_plan.detect_result_evidence_ac_bullets(
            "- The RESULT block names every skipped file.\n"
            "- Record the timings in the RESULT notes.\n")
        self.assertEqual(len(hits), 2)

    def test_lowercase_result_is_not_the_block(self):
        self.assertEqual(lint_plan.detect_result_evidence_ac_bullets(
            "- The result of `make test` is exit 0.\n"), [])

    def test_a_status_value_mention_is_not_evidence(self):
        self.assertEqual(lint_plan.detect_result_evidence_ac_bullets(
            "- `python3 -m unittest tests.test_x` passes.\n"), [])


class LintWarns(unittest.TestCase):

    def _lint(self, status: str, ac: str) -> "tuple[list[str], str]":
        with tempfile.TemporaryDirectory() as tmp:
            feature = _make_feature(tmp, status, ac)
            buf = io.StringIO()
            with redirect_stdout(buf):
                errs = lint_plan.lint(feature)
            return errs, buf.getvalue()

    def test_pending_unit_warns_and_does_not_error(self):
        errs, out = self._lint(
            "pending", "- Each skipped file is listed with its reason in the RESULT.")
        self.assertIn("RESULT", out)
        self.assertIn("WARN", out)
        self.assertIn("not retained", out)
        self.assertFalse(any("RESULT" in e for e in errs), errs)

    def test_done_unit_is_not_flagged(self):
        _, out = self._lint("done", "- Each skipped file is listed in the RESULT.")
        self.assertNotIn("not retained", out)


if __name__ == "__main__":
    unittest.main()
