# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Filing side of ``sensitivity: security`` (FEAT-LOOP-2026-0269 T04).

The required ``security`` label, ``report_fields``, and the public-repository
refusal with its ``allow_public_repo`` override. Every ``gh`` call goes to a
fake; nothing reaches GitHub.
"""

from __future__ import annotations

import io
import json
import subprocess
import sys
import tempfile
import types
import unittest
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import specfuse.monitor.cli as cli
from specfuse.loop.labels import LABEL_REGISTRY
from specfuse.monitor import issues
from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.fingerprint import fingerprint_artifact

_NOW = datetime(2026, 12, 28, 10, 0, 0, tzinfo=timezone.utc)
_REPO = "acme-widget/repo"
_PROVIDER = "fixture_filing"
_ROW_TEXT = "bucket=prod-vault-leak"
_SECRET = "AKIAIOSFODNN7EXAMPLE"

_CONFIG = """\
environments:
  production:
    telemetry:
      provider: fixture_filing
    broker:
      provider: fixture_filing
components:
  - name: order-worker
    type: service
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
      - type: invariant
        query: "select 1"
        fingerprint_by: owner
        sensitivity: security
        {extra}
"""

_PLAIN_CONFIG = """\
environments:
  production:
    telemetry:
      provider: fixture_filing
    broker:
      provider: fixture_filing
components:
  - name: order-worker
    type: service
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
      - type: invariant
        query: "select 1"
        fingerprint_by: owner
"""


class _InvariantAdapter:
    def __init__(self, *, component, query, fingerprint_by):
        self._component = component

    def fetch_failures(self):
        return [_artifact(self._component)]


def _artifact(component="order-worker", **overrides):
    base = FailureArtifact(
        component=component, check_type="invariant", failure_class="InvariantViolation",
        failure_signature="svc-7", observed_text=_ROW_TEXT,
        context={"Operation": f"copy key={_SECRET}", "Detail": "ctx-detail-value-31"},
    )
    return replace(base, **overrides) if overrides else base


def _resolver(module, check_type, binding):
    return object()


class _FakeGh:
    def __init__(self, visibility="PRIVATE", *, repo_view_rc=0, repo_view_out=None,
                 fail_labels=()):
        self.visibility = visibility
        self.repo_view_rc = repo_view_rc
        self.repo_view_out = repo_view_out
        self.fail_labels = tuple(fail_labels)
        self.calls: list = []

    def __call__(self, args, check=True):
        args = list(args)
        self.calls.append(args)
        if args[:3] == ["gh", "repo", "view"]:
            out = (self.repo_view_out if self.repo_view_out is not None
                   else json.dumps({"visibility": self.visibility}))
            return SimpleNamespace(returncode=self.repo_view_rc, stdout=out, stderr="boom")
        if args[:3] == ["gh", "label", "create"]:
            name = args[3]
            if any(name.startswith(prefix) for prefix in self.fail_labels):
                raise subprocess.CalledProcessError(1, args, stderr="HTTP 422: label refused\n")
            return SimpleNamespace(returncode=0, stdout="", stderr="")
        if args[:3] == ["gh", "issue", "create"]:
            return SimpleNamespace(
                returncode=0, stdout=f"https://github.com/{_REPO}/issues/7\n", stderr="")
        if args[:3] == ["gh", "issue", "list"]:
            return SimpleNamespace(returncode=0, stdout="[]", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def created(self) -> list:
        return [c for c in self.calls if c[:3] == ["gh", "issue", "create"]]

    def views(self) -> list:
        return [c for c in self.calls if c[:3] == ["gh", "repo", "view"]]


def _flag(args: list, name: str) -> list:
    return [args[i + 1] for i, a in enumerate(args) if a == name]


class _CycleCase(unittest.TestCase):
    config = _CONFIG.format(extra="# none")

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)
        module = types.ModuleType(f"specfuse.monitor.providers.{_PROVIDER}")
        module.InvariantAdapter = _InvariantAdapter
        sys.modules[module.__name__] = module
        self.addCleanup(sys.modules.pop, module.__name__, None)

    def run_cycle(self, gh, config=None):
        path = self.tmp / "monitoring.yml"
        path.write_text(config if config is not None else self.config, encoding="utf-8")
        out = io.StringIO()
        code = cli.run_cycle(
            cli.load_monitoring_config(path), repo=_REPO, transport_resolver=_resolver,
            gh_runner=gh, now=_NOW, watermark_dir=self.tmp / "wm", out=out,
        )
        return code, out.getvalue()

    def watermark_written(self) -> bool:
        return (self.tmp / "wm" / "production.json").exists()


class PublicRepoRefusedTest(_CycleCase):
    def assert_refused(self, gh):
        code, out = self.run_cycle(gh)
        self.assertEqual(gh.created(), [])
        self.assertEqual(code, 1)
        lines = [line for line in out.splitlines() if "not filed" in line]
        self.assertEqual(len(lines), 1, out)
        for expected in ("order-worker", "checks[0]", "could not be read"):
            self.assertIn(expected, lines[0])
        self.assertNotIn(_ROW_TEXT, out)
        self.assertTrue(self.watermark_written(), "a refusal must not hold the watermark")

    def test_unreadable_visibility_refuses(self):
        self.assert_refused(_FakeGh(repo_view_rc=1))

    def test_unparseable_visibility_refuses(self):
        self.assert_refused(_FakeGh(repo_view_out="not json"))

    def test_missing_visibility_field_refuses(self):
        self.assert_refused(_FakeGh(repo_view_out=json.dumps({"name": "repo"})))

    def test_public_names_the_cause(self):
        gh = _FakeGh("PUBLIC")
        code, out = self.run_cycle(gh)
        self.assertEqual(code, 1)
        self.assertEqual(gh.created(), [])
        self.assertIn("is public", out)

    def test_allow_public_repo_files_in_a_public_repository(self):
        gh = _FakeGh("PUBLIC")
        code, _ = self.run_cycle(gh, _CONFIG.format(extra="allow_public_repo: true"))
        self.assertEqual(code, 0)
        self.assertEqual(len(gh.created()), 1)
        self.assertEqual(gh.views(), [], "the override skips the visibility read")

    def test_allow_public_repo_files_when_visibility_is_unreadable(self):
        gh = _FakeGh(repo_view_rc=1)
        code, _ = self.run_cycle(gh, _CONFIG.format(extra="allow_public_repo: true"))
        self.assertEqual(code, 0)
        self.assertEqual(len(gh.created()), 1)

    def test_non_sensitive_findings_make_no_visibility_read(self):
        gh = _FakeGh("PUBLIC")
        code, _ = self.run_cycle(gh, _PLAIN_CONFIG)
        self.assertEqual(code, 0)
        self.assertEqual(len(gh.created()), 1)
        self.assertEqual(gh.views(), [])


class SecurityLabelTest(_CycleCase):
    def test_security_label_is_in_the_registry(self):
        self.assertIn("security", {spec.name for spec in LABEL_REGISTRY})

    def test_label_failure_files_nothing_and_is_a_filing_error(self):
        gh = _FakeGh("PRIVATE", fail_labels=("security",))
        code, out = self.run_cycle(gh)
        self.assertEqual(gh.created(), [])
        self.assertEqual(code, 1)
        self.assertIn("filing errored", out)
        self.assertFalse(self.watermark_written())

    def test_component_label_failure_still_files(self):
        gh = _FakeGh("PRIVATE", fail_labels=("component:",))
        err = io.StringIO()
        from contextlib import redirect_stderr
        with redirect_stderr(err):
            code, _ = self.run_cycle(gh)
        self.assertEqual(code, 0)
        self.assertEqual(len(gh.created()), 1)
        labels = _flag(gh.created()[0], "--label")
        self.assertIn("security", labels)
        self.assertNotIn("component:order-worker", labels)

    def _existing(self, state):
        artifact = _artifact(sensitivity="security", check_index=0)
        fp = fingerprint_artifact(artifact)
        body = issues._render_body(fp, artifact, occurrences=1, last_seen=1000.0)
        row = {"number": 7, "body": body, "title": "t", "state": state,
               "closedAt": "2026-12-27T00:00:00Z"}

        class Gh(_FakeGh):
            def __call__(self, args, check=True):
                if list(args[:3]) == ["gh", "issue", "list"]:
                    self.calls.append(list(args))
                    return SimpleNamespace(returncode=0, stdout=json.dumps([row]), stderr="")
                return super().__call__(args, check=check)

        return artifact, fp, Gh()

    def _edits(self, gh):
        return [c for c in gh.calls if c[:3] == ["gh", "issue", "edit"]]

    def test_an_update_adds_the_label_in_the_body_edit(self):
        artifact, fp, gh = self._existing("OPEN")
        issues.record_finding(fp, artifact, _REPO, runner=gh, now=_NOW.timestamp())
        edits = self._edits(gh)
        self.assertEqual(len(edits), 1)
        self.assertIn("--body", edits[0])
        self.assertEqual(_flag(edits[0], "--add-label"), ["security"])

    def test_a_reopen_adds_the_label_in_the_body_edit(self):
        artifact, fp, gh = self._existing("CLOSED")
        seen = issues.SeenThisRun(count=1, first="2026-12-28T09:00:00", last="2026-12-28T09:30:00")
        issues.record_finding(fp, artifact, _REPO, runner=gh, now=_NOW.timestamp(), seen=seen)
        self.assertTrue([c for c in gh.calls if c[:3] == ["gh", "issue", "reopen"]])
        edits = self._edits(gh)
        self.assertEqual(len(edits), 1)
        self.assertEqual(_flag(edits[0], "--add-label"), ["security"])

    def test_a_non_sensitive_update_adds_no_label(self):
        artifact = _artifact()
        fp = fingerprint_artifact(artifact)
        body = issues._render_body(fp, artifact, occurrences=1, last_seen=1000.0)
        row = {"number": 7, "body": body, "title": "t", "state": "OPEN"}

        def gh(args, check=True):
            gh.calls.append(list(args))
            out = json.dumps([row]) if list(args[:3]) == ["gh", "issue", "list"] else ""
            return SimpleNamespace(returncode=0, stdout=out, stderr="")

        gh.calls = []
        issues.record_finding(fp, artifact, _REPO, runner=gh, now=_NOW.timestamp())
        edit = [c for c in gh.calls if c[:3] == ["gh", "issue", "edit"]][0]
        self.assertNotIn("--add-label", edit)


class ReportFieldsTest(_CycleCase):
    def test_only_named_context_entries_appear_redacted(self):
        gh = _FakeGh("PRIVATE")
        code, _ = self.run_cycle(gh, _CONFIG.format(extra="report_fields: [Operation]"))
        self.assertEqual(code, 0)
        body = _flag(gh.created()[0], "--body")[0]
        self.assertIn("**Operation:**", body)
        self.assertNotIn(_SECRET, body)
        self.assertNotIn("Detail", body)
        self.assertNotIn("ctx-detail-value-31", body)
        self.assertNotIn(_ROW_TEXT, body)

    def test_a_named_key_the_artifact_lacks_is_left_out(self):
        gh = _FakeGh("PRIVATE")
        self.run_cycle(gh, _CONFIG.format(extra="report_fields: [Operation, Missing]"))
        body = _flag(gh.created()[0], "--body")[0]
        self.assertIn("**Operation:**", body)
        self.assertNotIn("Missing", body)

    def test_without_report_fields_no_context_entry_appears(self):
        gh = _FakeGh("PRIVATE")
        self.run_cycle(gh)
        body = _flag(gh.created()[0], "--body")[0]
        self.assertNotIn("**Operation:**", body)
        self.assertNotIn("**Detail:**", body)


if __name__ == "__main__":
    unittest.main()
