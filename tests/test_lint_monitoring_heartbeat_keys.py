# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`monitor-lint` on the heartbeat keys `ingestion_lag`, `success_within` and
`max_consecutive_failures` (FEAT-LOOP-2026-0258)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop.lint_monitoring import validate_monitoring

_CONFIG = """\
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
      - type: heartbeat
        targets:
          - name: first-job
          - name: second-job
            {line}
"""


class HeartbeatKeyLintTest(unittest.TestCase):
    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.path = Path(tmpdir.name) / "monitoring.yml"

    def _lint(self, line):
        self.path.write_text(_CONFIG.format(line=line))
        return validate_monitoring(self.path)

    def test_malformed_value_is_one_finding_naming_file_target_and_key(self):
        for key, value in (
            ("ingestion_lag", "soon"),
            ("success_within", "1 day"),
            ("max_consecutive_failures", "-1"),
            ("max_consecutive_failures", "1.5"),
            ("max_consecutive_failures", '"2"'),
            ("max_consecutive_failures", "true"),
        ):
            with self.subTest(key=key, value=value):
                findings = self._lint(f"{key}: {value}")
                self.assertEqual(len(findings), 1, findings)
                for expected in (str(self.path), "targets[1]", f"'{key}'"):
                    self.assertIn(expected, findings[0])

    def test_well_formed_values_are_clean(self):
        for line in (
            "ingestion_lag: 2m",
            "success_within: 6h",
            "max_consecutive_failures: 0",
        ):
            with self.subTest(line=line):
                self.assertEqual(self._lint(line), [])


if __name__ == "__main__":
    unittest.main()
