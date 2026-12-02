# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3668: a `component:` / `check:` label left off a finding issue is said so.

#3663 made the monitor file a finding without a label it cannot create. That
fallback was silent: nothing in the cycle's output named the missing label.
"""

from __future__ import annotations

import contextlib
import io
import subprocess
import unittest

from tests.test_monitor_component_label import _file


class TestLabelDropLine(unittest.TestCase):
    def test_a_dropped_label_is_named_on_stderr(self):
        def failing_ensure(name):
            if name.startswith("component:"):
                raise subprocess.CalledProcessError(
                    1, ["gh", "label", "create", name],
                    stderr="HTTP 422: Validation Failed\nmore detail\n")

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            number, runner, _ensured = _file(
                "orders-worker", ensure_label=failing_ensure)

        self.assertEqual(number, "7")
        self.assertNotIn("component:orders-worker", runner.created_labels())
        lines = [line for line in err.getvalue().splitlines() if line]
        self.assertEqual(len(lines), 1, err.getvalue())
        self.assertIn("component:orders-worker", lines[0])
        self.assertIn("f" * 12, lines[0])
        self.assertIn("HTTP 422: Validation Failed", lines[0])
        self.assertNotIn("more detail", lines[0])

    def test_an_exception_without_stderr_is_named_by_its_message(self):
        def failing_ensure(name):
            if name.startswith("check:"):
                raise RuntimeError("label service down")

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            _file("orders-worker", ensure_label=failing_ensure)

        self.assertIn("check:error-logs", err.getvalue())
        self.assertIn("label service down", err.getvalue())

    def test_every_label_created_prints_nothing(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            _file("orders-worker")

        self.assertEqual(err.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
