#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The `judged` event records what was trusted (FEAT-LOOP-2026-0261/T03)."""

from __future__ import annotations

import unittest
from unittest import mock

from tests._loop_loader import load_loop
import tests.test_judge_driver_oracle_conditions as cond

loop = load_loop()

_HEAD_KEYS = {
    "gate", "close_verdict", "close_model", "judge_verdict", "verdict",
    "lowered", "disagreed", "findings", "reason", "diff_base",
    "diff_base_source",
}


def _judge(oracle_env, settled=True, **kw):
    tmp, fd, wu, judge_key = cond._close(oracle_env, **kw)
    out = "```result\nverdict: met\n"
    if settled:
        out += "settled_by_driver_record: T01#1\n"
    out += "```"

    def runner(prompt, timeout=None):
        return out, {}

    with tmp, mock.patch.object(loop, "_working_tree_key", return_value=judge_key), \
            mock.patch.object(loop, "resolve_gate_start_sha", return_value=("abc", "gate")), \
            mock.patch.object(loop, "capture_gate_diff", return_value="d"):
        return loop.judge_close(wu, fd, fd, runner=runner)


class TrustedPayloadTest(unittest.TestCase):
    def test_trusted(self):
        p = _judge("macos_local")
        self.assertEqual({"trusted": True, "reason": None}, p["driver_oracle"])
        self.assertEqual(["T01#1"], p["settled_by_driver_record"])
        self.assertTrue(_HEAD_KEYS <= set(p))


class UntrustedPayloadTest(unittest.TestCase):
    def test_untrusted(self):
        for reason, kw in cond.UNTRUSTED.items():
            with self.subTest(reason=reason):
                p = _judge(settled=False, **kw)
                self.assertEqual({"trusted": False, "reason": reason},
                                 p["driver_oracle"])
                self.assertEqual([], p["settled_by_driver_record"])
                self.assertTrue(_HEAD_KEYS <= set(p))


class EarlyReturnUnchangedTest(unittest.TestCase):
    def _payload(self, plan, start):
        tmp, fd, wu, _ = cond._close("macos_local")
        with tmp:
            (fd / "PLAN.md").write_text(plan)
            with mock.patch.object(loop, "resolve_gate_start_sha", return_value=start):
                return loop.judge_close(wu, fd, fd, runner=lambda *a, **k: self.fail("ran"))

    def test_disabled(self):
        p = self._payload("---\nfeature_id: F\njudge_disabled: true\n---\n", ("abc", "g"))
        self.assertNotIn("driver_oracle", p)
        self.assertNotIn("settled_by_driver_record", p)
        self.assertEqual({"gate", "close_verdict", "close_model", "judge_verdict",
                          "verdict", "lowered", "disagreed", "findings", "reason"},
                         set(p))

    def test_no_start_sha(self):
        p = self._payload("---\nfeature_id: F\n---\n", (None, "no sha"))
        self.assertNotIn("driver_oracle", p)
        self.assertNotIn("settled_by_driver_record", p)
        self.assertEqual("no sha", p["reason"])


if __name__ == "__main__":
    unittest.main()
