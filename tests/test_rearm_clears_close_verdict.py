#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A re-armed close starts without the previous cycle's verdict (#3826).

A terminal close whose cycle-1 verdict the judge lowered to `not_met` kept
`verdict: not_met` in its frontmatter after a re-arm. When the re-armed
session did not write `verdict:` again, close-d accepted the stale value as
the new close's own and the judge comparison kept `not_met` against a judge
that now said `met`. The re-arm fold is the one place every re-armed close
passes through before its session starts, so it clears the field there.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()

_BODY = "\n# G1-CLOSE\n\nClose body, untouched.\n"


def _make_wu(wu_file: Path, wu_type: str) -> "loop.WorkUnit":
    return loop.WorkUnit(
        wu_id="FEAT-2026-9999/G1-CLOSE",
        file=wu_file,
        depends_on=[],
        type=wu_type,
        model="sonnet",
        status="pending",
        attempts=0,
        title="G1-CLOSE",
        body="",
        verdict="not_met",
    )


class TestRearmClearsCloseVerdict(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self._root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, wu_type: str, extra: str = "") -> Path:
        wu_file = self._root / "WU-90-close.md"
        wu_file.write_text(
            f"---\nid: FEAT-2026-9999/G1-CLOSE\ntype: {wu_type}\n"
            "status: pending\nattempts: 0\nverdict: not_met\n"
            "re_arm_count: 1\nfolded_through_re_arm: 0\n"
            f"{extra}---\n{_BODY}"
        )
        return wu_file

    def _rearm(self, wu_file: Path, wu_type: str) -> "loop.WorkUnit":
        wu = _make_wu(wu_file, wu_type)
        self.assertTrue(loop.detect_rearm_dispatch(wu))
        loop.fold_cumulative_on_rearm(wu, loop.Backend())
        return wu

    def test_terminal_close_rearm_drops_the_stale_verdict(self):
        wu_file = self._write("close")
        wu = self._rearm(wu_file, "close")
        fm, body = loop.read_frontmatter(wu_file)
        self.assertIsNone(fm.get("verdict"))
        self.assertIsNone(wu.verdict)
        self.assertEqual(body.strip(), _BODY.strip())
        self.assertEqual(fm["status"], "pending")
        self.assertEqual(fm["re_arm_count"], 1)

    def test_intermediate_close_rearm_drops_the_stale_verdict(self):
        wu_file = self._write("close-intermediate")
        self._rearm(wu_file, "close-intermediate")
        fm, _ = loop.read_frontmatter(wu_file)
        self.assertIsNone(fm.get("verdict"))

    def test_close_d_then_refuses_a_session_that_wrote_no_verdict(self):
        """The stale value can no longer stand in for the new close's own."""
        wu_file = self._write("close")
        wu = self._rearm(wu_file, "close")
        ok, reason = loop.assert_verdict_well_formed(
            wu, self._root, self._root, "HEAD")
        self.assertFalse(ok)
        self.assertIn("verdict", reason)

    def test_a_second_fold_for_the_same_rearm_is_harmless(self):
        wu_file = self._write("close")
        wu = self._rearm(wu_file, "close")
        loop.fold_cumulative_on_rearm(wu, loop.Backend())
        fm, _ = loop.read_frontmatter(wu_file)
        self.assertIsNone(fm.get("verdict"))

    def test_a_non_close_unit_keeps_its_fields(self):
        """Only closes record a verdict; nothing else is stripped."""
        wu_file = self._write("implementation")
        self._rearm(wu_file, "implementation")
        fm, _ = loop.read_frontmatter(wu_file)
        self.assertEqual(fm.get("verdict"), "not_met")


if __name__ == "__main__":
    unittest.main()
