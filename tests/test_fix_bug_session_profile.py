"""#3962: `/fix-bug` sessions carry the agent run's permission profile."""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace

from specfuse.loop import session_profile
from specfuse.loop.bug_lane_run import run_bug_lane
from specfuse.monitor import autofix_invoke, autofix_run
from tests.test_bug_lane_run import (
    _AGENT_POLICY_OFF,
    _ISSUE_NUMBER,
    _REPO,
    _dump,
    _StubRunner,
)

_PROFILE = session_profile.SessionProfile(
    mode="dontAsk", settings={"permissions": {"allow": ["Read"]}})


def _values(argv, flag):
    return [argv[i + 1] for i, arg in enumerate(argv) if arg == flag]


class FixBugSessionProfileTest(unittest.TestCase):
    def _assert_profiled(self, argv):
        self.assertEqual(_values(argv, "--permission-mode"), ["dontAsk"])
        self.assertEqual(_values(argv, "--setting-sources"), ["project"])
        # One --settings, holding both the profile and the #3418 env.
        [settings] = _values(argv, "--settings")
        settings = json.loads(settings)
        self.assertEqual(settings["permissions"], {"allow": ["Read"]})
        self.assertEqual(settings["env"], {"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"})

    def test_a_bug_lane_session_carries_the_profile(self):
        runner = _StubRunner()

        with session_profile.activated(_PROFILE):
            run_bug_lane(runner, _REPO, _ISSUE_NUMBER, ci_deadline_seconds=0,
                         policy_path=_dump(_AGENT_POLICY_OFF))

        [argv] = runner.calls_matching(["claude", "-p"])
        self._assert_profiled(argv)

    def test_a_findings_autofix_session_carries_the_profile(self):
        calls = []

        def runner(argv, check=False):
            calls.append(argv)
            return SimpleNamespace(returncode=0, stdout="outcome: refused", stderr="")

        with session_profile.activated(_PROFILE):
            autofix_run._invoke_and_classify(
                runner, autofix_invoke, _REPO, _ISSUE_NUMBER)

        self._assert_profiled(calls[0])

    def test_without_a_run_the_argv_is_unchanged(self):
        runner = _StubRunner()

        run_bug_lane(runner, _REPO, _ISSUE_NUMBER, ci_deadline_seconds=0,
                     policy_path=_dump(_AGENT_POLICY_OFF))

        [argv] = runner.calls_matching(["claude", "-p"])
        self.assertEqual(_values(argv, "--permission-mode"), [])
        self.assertEqual(_values(argv, "--settings"),
                         [autofix_invoke._NO_BACKGROUND_SETTINGS])


if __name__ == "__main__":
    unittest.main()
