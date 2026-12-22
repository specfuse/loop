"""`specfuse run --dry-run` makes no external writes through the backend (#3794).

`GhBackend.on_feature_start` relabels the feature issue (`state:ready` to
`state:in-progress`) and `on_feature_complete` relabels it again. A dry run
only inspects, so neither hook may fire: a drafting agent checking a freshly
armed gate used to flip the issue to in-progress with no driver running.
"""

from __future__ import annotations

import os
import unittest

from tests._workspace import integration_workspace
from tests.test_backend import StubBackend, loop, write_minimal_feature


class TestDryRunFiresNoBackendHook(unittest.TestCase):

    def setUp(self):
        self._cwd = os.getcwd()
        self._original = loop.make_backend

    def tearDown(self):
        os.chdir(self._cwd)
        loop.make_backend = self._original

    def _run_dry(self, gate_status: str, wu_status: str) -> list:
        events: list = []
        loop.make_backend = lambda feat_fm: StubBackend(events)
        with integration_workspace() as root:
            os.chdir(root)
            write_minimal_feature(root, "FEAT-2026-8101", "dry-run-hooks",
                                  "feat/dry-run-hooks", [
                                      ("FEAT-2026-8101/T01", "implementation", wu_status),
                                  ], gate_status=gate_status)
            rc = loop.run(None, dry_run=True)
        self.assertEqual(rc, 0)
        return [e[0] for e in events]

    def test_dry_run_on_an_open_gate_does_not_start_the_feature(self):
        self.assertEqual(self._run_dry("open", "pending"), [])

    def test_dry_run_on_a_finished_feature_does_not_complete_it(self):
        self.assertEqual(self._run_dry("passed", "done"), [])


if __name__ == "__main__":
    unittest.main()
