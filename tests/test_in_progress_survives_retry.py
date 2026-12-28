#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A retried unit still reads `in_progress` while it is verified (#3856).

The driver stamps `status: in_progress` and the dispatch metadata into the
unit's frontmatter once, after taking `head_before`, and leaves them
uncommitted. A failed attempt is cleaned up with `git reset --hard
head_before`, which erased that stamp, so from attempt 2 on the unit's file
read `status: pending` while it was dispatched and verified. A
`feature_oracle` that scopes its checks to "units started or done" saw no
unit in flight on the retry and passed without checking anything.

Drives a real `loop.run()` with `dispatch` and `verify` stubbed, as
`tests/test_guard_repair_e2e.py` does; `verify` records what the unit's file
says at the moment the gates would read it.
"""

from __future__ import annotations

import os
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_guard_repair_e2e import _read_frontmatter, _write_minimal_feature

loop = load_loop()


class InProgressSurvivesRetryTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._patches = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._patches:
            setattr(loop, name, original)

    def _patch(self, name, replacement):
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def test_every_attempt_is_verified_with_the_unit_in_progress(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _write_minimal_feature(
                root, "FEAT-2026-9561", "in-progress", "feat/in-progress",
                produces=["src/foo.py"], max_attempts=2)
            wu_file = fdir / "WU-T01.md"
            seen: list[dict] = []

            def fake_dispatch(wu, failure_note, cost_tracking=True):
                if wu.wu_id.endswith("/T01"):
                    Path("src").mkdir(exist_ok=True)
                    Path("src/foo.py").write_text("v\n")
                    return ("```result\nstatus: complete\n"
                            "files_changed:\n  - src/foo.py\n```\n")
                (fdir / "RETROSPECTIVE.md").write_text(
                    "# Retrospective\n\nNothing generalizes.\n")
                return "```result\nstatus: complete\n```\n"

            def fake_verify(wu, feature_dir, cfg=None):
                if not wu.wu_id.endswith("/T01"):
                    return True, "(stub)"
                fm = _read_frontmatter(wu_file)
                seen.append({k: fm.get(k) for k in
                             ("status", "attempts", "started_at")})
                # Attempt 1 fails its gates; attempt 2 passes.
                return len(seen) > 1, "(stub)"

            self._patch("dispatch", fake_dispatch)
            self._patch("verify", fake_verify)
            loop.run(None, dry_run=False)

            self.assertEqual(len(seen), 2, seen)
            self.assertEqual([s["status"] for s in seen],
                             ["in_progress", "in_progress"],
                             "the retry must not read as a pending unit")
            self.assertEqual([s["attempts"] for s in seen], ["1", "2"])
            self.assertTrue(seen[1]["started_at"],
                            "the dispatch metadata must survive the reset")
            self.assertEqual(seen[0]["started_at"], seen[1]["started_at"],
                             "started_at is the unit's first dispatch")


if __name__ == "__main__":
    unittest.main()
