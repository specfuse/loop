#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""An ATX section does not end at a paragraph that opens in bold (#3883).

`slice_wu_section` ended an ATX section (`## Measurements`) at the first line
starting with `**`, meant for a bold-preamble heading (`**Section name.**`)
but also matching an ordinary paragraph that opens with bold text. A close's
`## Measurements` holding `**The ten new test files exist** (...)` was cut
there, so the `### feature_oracle: PASS` line below it was invisible to
`specfuse lint --closing` (close-n) and to the judge's measurements bundle.
"""

from __future__ import annotations

import unittest

from specfuse.loop._wu_sections import slice_wu_section
from specfuse.loop.judge import closing_measurements

_RETRO = (
    "# Retrospective\n\n"
    "## Measurements\n\n"
    "**The ten new test files exist** (`ls tests/`): all ten listed.\n\n"
    "### feature_oracle: PASS\n\n"
    "- command: `python3 -m unittest tests.test_x`\n\n"
    "## Cost analysis\n\n"
    "- planned $1.00\n"
)


class AtxSectionBoldParagraphTest(unittest.TestCase):
    def test_a_bold_led_paragraph_does_not_end_the_section(self):
        section = slice_wu_section(_RETRO, "Measurements")
        self.assertIn("The ten new test files exist", section)
        self.assertIn("### feature_oracle: PASS", section)
        self.assertNotIn("Cost analysis", section)

    def test_the_judge_and_close_n_read_the_whole_measurements(self):
        """`closing_measurements` feeds close-n and the judge's bundle."""
        self.assertIn("### feature_oracle: PASS",
                      closing_measurements(_RETRO, 1))

    def test_a_bold_preamble_heading_still_ends_an_atx_section(self):
        body = ("## Acceptance criteria\n\n- one\n\n"
                "**Do not touch.** src/\n")
        section = slice_wu_section(body, "Acceptance criteria")
        self.assertIn("- one", section)
        self.assertNotIn("Do not touch", section)

    def test_a_bold_preamble_heading_with_the_period_outside_ends_it(self):
        body = ("## Acceptance criteria\n\n- one\n\n"
                "**Do not touch**. src/\n")
        self.assertNotIn("Do not touch",
                         slice_wu_section(body, "Acceptance criteria"))

    def test_bold_preamble_sections_are_unchanged(self):
        body = ("**Context.** inline context\n\nmore\n\n"
                "**Acceptance criteria.** the list\n")
        self.assertEqual(slice_wu_section(body, "Context"),
                         " inline context\n\nmore\n\n")


if __name__ == "__main__":
    unittest.main()
