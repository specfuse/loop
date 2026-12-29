#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The failure signature names the first load failure, not teardown fallout (#3866).

A Flutter unit was handed a PNG as a test file (#3855). The runner crashed
loading it (`Failed to load …: FileSystemException: Failed to decode data`),
and afterwards `flutter_test`'s listener failed to delete its temp folder
(`PathNotFoundException: Deletion failed …`). The report's tail held only the
fallout, so the signature, the spinning escalation and the operator brief all
quoted it, and the diagnosis started from the wrong lead. A load or compile
failure, in the report or in the full log it names, now wins over a later
exception.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()

FALLOUT = ("PathNotFoundException: Deletion failed, path = "
           "'/var/folders/x/T/flutter_test_listener.abc' (OS Error: No such "
           "file or directory, errno = 2)")
LOAD = ('Failed to load "test/goldens/ci/attention_en.png": FileSystemException: '
        "Failed to decode data using encoding 'utf-8'")


def _report(tail: list[str], log: "Path | None" = None) -> str:
    lines = ["### tests: FAIL", "```", "$ flutter test test/goldens", *tail]
    if log is not None:
        lines.append(f"full output: {log}")
    return "\n".join([*lines, "```"])


class FirstLoadFailureWins(unittest.TestCase):
    def test_prose_opening_with_failed_is_not_a_dotnet_test(self):
        self.assertEqual(loop.extract_failing_tests([LOAD]), [])
        self.assertEqual(
            loop.extract_failing_tests(["  Failed Ns.Tests.Adds [10 ms]"]),
            ["Ns.Tests.Adds"])

    def test_load_failure_in_the_full_log_beats_tail_fallout(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "tests.log"
            log.write_text("\n".join([
                "00:01 +0: loading test/goldens/ci/attention_en.png",
                "  " + LOAD,
                "00:02 +0 -1: Some tests failed.",
                FALLOUT,
            ]) + "\n")
            cls, sig = loop.parse_gate_failure_signature(
                _report(["00:02 +0 -1: Some tests failed.", FALLOUT], log))
        self.assertEqual(cls, "tests")
        self.assertIn("Failed to load", sig)
        self.assertNotIn("PathNotFoundException", sig)

    def test_load_failure_in_the_report_beats_a_later_exception(self):
        cls, sig = loop.parse_gate_failure_signature(_report([LOAD, FALLOUT]))
        self.assertIn("Failed to load", sig)

    def test_a_dart_compile_error_is_a_load_failure(self):
        compile_error = ("test/a_test.dart:12:5: Error: The method 'foo' isn't "
                         "defined for the class 'Bar'.")
        _, sig = loop.parse_gate_failure_signature(
            _report(["Some tests failed.", compile_error, FALLOUT]))
        self.assertIn("Error: The method 'foo'", sig)

    def test_without_a_load_failure_the_old_heuristic_holds(self):
        _, sig = loop.parse_gate_failure_signature(
            _report(["00:02 +0 -1: Some tests failed.", FALLOUT]))
        self.assertIn("Some tests failed", sig)


if __name__ == "__main__":
    unittest.main()
