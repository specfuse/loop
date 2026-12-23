# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The gate's own `feature_oracle` is allowed under an agent-run profile (#3816).

A gate's oracle lives in `GATE-NN.md`, not in `verification.yml`, so the
profile `resolve_session_profile` builds does not allow it. The driver adds it
for the gate it is about to work, so the judge (and a unit checking itself)
can re-run it under `dontAsk`.
"""

from __future__ import annotations

import json
import os
import sys
import unittest
from unittest.mock import patch

from tests._loop_loader import REPO_ROOT

if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from specfuse.loop import session_profile
from specfuse.loop.session_profile import MODE_ENV, SETTINGS_ENV

_SETTINGS = {"permissions": {"allow": ["Read", "Bash(git:*)"]}}


def _active_env():
    return {MODE_ENV: "dontAsk", SETTINGS_ENV: json.dumps(_SETTINGS)}


def _allow(env):
    return json.loads(env[SETTINGS_ENV])["permissions"]["allow"]


class AllowGateOracleTest(unittest.TestCase):
    def test_oracle_rule_added_when_profile_active(self):
        with patch.dict(os.environ, _active_env(), clear=False):
            session_profile.allow_gate_oracle("bash scripts/e2e.sh")
            self.assertIn("Bash(bash scripts/e2e.sh:*)", _allow(os.environ))
            self.assertIn("Read", _allow(os.environ))
            argv = session_profile.session_argv()
            settings = json.loads(argv[argv.index("--settings") + 1])
            self.assertIn("Bash(bash scripts/e2e.sh:*)", settings["permissions"]["allow"])

    def test_added_once(self):
        with patch.dict(os.environ, _active_env(), clear=False):
            session_profile.allow_gate_oracle("bash scripts/e2e.sh")
            session_profile.allow_gate_oracle("bash scripts/e2e.sh")
            self.assertEqual(
                1, _allow(os.environ).count("Bash(bash scripts/e2e.sh:*)"))

    def test_no_profile_no_change(self):
        env = {k: v for k, v in os.environ.items() if k not in (MODE_ENV, SETTINGS_ENV)}
        with patch.dict(os.environ, env, clear=True):
            session_profile.allow_gate_oracle("bash scripts/e2e.sh")
            self.assertNotIn(SETTINGS_ENV, os.environ)
            self.assertEqual([], session_profile.session_argv())

    def test_empty_or_missing_oracle_no_change(self):
        for oracle in (None, "", "   "):
            with self.subTest(oracle=oracle), \
                    patch.dict(os.environ, _active_env(), clear=False):
                session_profile.allow_gate_oracle(oracle)
                self.assertEqual(_SETTINGS["permissions"]["allow"], _allow(os.environ))


class DriverAllowsGateOracleTest(unittest.TestCase):
    """The driver's `run()` calls `allow_gate_oracle` with the gate it works."""

    def test_run_wires_the_gate_oracle(self):
        import inspect

        from specfuse.loop import loop

        source = inspect.getsource(loop.run)
        self.assertIn("allow_gate_oracle(", source)
        self.assertIn("read_gate_feature_oracle(", source)


if __name__ == "__main__":
    unittest.main()
