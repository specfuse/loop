#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`lint_plan` reports a malformed `waits:` block or `wait_checks:` entry
(FEAT-LOOP-2026-0263/T06), naming the key, and passes a well-formed one."""

from __future__ import annotations

import shutil
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import lint_plan

REPO = Path(__file__).resolve().parents[1]
GOOD = "2026-12-26T13:00:00+00:00"


def _errs(waits, wu_type="implementation", names=("soak",), status="pending"):
    fm = {"type": wu_type, "status": status}
    if waits is not ...:
        fm["waits"] = waits
    return lint_plan.wu_frontmatter_errors(fm, "WU-02.md", set(names))


class WaitsRulesTest(unittest.TestCase):
    def assertFinding(self, errs, key):
        self.assertTrue(any(key in e for e in errs), f"no finding names {key}: {errs}")

    def test_well_formed_blocks_lint_clean(self):
        for waits in ({"not_before": GOOD},
                      {"check": "soak"},
                      {"not_before": GOOD, "check": "soak", "every": 5,
                       "give_up_after": "2d"}):
            self.assertEqual(_errs(waits), [], waits)

    def test_waiting_status_is_valid(self):
        self.assertIn("waiting", lint_plan.VALID_STATUS)
        self.assertEqual(_errs({"not_before": GOOD}, status="waiting"), [])

    def test_neither_not_before_nor_check(self):
        self.assertFinding(_errs({"every": 5}), "not_before")
        self.assertFinding(_errs({"give_up_after": "1d"}), "check")

    def test_not_before_without_offset(self):
        self.assertFinding(_errs({"not_before": "2026-12-26T13:00:00"}), "not_before")

    def test_not_before_not_iso(self):
        self.assertFinding(_errs({"not_before": "tomorrow"}), "not_before")

    def test_check_not_in_wait_checks(self):
        self.assertFinding(_errs({"check": "nope"}), "check")

    def test_every_invalid(self):
        for bad in (0, -1, "soon", 1.5, True):
            self.assertFinding(_errs({"check": "soak", "every": bad}), "every")

    def test_every_without_check(self):
        self.assertFinding(_errs({"not_before": GOOD, "every": 5}), "every")

    def test_give_up_after_invalid(self):
        for bad in ("7", "soon", "-1d", "0d"):
            self.assertFinding(
                _errs({"not_before": GOOD, "give_up_after": bad}), "give_up_after")

    def test_forbidden_unit_types(self):
        for t in ("human", "close", "close-intermediate", "plan-next"):
            self.assertFinding(_errs({"not_before": GOOD}, wu_type=t), "waits")

    def test_not_a_mapping(self):
        self.assertFinding(_errs("later"), "waits")


class WaitChecksTest(unittest.TestCase):
    def test_well_formed(self):
        cfg = {"wait_checks": [{"name": "a", "command": "true"},
                               {"name": "b", "command": "true",
                                "timeout_seconds": 5}]}
        self.assertEqual(lint_plan.wait_checks_errors(cfg), [])
        self.assertEqual(lint_plan.wait_checks_errors({}), [])

    def test_missing_name(self):
        errs = lint_plan.wait_checks_errors({"wait_checks": [{"command": "true"}]})
        self.assertTrue(any("name" in e for e in errs), errs)

    def test_missing_command(self):
        errs = lint_plan.wait_checks_errors({"wait_checks": [{"name": "a"}]})
        self.assertTrue(any("command" in e for e in errs), errs)

    def test_duplicate_name(self):
        errs = lint_plan.wait_checks_errors({"wait_checks": [
            {"name": "a", "command": "x"}, {"name": "a", "command": "y"}]})
        self.assertTrue(any("duplicate" in e and "`a`" in e for e in errs), errs)


class RegressionTest(unittest.TestCase):
    def test_worked_example_lints_clean(self):
        fdir = REPO / ".specfuse/features/FEAT-LOOP-2026-0001-health-endpoint"
        if not fdir.is_dir():
            self.skipTest("fixture absent")
        errs = [e for e in lint_plan.lint(fdir) if "wait" in e.lower()]
        self.assertEqual(errs, [])

    def test_repo_verification_yml_has_no_wait_check_findings(self):
        cfg = lint_plan._verification_config(
            REPO / ".specfuse/features/x")
        self.assertEqual(lint_plan.wait_checks_errors(cfg), [])

    def test_lint_resolves_check_names_from_verification_yml(self):
        tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, tmp, True)
        src = REPO / ".specfuse/features/FEAT-LOOP-2026-0001-health-endpoint"
        if not src.is_dir():
            self.skipTest("fixture absent")
        fdir = tmp / ".specfuse/features" / src.name
        shutil.copytree(src, fdir)
        (tmp / ".specfuse/verification.yml").write_text(
            "wait_checks:\n  - name: soak\n    command: \"true\"\n"
            "  - name: soak\n    command: \"true\"\n")
        errs = lint_plan.lint(fdir)
        self.assertTrue(any("duplicate `wait_checks` name `soak`" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
