# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Denied calls are listed in the run summary (FEAT-LOOP-2026-0259/T04)."""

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

from specfuse.agent import invoke
from specfuse.agent.run import (
    ActionItem,
    ActionOutcome,
    STATUS_COMPLETED,
    run_agent,
)
from specfuse.loop import loop as loop_mod
from specfuse.loop import session_profile as sp

_BASH = {"tool_name": "Bash", "tool_use_id": "t1",
         "tool_input": {"command": "curl -s https://x"}}
_WRITE = {"tool_name": "Write", "tool_use_id": "t2",
          "tool_input": {"file_path": "/etc/hosts", "content": "x"}}


def _envelope(denials=None):
    data = {
        "result": "ok",
        "total_cost_usd": 0.5,
        "usage": {"input_tokens": 1, "output_tokens": 2,
                  "cache_read_input_tokens": 3, "cache_creation_input_tokens": 4},
    }
    if denials is not None:
        data["permission_denials"] = denials
    return json.dumps(data)


class DenialLabelTest(unittest.TestCase):
    def test_bash_uses_first_word(self):
        self.assertEqual(sp.denial_labels([_BASH]), ["Bash(curl)"])

    def test_write_uses_file_path(self):
        self.assertEqual(sp.denial_labels([_WRITE]), ["Write(/etc/hosts)"])

    def test_unknown_tool_without_input_is_its_name(self):
        self.assertEqual(sp.denial_labels([{"tool_name": "WebFetch"}]), ["WebFetch"])

    def test_path_key_used(self):
        self.assertEqual(
            sp.denial_labels([{"tool_name": "Glob", "tool_input": {"path": "/x"}}]),
            ["Glob(/x)"],
        )


class ParsersCarryDenialsTest(unittest.TestCase):
    def test_both_parsers_carry_labels(self):
        raw = _envelope([_BASH, _WRITE])
        for parse in (invoke._parse_envelope, loop_mod.parse_claude_json_output):
            _, usage = parse(raw)
            self.assertEqual(usage["permission_denials"], ["Bash(curl)", "Write(/etc/hosts)"])
            self.assertEqual(usage["cost_usd"], 0.5)
            self.assertEqual(usage["input_tokens"], 1)

    def test_no_denials_leaves_usage_unchanged(self):
        expected = {"cost_usd": 0.5, "input_tokens": 1, "output_tokens": 2,
                    "cache_read_input_tokens": 3, "cache_creation_input_tokens": 4}
        for denials in (None, []):
            raw = _envelope(denials)
            for parse in (invoke._parse_envelope, loop_mod.parse_claude_json_output):
                self.assertEqual(parse(raw)[1], expected)

    def test_collector_inactive_outside_run(self):
        sp.drain_denials()
        invoke._parse_envelope(_envelope([_BASH]))
        self.assertEqual(sp.drain_denials(), {})


class _DenyProvider:
    def __init__(self, envelopes):
        self.envelopes = envelopes
        self.done = False

    def advertise(self, snapshot):
        if self.done:
            return ()
        return (ActionItem(item_id="x-1", kind="bug", summary="x"),)

    def execute(self, item):
        self.done = True
        for raw in self.envelopes:
            invoke._parse_envelope(raw)
        return ActionOutcome(status=STATUS_COMPLETED, detail="ok")

    def reconcile(self, item, outcome):
        pass


def _runner(argv, check=False):
    return SimpleNamespace(returncode=0, stdout="[]", stderr="")


def _run(envelopes):
    with tempfile.TemporaryDirectory() as tmp:
        specfuse_dir = Path(tmp) / ".specfuse"
        specfuse_dir.mkdir()
        features_root = specfuse_dir / "features"
        features_root.mkdir()
        lines = []
        summary = run_agent(
            specfuse_dir=specfuse_dir,
            repo="acme/widget",
            runner=_runner,
            providers=(_DenyProvider(envelopes),),
            policy_path=str(specfuse_dir / "agent-policy.yml"),
            features_root=features_root,
            clock=lambda: 0.0,
            reporter=lines.append,
        )
    return summary, lines


class SummaryListsDenialsTest(unittest.TestCase):
    def test_denials_listed_most_frequent_first(self):
        _, lines = _run([_envelope([_BASH, _WRITE]), _envelope([_BASH])])
        self.assertIn("denied tool calls:", lines)
        bash = lines.index("  Bash(curl) ×2")
        write = lines.index("  Write(/etc/hosts) ×1")
        self.assertLess(bash, write)
        self.assertTrue(any(".specfuse/agent-settings.json" in ln for ln in lines))
        self.assertEqual(sp.drain_denials(), {})

    def test_summary_object_and_format_carry_denials(self):
        from specfuse.agent.run import _format_summary

        summary, _ = _run([_envelope([_BASH])])
        self.assertEqual(summary.denied_calls, (("Bash(curl)", 1),))
        self.assertIn("  Bash(curl) ×1", _format_summary(summary))

    def test_no_denials_no_section(self):
        summary, lines = _run([_envelope([])])
        self.assertFalse(any("denied tool calls:" in ln for ln in lines))
        self.assertEqual(summary.denied_calls, ())
        self.assertEqual(sp.drain_denials(), {})


if __name__ == "__main__":
    unittest.main()
