#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Python source scan for `specfuse.loop.oracle_reach`
(FEAT-LOOP-2026-0265/T03, GATE-01 clause 3)."""

from __future__ import annotations

import tempfile
import textwrap
import unittest
from pathlib import Path

from specfuse.loop import oracle_reach
from tests.test_oracle_reach_oracle import build_feature

ORACLE = "python3 -m unittest tests.test_flow_oracle"
ORACLE_FILE = "tests/test_flow_oracle.py"


def _units(*produced, first_produces=()):
    return [
        ("T01", "implementation", "draft", list(first_produces)),
        ("T02", "implementation", "draft", list(produced)),
        ("G1-CLOSE", "close", "draft", []),
    ]


class SourceScanTest(unittest.TestCase):
    def _scan(self, source, *, produced=("app/flow.py",), oracle=ORACLE,
              files=None, units=None, existing=()):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature = build_feature(
                root, oracle=oracle, units=units or _units(*produced),
                existing=existing)
            for rel, text in ({ORACLE_FILE: source, **(files or {})}).items():
                path = root / rel
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(textwrap.dedent(text))
            return oracle_reach.oracle_reach_findings(feature)

    def test_module_level_import_of_a_later_units_module_warns(self):
        found = self._scan("""\
            import unittest
            import app.flow
            """)
        self.assertEqual([f.path for f in found], ["app/flow.py"])
        self.assertTrue(found[0].definite)
        self.assertEqual(found[0].reached_by, f"{ORACLE_FILE}:2 imports app.flow")
        self.assertEqual([r.split("/")[-1] for r in found[0].red_after], ["T01"])
        self.assertEqual([p.split("/")[-1] for p in found[0].producers], ["T02"])

    def test_from_import_of_an_absent_module_is_definite(self):
        found = self._scan("from app.flow import run\n")
        self.assertEqual([f.path for f in found], ["app/flow.py"])
        self.assertTrue(found[0].definite)

    def test_from_import_of_a_submodule_is_definite(self):
        found = self._scan("from app import flow\n", existing=("app/__init__.py",))
        self.assertEqual([f.path for f in found], ["app/flow.py"])
        self.assertEqual(found[0].reached_by, f"{ORACLE_FILE}:1 imports app.flow")

    def test_package_init_form_is_resolved(self):
        found = self._scan("import app.flow\n", produced=("app/flow/__init__.py",))
        self.assertEqual([f.path for f in found], ["app/flow/__init__.py"])

    def test_relative_import_resolves_against_the_files_package(self):
        found = self._scan(
            "from . import helper\nfrom .sibling import x\nfrom ..top import y\n",
            produced=("tests/helper.py", "tests/sibling.py", "top.py"))
        self.assertEqual(
            sorted(f.path for f in found),
            ["tests/helper.py", "tests/sibling.py", "top.py"])
        by_path = {f.path: f for f in found}
        self.assertEqual(by_path["tests/helper.py"].reached_by,
                         f"{ORACLE_FILE}:1 imports .helper")
        self.assertEqual(by_path["top.py"].reached_by,
                         f"{ORACLE_FILE}:3 imports ..top")
        self.assertTrue(all(f.definite for f in found))

    def test_import_under_top_level_try_or_if_is_reported(self):
        found = self._scan("""\
            try:
                import app.flow
            except ImportError:
                pass
            if True:
                import app.other
            """, produced=("app/flow.py", "app/other.py"))
        self.assertEqual(sorted(f.path for f in found), ["app/flow.py", "app/other.py"])

    def test_import_inside_a_function_or_class_is_not_reported(self):
        found = self._scan("""\
            import unittest

            def helper():
                import app.flow

            class T(unittest.TestCase):
                import app.other

                @unittest.skip("T02 fills it")
                def test_a(self):
                    from app.flow import run
            """, produced=("app/flow.py", "app/other.py"))
        self.assertEqual(found, [])

    def test_third_party_import_is_not_reported(self):
        found = self._scan("import yaml\nimport os\nfrom requests import get\n")
        self.assertEqual(found, [])

    def test_existing_module_is_not_reported(self):
        found = self._scan("import app.flow\n", existing=("app/flow.py",))
        self.assertEqual(found, [])

    def test_missing_top_level_class_on_a_dotted_target_is_definite(self):
        found = self._scan(
            "import unittest\n\nclass OldCase(unittest.TestCase):\n    pass\n",
            oracle=f"{ORACLE}.NewCase",
            units=_units(ORACLE_FILE))
        self.assertEqual([f.path for f in found], [ORACLE_FILE])
        self.assertTrue(found[0].definite)
        self.assertEqual(found[0].reached_by, "tests.test_flow_oracle.NewCase")
        self.assertEqual([r.split("/")[-1] for r in found[0].red_after], ["T01"])
        self.assertEqual([p.split("/")[-1] for p in found[0].producers], ["T02"])

    def test_dotted_target_naming_a_defined_class_is_not_reported(self):
        found = self._scan(
            "import unittest\n\nclass OldCase(unittest.TestCase):\n    def test_a(self):\n"
            "        pass\n",
            oracle=f"{ORACLE}.OldCase.test_a",
            units=_units(ORACLE_FILE))
        self.assertEqual(found, [])

    def test_missing_class_with_no_pending_producer_is_not_reported(self):
        found = self._scan(
            "class OldCase:\n    pass\n", oracle=f"{ORACLE}.NewCase",
            units=_units("other.py"))
        self.assertEqual(found, [])

    def test_string_literal_path_is_probable(self):
        found = self._scan(
            "from pathlib import Path\n\n"
            "def test():\n    assert Path('docs/guide.md').exists()\n",
            produced=("docs/guide.md",))
        self.assertEqual([f.path for f in found], ["docs/guide.md"])
        self.assertFalse(found[0].definite)
        self.assertIn("(probable)", oracle_reach.format_finding(found[0]))

    def test_definite_wins_over_probable_for_one_path(self):
        found = self._scan(
            "import app.flow\nPATH = 'app/flow.py'\n")
        self.assertEqual([f.path for f in found], ["app/flow.py"])
        self.assertTrue(found[0].definite)

    def test_command_token_and_import_merge_into_one_finding(self):
        found = self._scan(
            "import app.flow\n", oracle=f"{ORACLE} app/flow.py")
        self.assertEqual([f.path for f in found], ["app/flow.py"])
        self.assertTrue(found[0].definite)

    def test_syntax_error_file_is_skipped_and_the_rest_reported(self):
        found = self._scan(
            "def broken(:\n",
            oracle=f"{ORACLE} tests.test_second_oracle",
            files={"tests/test_second_oracle.py": "import app.flow\n"})
        self.assertEqual([f.path for f in found], ["app/flow.py"])
        self.assertEqual(found[0].reached_by,
                         "tests/test_second_oracle.py:1 imports app.flow")

    def test_undecodable_file_is_skipped(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature = build_feature(root, oracle=ORACLE, units=_units("app/flow.py"))
            (root / "tests").mkdir(exist_ok=True)
            (root / ORACLE_FILE).write_bytes(b"\xff\xfe import app.flow\n")
            self.assertEqual(oracle_reach.oracle_reach_findings(feature), [])

    def test_path_token_oracle_file_is_scanned(self):
        found = self._scan(
            "import app.flow\n",
            oracle=f"python3 -m pytest {ORACLE_FILE}::test_a")
        self.assertEqual([f.path for f in found], ["app/flow.py"])


if __name__ == "__main__":
    unittest.main()
