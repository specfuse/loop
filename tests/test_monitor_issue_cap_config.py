# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0260 gate clause 6: `issue_cap` is linted, shown in a dry
run, and documented."""

from __future__ import annotations

import contextlib
import io
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import specfuse.monitor.cli as cli
from specfuse.loop import lint_monitoring
from specfuse.loop.lint_monitoring import _check_components

from tests.test_monitor_issue_cap import _NOW, _Transport, _component, _config, _rows

_ROOT = Path(__file__).resolve().parent.parent


class IssueCapLintTest(unittest.TestCase):
    def findings(self, value):
        return _check_components([_component("web", issue_cap=value)], "monitoring.yml")

    def test_valid_cap_has_no_finding(self):
        self.assertEqual(self.findings(5), [])

    def test_bad_values_each_give_one_error_naming_component_and_key(self):
        for bad in (0, -1, True, 2.5, "10"):
            with self.subTest(bad=bad):
                found = self.findings(bad)
                self.assertEqual(len(found), 1)
                self.assertIn("web", found[0])
                self.assertIn("issue_cap", found[0])


_LINT_YAML = """\
environments:
  production:
    telemetry:
      provider: azure_app_insights
      credentials:
        api_key: ACME_API_KEY
    broker:
      provider: acme-broker
      credentials:
        connection_string: ACME_BROKER_CONNECTION_STRING
components:
  - name: web
    type: api
    runner: local
    diagnose: manual
    autofix: "off"
    issue_cap: {cap}
    checks:
      - type: error-logs
"""


class IssueCapLintCliTest(unittest.TestCase):
    """The linter's own output: a bad cap fails the run under its `FAIL` header."""

    def lint(self, cap):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "monitoring.yml"
            path.write_text(_LINT_YAML.format(cap=cap))
            out = io.StringIO()
            with mock.patch.object(sys, "argv", ["lint_monitoring.py", str(path)]), \
                    contextlib.redirect_stdout(out):
                code = lint_monitoring.main()
        return code, out.getvalue()

    def test_valid_cap_passes(self):
        code, out = self.lint(5)
        self.assertEqual(code, 0, out)
        self.assertIn("OK", out)

    def test_zero_cap_fails_naming_component_and_key(self):
        code, out = self.lint(0)
        self.assertEqual(code, 1, out)
        self.assertIn("FAIL", out)
        lines = [line for line in out.splitlines() if line.startswith("  - ")]
        self.assertEqual(len(lines), 1, out)
        self.assertIn("web", lines[0])
        self.assertIn("issue_cap", lines[0])

class DryRunReportsCapTest(unittest.TestCase):
    def test_dry_run_reports_create_and_rollup_counts_without_gh(self):
        def no_gh(args, check=True):
            raise AssertionError(f"gh must not be invoked under --dry-run, got {args}")

        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            cli.run_cycle(
                _config(_component("web")), dry_run=True,
                transport_resolver=lambda m, c, b: _Transport(_rows(25)),
                gh_runner=no_gh, now=_NOW, watermark_dir=Path(tmp), out=out,
            )
        self.assertIn("would create 10, would roll up 15", out.getvalue())


class DocumentedTest(unittest.TestCase):
    def test_examples_carry_same_commented_line(self):
        canonical = (_ROOT / ".specfuse/monitoring.yml.example").read_text()
        packaged = (_ROOT / "specfuse/loop/data/monitoring.yml.example").read_text()
        self.assertIn("# issue_cap: 10", canonical)
        self.assertIn("# issue_cap: 10", packaged)
        self.assertEqual(canonical, packaged)

    def test_schema_doc_names_cap_default_label_and_release(self):
        doc = (_ROOT / "docs/concepts/monitoring-schema.md").read_text()
        for needle in ("issue_cap", "`10`", "monitoring-finding-rollup",
                       "closing the summary releases its fingerprints"):
            self.assertIn(needle, doc)
