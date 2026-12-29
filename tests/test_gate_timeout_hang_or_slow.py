#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A gate timeout says whether the output had stopped or was still coming (#3815).

The broad run's `tests` gate crossed its limit once. The timeout message
called every timeout "a hang", although the log read like a slow suite: the
last test it named passes alone in 10 s, and a re-run on the same tree passed.
Nothing in the report told a hang from a run slower than its limit. The
report now says how long the gate had been silent before the kill, and
reads that as a likely hang or a likely slow run.
"""

from __future__ import annotations

import shlex
import sys
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import loop


def _gate(source: str, timeout: int) -> dict:
    command = f"{shlex.quote(sys.executable)} -u -c {shlex.quote(source)}"
    return {"name": "tests", "command": command, "timeout_seconds": timeout}


class TimeoutReportsSilence(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(tmp.cleanup)
        self.feature_dir = Path(tmp.name)

    def test_silent_output_reads_as_a_hang(self):
        gate = _gate("import time; print('test_a ... ok'); "
                     "print('test_b ...'); time.sleep(30)", timeout=2)
        report = loop._run_gate(gate, self.feature_dir)["report"]
        self.assertIn("GATE TIMEOUT: exceeded 2s and was killed", report)
        self.assertIn("no output for the last", report)
        self.assertIn("likely a hang", report)
        self.assertIn("test_b ...", report)

    def test_steady_output_reads_as_a_slow_run(self):
        gate = _gate("import time\nfor i in range(1000):\n"
                     "    print(f'test_{i} ... ok'); time.sleep(0.1)", timeout=2)
        report = loop._run_gate(gate, self.feature_dir)["report"]
        self.assertIn("GATE TIMEOUT: exceeded 2s and was killed", report)
        self.assertIn("still producing output", report)
        self.assertIn("likely slower than its limit", report)
        self.assertNotIn("likely a hang", report)

    def test_a_passing_gate_is_unchanged(self):
        result = loop._run_gate(_gate("print('ok')", timeout=30),
                                self.feature_dir)
        self.assertTrue(result["ok"], result["report"])
        self.assertIn("ok", result["report"])


if __name__ == "__main__":
    unittest.main()
