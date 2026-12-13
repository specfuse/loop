#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3651: the terminal judge-editing stop sees judge-surface files a unit edits
without declaring them in ``produces:``.

On the terminal gate the units have already run, so the gate's real diff exists.
The stop takes hits from that diff as well as from the declared paths, and the
acknowledgement keys name the undeclared paths too.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from specfuse.loop.arm_eval import (
    evaluate_terminal_judge_editing,
    terminal_judge_edit_ack_keys,
)
from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_arm_eval_terminal import _plan, _wu
from tests.test_lifecycle_integration import _read_events, _read_frontmatter
from tests.test_terminal_judge_editing_end_to_end import (
    FEATURE_ID as E2E_FEATURE_ID,
    SLUG as E2E_SLUG,
    _acknowledge,
    _Base,
    _scaffold,
)

loop = load_loop()

FEATURE_ID = "FEAT-2026-8803"
RULES = ".specfuse/rules/undeclared.md"


class UndeclaredDiffPathsTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.feature = Path(self._tmp.name)
        self.t01 = f"{FEATURE_ID}/T01"
        self.close = f"{FEATURE_ID}/G1-CLOSE"
        _plan(self.feature, [(1, [(self.t01, "WU-01.md"), (self.close, "WU-90.md")])])
        _wu(self.feature, "WU-01.md", self.t01, produces=["docs/x.md"])

    def _close(self, ack_paths: "list[str] | None" = None) -> None:
        extra = ""
        if ack_paths is not None:
            extra = ("judge_edit_acknowledged:\n  paths:\n"
                     + "".join(f"    - {p}\n" for p in ack_paths)
                     + "  reason: \"operator words\"\n")
        (self.feature / "WU-90.md").write_text(
            f"---\nid: {self.close}\ntype: close\nstatus: pending\n{extra}---\n\n# Close\n")

    def test_undeclared_rules_edit_in_the_gate_diff_fires(self):
        self._close()
        v = evaluate_terminal_judge_editing(
            self.feature, 1, changed_paths=["docs/x.md", RULES])
        self.assertEqual(v.status, "fired")
        self.assertIn(RULES, v.reason)
        self.assertIn("not in produces:", v.reason)
        self.assertNotIn("docs/x.md", v.reason)

    def test_ack_keys_name_the_undeclared_path(self):
        self._close()
        self.assertEqual(
            terminal_judge_edit_ack_keys(self.feature, 1, changed_paths=[RULES]), [RULES])

    def test_acknowledgement_without_the_undeclared_path_does_not_clear(self):
        self._close(ack_paths=["specfuse/loop/arm_eval.py"])
        v = evaluate_terminal_judge_editing(self.feature, 1, changed_paths=[RULES])
        self.assertEqual(v.status, "fired")

    def test_acknowledgement_naming_it_clears(self):
        self._close(ack_paths=[RULES])
        v = evaluate_terminal_judge_editing(self.feature, 1, changed_paths=[RULES])
        self.assertEqual(v.status, "clean")
        self.assertIn(RULES, v.reason)

    def test_declared_path_in_the_diff_is_reported_once(self):
        _wu(self.feature, "WU-01.md", self.t01, produces=[RULES])
        self._close()
        v = evaluate_terminal_judge_editing(self.feature, 1, changed_paths=[RULES])
        self.assertEqual(v.reason, f"{self.t01} produces {RULES}")

    def test_feature_folder_paths_are_ignored(self):
        self._close()
        v = evaluate_terminal_judge_editing(self.feature, 1, changed_paths=[
            f".specfuse/features/{FEATURE_ID}-x/PLAN.md", "docs/x.md"])
        self.assertEqual(v.status, "clean")


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


class UndeclaredEditHaltsTheRun(_Base):
    """The repro from #3651, through ``loop.run()``: the unit declares only a doc,
    its commit also edits a rules file, and nothing else in the gate hits."""

    def _scaffold_with_undeclared_edit(self, root: Path) -> Path:
        fdir = _scaffold(root, produces="docs/x.md")
        # The unit's work lands on the feature branch, as the driver commits it.
        _git(root, "checkout", "-q", "-b", f"feat/{E2E_FEATURE_ID}-{E2E_SLUG}")
        entry = _git(root, "rev-parse", "HEAD")
        (root / "docs").mkdir(exist_ok=True)
        (root / "docs" / "x.md").write_text("doc\n")
        (root / ".specfuse" / "rules").mkdir(parents=True, exist_ok=True)
        (root / RULES).write_text("an undeclared rules edit\n")
        gate = fdir / "GATE-01.md"
        gate.write_text(gate.read_text().replace(
            "status: open\n",
            f"status: open\nbaseline:\n  sha: {entry}\n  entry_sha: {entry}\n"
            "  failing: []\n", 1))
        _git(root, "add", ".")
        _git(root, "commit", "-q", "-m", "T01 work")
        return fdir

    def test_halts_naming_the_undeclared_path(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = self._scaffold_with_undeclared_edit(root)
            self._stub_agent()

            rc = loop.run(None, dry_run=False)

            self.assertNotEqual(rc, 0, "an undeclared judge edit must halt the run")
            self.assertEqual(
                _read_frontmatter(fdir / "WU-G1-CLOSE.md").get("status"), "blocked_human")
            self.assertNotIn(f"{E2E_FEATURE_ID}/G1-CLOSE", self.dispatched)
            esc = [e for e in _read_events(fdir / "events.jsonl")
                   if e["event_type"] == "human_escalation"
                   and e["payload"].get("reason") == "judge_editing_terminal"]
            self.assertEqual(len(esc), 1)
            self.assertIn(RULES, str(esc[0]["payload"]["hits"]))
            self.assertIn(RULES, esc[0]["payload"]["message"])

    def test_acknowledging_the_path_lets_the_close_run(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = self._scaffold_with_undeclared_edit(root)
            self._stub_agent()
            self.assertNotEqual(loop.run(None, dry_run=False), 0)
            _acknowledge(root, fdir, [RULES], "reviewed by hand")

            self.assertEqual(loop.run(None, dry_run=False), 0)
            self.assertIn(f"{E2E_FEATURE_ID}/G1-CLOSE", self.dispatched)


if __name__ == "__main__":
    unittest.main()
