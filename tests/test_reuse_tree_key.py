#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0266/T02 — the reuse key ignores the close's changelog and
moves with the gate set.

`_reuse_tree_key()` drops `.specfuse/` and the changelog path the project's
mode writes; `_current_tree_hash()` and `_working_tree_key()` keep dropping
`.specfuse/` only. Broad-run and close-suite records are reused only while the
key and the record's `gate_set` digest both match.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import changelog_fragments

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_gate_broad_run import _CwdRestoringTestCase

loop = load_loop()


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True)


def _commit(root: Path, message: str) -> None:
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", message)


def _set_mode(root: Path, mode: str) -> None:
    (root / ".specfuse").mkdir(exist_ok=True)
    (root / ".specfuse" / "layout.yml").write_text(
        f"changelog:\n  mode: {mode}\n")
    if mode == "single":
        (root / "CHANGELOG.md").write_text("# Changelog\n\n## [Unreleased]\n")
    _commit(root, f"mode {mode}")


class ReuseTreeKeyTest(_CwdRestoringTestCase):

    def _in_mode(self, mode: str):
        ctx = integration_workspace()
        root = ctx.__enter__()
        self.addCleanup(ctx.__exit__, None, None, None)
        os.chdir(root)
        patch = mock.patch.object(loop, "REPO_ROOT", root)
        patch.start()
        self.addCleanup(patch.stop)
        _set_mode(root, mode)
        return root

    def test_changelog_only_change_keeps_the_key(self):
        root = self._in_mode("single")
        key, tree = loop._reuse_tree_key(), loop._current_tree_hash()
        changelog_fragments.add(
            root, entry_class="added", trace="FEAT-2026-0001", summary="a thing")
        _commit(root, "changelog")
        self.assertEqual(loop._reuse_tree_key(), key)
        self.assertNotEqual(loop._current_tree_hash(), tree)

    def test_fragment_only_change_keeps_the_key_in_fragments_mode(self):
        root = self._in_mode("fragments")
        key, tree = loop._reuse_tree_key(), loop._current_tree_hash()
        changelog_fragments.add(
            root, entry_class="added", trace="FEAT-2026-0001", summary="a thing")
        _commit(root, "fragment")
        self.assertTrue((root / "changelog.d").is_dir())
        self.assertEqual(loop._reuse_tree_key(), key)
        self.assertNotEqual(loop._current_tree_hash(), tree)

    def test_a_src_commit_changes_the_key_in_both_modes(self):
        for mode in ("single", "fragments"):
            with self.subTest(mode=mode):
                root = self._in_mode(mode)
                key = loop._reuse_tree_key()
                (root / "src").mkdir(exist_ok=True)
                (root / "src" / "x.py").write_text("X = 1\n")
                _commit(root, "code")
                self.assertNotEqual(loop._reuse_tree_key(), key)

    def test_specfuse_only_change_keeps_the_key(self):
        root = self._in_mode("single")
        key = loop._reuse_tree_key()
        (root / ".specfuse" / "note.md").write_text("x\n")
        _commit(root, "specfuse")
        self.assertEqual(loop._reuse_tree_key(), key)

    def test_written_paths_are_top_level_names_in_both_modes(self):
        for mode in ("single", "fragments"):
            with self.subTest(mode=mode), tempfile.TemporaryDirectory() as tmp:
                root = Path(tmp)
                (root / ".specfuse").mkdir()
                (root / ".specfuse" / "layout.yml").write_text(
                    f"changelog:\n  mode: {mode}\n")
                paths = changelog_fragments.written_paths(root)
                self.assertTrue(paths)
                for path in paths:
                    self.assertNotIn("/", path)
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(
                changelog_fragments.written_paths(tmp), ("CHANGELOG.md",))


class GateSetKeyTest(_CwdRestoringTestCase):

    def _cfg(self, command: str) -> dict:
        return {"code": [
            {"name": "tests", "command": "true"},
            {"name": "functional", "command": command, "tier": "close"},
        ]}

    def test_changing_the_close_gate_command_reruns_the_close_suite(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gate_file = root / "GATE-01.md"
            gate_file.write_text("---\ngate: 1\nstatus: open\n---\n\n# Gate 1\n")
            with mock.patch.object(loop, "_reuse_tree_key", lambda: "tree-1"):
                _, _, ran = loop.gate_close_suite_check(
                    gate_file, root, self._cfg("true"))
                self.assertTrue(ran)
                _, _, ran = loop.gate_close_suite_check(
                    gate_file, root, self._cfg("true"))
                self.assertFalse(ran)
                _, _, ran = loop.gate_close_suite_check(
                    gate_file, root, self._cfg("exit 0"))
                self.assertTrue(ran)

    def test_a_broad_run_record_without_gate_set_is_rerun(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            gate_file = root / "GATE-01.md"
            gate_file.write_text(
                "---\ngate: 1\nstatus: open\nbroad_run:\n  tree: tree-1\n"
                "  ran_at: 2026-01-01T00:00:00+00:00\n  ok: true\n"
                "  failing: []\n---\n\n# Gate 1\n")
            cfg = self._cfg("true")
            with mock.patch.object(loop, "_reuse_tree_key", lambda: "tree-1"):
                _, _, ran = loop.gate_broad_run_check(gate_file, root, cfg)
                self.assertTrue(ran)
                _, _, ran = loop.gate_broad_run_check(gate_file, root, cfg)
                self.assertFalse(ran)
            record = loop.read_gate_broad_run(gate_file)
            self.assertTrue(record["gate_set"])
            self.assertIsNotNone(record["duration_seconds"])

    def test_digest_moves_with_name_command_and_order(self):
        a = {"name": "a", "command": "x"}
        b = {"name": "b", "command": "y"}
        digest = loop._gate_set_digest
        self.assertEqual(digest([a, b]), digest([dict(a), dict(b)]))
        self.assertNotEqual(digest([a, b]), digest([b, a]))
        self.assertNotEqual(digest([a, b]), digest([a, {**b, "command": "z"}]))
        self.assertNotEqual(digest([a, b]), digest([a, {**b, "name": "c"}]))


if __name__ == "__main__":
    unittest.main()
