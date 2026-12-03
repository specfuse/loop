#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3687 — a changelog entry may trace an initiative feature, INIT-YYYY-NNNN/FNN.

A feature adopted from an orchestrator initiative carries an ID like
`INIT-2026-0012/F07`, which `lint_plan.CORRELATION_ID_RE` already accepts as a
loop feature ID. The changelog trace grammar accepted only `FEAT-...` and
`#N`, so `changelog_fragments add --trace INIT-2026-0012/F07` exited 2 and the
feature's terminal close could not record the entry close-k asks for.

Pinned here: the writer accepts the trace in both changelog modes, the parser
reads it back without a finding, and close-k's reader counts it for the
feature. A bare `INIT-YYYY-NNNN` is still not a feature ID and stays refused.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop import changelog_fragments
from specfuse.loop.changelog import parse_changelog
from specfuse.loop.closing_requirements import changelog_has_entry_for_feature

_SEED = "# Changelog\n\n## [Unreleased]\n\n## [0.1.0] - 2026-01-01\n\n### Added\n\n- first (#1)\n"
FEATURE = "INIT-2026-0012/F07"


def _repo(root: Path, mode: str) -> Path:
    (root / "CHANGELOG.md").write_text(_SEED, encoding="utf-8")
    (root / ".specfuse").mkdir()
    (root / ".specfuse" / "layout.yml").write_text(
        f"changelog:\n  mode: {mode}\n", encoding="utf-8"
    )
    return root


class InitiativeTraceIsAccepted(unittest.TestCase):

    def test_add_writes_an_initiative_trace_in_either_mode(self):
        for mode in ("fragments", "single"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = _repo(Path(tmp), mode)

                changelog_fragments.add(
                    root, entry_class="added", trace=FEATURE,
                    summary="widgets can be archived",
                )

                self.assertTrue(changelog_has_entry_for_feature(root, FEATURE))

    def test_a_unit_level_initiative_trace_counts_for_its_feature(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(Path(tmp), "fragments")

            changelog_fragments.add(
                root, entry_class="fixed", trace=f"{FEATURE}/T02",
                summary="archive keeps child rows",
            )

            self.assertTrue(changelog_has_entry_for_feature(root, FEATURE))

    def test_parser_reads_an_initiative_trace_without_a_finding(self):
        text = _SEED.replace(
            "## [Unreleased]\n",
            f"## [Unreleased]\n\n### Added\n\n- widgets can be archived ({FEATURE})\n",
        )

        result = parse_changelog(text)

        self.assertEqual(result.findings, [])
        self.assertEqual(
            [e.trace for e in result.unreleased().entries], [FEATURE],
        )

    def test_a_bare_initiative_id_is_still_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(Path(tmp), "fragments")
            with self.assertRaises(ValueError):
                changelog_fragments.add(
                    root, entry_class="added", trace="INIT-2026-0012",
                    summary="not a feature",
                )


if __name__ == "__main__":
    unittest.main()
