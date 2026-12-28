#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""close-d names the file whose frontmatter lacks `verdict` (#3881).

`specfuse lint --closing` said only "verdict frontmatter field is absent". A
close session that had written `verdict: met` into RETROSPECTIVE.md read the
message as being about that file and spent a turn finding out it meant the
close work unit. Both the lint and the driver guard now name the close unit's
file and say it is not RETROSPECTIVE.md.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests.test_lint_closing import _init_repo, _write_plan, _write_wu

loop = load_loop()

from specfuse.loop import lint_closing as lc  # noqa: E402


def _feature(tmp: str, extra_fm: str = "") -> Path:
    root = Path(tmp)
    _init_repo(root)
    fdir = root / ".specfuse" / "features" / "FEAT-9999-test"
    fdir.mkdir(parents=True)
    _write_plan(fdir, (
        "  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
        "      - id: FEAT-9999/G1-CLOSE\n        file: WU-90-gate-1-close.md\n"
        "        depends_on: []\n"
    ))
    _write_wu(fdir / "WU-90-gate-1-close.md", "FEAT-9999/G1-CLOSE", "close",
              "pending", extra_fm=extra_fm)
    (fdir / "RETROSPECTIVE.md").write_text("---\nverdict: met\n---\n# Retro\n")
    return fdir


class VerdictAbsentNamesTheCloseUnit(unittest.TestCase):
    def test_lint_names_the_close_unit_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = _feature(tmp)
            findings, _ = lc.lint_closing(fdir)
            line = next(f for f in findings if "verdict" in f and "absent" in f)
            self.assertIn("WU-90-gate-1-close.md", line)
            self.assertIn("not RETROSPECTIVE.md", line)

    def test_driver_guard_names_the_close_unit_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = _feature(tmp)
            wu = loop.WorkUnit(
                wu_id="FEAT-9999/G1-CLOSE", file=fdir / "WU-90-gate-1-close.md",
                depends_on=[], type="close", model="m", status="pending",
                attempts=1, title="t", body="",
            )
            ok, reason = loop.assert_verdict_well_formed(wu, fdir, fdir, "HEAD")
            self.assertFalse(ok)
            self.assertIn("WU-90-gate-1-close.md", reason)
            self.assertIn("not RETROSPECTIVE.md", reason)

    def test_a_present_verdict_still_passes(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = _feature(tmp, extra_fm="verdict: met\n")
            findings, _ = lc.lint_closing(fdir)
            self.assertFalse(
                [f for f in findings if "assert_verdict_well_formed" in f])


if __name__ == "__main__":
    unittest.main()
