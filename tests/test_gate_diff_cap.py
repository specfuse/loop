#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`capture_gate_diff` never returns more than `max_chars` (#3639).

The body's elision marker is about forty characters. When the budget left for
the body after the stat is smaller than that, or the stat itself had to be
truncated, the capture used to append the marker anyway and overshoot the cap.
Which caps hit that window depends on the stat's width, so the sweep in
`test_judge_close_path` overshot on macOS only; these cases are pinned to the
stat this fixture produces, on any platform.
"""

from __future__ import annotations

import os
import subprocess
import unittest

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace

loop = load_loop()


def _git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True, check=True).stdout


class CaptureGateDiffCapTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)

    def _big_commit(self, root):
        start = _git(root, "rev-parse", "HEAD").strip()
        (root / "big.txt").write_text("".join(
            f"line {i} padding padding padding\n" for i in range(2000)))
        _git(root, "add", ".")
        _git(root, "commit", "-q", "-m", "big")
        stat = _git(root, "diff", "--stat", f"{start}..HEAD").strip()
        return start, len(stat)

    def test_stat_fits_but_leaves_less_than_a_marker_for_the_body(self):
        with integration_workspace() as root:
            os.chdir(root)
            start, stat_len = self._big_commit(root)
            # Stat + the "\n\n" separator fit, with 1..20 characters to spare:
            # too few for the body's elision marker.
            for spare in range(1, 21):
                cap = stat_len + 2 + spare
                diff = loop.capture_gate_diff(start, max_chars=cap)
                self.assertLessEqual(len(diff), cap, f"cap {cap} overshot")

    def test_a_truncated_stat_takes_the_cap_and_the_body_goes(self):
        with integration_workspace() as root:
            os.chdir(root)
            start, stat_len = self._big_commit(root)
            for cap in range(60, stat_len, 5):
                diff = loop.capture_gate_diff(start, max_chars=cap)
                self.assertLessEqual(len(diff), cap, f"cap {cap} overshot")
                self.assertEqual(diff.count("elided"), 1,
                                 f"cap {cap}: only the stat's marker, no body")


if __name__ == "__main__":
    unittest.main()
