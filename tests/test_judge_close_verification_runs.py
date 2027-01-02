#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3957 — the judge the driver dispatches is handed the verification records
(FEAT-LOOP-2026-0266, clause 6).

Criterion: "The judge's bundle carries the same facts under `## The driver's
verification runs`". `JudgeBundleTest` in `test_close_suite_told` builds the
bundle itself; this drives `judge_close` — the driver's one call that builds
the bundle — with `run_judge_session` stubbed to capture the prompt and a gate
file carrying a `broad_run:` record, so dropping `verification_runs=` at that
call turns it red.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

from tests._loop_loader import load_loop

loop = load_loop()

TREE = "tree-abc"
RAN_AT = "2026-12-29T10:00:00+00:00"
CFG = {"code": [
    {"name": "tests", "command": "true"},
    {"name": "functional", "command": "true", "tier": "close"},
]}
WU_ID = "FEAT-2026-9999/G1-CLOSE"


class JudgeCloseCarriesVerificationRunsTest(unittest.TestCase):

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.fdir = Path(tmp.name)
        (self.fdir / "PLAN.md").write_text(
            "---\nfeature_id: FEAT-2026-9999\n---\n")
        gate = self.fdir / "GATE-01.md"
        gate.write_text("---\nstatus: open\n---\n\n# Gate 1\n")
        broad_set = loop._reuse_gate_set_digest(CFG, "broad")
        loop.write_gate_broad_run(gate, TREE, RAN_AT, True, [], broad_set, 1)
        with (self.fdir / "events.jsonl").open("a") as fh:
            fh.write(json.dumps({
                "event_type": "broad_run_result",
                "correlation_id": "FEAT-2026-9999",
                "timestamp": RAN_AT,
                "payload": {"gate": 1, "tree": TREE, "gate_set": broad_set,
                            "ok": True},
            }) + "\n")
        wu_file = self.fdir / "WU-90-close.md"
        wu_file.write_text(f"---\nid: {WU_ID}\nverdict: met\n---\n")
        self.wu = SimpleNamespace(file=wu_file, wu_id=WU_ID, verdict="met",
                                  last_gate_results=[])

    def _dispatch(self) -> list[str]:
        seen: list[str] = []

        def fake_session(prompt, timeout=None):
            seen.append(prompt)
            return "```result\nverdict: met\n```", {}

        with mock.patch.object(loop, "run_judge_session", fake_session), \
             mock.patch.object(loop, "_reuse_tree_key", return_value=TREE), \
             mock.patch.object(loop, "_working_tree_key", return_value="K"), \
             mock.patch.object(loop, "resolve_gate_start_sha",
                               return_value=("abc", "gate")), \
             mock.patch.object(loop, "capture_gate_diff", return_value="d"):
            loop.judge_close(self.wu, self.fdir, self.fdir, cfg=CFG)
        return seen

    def test_dispatched_prompt_carries_the_broad_run_record(self):
        seen = self._dispatch()
        self.assertEqual(1, len(seen))
        prompt = seen[0]
        self.assertIn("## The driver's verification runs", prompt)
        self.assertIn(
            f"- Broad run (`tests`): fresh, ran_at {RAN_AT}, ok: true.", prompt)
        self.assertIn(
            "- Close suite (`functional`): no record at this gate.", prompt)
        self.assertLess(prompt.index("## The driver's verification runs"),
                        prompt.index("## Your answer"))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
