#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A unit is dispatched with its text as it is on disk now, not at run start (#3838).

`specfuse run` read every work unit once, when the run started. While the
driver was on T02, a PM re-planned T04 after a human answered an open question
and committed it; T04's session still got the old body, saw the conflict with
the recorded answer, and blocked: two wasted sessions and a human round trip.
`prepare_unit_dispatch`, which every dispatch path calls before a session
starts, now re-reads the unit file first.
"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()

FRONTMATTER = (
    "---\nid: FEAT-2026-9999/T04\ntype: implementation\n"
    "model: claude-haiku-4-5-20251001\nstatus: pending\nattempts: 0\n"
    "produces:\n  - src/{name}.py\n---\n\n"
)
OLD = "# T04 — use the drafted recommendation\n\n**Objective.** Use option A.\n"
NEW = "# T04 — use the operator's answer\n\n**Objective.** Use option B, as answered.\n"


class DispatchReadsCurrentText(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.feature_dir = Path(tmp.name)
        self.path = self.feature_dir / "WU-04.md"
        self.path.write_text(FRONTMATTER.format(name="a") + OLD)
        ref = {"id": "FEAT-2026-9999/T04", "file": "WU-04.md", "depends_on": []}
        self.wu = loop.load_wu(self.feature_dir, ref)

    def prepare(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            loop.prepare_unit_dispatch(self.wu, self.feature_dir, {})
        return out.getvalue()

    def test_a_body_committed_mid_run_is_the_one_dispatched(self):
        self.path.write_text(FRONTMATTER.format(name="b") + NEW)
        printed = self.prepare()
        self.assertIn("Use option B, as answered.", self.wu.body)
        self.assertNotIn("Use option A.", self.wu.body)
        self.assertEqual(self.wu.title, "T04 — use the operator's answer")
        self.assertEqual(self.wu.produces, ["src/b.py"])
        self.assertIn("changed on disk since the run started", printed)

    def test_an_unchanged_unit_is_dispatched_as_loaded_and_quietly(self):
        before = self.wu.body
        printed = self.prepare()
        self.assertEqual(self.wu.body, before)
        self.assertNotIn("changed on disk", printed)

    def test_a_retry_does_not_stack_appended_sections(self):
        self.wu.body += "\n\n## Oracle capture\n\nfrom attempt 1"
        self.prepare()
        self.assertNotIn("from attempt 1", self.wu.body)


if __name__ == "__main__":
    unittest.main()
