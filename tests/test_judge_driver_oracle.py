#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A passing live oracle reaches the judge as evidence (FEAT-LOOP-2026-0261/T01)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from specfuse.loop import judge
from tests._loop_loader import load_loop

loop = load_loop()

_FIELDS = dict(
    gate_number=1,
    definition_of_done="- it works",
    criteria=[],
    diff_text="diff body",
    measurements="- 3 passed",
    produces_dropped="",
)
_RECORD = judge.DriverOracleRecord(
    command="bash scripts/live-oracle.sh", exit_code=0,
    oracle_env="macos_local", tree_key="abc:def")


class RecordInPromptTest(unittest.TestCase):
    def test_record_rendered(self):
        prompt = judge.render_judge_prompt(
            judge.JudgeBundle(**_FIELDS, driver_oracle=_RECORD))
        for needle in ("bash scripts/live-oracle.sh", "exit 0", "macos_local",
                       "abc:def", "take that run as the evidence",
                       "settled_by_driver_record:",
                       "The driver's own feature_oracle run"):
            self.assertIn(needle, prompt)


class NoRecordPromptUnchangedTest(unittest.TestCase):
    def test_no_record_matches_head_rendering(self):
        with_none = judge.render_judge_prompt(judge.JudgeBundle(**_FIELDS))
        with_rec = judge.render_judge_prompt(
            judge.JudgeBundle(**_FIELDS, driver_oracle=_RECORD))
        self.assertNotIn("settled_by_driver_record", with_none)
        self.assertNotIn("feature_oracle run", with_none)
        self.assertIn("## Gate diff\n\n```\ndiff body\n```\n\n## Measurements", with_none)
        # Removing the two inserted blocks from the record prompt gives HEAD's text.
        stripped = with_rec.replace(judge._render_driver_oracle_rule(_RECORD), "", 1)
        stripped = stripped.replace(
            judge._render_driver_oracle_section(_RECORD), "", 1)
        self.assertEqual(with_none, stripped)


class JudgeCloseCarriesRecordTest(unittest.TestCase):
    def test_prompt_contains_record(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        fd = Path(tmp.name)
        (fd / "PLAN.md").write_text("---\nfeature_id: FEAT-2026-9999\n---\n")
        (fd / "GATE-01.md").write_text(
            "---\noracle_env: macos_local\nfeature_oracle: bash o.sh\n---\n")
        wu_file = fd / "WU-90-close.md"
        wu_file.write_text("---\nid: X/G1-CLOSE\nverdict: met\n---\n")
        wu = SimpleNamespace(
            file=wu_file, wu_id="X/G1-CLOSE", verdict="met",
            last_gate_results=[{"name": "feature_oracle", "ok": True,
                                "command": "bash o.sh", "exit_code": 0,
                                "tree_key": "K"}])
        seen = []

        def runner(prompt, timeout=None):
            seen.append(prompt)
            return "```result\nverdict: met\n```", {}

        with mock.patch.object(loop, "_working_tree_key", return_value="K"), \
             mock.patch.object(loop, "resolve_gate_start_sha",
                               return_value=("abc", "gate")), \
             mock.patch.object(loop, "capture_gate_diff", return_value="d"):
            loop.judge_close(wu, fd, fd, runner=runner)
        self.assertEqual(1, len(seen))
        self.assertIn("bash o.sh", seen[0])
        self.assertIn("macos_local", seen[0])
        self.assertIn("settled_by_driver_record:", seen[0])


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
