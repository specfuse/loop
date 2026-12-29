# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0269/T03: automatic diagnosis is off for a sensitive check
unless it sets `allow_diagnosis: true`. Every `gh` call goes to a fake."""

from __future__ import annotations

import unittest
from unittest.mock import patch

from specfuse.agent.providers.findings_diagnose import REDIAGNOSE_LABEL, FindingsDiagnoseProvider
from specfuse.agent.run import STATUS_COMPLETED
from specfuse.monitor.diagnose_cli import render_headless
from specfuse.monitor.issues import FINDING_LABEL, REOPENED_MARKER
from tests.test_agent_provider_findings_diagnose import (
    _ANALYSIS_JSON,
    _finding_issue,
    _snapshot,
    _view_runner,
)

_BODY = (
    "<!-- specfuse:finding fingerprint=abc123 -->\n"
    "**Component:** widget-api\n**Check type:** invariant\n"
)
_DIAGNOSIS = {"body": render_headless(_ANALYSIS_JSON)}
_REOPEN = {"body": f"{REOPENED_MARKER}\nRecurred after close."}


def _config(dial="auto", *, allow=None, second=None):
    check = {"type": "invariant", "sensitivity": "security"}
    if allow is not None:
        check["allow_diagnosis"] = allow
    checks = [check]
    if second is not None:
        checks.append({"type": "invariant", "sensitivity": "security", **second})
    return {"components": [{"name": "widget-api", "diagnose": dial, "checks": checks}]}


def _advertise(config, comments, labels=(FINDING_LABEL,), body=_BODY):
    calls, reports = [], []
    provider = FindingsDiagnoseProvider(
        repo="o/r", runner=_view_runner(calls, body=body, comments=comments),
        report=reports.append)
    with patch("specfuse.agent.providers.findings_diagnose.load_monitoring_config",
               return_value=config):
        items = provider.advertise(_snapshot((_finding_issue(7, labels),)))
    return provider, items, calls, reports


class AutoDiagnosisOffTest(unittest.TestCase):
    def test_sensitive_finding_not_advertised_under_auto(self):
        _, items, _, reports = _advertise(_config(), [])
        self.assertEqual(items, [])
        self.assertEqual(len(reports), 1)
        self.assertIn("#7", reports[0])

    def test_reopened_sensitive_finding_not_advertised(self):
        _, items, _, reports = _advertise(_config(), [_DIAGNOSIS, _REOPEN])
        self.assertEqual(items, [])
        self.assertEqual(len(reports), 1)

    def test_allow_diagnosis_true_advertises_both(self):
        for comments in ([], [_DIAGNOSIS, _REOPEN]):
            _, items, _, reports = _advertise(_config(allow=True), comments)
            self.assertEqual([i.item_id for i in items], ["finding-diagnose-7"])
            self.assertEqual(reports, [])

    def test_string_true_is_not_permission(self):
        _, items, _, _ = _advertise(_config(allow="true"), [])
        self.assertEqual(items, [])

    def test_one_check_without_permission_keeps_it_off(self):
        _, items, _, _ = _advertise(_config(allow=True, second={}), [])
        self.assertEqual(items, [])

    def test_non_sensitive_finding_advertised_as_today(self):
        config = {"components": [{"name": "widget-api", "diagnose": "auto",
                                  "checks": [{"type": "invariant"}]}]}
        _, items, _, reports = _advertise(config, [])
        self.assertEqual(len(items), 1)
        self.assertEqual(reports, [])


class RediagnoseRefusedTest(unittest.TestCase):
    def _refused(self, dial):
        provider, items, calls, _ = _advertise(
            _config(dial), [_DIAGNOSIS], labels=(FINDING_LABEL, REDIAGNOSE_LABEL))
        self.assertEqual(len(items), 1)
        calls.clear()
        with patch("specfuse.agent.providers.findings_diagnose.run_claude") as claude:
            outcome = provider.execute(items[0])
        claude.assert_not_called()
        self.assertEqual(outcome.status, STATUS_COMPLETED)
        comments = [c for c in calls if c[:3] == ["gh", "issue", "comment"]]
        self.assertEqual(len(comments), 1)
        self.assertIn("allow_diagnosis", comments[0][-1])
        self.assertTrue(any("--remove-label" in c and REDIAGNOSE_LABEL in c for c in calls))

    def test_refused_under_auto(self):
        self._refused("auto")

    def test_refused_under_manual(self):
        self._refused("manual")

    def test_permitted_under_auto_runs_today(self):
        provider, items, calls, _ = _advertise(
            _config("auto", allow=True), [_DIAGNOSIS],
            labels=(FINDING_LABEL, REDIAGNOSE_LABEL))
        self.assertEqual(len(items), 1)
        with patch("specfuse.agent.providers.findings_diagnose.run_claude") as claude:
            claude.return_value = unittest.mock.Mock(text=_ANALYSIS_JSON, usage=None)
            provider.execute(items[0])
        claude.assert_called_once()


if __name__ == "__main__":
    unittest.main()
