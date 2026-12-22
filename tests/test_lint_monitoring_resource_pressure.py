# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`monitor-lint` on the `resource-pressure` check and its keys `window`,
`sustain`, `memory_ratio` and `max_restarts` (FEAT-LOOP-2026-0256)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop.lint_monitoring import validate_monitoring

_HEAD = """\
environments:
  staging:
    telemetry:
      provider: acme-telemetry
    broker:
      provider: acme-broker
components:
  - name: web
    type: service
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
"""


class ResourcePressureLintTest(unittest.TestCase):
    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.path = Path(tmpdir.name) / "monitoring.yml"

    def _lint(self, body):
        self.path.write_text(_HEAD + body)
        return validate_monitoring(self.path)

    def _check_level(self, line):
        return self._lint(
            "      - type: resource-pressure\n"
            f"        {line}\n"
            "        targets:\n"
            "          - namespace: acme-widget\n"
            "            name: api\n"
        )

    def _target_level(self, line):
        return self._lint(
            "      - type: resource-pressure\n"
            "        targets:\n"
            "          - namespace: acme-widget\n"
            "            name: api\n"
            f"            {line}\n"
        )

    def test_valid_check_yields_no_findings(self):
        for lint in (self._check_level, self._target_level):
            with self.subTest(lint=lint.__name__):
                self.assertEqual(
                    lint("window: 2h\n        sustain: 10m\n        "
                         "memory_ratio: 0.9\n        max_restarts: 5"
                         if lint is self._check_level else "memory_ratio: 1"),
                    [],
                )

    def test_missing_targets_is_a_finding(self):
        findings = self._lint("      - type: resource-pressure\n")
        self.assertEqual(len(findings), 1, findings)
        self.assertIn("targets", findings[0])

    def test_target_without_namespace_or_name(self):
        for missing, keep in (("namespace", "name: api"), ("name", "namespace: x")):
            with self.subTest(missing=missing):
                findings = self._lint(
                    "      - type: resource-pressure\n"
                    "        targets:\n"
                    f"          - {keep}\n"
                )
                self.assertEqual(len(findings), 1, findings)
                self.assertIn(f"'{missing}'", findings[0])

    def test_malformed_values_one_finding_naming_file_and_key(self):
        cases = (
            ("window", '"soon"'),
            ("sustain", '"x"'),
            ("memory_ratio", "0"),
            ("memory_ratio", "1.5"),
            ("memory_ratio", '"high"'),
            ("max_restarts", "0"),
            ("max_restarts", '"3"'),
        )
        for lint in (self._check_level, self._target_level):
            for key, value in cases:
                with self.subTest(level=lint.__name__, key=key, value=value):
                    findings = lint(f"{key}: {value}")
                    self.assertEqual(len(findings), 1, findings)
                    self.assertIn(str(self.path), findings[0])
                    self.assertIn(f"'{key}'", findings[0])


if __name__ == "__main__":
    unittest.main()
