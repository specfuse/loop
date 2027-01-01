#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Dispatch order and selection formats for `specfuse.loop.oracle_reach`
(FEAT-LOOP-2026-0265/T02, GATE-01 clause 2)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from specfuse.loop import oracle_reach
from tests.test_oracle_reach_oracle import FID, build_feature

ORACLE_B = "python3 -m unittest tests.test_b_contract"
ORACLE_A = "python3 -m unittest tests.test_a_contract"
B_FILE = "tests/test_b_contract.py"
A_FILE = "tests/test_a_contract.py"


def _short(ids):
    return [i.split("/", 1)[1] for i in ids]


class DispatchOrderTest(unittest.TestCase):
    def _find(self, units, oracle=ORACLE_B, **kw):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp), units=units, oracle=oracle, **kw)
            return oracle_reach.oracle_reach_findings(feature)

    def test_file_the_second_root_produces_is_red_after_the_first_root(self):
        # A2 follows A in plan order but needs A, so the driver runs B in the
        # first wave, before A2: plan order would wrongly add A2 to red-after.
        found = self._find([
            ("A", "implementation", "draft", [], []),
            ("A2", "implementation", "draft", [], ["A"]),
            ("B", "implementation", "draft", [B_FILE], []),
            ("G1-CLOSE", "close", "draft", [], ["A2", "B"]),
        ])
        self.assertEqual([f.path for f in found], [B_FILE])
        self.assertEqual(_short(found[0].red_after), ["A"])
        self.assertEqual(_short(found[0].producers), ["B"])
        self.assertEqual(found[0].first_unit, f"{FID}/A")

    def test_file_the_first_root_produces_is_not_reported(self):
        found = self._find([
            ("A", "implementation", "draft", [A_FILE], []),
            ("B", "implementation", "draft", [], []),
            ("G1-CLOSE", "close", "draft", [], ["A", "B"]),
        ], oracle=ORACLE_A)
        self.assertEqual(found, [])

    def test_a_root_after_a_chains_second_unit_runs_in_the_first_wave(self):
        # Plan order C1, C2 (needs C1), R: the driver runs C1 and R before C2.
        found = self._find([
            ("C1", "implementation", "draft", [], []),
            ("C2", "implementation", "draft", [], ["C1"]),
            ("R", "implementation", "draft", [B_FILE], []),
            ("G1-CLOSE", "close", "draft", [], ["C2", "R"]),
        ])
        self.assertEqual(_short(found[0].red_after), ["C1"])

    def test_chain_producer_is_red_after_every_earlier_wave(self):
        found = self._find([
            ("C1", "implementation", "draft", [], []),
            ("C2", "implementation", "draft", [B_FILE], ["C1"]),
            ("R", "implementation", "draft", [], []),
            ("G1-CLOSE", "close", "draft", [], ["C2", "R"]),
        ])
        self.assertEqual(_short(found[0].red_after), ["C1", "R"])

    def test_done_producer_has_already_landed(self):
        found = self._find([
            ("A", "implementation", "done", [B_FILE], []),
            ("B", "implementation", "draft", [], []),
            ("G1-CLOSE", "close", "draft", [], ["A", "B"]),
        ])
        self.assertEqual(found, [])

    def test_done_unit_is_not_red_after_and_unblocks_dependents(self):
        found = self._find([
            ("A", "implementation", "done", [], []),
            ("B", "implementation", "draft", [], ["A"]),
            ("C", "implementation", "draft", [B_FILE], ["B"]),
            ("G1-CLOSE", "close", "draft", [], ["C"]),
        ])
        self.assertEqual(_short(found[0].red_after), ["B"])

    def test_blocked_human_and_abandoned_units_never_run(self):
        for status in ("blocked_human", "abandoned"):
            with self.subTest(status=status):
                found = self._find([
                    ("A", "implementation", "draft", [], []),
                    ("X", "implementation", status, [], []),
                    ("B", "implementation", "draft", [B_FILE], []),
                    ("D", "implementation", "draft", [], ["X"]),
                    ("G1-CLOSE", "close", "draft", [], ["A", "B", "D"]),
                ])
                # X never runs, so it is never red-after; its dependent D never
                # enters the order either.
                self.assertEqual(_short(found[0].red_after), ["A"])

    def test_producer_that_never_runs_leaves_the_file_red_after_every_unit_that_runs(self):
        for status in ("blocked_human", "abandoned"):
            with self.subTest(status=status):
                found = self._find([
                    ("A", "implementation", "draft", [], []),
                    ("B", "implementation", status, [B_FILE], []),
                    ("C", "implementation", "draft", [], ["A"]),
                    ("D", "implementation", "draft", [], ["B"]),
                    ("G1-CLOSE", "close", "draft", [], ["C"]),
                ])
                self.assertEqual(_short(found[0].red_after), ["A", "C"])

    def test_producer_downstream_of_a_blocked_unit_never_runs(self):
        found = self._find([
            ("A", "implementation", "draft", [], []),
            ("X", "implementation", "blocked_human", [], []),
            ("B", "implementation", "draft", [B_FILE], ["X"]),
            ("G1-CLOSE", "close", "draft", [], ["A", "B"]),
        ])
        self.assertEqual(_short(found[0].red_after), ["A"])

    def test_human_and_close_units_are_never_red_after(self):
        found = self._find([
            ("A", "implementation", "draft", [], []),
            ("H", "human", "draft", [], ["A"]),
            ("B", "implementation", "draft", [B_FILE], ["H"]),
            ("G1-CLOSE", "close", "draft", [], ["B"]),
        ])
        self.assertEqual(_short(found[0].red_after), ["A"])

    def test_in_progress_unit_counts_as_pending(self):
        found = self._find([
            ("A", "implementation", "in_progress", [], []),
            ("B", "implementation", "draft", [B_FILE], []),
            ("G1-CLOSE", "close", "draft", [], ["A", "B"]),
        ])
        self.assertEqual(_short(found[0].red_after), ["A"])


class SelectionFormatTest(unittest.TestCase):
    JAVA = "src/test/java/FooTest.java"

    def _units(self, produces):
        return [
            ("A", "implementation", "draft", [], []),
            ("B", "implementation", "draft", produces, []),
            ("G1-CLOSE", "close", "draft", [], ["A", "B"]),
        ]

    def _cfg(self, fmt, **extra):
        sel = {"format": fmt, "test_roots": ["src/test/"], **extra}
        return {"code": [{"name": "tests", "command": "mvn test",
                          "narrow_command": "mvn test {selected_test_modules}",
                          "narrow_selection": sel}]}

    def _find(self, produces, oracle, cfg):
        with tempfile.TemporaryDirectory() as tmp:
            feature = build_feature(Path(tmp), units=self._units(produces), oracle=oracle)
            return oracle_reach.oracle_reach_findings(feature, cfg)

    def test_glob_producer_matches_a_named_path(self):
        found = self._find(["tests/functional/*.py"],
                           "python3 -m pytest tests/functional/test_flow.py::test_a", {})
        self.assertEqual([f.path for f in found], ["tests/functional/test_flow.py"])
        self.assertEqual(_short(found[0].producers), ["B"])
        self.assertEqual(_short(found[0].red_after), ["A"])

    def test_glob_producer_does_not_match_another_directory(self):
        found = self._find(["tests/functional/*.py"],
                           "python3 -m pytest tests/other/test_flow.py", {})
        self.assertEqual(found, [])

    def test_class_name_format_matches_the_item_at_a_word_boundary(self):
        cfg = self._cfg("class_name")
        found = self._find([self.JAVA], "mvn test -Dtest=FooTest", cfg)
        self.assertEqual([f.path for f in found], [self.JAVA])
        self.assertEqual(found[0].reached_by, "FooTest")

    def test_class_name_format_does_not_match_a_longer_class(self):
        cfg = self._cfg("class_name")
        self.assertEqual(self._find([self.JAVA], "mvn test -Dtest=FooTestX", cfg), [])

    def test_path_format_matches_the_path_as_a_token(self):
        cfg = self._cfg("path", item_template="--spec {module}")
        found = self._find([self.JAVA], f"runner {self.JAVA}", cfg)
        self.assertEqual([f.path for f in found], [self.JAVA])

    def test_a_format_the_project_did_not_declare_is_not_mapped(self):
        # Default python_module format and the default `tests/` root: a Java
        # class is not reachable, so nothing is reported.
        self.assertEqual(self._find([self.JAVA], "mvn test -Dtest=FooTest", {}), [])

    def test_a_gate_whose_config_raises_is_skipped(self):
        cfg = {"code": [
            {"name": "bad", "command": "x", "narrow_selection": {"format": "nonsense"}},
            self._cfg("class_name")["code"][0],
        ]}
        found = self._find([self.JAVA], "mvn test -Dtest=FooTest", cfg)
        self.assertEqual([f.path for f in found], [self.JAVA])

    def test_configs_are_deduplicated(self):
        gate = self._cfg("class_name")["code"][0]
        confs = oracle_reach._selection_configs({"code": [gate, dict(gate, name="again")]})
        self.assertEqual(len(confs), 1)
        self.assertEqual(oracle_reach._selection_configs({})[0]["format"], "python_module")


if __name__ == "__main__":
    unittest.main()
