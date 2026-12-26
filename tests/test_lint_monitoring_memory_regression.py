# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`monitor-lint` on the `memory-regression` check (FEAT-LOOP-2026-0257)."""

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

_BASE = (
    "      - type: memory-regression\n"
    "        deploy_signal:\n"
    "          kind: app-version\n"
    "        window_after_deploy: 4h\n"
)


class MemoryRegressionLintTest(unittest.TestCase):
    def setUp(self):
        tmpdir = tempfile.TemporaryDirectory()
        self.addCleanup(tmpdir.cleanup)
        self.path = Path(tmpdir.name) / "monitoring.yml"

    def _lint(self, body):
        self.path.write_text(_HEAD + body)
        return validate_monitoring(self.path)

    def _with(self, extra="", base=_BASE):
        return self._lint(base + "".join(f"        {line}\n" for line in extra.splitlines()))

    def _assert_names(self, findings, key):
        self.assertTrue(findings, f"expected a finding naming {key}")
        self.assertTrue(any(key in f for f in findings), findings)

    def test_minimal_valid(self):
        self.assertEqual(self._with(), [])

    def test_every_optional_key_valid(self):
        self.assertEqual(
            self._with("at_age: 2h\nratio: 1.5\nmin_delta: 64Mi\ncontainer: api"), []
        )

    def test_min_delta_integer_bytes_and_units_valid(self):
        for v in ("0", "1048576", "512Ki", "1Gi", "64Mi"):
            with self.subTest(v=v):
                self.assertEqual(self._with(f"min_delta: {v}"), [])

    def test_ratio_integer_above_one_valid(self):
        self.assertEqual(self._with("ratio: 2"), [])

    def test_missing_deploy_signal(self):
        base = "      - type: memory-regression\n        window_after_deploy: 4h\n"
        self._assert_names(self._with(base=base), "deploy_signal")

    def test_unknown_deploy_signal_kind(self):
        base = _BASE.replace("app-version", "git-tag")
        self._assert_names(self._with(base=base), "deploy_signal")

    def test_missing_window_after_deploy(self):
        base = (
            "      - type: memory-regression\n"
            "        deploy_signal:\n          kind: app-version\n"
        )
        self._assert_names(self._with(base=base), "window_after_deploy")

    def test_invalid_window_after_deploy(self):
        self._assert_names(
            self._with(base=_BASE.replace("4h", "soon")), "window_after_deploy"
        )

    def test_invalid_at_age(self):
        for v in ("soon", "2", "-1h"):
            with self.subTest(v=v):
                self._assert_names(self._with(f"at_age: {v}"), "at_age")

    def test_at_age_longer_than_window(self):
        self._assert_names(self._with("at_age: 5h"), "at_age")

    def test_at_age_equal_to_window_valid(self):
        self.assertEqual(self._with("at_age: 4h"), [])

    def test_bad_ratio(self):
        for v in ("1", "0.9", "-2", "big", "true", "[1.5]"):
            with self.subTest(v=v):
                self._assert_names(self._with(f"ratio: {v}"), "ratio")

    def test_bad_min_delta(self):
        for v in ("-1", "1.5", "64MB", "Mi", "64 Mi", "true", "[1]", "64mi"):
            with self.subTest(v=v):
                self._assert_names(self._with(f"min_delta: {v}"), "min_delta")

    def test_bad_container(self):
        for v in ('""', "7", "[api]", "true"):
            with self.subTest(v=v):
                self._assert_names(self._with(f"container: {v}"), "container")

    def test_targets_rejected(self):
        self._assert_names(
            self._with("targets:\n  - name: x"), "targets"
        )

    def test_existing_checks_still_lint_clean(self):
        body = (
            "      - type: http-status-regression\n"
            "        deploy_signal:\n          kind: app-version\n"
            "        window_after_deploy: 1h\n"
            "      - type: dependency-regression\n"
            "        deploy_signal:\n          kind: app-version\n"
            "        window_after_deploy: 1h\n"
        )
        self.assertEqual(self._lint(body), [])

    def test_repo_example_lints_clean(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual(
            validate_monitoring(root / ".specfuse" / "monitoring.yml.example"), []
        )


if __name__ == "__main__":
    unittest.main()
