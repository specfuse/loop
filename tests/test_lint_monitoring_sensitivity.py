# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`sensitivity:` key lint (FEAT-LOOP-2026-0269, gate-1 clause 1)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop.lint_monitoring import validate_monitoring

_EXAMPLE = Path(__file__).resolve().parent.parent / ".specfuse" / "monitoring.yml.example"

_TEMPLATE = """\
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
      - type: invariant
        query: "select 1"
        fingerprint_by: order_id
        {sensitivity}
      - type: dlq
        harvest_mode: peek
        targets:
          - subscription: orders-sub
            function: ProcessOrder
        {sensitivity}
"""


class SensitivityKeyTest(unittest.TestCase):
    def _lint(self, sensitivity_line: str) -> list:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "monitoring.yml"
            path.write_text(_TEMPLATE.format(sensitivity=sensitivity_line), encoding="utf-8")
            return validate_monitoring(path)

    def test_security_lints_clean_on_invariant_and_dlq(self):
        self.assertEqual(self._lint("sensitivity: security"), [])

    def test_absent_key_lints_clean(self):
        self.assertEqual(self._lint("# no sensitivity"), [])

    def test_unknown_value_names_allowed_set(self):
        findings = self._lint("sensitivity: secret")
        self.assertEqual(len(findings), 2)  # one per check
        for finding in findings:
            self.assertIn("['security']", finding)
            self.assertIn("sensitivity", finding)

    def test_non_string_names_allowed_set(self):
        findings = self._lint("sensitivity: 1")
        self.assertEqual(len(findings), 2)
        for finding in findings:
            self.assertIn("['security']", finding)

    def test_example_still_lints_clean(self):
        self.assertEqual(validate_monitoring(_EXAMPLE), [])


if __name__ == "__main__":
    unittest.main()
