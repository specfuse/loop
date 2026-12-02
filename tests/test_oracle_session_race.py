# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3674: the parallel-dispatch oracle's stub sessions must see a batch's
sessions together however slowly the batch launches them.

The batch starts its members one after another, each after some git work. With
0.05 s stub sessions a slow runner let the first finish before the third began,
and `TestDiffApply` read `peak == 2` (CI on #3669). These tests launch the
stub's sessions further apart than a session lasts.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import threading
import time
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests.test_parallel_dispatch_oracle import _Sessions

_LAUNCH_GAP_SECONDS = 0.2
_SESSION_SECONDS = 0.05


def _unit(n: int) -> SimpleNamespace:
    return SimpleNamespace(wu_id=f"FEAT-2026-9916/T0{n}", produces=[])


class TestStubSessionGather(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self.addCleanup(self._tmp.cleanup)
        # A serial stub session writes under the working directory.
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(self.root)

    def test_batched_sessions_launched_slowly_still_overlap(self):
        sessions = _Sessions(self.root, _SESSION_SECONDS)
        sessions.gather = 3
        threads = []
        for n in (1, 2, 3):
            cwd = self.root / f"wt{n}"
            cwd.mkdir()
            thread = threading.Thread(
                target=sessions.dispatch, args=(_unit(n), None),
                kwargs={"cwd": cwd})
            thread.start()
            threads.append(thread)
            time.sleep(_LAUNCH_GAP_SECONDS)
        for thread in threads:
            thread.join(timeout=30)

        self.assertEqual(sessions.peak, 3)
        self.assertEqual(sessions.running, 0)

    def test_serial_sessions_never_wait_for_the_gather(self):
        sessions = _Sessions(self.root, _SESSION_SECONDS)
        sessions.gather = 3
        started = time.monotonic()
        for n in (1, 2, 3):
            sessions.dispatch(_unit(n), None)

        self.assertEqual(sessions.peak, 1)
        self.assertLess(time.monotonic() - started, 2.0)

    def test_a_gather_that_never_fills_gives_up(self):
        sessions = _Sessions(self.root, _SESSION_SECONDS)
        sessions.gather = 3
        sessions.gather_timeout = 0.3
        cwd = self.root / "wt"
        cwd.mkdir()
        started = time.monotonic()
        sessions.dispatch(_unit(1), None, cwd=cwd)

        self.assertEqual(sessions.peak, 1)
        self.assertLess(time.monotonic() - started, 2.0)


if __name__ == "__main__":
    unittest.main()
