# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""`rules.bugs.skip_labels`: fixed-awaiting-verification issues stay out of the lane."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.providers.triage import TriageProvider
from specfuse.agent.run import _format_summary, run_agent
from specfuse.agent.state import AgentSnapshot
from specfuse.loop import agent_policy
from tests.test_agent_snapshot_refresh import (
    _BugsDouble,
    _FakeClock,
    _IssueListRunner,
    _TriageDouble,
)

_BASE = """\
version: 1
queue: []
rules:
  bugs:
    preempt: true
    min_severity: low
"""
_WITH = _BASE + '    skip_labels: ["status:resolved"]\n'
# GitHub label names are case-insensitive; the policy may spell one differently.
_WITH_OTHER_CASE = _BASE + '    skip_labels: ["Status:Resolved"]\n'


def _write(tmp, text):
    path = Path(tmp) / "agent-policy.yml"
    path.write_text(text)
    return str(path)


def _validate(text):
    with tempfile.TemporaryDirectory() as tmp:
        return agent_policy.validate_agent_policy(_write(tmp, text))


class SkipLabelsValidationTest(unittest.TestCase):
    def _errors(self, value):
        return [
            f for f in _validate(_BASE + f"    skip_labels: {value}\n")
            if "skip_labels" in f
        ]

    def test_list_of_strings_is_clean(self):
        self.assertEqual([], self._errors('["status:resolved"]'))

    def test_absent_is_clean(self):
        self.assertEqual([], [f for f in _validate(_BASE) if "skip_labels" in f])

    def test_bad_values_error(self):
        for value in ('"x"', "[1]", '[""]'):
            errors = self._errors(value)
            self.assertTrue(errors, value)
            self.assertTrue(errors[0].startswith("ERROR:"), errors)
            self.assertIn("rules.bugs.skip_labels", errors[0])

    def test_repo_policy_and_example_validate_clean(self):
        for path in (".specfuse/agent-policy.yml", ".specfuse/agent-policy.yml.example"):
            if Path(path).exists():
                errors = [f for f in agent_policy.validate_agent_policy(path)
                          if f.startswith("ERROR")]
                self.assertEqual([], errors, path)


class _Issue:
    def __init__(self, number, labels):
        self.number = number
        self.title = "t"
        self.labels = tuple(labels)
        self.triage_category = "bug"


def _snapshot(issues):
    return AgentSnapshot(
        queue=(), triage_auto=False, bug_automerge=False, bug_lane_limits={},
        issues=tuple(issues), issues_error=None, prs=(), prs_error=None,
        features=(),
    )


class BugsAdvertiseSkipTest(unittest.TestCase):
    def _advertise(self, policy_text):
        reports = []
        with tempfile.TemporaryDirectory() as tmp:
            provider = BugsProvider(
                repo="o/r", runner=lambda *a, **k: None,
                policy_path=_write(tmp, policy_text), report=reports.append)
            items = provider.advertise(
                _snapshot([_Issue(7, ["bug", "status:resolved"])]))
        return items, reports

    def test_skip_labelled_bug_not_advertised(self):
        items, reports = self._advertise(_WITH)
        self.assertEqual([], list(items))
        self.assertIn("bug #7 skipped — labelled status:resolved", reports)

    def test_without_key_advertised(self):
        items, _ = self._advertise(_BASE)
        self.assertEqual(["bug-7"], [i.item_id for i in items])

    def test_label_case_differs_from_policy(self):
        items, reports = self._advertise(_WITH_OTHER_CASE)
        self.assertEqual([], list(items))
        self.assertIn("bug #7 skipped — labelled status:resolved", reports)


class TriageIntakeSkipTest(unittest.TestCase):
    def _items(self, policy_text, labels):
        runner = _IssueListRunner([
            {"number": 9, "title": "x", "labels": labels, "body": "no marker"},
        ])
        with tempfile.TemporaryDirectory() as tmp:
            provider = TriageProvider(
                repo="acme/widget", runner=runner,
                policy_path=_write(tmp, policy_text))
            return provider.advertise(_snapshot([]))

    def test_skip_labelled_issue_gets_no_item(self):
        self.assertEqual([], list(self._items(_WITH, [{"name": "status:resolved"}])))

    def test_other_issue_still_gets_item(self):
        self.assertEqual(1, len(self._items(_WITH, [{"name": "other"}])))

    def test_label_case_differs_from_policy(self):
        self.assertEqual(
            [], list(self._items(_WITH_OTHER_CASE, [{"name": "status:resolved"}])))


class SummarySkipTest(unittest.TestCase):
    def _summary(self, policy_text, labels):
        runner = _IssueListRunner([
            {"number": 2833, "title": "t", "labels": labels, "body": "no marker"},
        ])
        with tempfile.TemporaryDirectory() as tmp:
            specfuse_dir = Path(tmp) / ".specfuse"
            specfuse_dir.mkdir()
            features_root = specfuse_dir / "features"
            features_root.mkdir()
            policy = specfuse_dir / "agent-policy.yml"
            policy.write_text(policy_text)
            return run_agent(
                specfuse_dir=specfuse_dir, repo="acme/widget", runner=runner,
                providers=(_BugsDouble(), _TriageDouble(runner, spend=100)),
                policy_path=str(policy), features_root=features_root,
                clock=_FakeClock(), max_tokens=100, reporter=lambda _m: None)

    def test_skip_labelled_bug_absent_from_rerun_list(self):
        summary = self._summary(_WITH, [{"name": "status:resolved"}])
        self.assertEqual((), summary.newly_triaged_bugs_undispatched)
        self.assertNotIn("#2833", _format_summary(summary))

    def test_unlabelled_bug_still_listed(self):
        summary = self._summary(_WITH, [{"name": "other"}])
        self.assertEqual((2833,), summary.newly_triaged_bugs_undispatched)

    def test_label_case_differs_from_policy(self):
        summary = self._summary(_WITH_OTHER_CASE, [{"name": "status:resolved"}])
        self.assertEqual((), summary.newly_triaged_bugs_undispatched)


class DocsTest(unittest.TestCase):
    def test_example_mentions_skip_labels(self):
        self.assertIn(
            "skip_labels", Path(".specfuse/agent-policy.yml.example").read_text())

    def test_lifecycles_mentions_skip_labels_and_merged_fix(self):
        text = Path("docs/lifecycles.md").read_text()
        self.assertIn("skip_labels", text)
        self.assertIn("merged", text)


if __name__ == "__main__":
    unittest.main()
