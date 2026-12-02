#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A failed attempt's reset removes the directories it emptied (#3679).

`reset_preserving_events` deletes the untracked (and, before the baseline
probe, gitignored) files an attempt created, but deleted files only: the
directories the attempt created stayed behind, empty. A gate that scans for
directories it does not expect (a spec validator refusing an unregistered
folder) then failed on them, and the baseline probe blamed the integration
branch -- `preexisting_gate_failure`, with the unit's remaining attempts
never used.

After the reset, a directory the cleanup emptied is removed, up to the first
ancestor that still holds something. Directories that still hold a file the
operator had before dispatch, a tracked file, or a kept ignored path survive.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from contextlib import contextmanager
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()


@contextmanager
def _repo():
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
        root = Path(tmp)
        run = lambda *a: subprocess.run(  # noqa: E731
            ["git", "-C", str(root), *a], check=True, capture_output=True,
        )
        run("init", "-q", "-b", "main")
        run("config", "commit.gpgSign", "false")
        run("config", "user.email", "test@example.com")
        run("config", "user.name", "Test")
        (root / ".gitignore").write_text("work/\n.cache/\n")
        (root / "specs/domains/existing").mkdir(parents=True)
        (root / "specs/domains/existing/model.yaml").write_text("a: 1\n")
        (root / "README.md").write_text("# fixture\n")
        run("add", ".")
        run("commit", "-q", "-m", "init")
        prev = os.getcwd()
        try:
            os.chdir(root)
            yield root, run
        finally:
            os.chdir(prev)


def _write(path: Path, text: str = "x") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def _head() -> str:
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True,
        check=True,
    ).stdout.strip()


class ResetRemovesDirectoriesTheAttemptCreated(unittest.TestCase):

    def test_new_folder_tree_is_gone_after_the_reset(self):
        with _repo() as (root, _run):
            head = _head()
            events = root / "events.jsonl"
            untracked_before = loop.untracked_paths()

            for sub in ("models", "operations", "events"):
                _write(root / f"specs/domains/widgets/{sub}/one.yaml")

            loop.reset_preserving_events(head, events, untracked_before)

            self.assertFalse((root / "specs/domains/widgets").exists())
            # The tracked parent and its tracked sibling are untouched.
            self.assertTrue((root / "specs/domains/existing/model.yaml").is_file())

    def test_ignored_leftovers_inside_the_new_folder_are_removed_too(self):
        with _repo() as (root, _run):
            head = _head()
            events = root / "events.jsonl"
            untracked_before = loop.untracked_paths()
            ignored_before = loop.ignored_paths()

            _write(root / "specs/domains/widgets/models/one.yaml")
            _write(root / "specs/domains/widgets/.cache/state.json")

            loop.reset_preserving_events(
                head, events, untracked_before, ignored_before,
            )

            self.assertFalse((root / "specs/domains/widgets").exists())

    def test_directory_holding_an_operator_file_survives(self):
        with _repo() as (root, _run):
            head = _head()
            events = root / "events.jsonl"
            _write(root / "specs/domains/draft/notes.md")
            untracked_before = loop.untracked_paths()

            _write(root / "specs/domains/draft/sub/new.yaml")

            loop.reset_preserving_events(head, events, untracked_before)

            self.assertFalse((root / "specs/domains/draft/sub").exists())
            self.assertTrue((root / "specs/domains/draft/notes.md").is_file())

    def test_kept_ignored_work_notes_keep_their_directory(self):
        with _repo() as (root, _run):
            head = _head()
            events = root / "events.jsonl"
            untracked_before = loop.untracked_paths()
            ignored_before = loop.ignored_paths()

            _write(root / "specs/domains/widgets/one.yaml")
            _write(root / "work/notes.md")

            loop.reset_preserving_events(
                head, events, untracked_before, ignored_before,
            )

            self.assertFalse((root / "specs/domains/widgets").exists())
            self.assertTrue((root / "work/notes.md").is_file())

    def test_no_snapshot_removes_nothing(self):
        with _repo() as (root, _run):
            head = _head()
            events = root / "events.jsonl"

            _write(root / "specs/domains/widgets/one.yaml")

            loop.reset_preserving_events(head, events)

            self.assertTrue((root / "specs/domains/widgets/one.yaml").is_file())


if __name__ == "__main__":
    unittest.main()
