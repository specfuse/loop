#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0266/T04 — the close and the judge are told what the driver
ran at this tree.

A terminal close's prompt carries the broad-run and close-suite records the
driver holds for the current tree and is told to cite them rather than re-run
them; the judge prompt carries the same facts when handed them.
"""

from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop.judge import build_judge_bundle, render_judge_prompt
from tests._loop_loader import load_loop
from tests.test_close_profile_readers import FEATURE, _close_wu, _write_feature
from tests.test_judge_module import DIFF_TEXT, RETRO_MD, _feature_dir

loop = load_loop()

TREE = "tree-abc"
RAN_AT = "2026-12-29T10:00:00+00:00"
CFG = {"code": [
    {"name": "tests", "command": "true"},
    {"name": "functional", "command": "true", "tier": "close"},
]}
NO_CLOSE_CFG = {"code": [{"name": "tests", "command": "true"}]}


def _event(fdir: Path, event_type: str, tree: str, gate_set: str) -> None:
    with (fdir / "events.jsonl").open("a") as fh:
        fh.write(json.dumps({
            "event_type": event_type, "correlation_id": FEATURE,
            "timestamp": RAN_AT,
            "payload": {"gate": 1, "tree": tree, "gate_set": gate_set,
                        "ok": True},
        }) + "\n")


class ClosePromptSectionTest(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fdir = Path(self._tmp.name) / "feature"
        patcher = mock.patch.object(loop, "_reuse_tree_key", return_value=TREE)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _records(self, cfg, *, broad_event, close_event, tree=TREE):
        gate = self.fdir / "GATE-01.md"
        broad_set = loop._reuse_gate_set_digest(cfg, "broad")
        close_set = loop._reuse_gate_set_digest(cfg, "close")
        loop.write_gate_broad_run(gate, tree, RAN_AT, True, [], broad_set, 1)
        loop.write_gate_close_suite(gate, tree, RAN_AT, True, [], 1, close_set)
        _event(self.fdir, broad_event, tree, broad_set)
        _event(self.fdir, close_event, tree, close_set)

    def _prepare(self, wu, cfg) -> str:
        outcome = {"halted": False, "oracle_results": []}
        with mock.patch("specfuse.loop.prerun.run_pre_dispatch",
                        return_value=outcome), \
                mock.patch("specfuse.loop.prerun_capture.format_oracle_capture",
                           return_value=""):
            loop.prepare_unit_dispatch(wu, self.fdir, cfg)
        return wu.body

    def _section(self, body: str) -> str:
        self.assertIn("## Driver verification at this tree", body)
        # Bound the section at the next heading: later sections (e.g. the
        # close's `## Recorded cost`, FEAT-LOOP-2026-0271/T04) carry bullets too.
        rest = body.split("## Driver verification at this tree", 1)[1]
        return rest.split("\n## ", 1)[0]

    def test_terminal_close_prompt_names_both_records(self):
        _write_feature(self.fdir, initiative=None)
        self._records(CFG, broad_event="broad_run_result",
                      close_event="close_suite_reused")
        section = self._section(self._prepare(_close_wu(self.fdir), CFG))
        broad, close = [ln for ln in section.splitlines()
                        if ln.startswith("- ")]
        self.assertIn("Broad run (`tests`)", broad)
        self.assertIn("fresh", broad)
        self.assertNotIn("reused", broad)
        self.assertIn("Close suite (`functional`)", close)
        self.assertIn("reused", close)
        for line in (broad, close):
            self.assertIn(RAN_AT, line)
            self.assertIn("ok: true", line)
        self.assertIn("Do not re-run", section)
        self.assertIn("`## Measurements`", section)

    def test_light_profile_close_gets_the_section_too(self):
        _write_feature(self.fdir, initiative="INIT-2026-0001")
        self._records(CFG, broad_event="broad_run_reused",
                      close_event="close_suite_result")
        body = self._prepare(_close_wu(self.fdir), CFG)
        self.assertIn("## Close profile", body)
        section = self._section(body)
        broad, close = [ln for ln in section.splitlines()
                        if ln.startswith("- ")]
        self.assertIn("reused", broad)
        self.assertIn("fresh", close)
        self.assertIn("Do not re-run", section)

    def test_record_for_another_tree_does_not_cover_this_one(self):
        _write_feature(self.fdir, initiative=None)
        self._records(CFG, broad_event="broad_run_result",
                      close_event="close_suite_result", tree="other-tree")
        section = self._section(self._prepare(_close_wu(self.fdir), CFG))
        self.assertEqual(section.count("does not cover this tree"), 2, section)

    def test_no_close_gate_says_none_declared(self):
        _write_feature(self.fdir, initiative=None)
        self._records(NO_CLOSE_CFG, broad_event="broad_run_result",
                      close_event="close_suite_result")
        section = self._section(
            self._prepare(_close_wu(self.fdir), NO_CLOSE_CFG))
        close = [ln for ln in section.splitlines()
                 if ln.startswith("- Close suite")]
        self.assertEqual(len(close), 1)
        self.assertIn("none declared", close[0])

    def test_intermediate_and_implementation_units_get_no_section(self):
        _write_feature(self.fdir, initiative=None, close_type="close-intermediate")
        self._records(CFG, broad_event="broad_run_result",
                      close_event="close_suite_result")
        for wu_type in ("close-intermediate", "implementation"):
            body = self._prepare(_close_wu(self.fdir, wu_type), CFG)
            self.assertNotIn("Driver verification at this tree", body, wu_type)


class JudgeBundleTest(unittest.TestCase):

    RUNS = ("- Broad run (`tests`): fresh, ran_at 2026-12-29T10:00:00+00:00, "
            "ok: true.")

    def _prompt(self, **kwargs) -> str:
        with tempfile.TemporaryDirectory() as tmp:
            d = _feature_dir(tmp)
            return render_judge_prompt(build_judge_bundle(
                d, 1, diff_text=DIFF_TEXT, measurements=RETRO_MD, **kwargs))

    def test_prompt_carries_the_section_when_records_are_passed(self):
        prompt = self._prompt(verification_runs=self.RUNS)
        self.assertIn("## The driver's verification runs", prompt)
        self.assertIn(self.RUNS, prompt)
        self.assertLess(prompt.index("## The driver's verification runs"),
                        prompt.index("## Your answer"))

    def test_prompt_without_records_equals_the_plain_render(self):
        plain = self._prompt()
        self.assertEqual(plain, self._prompt(verification_runs=None))
        self.assertNotIn("verification runs", plain)

    def test_section_adds_no_numbered_rule(self):
        import re
        rules = lambda p: re.findall(r"^\d+\. ", p, re.M)  # noqa: E731
        self.assertEqual(rules(self._prompt()),
                         rules(self._prompt(verification_runs=self.RUNS)))


if __name__ == "__main__":
    unittest.main()


class MissingGateFileTest(unittest.TestCase):
    """A prompt or judge bundle built where the gate file does not exist (the
    judge's own tests build one from a bare feature folder) reports no record;
    it does not raise FileNotFoundError."""

    def test_missing_gate_file_reports_no_record(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp)
            with mock.patch.object(loop, "_reuse_tree_key", return_value=TREE):
                lines = loop._verification_record_lines(fdir, 1, CFG)
        self.assertEqual(lines, [
            "- Broad run (`tests`): no record at this gate.",
            "- Close suite (`functional`): no record at this gate.",
        ])
