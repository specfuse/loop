"""The recovery, the new cost fields and the partial marker are documented
(FEAT-LOOP-2026-0271/T05)."""

import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
METHODOLOGY = ("docs/methodology.md", "specfuse/loop/data/docs/methodology.md")
CLOSE_RULE = (".specfuse/rules/close-discipline.md",
              "specfuse/loop/data/rules/close-discipline.md")
TEMPLATE = (".specfuse/templates/WU.template.md",
            "specfuse/loop/data/templates/WU.template.md")


def _read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


class UnitCostDocsTest(unittest.TestCase):
    def _assert_names(self, rel: str, names: tuple) -> None:
        text = _read(rel)
        for name in names:
            with self.subTest(file=rel, name=name):
                self.assertTrue(name in text, f"{rel} does not name {name}")

    def test_methodology_names_usage_partial_and_settled_marker(self):
        self._assert_names(METHODOLOGY[0], (
            "cost_settled_through", "usage_partial", "no_envelope",
            "no_total_cost", "tokens_not_running_total",
            "last_attempt_cost_usd", "recovered_cost_usd"))

    def test_close_rule_names_recorded_cost_section(self):
        self._assert_names(CLOSE_RULE[0], ("## Recorded cost", "usage_partial"))

    def test_wu_template_names_settled_marker(self):
        self._assert_names(TEMPLATE[0], ("cost_settled_through",))

    def test_packaged_copies_are_byte_identical(self):
        for canonical, packaged in (METHODOLOGY, CLOSE_RULE, TEMPLATE):
            with self.subTest(file=canonical):
                self.assertEqual((ROOT / canonical).read_bytes(),
                                 (ROOT / packaged).read_bytes())


if __name__ == "__main__":
    unittest.main()
