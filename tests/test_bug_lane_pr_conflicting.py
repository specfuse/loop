# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""A conflicted PR declines as `pr_conflicting` at once, not `ci_pending` after
the whole CI wait (#3965).

GitHub never runs `pull_request` workflows on a PR that conflicts with its
base, so `gh pr checks` reports no checks and never will until the branch is
rebased. Since #3445 an empty checks read is "pending", and with the wait loop
(#3177) a conflicted PR was indistinguishable from a slow CI: it burned the
full `ci_wait_minutes` and escalated as `ci_pending` with advice to "re-run
the lane", which changes nothing. Observed on a consumer repository with a
20-minute wait on a PR that conflicted on `CHANGELOG.md`.

On an empty checks read the lane now also reads the PR's `mergeable` /
`mergeStateStatus`. `CONFLICTING` or `DIRTY` returns `pr_conflicting`
immediately; `UNKNOWN` (GitHub has not computed it yet) keeps polling.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from specfuse.agent.providers.bugs import BugsProvider
from specfuse.agent.run import KIND_BUG, STATUS_ESCALATED, ActionItem
from specfuse.loop import bug_lane
from specfuse.loop.bug_lane_run import OUTCOME_DECLINED, BugLaneResult, run_bug_lane
from specfuse.loop.labels import LABEL_REGISTRY

_REPO = "acme-widget/example"
_ISSUE_NUMBER = 7
_PR_NUMBER = 21
_WAIT_SECONDS = 1200.0

_POLICY = """
version: 1
queue: []
rules:
  bugs:
    preempt: false
    min_severity: low
    automerge: "on"
  features:
    gate_review: human
    wip_limit: 1
  triage:
    auto: false
budgets:
  max_tokens_per_run: 1
  max_open_prs: 1
  max_items_per_day: 1
escalation:
  webhook_env: x
  assignee: x
  quiet_hours: x
  sla_hours: 1
"""


def _dump(text: str) -> str:
    handle = tempfile.NamedTemporaryFile(
        mode="w", suffix=".yml", delete=False, encoding="utf-8"
    )
    handle.write(text)
    handle.close()
    return handle.name


def _result(returncode=0, stdout="", stderr=""):
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


# What `gh pr checks --json` really does on a PR with no check runs (#3445).
_NO_CHECKS = _result(
    returncode=1, stderr="no checks reported on the 'fix/issue-7-thing' branch\n"
)


def _state(mergeable: str, merge_state: str):
    return _result(stdout=json.dumps(
        {"mergeable": mergeable, "mergeStateStatus": merge_state}
    ))


class _Runner:
    """Fake `gh`/`claude`: fixes the issue, opens a PR with no checks, and
    answers the mergeability read from *states* (one per read, last repeats)."""

    def __init__(self, *states):
        self.calls: list[list[str]] = []
        self._states = list(states)

    def __call__(self, args, check=True):
        self.calls.append(list(args))
        if args[:3] == ["gh", "issue", "view"]:
            return _result(stdout=json.dumps({
                "body": "<!-- specfuse:triage category=bug confidence=high -->\nRepro."
            }))
        if args[:3] == ["gh", "pr", "list"]:
            return _result(stdout=json.dumps(
                [{"number": _PR_NUMBER, "body": f"Fix.\n\ncloses #{_ISSUE_NUMBER}\n"}]
            ))
        if args[:3] == ["gh", "pr", "view"]:
            if "mergeable" in " ".join(args):
                if len(self._states) > 1:
                    return self._states.pop(0)
                return self._states[0]
            return _result(stdout=json.dumps({"files": [
                {"path": "tests/test_thing.py", "additions": 10, "deletions": 0},
                {"path": "src/thing.py", "additions": 3, "deletions": 1},
            ]}))
        if args[:3] == ["gh", "pr", "checks"]:
            return _NO_CHECKS
        if args[:3] == ["gh", "pr", "edit"]:
            return _result()
        if args[:2] == ["claude", "-p"]:
            return _result(stdout="completed")
        raise AssertionError(f"unexpected call: {args}")

    def matching(self, prefix):
        return [c for c in self.calls if c[: len(prefix)] == prefix]


class _Clock:
    def __init__(self):
        self.now = 0.0
        self.sleeps: list[float] = []

    def __call__(self):
        return self.now

    def sleep(self, seconds):
        self.sleeps.append(seconds)
        self.now += seconds


def _run(runner, clock):
    return run_bug_lane(
        runner, _REPO, _ISSUE_NUMBER,
        policy_path=_dump(_POLICY),
        ci_sleep=clock.sleep, ci_clock=clock, ci_deadline_seconds=_WAIT_SECONDS,
    )


class TestConflictedPrDeclinesAtOnce(unittest.TestCase):
    def test_no_checks_and_conflicting_declines_pr_conflicting_without_waiting(self):
        runner, clock = _Runner(_state("CONFLICTING", "DIRTY")), _Clock()

        result = _run(runner, clock)

        self.assertEqual(result.outcome, OUTCOME_DECLINED)
        self.assertEqual(result.reason, "pr_conflicting")
        self.assertEqual(clock.sleeps, [], "waited on CI that can never start")
        self.assertEqual(runner.matching(["gh", "pr", "merge"]), [])

    def test_dirty_merge_state_alone_is_conflicting(self):
        runner, clock = _Runner(_state("UNKNOWN", "DIRTY")), _Clock()

        result = _run(runner, clock)

        self.assertEqual(result.reason, "pr_conflicting")
        self.assertEqual(clock.sleeps, [])

    def test_pr_is_labelled_pr_conflicting(self):
        runner = _Runner(_state("CONFLICTING", "DIRTY"))

        _run(runner, _Clock())

        edits = runner.matching(["gh", "pr", "edit"])
        self.assertTrue(edits, "expected the PR to be labelled")
        self.assertIn("bug-lane:pr-conflicting", edits[0])


class TestUnknownMergeabilityKeepsPolling(unittest.TestCase):
    def test_unknown_then_conflicting_polls_then_declines(self):
        runner = _Runner(
            _state("UNKNOWN", "UNKNOWN"), _state("CONFLICTING", "DIRTY")
        )
        clock = _Clock()

        result = _run(runner, clock)

        self.assertEqual(result.reason, "pr_conflicting")
        self.assertEqual(len(clock.sleeps), 1)

    def test_unknown_throughout_waits_out_the_deadline_as_ci_pending(self):
        runner, clock = _Runner(_state("UNKNOWN", "UNKNOWN")), _Clock()

        result = _run(runner, clock)

        self.assertEqual(result.reason, bug_lane.REASON_CI_PENDING)
        self.assertGreaterEqual(clock.now, _WAIT_SECONDS)

    def test_mergeable_pr_with_no_checks_is_still_pending(self):
        runner, clock = _Runner(_state("MERGEABLE", "BLOCKED")), _Clock()

        result = _run(runner, clock)

        self.assertEqual(result.reason, bug_lane.REASON_CI_PENDING)
        self.assertTrue(clock.sleeps)


class TestPrConflictingIsRegistered(unittest.TestCase):
    def test_reason_and_label_are_registered(self):
        self.assertEqual(bug_lane.REASON_PR_CONFLICTING, "pr_conflicting")
        label = bug_lane.DECLINE_LABELS[bug_lane.REASON_PR_CONFLICTING]
        self.assertEqual(label, "bug-lane:pr-conflicting")
        self.assertIn(label, {spec.name for spec in LABEL_REGISTRY})


class TestPrConflictingEscalation(unittest.TestCase):
    def test_escalation_says_rebase_not_rerun_once_ci_finishes(self):
        provider = BugsProvider(
            repo="o/r", runner=lambda argv, check=False: _result()
        )
        with patch(
            "specfuse.agent.providers.bugs.run_bug_lane",
            return_value=BugLaneResult(
                outcome=OUTCOME_DECLINED, reason="pr_conflicting",
                pr_number=_PR_NUMBER,
            ),
        ):
            outcome = provider.execute(ActionItem(item_id="bug-7", kind=KIND_BUG))

        self.assertEqual(outcome.status, STATUS_ESCALATED)
        esc = outcome.escalation
        text = " ".join(
            [esc.done_so_far, esc.issue_summary, esc.decision_needed,
             esc.why_not_auto, esc.recommendation]
            + [opt[0] for opt in esc.options]
        )
        self.assertIn("conflicts", text)
        self.assertIn("rebase", text.lower())
        self.assertIn(f"PR #{_PR_NUMBER}", text)
        self.assertNotIn("once CI finishes", text)
        self.assertNotIn("may already be green", text)


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
