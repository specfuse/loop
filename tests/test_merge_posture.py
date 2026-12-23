# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Tests for the merge-posture read and its run report (FEAT-LOOP-2026-0259/T05)."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.agent import merge_posture
from specfuse.agent.merge_posture import read_merge_posture
from specfuse.agent.run import ActionItem, ActionOutcome, STATUS_COMPLETED, run_agent

REPO_INFO = json.dumps({"default_branch": "main"})


def _res(stdout="", returncode=0, stderr=""):
    return SimpleNamespace(returncode=returncode, stdout=stdout, stderr=stderr)


def _stub(protection, rules, calls=None):
    def runner(argv, check=False):
        if calls is not None:
            calls.append(list(argv))
        target = argv[-1]
        if target.endswith("/protection"):
            return protection
        if "/rules/branches/" in target:
            return rules
        if target.startswith("repos/"):
            return _res(REPO_INFO)
        return _res("[]")

    return runner


PROTECTED = _res(json.dumps({"required_pull_request_reviews": {}}))
NOT_PROTECTED = _res("", 1, "gh: Branch not protected (HTTP 404)")
NO_RULES = _res("[]")
PR_RULE = _res(json.dumps([{"type": "pull_request"}]))


class PostureReadTest(unittest.TestCase):
    def test_protection_requiring_pr_is_enforced(self):
        p = read_merge_posture(_stub(PROTECTED, NO_RULES), "acme/widget")
        self.assertEqual(p.state, merge_posture.ENFORCED)

    def test_ruleset_pull_request_rule_is_enforced(self):
        p = read_merge_posture(_stub(NOT_PROTECTED, PR_RULE), "acme/widget")
        self.assertEqual(p.state, merge_posture.ENFORCED)

    def test_no_protection_and_no_rules_is_not_enforced(self):
        p = read_merge_posture(_stub(NOT_PROTECTED, NO_RULES), "acme/widget")
        self.assertEqual(p.state, merge_posture.NOT_ENFORCED)

    def test_protection_403_is_unknown_with_reason(self):
        p = read_merge_posture(
            _stub(_res("", 1, "gh: Forbidden (HTTP 403)"), NO_RULES), "acme/widget"
        )
        self.assertEqual(p.state, merge_posture.UNKNOWN)
        self.assertIn("403", p.detail)

    def test_unparsable_json_is_unknown(self):
        p = read_merge_posture(_stub(_res("not json"), NO_RULES), "acme/widget")
        self.assertEqual(p.state, merge_posture.UNKNOWN)

    def test_enforced_by_one_source_wins_over_unreadable_other(self):
        p = read_merge_posture(
            _stub(PROTECTED, _res("", 1, "HTTP 403")), "acme/widget"
        )
        self.assertEqual(p.state, merge_posture.ENFORCED)


class _Provider:
    def advertise(self, snapshot):
        return [ActionItem(item_id="x-1", kind="bug", queue_key="x")]

    def execute(self, item):
        return ActionOutcome(status=STATUS_COMPLETED)

    def reconcile(self, item, outcome):
        pass


class RunReportsPostureTest(unittest.TestCase):
    def _run(self, automerge, protection, rules):
        calls, lines = [], []
        with tempfile.TemporaryDirectory() as tmp:
            sd = Path(tmp) / ".specfuse"
            sd.mkdir()
            (sd / "features").mkdir()
            policy = sd / "agent-policy.yml"
            policy.write_text(f"rules:\n  bugs:\n    automerge: \"{automerge}\"\n")
            summary = run_agent(
                specfuse_dir=sd,
                repo="acme/widget",
                runner=_stub(protection, rules, calls),
                providers=(_Provider(),),
                policy_path=str(policy),
                features_root=sd / "features",
                reporter=lines.append,
            )
        return summary, calls, lines

    def test_not_enforced_warns_in_summary(self):
        summary, _, lines = self._run("off", NOT_PROTECTED, NO_RULES)
        self.assertIn("merge posture: not enforced", summary.merge_posture_note)
        self.assertTrue(any("accepts direct pushes" in line for line in lines))
        self.assertEqual(summary.items_completed, 1)

    def test_enforced_says_nothing(self):
        summary, _, lines = self._run("off", PROTECTED, NO_RULES)
        self.assertEqual(summary.merge_posture_note, "")
        self.assertFalse(any("merge posture" in line for line in lines))
        self.assertEqual(summary.items_completed, 1)

    def test_unknown_says_unknown_never_enforced(self):
        summary, _, _ = self._run("off", _res("", 1, "HTTP 403"), NO_RULES)
        self.assertIn("merge posture: unknown", summary.merge_posture_note)
        self.assertNotIn("not enforced", summary.merge_posture_note)
        self.assertEqual(summary.items_completed, 1)

    def test_automerge_on_makes_no_posture_call(self):
        summary, calls, _ = self._run("on", NOT_PROTECTED, NO_RULES)
        flat = [" ".join(c) for c in calls]
        self.assertFalse(any("rules/branches" in c or "protection" in c for c in flat))
        self.assertEqual(summary.merge_posture_note, "")
        self.assertEqual(summary.items_completed, 1)


if __name__ == "__main__":
    unittest.main()
