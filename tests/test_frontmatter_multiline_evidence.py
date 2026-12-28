#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Multi-line operator evidence round-trips in frontmatter (#3912).

`/unblock-wu --done --evidence` records the operator's text verbatim. When the
text was several lines of command output, the frontmatter parser rejected
every faithful encoding: `evidence: |` ("literal/folded block scalars
unsupported"), and inside the block an indented `---` line ("multi-document
separator unsupported"). The only way left was flattening the text, which
rewrites what the operator gave. A literal block scalar (`|`, `|-`, `|+`) as
a mapping value now parses exactly as `yaml.safe_load` reads it; folded
scalars (`>`) stay unsupported.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

import yaml  # dev-only, as in test_miniyaml_equivalence

from tests._loop_loader import load_loop, load_miniyaml

miniyaml = load_miniyaml()
loop = load_loop()

EVIDENCE = (
    "id: FEAT-9999/T03\n"
    "type: human\n"
    "status: done\n"
    "evidence: |\n"
    "  $ ./scripts/live-proof.sh --env staging\n"
    "  # step 1: health\n"
    "  GET /health -> 200 {\"status\": \"ok\"}\n"
    "\n"
    "  ---\n"
    "    indented: detail kept\n"
    "  done: 17 checks passed\n"
    "attempts: 0\n"
)


class LiteralBlockScalar(unittest.TestCase):
    def assert_same_as_pyyaml(self, text):
        self.assertEqual(miniyaml.parse(text), yaml.safe_load(text))

    def test_operator_output_round_trips_exactly(self):
        data = miniyaml.parse(EVIDENCE)
        self.assertEqual(data["evidence"], (
            "$ ./scripts/live-proof.sh --env staging\n"
            "# step 1: health\n"
            "GET /health -> 200 {\"status\": \"ok\"}\n"
            "\n"
            "---\n"
            "  indented: detail kept\n"
            "done: 17 checks passed\n"
        ))
        self.assertEqual(data["attempts"], 0)
        self.assert_same_as_pyyaml(EVIDENCE)

    def test_chomping_indicators_match_pyyaml(self):
        for header in ("|", "|-", "|+"):
            with self.subTest(header=header):
                self.assert_same_as_pyyaml(
                    f"a: {header}\n  one\n  two\n\n\nb: 1\n")
                self.assert_same_as_pyyaml(f"a: {header}\n  one\n\n")

    def test_comment_after_the_indicator_is_allowed(self):
        self.assert_same_as_pyyaml("a: | # note\n  x\nb: 1\n")

    def test_empty_block(self):
        self.assert_same_as_pyyaml("a: |\nb: 1\n")

    def test_block_inside_a_sequence_item(self):
        self.assert_same_as_pyyaml(
            "items:\n  - id: x\n    note: |\n      a\n      b\n    k: 2\n"
            "  - note: |-\n      c\n")

    def test_block_in_a_nested_mapping(self):
        self.assert_same_as_pyyaml("outer:\n  inner: |\n    l1\n    l2\nz: 0\n")

    def test_a_less_indented_content_line_is_an_error(self):
        with self.assertRaises(miniyaml.MiniYAMLError):
            miniyaml.parse("a: |\n    deep\n  shallow\n")

    def test_folded_and_explicit_indent_stay_unsupported(self):
        for text in ("a: >\n  x\n", "a: |2\n  x\n"):
            with self.subTest(text=text), self.assertRaises(miniyaml.MiniYAMLError):
                miniyaml.parse(text)


class FrontmatterReadsTheBlock(unittest.TestCase):
    def test_read_frontmatter_and_body(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "WU-03.md"
            path.write_text("---\n" + EVIDENCE + "---\n\n# Human step\n")
            fm, body = loop.read_frontmatter(path)
            self.assertIn("\n---\n", fm["evidence"])
            self.assertEqual(fm["status"], "done")
            self.assertEqual(body.strip(), "# Human step")

    def test_a_driver_write_leaves_the_block_intact(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "WU-03.md"
            path.write_text("---\n" + EVIDENCE + "---\n\n# Human step\n")
            before, _ = loop.read_frontmatter(path)
            loop.write_frontmatter_field(path, "status", "done")
            loop.write_frontmatter_field(path, "driver_version", "0.39.0")
            after, _ = loop.read_frontmatter(path)
            self.assertEqual(after["evidence"], before["evidence"])
            self.assertEqual(after["driver_version"], "0.39.0")


if __name__ == "__main__":
    unittest.main()
