#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A judge that times out leaves nothing running behind it (#3851).

A terminal judge reproduced a consumer's 56-80 minute functional suite and
hit its 1800 s budget. `subprocess.run(timeout=...)` killed the `claude`
process only, so the suite it had started kept the consumer's test pool and
CPU busy after the session was gone. The judge now runs in its own process
group, and a timeout kills the whole group before `TimeoutExpired` reaches
`judge_close`.
"""

from __future__ import annotations

import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import load_loop

loop = load_loop()

SESSION = """\
import subprocess, sys, time
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
open(sys.argv[1], "w").write(str(child.pid))
sys.stdin.read()
time.sleep(60)
"""


def _alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except (ProcessLookupError, PermissionError):
        return False
    return True


@unittest.skipIf(sys.platform == "win32", "POSIX process groups")
class JudgeTimeoutKillsItsTree(unittest.TestCase):
    def test_the_suite_a_timed_out_judge_started_is_killed(self):
        with tempfile.TemporaryDirectory() as tmp:
            script = Path(tmp) / "session.py"
            script.write_text(SESSION)
            pid_file = Path(tmp) / "child.pid"
            cmd = [sys.executable, str(script), str(pid_file)]
            with mock.patch.object(loop, "build_judge_cmd", return_value=cmd):
                with self.assertRaises(subprocess.TimeoutExpired):
                    loop.run_judge_session("judge this", timeout=2)
            child = int(pid_file.read_text())
            deadline = time.monotonic() + 5
            while _alive(child) and time.monotonic() < deadline:
                time.sleep(0.05)
            alive = _alive(child)
            if alive:
                os.kill(child, 9)
            self.assertFalse(alive, "the judge's child outlived the timeout")

    def test_a_session_that_finishes_returns_its_output(self):
        cmd = [sys.executable, "-c",
               "import sys, json; sys.stdin.read(); "
               "print(json.dumps({'result': 'verdict: met'}))"]
        with mock.patch.object(loop, "build_judge_cmd", return_value=cmd):
            text, _usage = loop.run_judge_session("judge this", timeout=30)
        self.assertIn("verdict: met", text)


if __name__ == "__main__":
    unittest.main()
