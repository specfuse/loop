#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Clause 5 of FEAT-LOOP-2026-0271 is documented where it says (#3989).

The criterion: `docs/methodology.md` §2.1 lists `cost_settled_through` as
driver-owned; its per-attempt outcome section names `usage_partial` and its
three reasons; its re-arm section names the new `task_completed` fields and
the recovery; `close-discipline.md` tells a close to name partial attempts and
not present an unread figure as the spend.

`tests/test_unit_cost_docs.py` checks each name occurs somewhere in the file.
These tests pin each name inside the section the clause puts it in (the text
between the section's heading and the next heading of the same or a higher
level) and pin the close rule's two instructions as sentences.
"""

import re
import unittest
from pathlib import Path

from test_unit_cost_docs import CLOSE_RULE, METHODOLOGY, TEMPLATE

ROOT = Path(__file__).resolve().parent.parent

_HEADING = re.compile(r"^(#{1,6})\s+(.*)$")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def _section(text: str, heading_prefix: str) -> str:
    """Body of the first heading starting with `heading_prefix`, up to the
    next heading of the same or a higher level. Fenced code is not scanned
    for headings."""
    lines = text.splitlines()
    start = level = None
    in_fence = False
    for i, line in enumerate(lines):
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        m = _HEADING.match(line)
        if not m:
            continue
        if start is None:
            if m.group(2).startswith(heading_prefix):
                start, level = i, len(m.group(1))
        elif len(m.group(1)) <= level:
            return "\n".join(lines[start + 1:i])
    if start is None:
        raise AssertionError(f"no heading starting with {heading_prefix!r}")
    return "\n".join(lines[start + 1:])


def _flat(text: str) -> str:
    return " ".join(text.split())


class MethodologySectionPlacementTest(unittest.TestCase):
    def setUp(self):
        self.text = _read(METHODOLOGY[0])

    def _assert_in_section(self, heading: str, names: tuple) -> None:
        body = _section(self.text, heading)
        for name in names:
            with self.subTest(section=heading, name=name):
                self.assertRegex(body, rf"(?<!\w){re.escape(name)}(?!\w)",
                                 f"{METHODOLOGY[0]} section {heading!r} does "
                                 f"not name {name}")

    def test_section_2_1_lists_settled_marker_as_driver_owned(self):
        body = _section(self.text, "2.1 WU frontmatter fields")
        bullets = [b for b in re.split(r"\n(?=- )", body)
                   if b.startswith("- Driver-owned, written at dispatch")]
        self.assertEqual(len(bullets), 1,
                         "§2.1 has no single driver-owned fields bullet")
        self.assertIn("`cost_settled_through`", bullets[0])

    def test_outcome_section_names_usage_partial_and_three_reasons(self):
        self._assert_in_section("Per-attempt outcome events", (
            "usage_partial", "usage_partial_reason",
            "no_envelope", "no_total_cost", "tokens_not_running_total"))

    def test_rearm_section_names_task_completed_fields_and_recovery(self):
        self._assert_in_section("Re-arm WU frontmatter additions", (
            "task_completed", "last_attempt_cost_usd",
            "recovered_cost_usd", "recovered_attempts",
            "cost_settled_through"))
        self.assertIn("**Recovery of a dead process's attempts.**",
                      _section(self.text, "Re-arm WU frontmatter additions"))


class CloseRuleSentenceTest(unittest.TestCase):
    def setUp(self):
        self.text = _flat(_read(CLOSE_RULE[0]))

    def test_close_names_each_partial_attempt(self):
        self.assertIn(
            "State there how many attempts are partial and name each one by "
            "unit, attempt number and reason.", self.text)

    def test_close_does_not_present_unread_figure_as_spend(self):
        self.assertIn(
            "Do not reconcile against an unread figure or present it as the "
            "spend", self.text)


class WuTemplatePlacementTest(unittest.TestCase):
    def test_settled_marker_is_in_driver_owned_fields_note(self):
        text = _read(TEMPLATE[0])
        m = re.search(r"DRIVER-OWNED FIELDS.*?(?:\n\s*\n|-->)", text, re.S)
        self.assertIsNotNone(m, "template has no DRIVER-OWNED FIELDS note")
        self.assertIn("cost_settled_through", m.group(0))


if __name__ == "__main__":
    unittest.main()
