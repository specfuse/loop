#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A gate may declare its own `timeout_seconds` in verification.yml.

`GATE_TIMEOUT_SECONDS` (900) was the only ceiling, for every gate. A suite that
needs longer on a loaded machine failed the once-per-gate broad run with no
way to say so short of editing the driver. A gate without the key keeps the
default; a malformed value is a CONFIGURATION ERROR, never a silent default.
"""

from __future__ import annotations

import shlex
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import loop


def _sleep_gate(name: str, seconds: float, **extra) -> dict:
    command = (f"{shlex.quote(sys.executable)} -c "
               f"{shlex.quote(f'import time; time.sleep({seconds})')}")
    return {"name": name, "command": command, **extra}


class GateTimeoutSecondsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.feature_dir = Path(self._tmp.name)

    def test_a_gate_longer_than_the_default_passes_under_its_own_ceiling(self):
        gate = _sleep_gate("slow", 2, timeout_seconds=30)
        with mock.patch.object(loop, "GATE_TIMEOUT_SECONDS", 1):
            result = loop._run_gate(gate, self.feature_dir)
        self.assertTrue(result["ok"], result["report"])

    def test_a_gate_over_its_own_ceiling_is_killed_naming_it(self):
        gate = _sleep_gate("slow", 10, timeout_seconds=1)
        with mock.patch.object(loop, "GATE_TIMEOUT_SECONDS", 900):
            result = loop._run_gate(gate, self.feature_dir)
        self.assertFalse(result["ok"])
        self.assertIn("GATE TIMEOUT: exceeded 1s", result["report"])

    def test_a_gate_without_the_key_keeps_the_default(self):
        gate = _sleep_gate("slow", 10)
        with mock.patch.object(loop, "GATE_TIMEOUT_SECONDS", 1):
            result = loop._run_gate(gate, self.feature_dir)
        self.assertFalse(result["ok"])
        self.assertIn("GATE TIMEOUT: exceeded 1s", result["report"])

    def test_a_malformed_value_is_a_configuration_error(self):
        for bad in (0, -5, "1800", True, 1.5, None):
            with self.subTest(value=bad):
                gate = {"name": "tests", "command": "true", "timeout_seconds": bad}
                with self.assertRaisesRegex(ValueError, "timeout_seconds"):
                    loop.order_gate_set([gate])

    def test_a_valid_value_passes_validation(self):
        gate = {"name": "tests", "command": "true", "timeout_seconds": 1800}
        self.assertEqual(loop.order_gate_set([gate]), [gate])


class ThisRepositoryDeclaresItsTestsCeiling(unittest.TestCase):
    def test_tests_gate_sets_a_ceiling_above_the_default(self):
        import yaml
        root = Path(__file__).resolve().parent.parent
        cfg = yaml.safe_load((root / ".specfuse" / "verification.yml").read_text())
        tests = next(g for g in cfg["code"] if g["name"] == "tests")
        self.assertGreater(tests.get("timeout_seconds", 0), loop.GATE_TIMEOUT_SECONDS)


if __name__ == "__main__":
    unittest.main()
