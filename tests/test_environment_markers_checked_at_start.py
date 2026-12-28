#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A malformed `environment_markers` entry stops the run before dispatch (#3886).

`resolve_environment_markers` validates `defaults.environment_markers`
(FEAT-LOOP-2026-0267/T02), but it ran only inside `detect_could_not_run`,
after a gate had failed. A pattern that does not compile was therefore found
only once an attempt had been paid for, and escaped `loop.run()` as a
`ValueError` traceback. The run now reads the key before the first dispatch
and stops with the configuration error, as it does for a malformed unit.
"""

from __future__ import annotations

import contextlib
import io
import os
import unittest

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_guard_repair_e2e import _write_minimal_feature

loop = load_loop()


class EnvironmentMarkersCheckedAtStartTest(unittest.TestCase):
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

    def test_an_uncompilable_pattern_stops_the_run_before_dispatch(self):
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                "defaults:\n"
                "  environment_markers:\n"
                "    - pattern: \"(unclosed\"\n"
                "      class: sandbox\n"
                "code:\n  - name: noop\n    command: \"true\"\n"
                "doc:\n  - name: noop\n    command: \"true\"\n"
                "plannext:\n  - name: noop\n    command: \"true\"\n"
            )
            _write_minimal_feature(
                root, "FEAT-2026-9886", "markers", "feat/markers",
                produces=["src/foo.py"])
            dispatched = []

            def fake_dispatch(wu, failure_note, cost_tracking=True):
                dispatched.append(wu.wu_id)
                return "```result\nstatus: complete\n```\n"

            self._patch("dispatch", fake_dispatch)
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = loop.run(None, dry_run=False)

            self.assertEqual(rc, 1)
            self.assertEqual(dispatched, [],
                             "no attempt may be paid for on a bad config")
            self.assertIn("environment_markers[0]", out.getvalue())
            self.assertIn("does not compile", out.getvalue())


if __name__ == "__main__":
    unittest.main()
