"""#3272, the two requests in its latest comment.

1. The scaffold must not seed a consumer's LEARNINGS.md with the loop's own
   entries: a consumer's planning agent then loads lessons about building the
   loop (27 such copies were found across one project's repositories).
2. Once LEARNINGS.md passes a size bound, the close suggests
   `/learnings-curate`, which merges and archives but writes only on accept.
"""

from __future__ import annotations

import re
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import loop
from specfuse.loop.scaffold import read_scaffold

_ENTRY = re.compile(r"^- \[", re.MULTILINE)


def _learnings(entries: int) -> str:
    body = "".join(
        f"- [FEAT-2026-{n:04d}/G1] Rule number {n}.\n  Evidence line.\n"
        for n in range(1, entries + 1)
    )
    return "# LEARNINGS\n\n## Entries\n\n<!-- lessons work units append below this line -->\n" + body


class SeedCarriesNoEntriesTest(unittest.TestCase):
    def test_the_seeded_learnings_file_has_no_entries(self):
        seed = read_scaffold("LEARNINGS.template.md").decode("utf-8")
        # The `## Format` example sits in a code fence and is not an entry.
        self.assertEqual(loop.count_learnings_entries(seed), 0)
        outside_fences = re.sub(r"```.*?```", "", seed, flags=re.DOTALL)
        self.assertEqual(_ENTRY.findall(outside_fences), [])

    def test_the_seed_keeps_the_header_format_and_append_marker(self):
        seed = read_scaffold("LEARNINGS.template.md").decode("utf-8")
        self.assertIn("# LEARNINGS", seed)
        self.assertIn("## Format", seed)
        self.assertIn("<!-- lessons work units append below this line -->", seed)


class CurateHintTest(unittest.TestCase):
    def _hint(self, text):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "LEARNINGS.md"
            if text is not None:
                path.write_text(text, encoding="utf-8")
            return loop.learnings_curate_hint(path)

    def test_no_hint_at_or_under_the_bound(self):
        self.assertIsNone(self._hint(_learnings(loop.LEARNINGS_CURATE_HINT_ENTRIES)))

    def test_hint_above_the_bound_names_the_count_and_the_skill(self):
        hint = self._hint(_learnings(loop.LEARNINGS_CURATE_HINT_ENTRIES + 1))
        self.assertIsNotNone(hint)
        self.assertIn(str(loop.LEARNINGS_CURATE_HINT_ENTRIES + 1), hint)
        self.assertIn("/learnings-curate", hint)

    def test_the_bound_is_fifty_entries(self):
        self.assertEqual(loop.LEARNINGS_CURATE_HINT_ENTRIES, 50)

    def test_a_missing_file_gives_no_hint(self):
        self.assertIsNone(self._hint(None))

    def test_entries_inside_comments_and_code_fences_are_not_counted(self):
        fenced = "```\n" + "".join(f"- [FEAT-2026-{n:04d}/G1] x\n" for n in range(60)) + "```\n"
        self.assertIsNone(self._hint("# LEARNINGS\n\n## Format\n\n" + fenced))

    def test_the_terminal_close_prints_the_hint(self):
        source = Path(loop.__file__).read_text(encoding="utf-8")
        start = source.index("Terminal — feature ready to wrap")
        window = source[start - 4000:start + 2000]
        self.assertIn("learnings_curate_hint(", window)


if __name__ == "__main__":
    unittest.main()
