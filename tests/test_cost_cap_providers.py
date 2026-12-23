# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Every provider that runs a session reports its cost
(FEAT-LOOP-2026-0223/T02, gate 1 clause 2).

Stub sessions return a CLI JSON envelope; no real `claude` runs.
"""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent.drafting_answers import OUTCOME_DRAFT_READY, AnswerGateResult
from specfuse.agent.providers.answers import AnsweredEscalationProvider
from specfuse.agent.providers.feature import FeatureProvider
from specfuse.agent.providers.findings_autofix import FindingsAutofixProvider
from specfuse.agent.providers.findings_diagnose import FindingsDiagnoseProvider
from specfuse.agent.providers.triage import TriageProvider
from specfuse.agent.run import STATUS_COMPLETED, STATUS_ESCALATED
from tests import test_agent_provider_answers as answers_t
from tests import test_feature_provider_drafting_dispatch as drafting_t
from tests import test_agent_provider_findings_autofix as autofix_t
from tests import test_agent_provider_findings_diagnose as diagnose_t

_USAGE = {"input_tokens": 10, "output_tokens": 5}


def _envelope(text: str, cost=0.37) -> str:
    data = {"result": text, "usage": dict(_USAGE)}
    if cost is not None:
        data["total_cost_usd"] = cost
    return json.dumps(data)


class FeatureProviderCostTest(unittest.TestCase):
    def _run(self, cost):
        with tempfile.TemporaryDirectory() as tmp:
            runner = lambda argv, check=False: SimpleNamespace(  # noqa: E731
                returncode=0, stdout=_envelope("drafted", cost), stderr="")
            provider = FeatureProvider(
                repo="o/r", runner=runner, features_root=Path(tmp),
                answer_gate=lambda fid: AnswerGateResult(
                    outcome=OUTCOME_DRAFT_READY, answers={"roadmap-goal": "x"}),
            )
            items = provider.advertise(drafting_t._snapshot(("FEAT-MISSING",)))
            return provider.execute(items[0])

    def test_reports_cost(self):
        outcome = self._run(0.37)
        self.assertEqual(outcome.status, STATUS_COMPLETED)
        self.assertEqual(outcome.cost_usd, 0.37)
        self.assertEqual(outcome.spend, 15)

    def test_no_cost_is_zero(self):
        self.assertEqual(self._run(None).cost_usd, 0.0)


class FindingsDiagnoseCostTest(unittest.TestCase):
    def _run(self, text, cost):
        runner = diagnose_t._view_runner(
            [], analysis_stdout=_envelope(text, cost))
        provider = FindingsDiagnoseProvider(repo="o/r", runner=runner)
        with patch(
            "specfuse.agent.providers.findings_diagnose.load_monitoring_config",
            return_value=diagnose_t._MONITORING_CONFIG_AUTO,
        ):
            items = provider.advertise(
                diagnose_t._snapshot(issues=(diagnose_t._finding_issue(10),)))
            return provider.execute(items[0])

    def test_completed_path_reports_cost(self):
        outcome = self._run(diagnose_t._ANALYSIS_JSON, 0.37)
        self.assertEqual(outcome.status, STATUS_COMPLETED)
        self.assertEqual(outcome.cost_usd, 0.37)
        self.assertEqual(outcome.spend, 15)

    def test_escalated_path_reports_cost(self):
        outcome = self._run("not json at all", 0.37)
        self.assertEqual(outcome.status, STATUS_ESCALATED)
        self.assertEqual(outcome.cost_usd, 0.37)

    def test_no_cost_is_zero(self):
        self.assertEqual(
            self._run(diagnose_t._ANALYSIS_JSON, None).cost_usd, 0.0)


class FindingsAutofixCostTest(unittest.TestCase):
    def _run(self, cost, stdout="completed"):
        runner = autofix_t.FakeRunner(
            comments=[autofix_t._diagnosis_comment()],
            session_stdout=_envelope(stdout, cost))
        provider = FindingsAutofixProvider(repo=autofix_t._REPO, runner=runner)
        with patch(
            "specfuse.agent.providers.findings_autofix.load_monitoring_config",
            return_value=autofix_t._MONITORING_CONFIG_ON,
        ):
            items = provider.advertise(
                autofix_t._snapshot(issues=(autofix_t._finding_issue(11),)))
            return provider.execute(items[0])

    def test_completed_path_reports_cost(self):
        outcome = self._run(0.37)
        self.assertEqual(outcome.status, STATUS_COMPLETED)
        self.assertEqual(outcome.cost_usd, 0.37)
        self.assertEqual(outcome.spend, 15)

    def test_no_cost_is_zero(self):
        self.assertEqual(self._run(None).cost_usd, 0.0)


class TriageProviderCostTest(unittest.TestCase):
    _MARKER = "<!-- specfuse:triage category=bug confidence=high -->"

    def _provider(self, cost):
        def runner(argv, check=False):
            return SimpleNamespace(
                returncode=0, stdout=_envelope(self._MARKER, cost), stderr="")
        return TriageProvider(repo="o/r", runner=runner)

    def _execute(self, provider, **patches):
        from tests.test_agent_provider_triage import _row, _snapshot
        with patch(
            "specfuse.agent.providers.triage.list_untriaged",
            return_value=[_row(6, body="some body")],
        ):
            items = provider.advertise(_snapshot(triage_auto=True))
            if patches:
                with patch("specfuse.agent.providers.triage.apply_triage",
                           **patches):
                    return provider.execute(items[0])
            return provider.execute(items[0])

    def test_classified_path_reports_cost(self):
        outcome = self._execute(self._provider(0.37))
        self.assertEqual(outcome.status, STATUS_COMPLETED)
        self.assertEqual(outcome.cost_usd, 0.37)
        self.assertEqual(outcome.spend, 15)

    def test_already_triaged_path_reports_cost(self):
        outcome = self._execute(
            self._provider(0.37), return_value=[{"skipped": True}])
        self.assertEqual(outcome.detail, "already triaged")
        self.assertEqual(outcome.cost_usd, 0.37)
        self.assertEqual(outcome.spend, 15)

    def test_marker_write_failed_path_reports_cost(self):
        outcome = self._execute(
            self._provider(0.37),
            return_value=[{"marker_written": False, "marker_error": "boom"}])
        self.assertEqual(outcome.status, STATUS_ESCALATED)
        self.assertEqual(outcome.cost_usd, 0.37)

    def test_no_cost_is_zero(self):
        self.assertEqual(self._execute(self._provider(None)).cost_usd, 0.0)


class AnswersProviderCostTest(unittest.TestCase):
    def test_runs_no_session_cost_is_zero(self):
        calls: list = []
        runner = answers_t._view_runner(
            answers_t._body(), [{"body": "1"}], calls)
        provider = AnsweredEscalationProvider(repo="o/r", runner=runner)
        items = provider.advertise(answers_t._snapshot((answers_t._issue(7),)))
        self.assertEqual(len(items), 1)
        outcome = provider.execute(items[0])
        self.assertEqual(outcome.status, STATUS_COMPLETED)
        self.assertEqual(outcome.cost_usd, 0.0)


if __name__ == "__main__":
    unittest.main()
