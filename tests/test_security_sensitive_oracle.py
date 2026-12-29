# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Gate-1 oracle for FEAT-LOOP-2026-0269: a `sensitivity: security` check files
a minimal, labelled issue, is never fixed automatically, and is refused a
public repository. Every `gh` call goes to a fake; nothing reaches GitHub."""

from __future__ import annotations

import io
import json
import sys
import tempfile
import types
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import specfuse.monitor.cli as cli
from specfuse.loop.lint_monitoring import validate_monitoring
from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.autofix import DECLINE
from specfuse.monitor.autofix_run import run_autofix
from specfuse.monitor.fingerprint import fingerprint_artifact
from specfuse.monitor.sensitivity import SENSITIVITY_MARKER
from tests.test_autofix_run import _diagnosis_comment, _make_invoker

_NOW = datetime(2026, 12, 28, 10, 0, 0, tzinfo=timezone.utc)
_REPO = "acme-widget/repo"
_PROVIDER = "fixture_sensitive"

_ROW_TEXT = "bucket=prod-vault-leak owner=svc-payroll"
_SIGNATURE = "svc-payroll-7"
_CONTEXT_VALUE = "ctx-detail-value-31"
_FAILURE_CLASS = "InvariantViolation-vault-leak"

_CONFIG = """\
environments:
  production:
    telemetry:
      provider: fixture_sensitive
    broker:
      provider: fixture_sensitive
components:
  - name: order-worker
    type: service
    runner: local
    diagnose: manual
    autofix: "on"
    checks:
      - type: invariant
        query: "select * from vault"
        fingerprint_by: owner
        sensitivity: security
"""


class _InvariantAdapter:
    def __init__(self, *, component, query, fingerprint_by):
        self._component = component

    def fetch_failures(self):
        return [FailureArtifact(
            component=self._component,
            check_type="invariant",
            failure_class=_FAILURE_CLASS,
            failure_signature=_SIGNATURE,
            observed_text=_ROW_TEXT,
            context={"Detail": _CONTEXT_VALUE, "Where": "Acme.Vault.Leak (acme)"},
        )]


def _resolver(module, check_type, binding):
    return object()


class _FakeGh:
    def __init__(self, visibility="PRIVATE", *, repo_view_rc=0):
        self.visibility = visibility
        self.repo_view_rc = repo_view_rc
        self.calls: list = []

    def __call__(self, args, check=True):
        args = list(args)
        self.calls.append(args)
        if args[:3] == ["gh", "repo", "view"]:
            return SimpleNamespace(
                returncode=self.repo_view_rc,
                stdout=json.dumps({"visibility": self.visibility}), stderr="",
            )
        if args[:3] == ["gh", "issue", "create"]:
            return SimpleNamespace(
                returncode=0, stdout=f"https://github.com/{_REPO}/issues/7\n", stderr="")
        if args[:3] == ["gh", "issue", "list"]:
            return SimpleNamespace(returncode=0, stdout="[]", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def created(self) -> list:
        return [c for c in self.calls if c[:3] == ["gh", "issue", "create"]]


def _flag(args: list, name: str) -> list:
    return [args[i + 1] for i, a in enumerate(args) if a == name]


class _OracleCase(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        self.config_path = self.tmp / "monitoring.yml"
        self.config_path.write_text(_CONFIG, encoding="utf-8")
        module = types.ModuleType(f"specfuse.monitor.providers.{_PROVIDER}")
        module.InvariantAdapter = _InvariantAdapter
        sys.modules[module.__name__] = module
        self.addCleanup(sys.modules.pop, module.__name__, None)

    def run_cycle(self, gh, **kwargs):
        out = io.StringIO()
        code = cli.run_cycle(
            cli.load_monitoring_config(self.config_path),
            repo=_REPO, transport_resolver=_resolver, gh_runner=gh, now=_NOW,
            watermark_dir=self.tmp / "wm", out=out, **kwargs,
        )
        return code, out.getvalue()


class SensitiveFindingEndToEndTest(_OracleCase):
    def test_filed_issue_is_minimal_labelled_and_not_fixed(self):
        self.assertEqual(validate_monitoring(self.config_path), [])
        gh = _FakeGh("PRIVATE")

        code, _ = self.run_cycle(gh)

        self.assertEqual(code, 0)
        created = gh.created()
        self.assertEqual(len(created), 1)
        args = created[0]
        title, body = _flag(args, "--title")[0], _flag(args, "--body")[0]
        for leaked in (_ROW_TEXT, _SIGNATURE, _CONTEXT_VALUE, _FAILURE_CLASS, "prod-vault-leak"):
            self.assertNotIn(leaked, title)
            self.assertNotIn(leaked, body)
        fingerprint = fingerprint_artifact(_InvariantAdapter(
            component="order-worker", query=None, fingerprint_by=None).fetch_failures()[0])
        self.assertIn("order-worker", title)
        self.assertIn(fingerprint[:12], title)
        for expected in ("order-worker", "invariant", "checks[0]", fingerprint, SENSITIVITY_MARKER):
            self.assertIn(expected, body)
        self.assertIn("security", _flag(args, "--label"))
        self.assertIn(["gh", "label", "create", "security", "--repo", _REPO, "--force"], gh.calls)

        # The autofix wiring reads the filed body back and declines.
        issue_body = body

        def runner(argv, check=False):
            if list(argv[:3]) == ["gh", "issue", "view"]:
                return SimpleNamespace(returncode=0, stdout=json.dumps({
                    "body": issue_body, "comments": [_diagnosis_comment()]}))
            return SimpleNamespace(returncode=0, stdout="")

        invoker = _make_invoker()
        result = run_autofix(
            runner=runner, invoker=invoker, repo=_REPO, finding_issue_number=7,
            monitoring_config=cli.load_monitoring_config(self.config_path),
            component="order-worker",
        )
        self.assertEqual(result.decision, DECLINE)
        self.assertEqual(result.reason, "security_sensitive")
        self.assertIsNone(result.outcome)
        invoker.build_invocation.assert_not_called()
        invoker.classify_outcome.assert_not_called()

    def test_public_repository_is_refused(self):
        gh = _FakeGh("PUBLIC")

        code, out = self.run_cycle(gh)

        self.assertEqual(gh.created(), [])
        self.assertNotEqual(code, 0)
        self.assertIn("order-worker", out)
        self.assertIn("checks[0]", out)
        self.assertIn("public", out)
        self.assertNotIn(_ROW_TEXT, out)

    def test_dry_run_listing_prints_no_row_contents(self):
        gh = _FakeGh("PRIVATE")

        _, out = self.run_cycle(gh, dry_run=True)

        for leaked in (_ROW_TEXT, _SIGNATURE, _CONTEXT_VALUE, _FAILURE_CLASS):
            self.assertNotIn(leaked, out)
        self.assertIn("checks[0]", out)
        self.assertEqual([c for c in gh.calls if c[:3] == ["gh", "repo", "view"]], [])


if __name__ == "__main__":
    unittest.main()
