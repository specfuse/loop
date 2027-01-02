#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3851 — the terminal judge takes the driver's passing record for a long
suite instead of re-running it.

A consumer's close suite took close to an hour; the judge, told to "reproduce
any of them yourself", started it, hit its 1800 s budget and left the close
unjudged. Operator decision: when the driver ran a suite at the judged tree,
it passed, and it took longer than half the judge's time budget, the judge
takes that run as the evidence and lists the criteria it settles on the
existing `settled_by_driver_record:` line — the driver-oracle rule's shape.

Drives `judge_close` — the driver's one call that builds the judge bundle —
with `run_judge_session` stubbed to capture the prompt, over a real gate file
carrying `close_suite:` / `broad_run:` records.
"""

from __future__ import annotations

import re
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
LONG = loop.JUDGE_TIMEOUT_SECONDS / 2 + 2700  # 3600 s with a 30 min budget
RULE_MARK = "longer than half of your"


class _Feature:
    """A feature folder with one gate file and a terminal close WU."""

    def __init__(self, test: unittest.TestCase):
        tmp = tempfile.TemporaryDirectory()
        test.addCleanup(tmp.cleanup)
        self.fdir = Path(tmp.name)
        (self.fdir / "PLAN.md").write_text(
            "---\nfeature_id: FEAT-2026-9999\n---\n")
        self.gate = self.fdir / "GATE-01.md"
        self.gate.write_text("---\nstatus: open\n---\n\n# Gate 1\n")
        wu_file = self.fdir / "WU-90-close.md"
        wu_file.write_text(f"---\nid: {WU_ID}\nverdict: met\n---\n")
        self.wu = SimpleNamespace(file=wu_file, wu_id=WU_ID, verdict="met",
                                  last_gate_results=[])

    def close_suite(self, *, ok=True, duration=LONG, tree=TREE):
        loop.write_gate_close_suite(
            self.gate, tree, RAN_AT, ok, [], duration,
            loop._reuse_gate_set_digest(CFG, "close"))

    def broad_run(self, *, ok=True, duration=1, tree=TREE):
        loop.write_gate_broad_run(
            self.gate, tree, RAN_AT, ok, [],
            loop._reuse_gate_set_digest(CFG, "broad"), duration)

    def _patches(self):
        return (
            mock.patch.object(loop, "_reuse_tree_key", return_value=TREE),
            mock.patch.object(loop, "_working_tree_key", return_value="K"),
            mock.patch.object(loop, "resolve_gate_start_sha",
                              return_value=("abc", "gate")),
            mock.patch.object(loop, "capture_gate_diff", return_value="d"),
        )

    def judge(self, answer="```result\nverdict: met\n```"):
        """Return (prompt the judge was given, the `judged` payload)."""
        seen: list[str] = []

        def fake_session(prompt, timeout=None):
            seen.append(prompt)
            return answer, {}

        p1, p2, p3, p4 = self._patches()
        with mock.patch.object(loop, "run_judge_session", fake_session), \
             p1, p2, p3, p4:
            payload = loop.judge_close(self.wu, self.fdir, self.fdir, cfg=CFG)
        assert len(seen) == 1, seen
        return seen[0], payload

    def todays_prompt(self):
        """The prompt as the judge got it before #3851: the same bundle, with
        the plain verification-record lines and nothing else."""
        p1, _p2, _p3, _p4 = self._patches()
        with p1:
            runs = "\n".join(loop._verification_record_lines(self.fdir, 1, CFG))
        return loop.render_judge_prompt(loop.build_judge_bundle(
            self.fdir, 1, diff_text="d", verification_runs=runs))


def _rules(prompt: str) -> list[str]:
    return re.findall(r"^(\d+)\. ", prompt, re.M)


def _rule_line(prompt: str) -> str:
    """The one numbered rule line carrying the long-suite wording."""
    return next(line for line in prompt.splitlines()
                if RULE_MARK in line and re.match(r"\d+\. ", line))


class LongGreenRecordSettlesTest(unittest.TestCase):

    def test_long_green_close_suite_gets_the_rule_and_names_the_suite(self):
        f = _Feature(self)
        f.broad_run()
        f.close_suite()
        prompt, _ = f.judge()
        self.assertIn(RULE_MARK, prompt)
        rule = _rule_line(prompt)
        self.assertTrue(rule.startswith("7. "), rule)
        self.assertIn("Close suite (`functional`", rule)
        self.assertIn("settled_by_driver_record:", rule)
        self.assertIn("do not re-run it", rule)
        self.assertNotIn("Broad run", rule)  # 1 s broad run: re-run as today
        self.assertEqual(["1", "2", "3", "4", "5", "6", "7"], _rules(prompt))
        # The record's line says how long the run took; the short one does not.
        self.assertIn(
            f"- Close suite (`functional`): recorded, ran_at {RAN_AT}, "
            f"ok: true, took {LONG:.0f}s.", prompt)
        self.assertIn(
            f"- Broad run (`tests`): recorded, ran_at {RAN_AT}, ok: true.",
            prompt)

    def test_long_green_broad_run_qualifies_too(self):
        f = _Feature(self)
        f.broad_run(duration=LONG)
        prompt, _ = f.judge()
        rule = _rule_line(prompt)
        self.assertIn("Broad run (`tests`", rule)

    def test_settled_line_citing_the_suite_is_accepted(self):
        f = _Feature(self)
        f.close_suite()
        _, payload = f.judge(
            "```result\nverdict: met\nsettled_by_driver_record: T02#1, T03#2\n```")
        self.assertEqual("met", payload["judge_verdict"])
        self.assertEqual(["T02#1", "T03#2"], payload["settled_by_driver_record"])

    def test_numbered_after_the_driver_oracle_rule(self):
        with tempfile.TemporaryDirectory() as tmp:
            prompt = loop.render_judge_prompt(loop.build_judge_bundle(
                Path(tmp), 1, diff_text="d",
                driver_oracle=loop.DriverOracleRecord(
                    command="make e2e", exit_code=0,
                    oracle_env="linux_docker", tree_key="K"),
                verification_runs="- Close suite (`functional`): fresh.",
                long_suite_runs=(loop.LongSuiteRecord(
                    "Close suite (`functional`)", LONG,
                    loop.JUDGE_TIMEOUT_SECONDS),),
            ))
        self.assertEqual([str(n) for n in range(1, 9)], _rules(prompt))
        self.assertTrue(_rule_line(prompt).startswith("8. "))


class NoQualifyingRecordIsUnchangedTest(unittest.TestCase):
    """A red record, a short one, one at another tree, or one without a
    duration never qualifies: the prompt is byte-identical to today's."""

    def _assert_unchanged(self, f: _Feature):
        prompt, _ = f.judge()
        self.assertNotIn(RULE_MARK, prompt)
        self.assertNotIn("settled_by_driver_record", prompt)
        self.assertNotIn("took ", prompt)
        self.assertEqual(f.todays_prompt(), prompt)

    def test_red_long_record(self):
        f = _Feature(self)
        f.close_suite(ok=False)
        self._assert_unchanged(f)

    def test_short_record(self):
        f = _Feature(self)
        f.close_suite(duration=loop.JUDGE_TIMEOUT_SECONDS / 2)  # not above
        self._assert_unchanged(f)

    def test_record_at_another_tree(self):
        f = _Feature(self)
        f.close_suite(tree="tree-other")
        self._assert_unchanged(f)

    def test_record_without_duration(self):
        f = _Feature(self)
        f.close_suite()
        text = f.gate.read_text()
        self.assertIn("duration_seconds:", text)
        f.gate.write_text(re.sub(r"(?m)^  duration_seconds: .*\n", "", text))
        self._assert_unchanged(f)

    def test_no_record_at_all(self):
        self._assert_unchanged(_Feature(self))


if __name__ == "__main__":  # pragma: no cover
    unittest.main()
