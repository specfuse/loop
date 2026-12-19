#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3769: the driver's own scaffold-sync commit is not a unit's judge-surface edit.

`specfuse run` commits `chore(loop): sync scaffold to X.Y.Z` on the feature
branch when the installed driver is newer than the scaffold. That commit lands
inside the terminal gate's diff, and `gate_changed_paths` reported the paths it
wrote as undeclared judge-surface edits, so the terminal close blocked as
judge-editing on an edit no work unit made. A unit that edits the same path on
top of the sync must still be reported.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()

RULES = ".specfuse/rules/design-for-diagnosis.md"
EXAMPLE = ".specfuse/verification.yml.example"
FEATURE = ".specfuse/features/FEAT-2026-8805-x"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout.strip()


def _commit(root: Path, files: dict, message: str) -> str:
    for rel, text in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", message)
    return _git(root, "rev-parse", "HEAD")


class ScaffoldSyncJudgeHitTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        self._cwd = os.getcwd()
        self.addCleanup(os.chdir, self._cwd)
        os.chdir(self.root)
        _git(self.root, "init", "-q", "-b", "main")
        for key, value in (("user.email", "test@example.com"), ("user.name", "Test"),
                           ("commit.gpgSign", "false")):
            _git(self.root, "config", key, value)
        self.fdir = self.root / FEATURE
        self.fdir.mkdir(parents=True)
        (self.fdir / "PLAN.md").write_text("---\nfeature_id: FEAT-2026-8805\nbase: main\n---\n")
        (self.fdir / "GATE-01.md").write_text("---\ngate: 1\nstatus: open\n---\n")
        self.start = _commit(self.root, {"README.md": "x\n", RULES: "v1\n", EXAMPLE: "v1\n"},
                             "init")
        gate = self.fdir / "GATE-01.md"
        gate.write_text(gate.read_text().replace(
            "status: open\n",
            f"status: open\nbaseline:\n  sha: {self.start}\n  entry_sha: {self.start}\n"
            "  failing: []\n", 1))
        _git(self.root, "add", ".")
        _git(self.root, "commit", "-q", "-m", "gate baseline")
        _git(self.root, "checkout", "-q", "-b", "feat/x")

    def test_paths_only_the_scaffold_sync_changed_are_not_the_gates(self):
        _commit(self.root, {"docs/x.md": "doc\n"}, "feat: unit work")
        _commit(self.root, {RULES: "v2\n", EXAMPLE: "v2\n"},
                "chore(loop): sync scaffold to 0.37.0")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn("docs/x.md", paths)
        self.assertNotIn(RULES, paths)
        self.assertNotIn(EXAMPLE, paths)

    def test_a_unit_edit_on_top_of_the_sync_is_still_reported(self):
        _commit(self.root, {RULES: "v2\n", EXAMPLE: "v2\n"},
                "chore(loop): sync scaffold to 0.37.0")
        _commit(self.root, {RULES: "v2 + unit edit\n"}, "feat: unit work")

        paths = loop.gate_changed_paths(self.fdir, 1)

        self.assertIn(RULES, paths)
        self.assertNotIn(EXAMPLE, paths)

    def test_a_unit_edit_before_the_sync_is_still_reported(self):
        _commit(self.root, {RULES: "unit edit\n"}, "feat: unit work")
        _commit(self.root, {RULES: "v2\n"}, "chore(loop): sync scaffold to 0.37.0")

        self.assertIn(RULES, loop.gate_changed_paths(self.fdir, 1))


if __name__ == "__main__":
    unittest.main()
