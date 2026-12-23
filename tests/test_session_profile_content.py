# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Content of the session permission profile (FEAT-LOOP-2026-0259/T02)."""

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

from specfuse.agent.run import run_agent
from specfuse.loop import session_profile as sp

DEFAULTS = [
    "Read", "Glob", "Grep", "Edit", "Write", "Bash(git:*)", "Bash(gh:*)",
    "Bash(python3 -m unittest:*)",
]


class _Dir(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name) / ".specfuse"
        self.dir.mkdir()


class DefaultProfileTest(_Dir):
    def test_default_allow_list(self):
        profile = sp.resolve_session_profile(self.dir)
        self.assertEqual(profile.source, "default")
        self.assertEqual(profile.settings["permissions"]["allow"], DEFAULTS)
        text = " ".join(profile.settings["permissions"]["allow"])
        for banned in ("curl", "wget", "WebFetch"):
            self.assertNotIn(banned, text)

    def test_default_denies_credential_dirs(self):
        deny = sp.resolve_session_profile(self.dir).settings["permissions"]["deny"]
        self.assertIn("Read(~/.ssh/**)", deny)


class ProjectProfileTest(_Dir):
    def test_project_file_replaces_default(self):
        (self.dir / "agent-settings.json").write_text(
            json.dumps({"permissions": {"allow": ["Read"]}}))
        (self.dir / "verification.yml").write_text(
            'code:\n  - name: lint\n    command: "ruff check specfuse"\n')
        profile = sp.resolve_session_profile(self.dir)
        self.assertEqual(profile.source, "project")
        self.assertEqual(
            profile.settings["permissions"]["allow"],
            ["Read", "Bash(ruff check specfuse:*)"],
        )


class VerificationRulesTest(_Dir):
    def test_commands_and_narrow_prefix_once(self):
        (self.dir / "verification.yml").write_text(
            "code:\n"
            "  - name: tests\n"
            '    command: "ruff check specfuse"\n'
            '    narrow_command: "python3 -m unittest {selected_test_modules} -v"\n'
        )
        allow = sp.resolve_session_profile(self.dir).settings["permissions"]["allow"]
        self.assertEqual(allow.count("Bash(ruff check specfuse:*)"), 1)
        self.assertEqual(allow.count("Bash(python3 -m unittest:*)"), 1)

    def test_no_verification_yml_adds_nothing(self):
        allow = sp.resolve_session_profile(self.dir).settings["permissions"]["allow"]
        self.assertEqual(allow, DEFAULTS)


class MalformedProfileTest(_Dir):
    def _run(self, body):
        (self.dir / "agent-settings.json").write_text(body)
        (self.dir / "features").mkdir()
        calls, lines = [], []

        def runner(argv, check=False):
            calls.append(argv)
            return SimpleNamespace(returncode=0, stdout="[]", stderr="")

        summary = run_agent(
            specfuse_dir=self.dir, repo="acme/widget", runner=runner,
            providers=(), policy_path=str(self.dir / "agent-policy.yml"),
            features_root=self.dir / "features", clock=lambda: 0.0,
            reporter=lines.append,
        )
        return summary, calls, lines

    def _check(self, body):
        summary, calls, lines = self._run(body)
        self.assertEqual(calls, [])
        self.assertEqual(summary.items_attempted, 0)
        self.assertIn("agent-settings.json", summary.escalations[0].reason)
        self.assertTrue(any("agent-settings.json" in line for line in lines))

    def test_invalid_json(self):
        self._check("{not json")

    def test_allow_not_a_list(self):
        self._check('{"permissions": {"allow": "Read"}}')

    def test_allow_holds_a_non_string(self):
        # #3819: a list holding a number is not a list of strings.
        self._check('{"permissions": {"allow": ["Read", 1]}}')


class PackagedCopyTest(unittest.TestCase):
    def test_copy_identical_and_json(self):
        a = REPO_ROOT / ".specfuse" / "agent-settings.json.example"
        b = REPO_ROOT / "specfuse" / "loop" / "data" / "agent-settings.json.example"
        self.assertEqual(a.read_bytes(), b.read_bytes())
        json.loads(a.read_text())


if __name__ == "__main__":
    unittest.main()
