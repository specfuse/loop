# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The stop record points at the folder the run started in, whatever the cwd later is (#3784).

`progress.remember_run` stored `feature_dir` as given. `loop.run()` passes a
relative `.specfuse/features/<slug>`, so a stop record left behind by a run
that `main()` did not wrap (a test calling `run()` directly) was resolved
against whatever folder was current when `notify_stop` later ran. Every full
test run wrote `FEAT-2026-9601-guard-repair/work/STATUS.json` into the loop
checkout's own `.specfuse/` that way.
"""

from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import herdr, progress


class TestTheStopRecordIsAbsolute(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)
        self.addCleanup(progress.forget_run)
        started = tempfile.TemporaryDirectory()
        later = tempfile.TemporaryDirectory()
        self.addCleanup(started.cleanup)
        self.addCleanup(later.cleanup)
        self.started = Path(started.name).resolve()
        self.later = Path(later.name).resolve()

    def _remember_relative(self):
        os.chdir(self.started)
        rel = Path(".specfuse/features/FEAT-2026-9601-guard-repair")
        rel.mkdir(parents=True)
        progress.remember_run(
            "FEAT-2026-9601", rel, rel / "events.jsonl", load_graph=lambda *a: None
        )

    def test_the_remembered_paths_are_absolute(self):
        self._remember_relative()

        self.assertTrue(progress._stop.feature_dir.is_absolute())
        self.assertTrue(progress._stop.events_path.is_absolute())

    def test_a_late_stop_writes_where_the_run_started_not_into_the_new_cwd(self):
        self._remember_relative()
        os.chdir(self.later)

        with mock.patch.object(herdr, "report_stop"), \
                mock.patch.object(progress.notify, "post_notification"), \
                mock.patch.object(progress, "_run_notify_command"):
            progress.notify_stop(raised=False)

        rel_status = Path(".specfuse/features/FEAT-2026-9601-guard-repair/work/STATUS.json")
        self.assertFalse((self.later / rel_status).exists(),
                         "the stop wrote into the folder that was current later")
        self.assertTrue((self.started / rel_status).exists())


if __name__ == "__main__":
    unittest.main()
