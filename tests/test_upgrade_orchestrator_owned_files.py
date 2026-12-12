# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`specfuse upgrade` leaves orchestrator-installed rules alone, silently (#3728).

In a component repository that also carries the orchestrator's substrate,
`specfuse-orchestrator init --target component` writes files such as
`.specfuse/rules/verify-before-report.md` and records them in
`.specfuse/orchestrator-install.json` (target-relative path -> sha256). The
loop's manifest-scoped prune never read that record, so every upgrade warned
"keeping rules/<file>: not in the shipped scaffold" for files that are owned
and current. A file the record lists is the orchestrator's: the loop neither
prunes it nor warns about it. Files nobody claims still warn.
"""

import contextlib
import io
import json
import pathlib
import tempfile
import unittest

from specfuse.loop.scaffold import init_specfuse, upgrade_specfuse

ORCH_FILE = "rules/verify-before-report.md"
STRAY_FILE = "rules/project-stray.md"


class OrchestratorOwnedRulesAreLeftAlone(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.target = pathlib.Path(self._tmp.name)
        init_specfuse(self.target)
        self.specfuse = self.target / ".specfuse"
        (self.specfuse / ORCH_FILE).write_text("orchestrator rule\n")
        (self.specfuse / STRAY_FILE).write_text("nobody's\n")

    def _record(self, payload) -> None:
        path = self.specfuse / "orchestrator-install.json"
        path.write_text(payload if isinstance(payload, str) else json.dumps(payload))

    def _upgrade(self) -> str:
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            upgrade_specfuse(self.target, no_labels=True)
        return err.getvalue()

    def test_a_recorded_file_is_kept_without_a_warning(self):
        self._record({f".specfuse/{ORCH_FILE}": "0" * 64})

        stderr = self._upgrade()

        self.assertTrue((self.specfuse / ORCH_FILE).is_file())
        self.assertNotIn(ORCH_FILE, stderr)

    def test_an_unclaimed_file_still_warns(self):
        self._record({f".specfuse/{ORCH_FILE}": "0" * 64})

        stderr = self._upgrade()

        self.assertIn(f"keeping {STRAY_FILE}", stderr)
        self.assertTrue((self.specfuse / STRAY_FILE).is_file())

    def test_without_a_record_both_warn(self):
        stderr = self._upgrade()

        self.assertIn(f"keeping {ORCH_FILE}", stderr)
        self.assertIn(f"keeping {STRAY_FILE}", stderr)

    def test_an_unreadable_record_claims_nothing(self):
        self._record("{not json")

        stderr = self._upgrade()

        self.assertIn(f"keeping {ORCH_FILE}", stderr)
        self.assertTrue((self.specfuse / ORCH_FILE).is_file())


if __name__ == "__main__":
    unittest.main()
