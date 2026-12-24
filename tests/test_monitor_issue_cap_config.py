# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0260 gate clause 6: `issue_cap` is linted, shown in a dry
run, and documented."""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

import specfuse.monitor.cli as cli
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
