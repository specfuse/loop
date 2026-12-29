# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0269/T02: a security-sensitive finding is never fixed or
merged automatically, whatever the component's dial, and every refusal is
reported. Every `gh` call goes to a fake; nothing reaches GitHub."""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.providers.findings_autofix import FindingsAutofixProvider
from specfuse.agent.state import AgentSnapshot, IssueSummary
from specfuse.monitor.autofix import DECLINE, FIRE, decide
from specfuse.monitor.autofix_run import run_autofix
from specfuse.monitor.issues import FINDING_LABEL
from specfuse.monitor.sensitivity import SENSITIVITY_MARKER, resolve_finding_sensitivity
from tests.test_autofix_run import _diagnosis_comment, _make_invoker

_REPO = "acme-widget/repo"
_COMPONENT = "order-worker"
_FINGERPRINT = "fp-sensitive-0001"


def _config(dial: str = "on", *, sensitive: bool = True) -> dict:
    check = {"type": "invariant", "query": "select 1", "fingerprint_by": "owner"}
    other = {"type": "dlq", "queue": "q"}
    if sensitive:
        check["sensitivity"] = "security"
    return {"components": [{
        "name": _COMPONENT, "autofix": dial, "checks": [other, check],
    }]}


def _body(*, marker: bool) -> str:
    lines = [f"<!-- specfuse:finding fingerprint={_FINGERPRINT} -->"]
    if marker:
        lines.append(SENSITIVITY_MARKER)
    lines += [f"**Component:** {_COMPONENT}", "**Check type:** invariant"]
    return "\n".join(lines) + "\n"


class _Runner:
    def __init__(self, body, comments):
        self.body, self.comments, self.calls = body, comments, []

    def __call__(self, argv, check=False):
        self.calls.append(list(argv))
        if list(argv[:3]) == ["gh", "issue", "view"]:
            return SimpleNamespace(returncode=0, stdout=json.dumps(
                {"body": self.body, "comments": self.comments}))
        if list(argv[:3]) == ["gh", "issue", "list"]:
            return SimpleNamespace(returncode=0, stdout="[]")
        return SimpleNamespace(returncode=0, stdout="")

    def writes(self):
        return [c for c in self.calls if c[:3] == ["gh", "issue", "edit"]]


def _diagnosis_body() -> str:
    return _diagnosis_comment()["body"]


class _State:
    def has_prior_attempt(self, fingerprint):
        return False

    def daily_cap_reached(self):
        return False


class AutofixRefusedTest(unittest.TestCase):
    def _run(self, body, config):
        runner = _Runner(body, [_diagnosis_comment()])
        invoker = _make_invoker()
        with patch("specfuse.monitor.autofix_run.record_attempt") as record:
            result = run_autofix(
                runner=runner, invoker=invoker, repo=_REPO, finding_issue_number=7,
                monitoring_config=config, component=_COMPONENT)
        return result, invoker, record, runner

    def _assert_refused(self, result, invoker, record, runner):
        self.assertEqual(result.decision, DECLINE)
        self.assertEqual(result.reason, "security_sensitive")
        self.assertIsNone(result.outcome)
        record.assert_not_called()
        invoker.build_invocation.assert_not_called()
        invoker.classify_outcome.assert_not_called()
        self.assertEqual(runner.writes(), [])

    def test_dial_on_declines_when_config_marks_check_sensitive(self):
        self._assert_refused(*self._run(_body(marker=False), _config("on")))

    def test_dial_on_declines_on_marker_alone(self):
        self._assert_refused(*self._run(_body(marker=True), _config("on", sensitive=False)))

    def test_unreadable_config_with_marker_still_declines(self):
        self._assert_refused(*self._run(_body(marker=True), {"components": "nope"}))

    def test_decide_sensitive_declines_for_both_dials(self):
        for dial in ("on", "off"):
            with self.subTest(dial=dial):
                result = decide(
                    diagnosis_body=_diagnosis_body(),
                    monitoring_config={_COMPONENT: {"autofix": dial}},
                    component=_COMPONENT, fingerprint=_FINGERPRINT,
                    state_reader=_State(), sensitive=True)
                self.assertEqual((result.decision, result.reason), (DECLINE, "security_sensitive"))

    def test_decide_not_sensitive_still_fires(self):
        result = decide(
            diagnosis_body=_diagnosis_body(),
            monitoring_config={_COMPONENT: {"autofix": "on"}},
            component=_COMPONENT, fingerprint=_FINGERPRINT, state_reader=_State())
        self.assertEqual(result.decision, FIRE)

    def test_non_sensitive_finding_still_fires(self):
        runner = _Runner(_body(marker=False), [_diagnosis_comment()])
        invoker = _make_invoker()
        with patch("specfuse.monitor.autofix_run.record_attempt") as record, \
                patch("specfuse.monitor.autofix_run.GitHubAutofixState", return_value=_State()), \
                patch("specfuse.monitor.autofix_run.run_claude",
                      return_value=SimpleNamespace(text="completed", usage=None)):
            result = run_autofix(
                runner=runner, invoker=invoker, repo=_REPO, finding_issue_number=7,
                monitoring_config=_config("on", sensitive=False), component=_COMPONENT)
        self.assertEqual(result.decision, FIRE)
        record.assert_called_once()
        invoker.build_invocation.assert_called_once()

    def test_resolver_matches_on_check_type_only(self):
        sensitive, indexes = resolve_finding_sensitivity(_body(marker=False), _config("on"))
        self.assertTrue(sensitive)
        self.assertEqual(indexes, [1])
        body = _body(marker=False).replace("invariant", "dlq")
        self.assertEqual(resolve_finding_sensitivity(body, _config("on")), (False, []))
        self.assertEqual(resolve_finding_sensitivity(None, None), (False, []))


def _snapshot(issues) -> AgentSnapshot:
    return AgentSnapshot(
        queue=(), triage_auto=False, bug_automerge=False, bug_lane_limits={},
        issues=tuple(issues), issues_error=None, prs=(), prs_error=None, features=())


def _issue(number, labels, category=None):
    return IssueSummary(
        number=number, title=f"issue {number}", labels=tuple(labels),
        triage_category=category, triage_confidence=None)


class ProviderRefusalReportedTest(unittest.TestCase):
    def _advertise(self, body, config):
        reports = []
        provider = FindingsAutofixProvider(
            repo=_REPO, runner=_Runner(body, [_diagnosis_comment()]), report=reports.append)
        with patch("specfuse.agent.providers.findings_autofix.load_monitoring_config",
                   return_value=config):
            items = provider.advertise(_snapshot([_issue(7, (FINDING_LABEL, "security"))]))
        return items, reports

    def test_config_sensitive_finding_not_advertised_and_reported(self):
        items, reports = self._advertise(_body(marker=False), _config("on"))
        self.assertEqual(list(items), [])
        self.assertEqual(len(reports), 1)
        for expected in ("#7", "checks[1]", "security_sensitive"):
            self.assertIn(expected, reports[0])

    def test_marker_only_finding_reports_check_type(self):
        items, reports = self._advertise(_body(marker=True), _config("on", sensitive=False))
        self.assertEqual(list(items), [])
        self.assertEqual(len(reports), 1)
        for expected in ("#7", "invariant", "security_sensitive"):
            self.assertIn(expected, reports[0])

    def test_non_sensitive_finding_still_advertised(self):
        items, reports = self._advertise(_body(marker=False), _config("on", sensitive=False))
        self.assertEqual(len(items), 1)
        self.assertEqual(reports, [])

    def test_report_is_optional(self):
        provider = FindingsAutofixProvider(
            repo=_REPO, runner=_Runner(_body(marker=True), [_diagnosis_comment()]))
        with patch("specfuse.agent.providers.findings_autofix.load_monitoring_config",
                   return_value=_config("on")):
            self.assertEqual(
                list(provider.advertise(_snapshot([_issue(7, (FINDING_LABEL,))]))), [])


class BugLaneRefusedTest(unittest.TestCase):
    def _advertise(self, issues):
        reports = []
        provider = BugsProvider(
            repo=_REPO, runner=lambda *a, **k: None, policy_path=None, report=reports.append)
        return provider.advertise(_snapshot(issues)), reports

    def test_finding_issue_labelled_security_is_refused_and_reported(self):
        items, reports = self._advertise([_issue(7, ("monitoring-finding", "security"), "bug")])
        self.assertEqual(list(items), [])
        self.assertEqual(len(reports), 1)
        self.assertIn("bug #7", reports[0])
        self.assertIn("security_sensitive", reports[0])

    def test_plain_security_labelled_bug_still_advertised(self):
        items, reports = self._advertise([_issue(8, ("security",), "bug")])
        self.assertEqual([i.item_id for i in items], ["bug-8"])
        self.assertEqual(reports, [])


if __name__ == "__main__":
    unittest.main()
