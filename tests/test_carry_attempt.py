#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3667 — /unblock-wu can re-arm a blocked unit from its saved attempt work.

Since #3657 an attempt that ends `blocked` keeps its uncommitted work under
`refs/specfuse/attempts/<WU-ID>/<N>` (a commit parented on the attempt's
starting HEAD), and its `human_escalation` event names that `saved_ref`.
`/unblock-wu` re-armed from a clean tree, so carrying the work over meant
applying the diff by hand.

`specfuse.loop.carry_attempt` is the step the skill runs for the new choice:
it finds the unit's latest saved ref, applies its diff onto the current tree,
and commits it; a diff that does not apply is refused with a plain message
and nothing changed; a unit with no saved ref offers nothing.
"""

from __future__ import annotations

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import carry_attempt

WU = "FEAT-2026-0001/T02"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], capture_output=True,
                          text=True, check=True).stdout.strip()


class _Repo:
    def __enter__(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        root = self.root = Path(self._tmp.name)
        _git(root, "init", "-q", "-b", "main")
        for k, v in (("user.email", "test@example.com"), ("user.name", "Test"),
                     ("commit.gpgSign", "false")):
            _git(root, "config", k, v)
        (root / "app.py").write_text("one\n")
        self.feature = root / ".specfuse" / "features" / "FEAT-2026-0001-x"
        self.feature.mkdir(parents=True)
        (self.feature / "events.jsonl").write_text("")
        _git(root, "add", ".")
        _git(root, "commit", "-q", "-m", "init")
        self.head = _git(root, "rev-parse", "HEAD")
        return self

    def __exit__(self, *exc):
        self._tmp.cleanup()

    def save_attempt(self, n: int, files: dict) -> str:
        """What the driver does on a blocked attempt: commit the attempt's
        files to the attempt ref, parented on its starting HEAD, then reset."""
        for rel, text in files.items():
            (self.root / rel).write_text(text)
        _git(self.root, "add", *files)
        tree = _git(self.root, "write-tree")
        sha = _git(self.root, "commit-tree", tree, "-p", self.head, "-m", "saved")
        ref = f"refs/specfuse/attempts/{WU}/{n}"
        _git(self.root, "update-ref", ref, sha)
        _git(self.root, "reset", "-q", "--hard", self.head)
        with (self.feature / "events.jsonl").open("a") as fh:
            fh.write(json.dumps({"event_type": "human_escalation",
                                 "correlation_id": WU,
                                 "payload": {"reason": "agent_reported_blocked",
                                             "saved_ref": ref}}) + "\n")
        return ref


class CarryAttempt(unittest.TestCase):

    def setUp(self):
        self._cwd = os.getcwd()

    def tearDown(self):
        os.chdir(self._cwd)

    def test_the_latest_saved_ref_is_found(self):
        with _Repo() as r:
            r.save_attempt(1, {"app.py": "first\n"})
            ref = r.save_attempt(2, {"app.py": "second\n"})
            self.assertEqual(carry_attempt.latest_saved_ref(r.feature, WU), ref)

    def test_no_saved_ref_offers_nothing(self):
        with _Repo() as r:
            self.assertIsNone(carry_attempt.latest_saved_ref(r.feature, WU))

    def test_carry_applies_and_commits_the_saved_work(self):
        with _Repo() as r:
            ref = r.save_attempt(2, {"app.py": "carried\n", "new.py": "x\n"})
            os.chdir(r.root)

            sha = carry_attempt.carry(ref, WU)

            self.assertEqual((r.root / "app.py").read_text(), "carried\n")
            self.assertEqual((r.root / "new.py").read_text(), "x\n")
            # events.jsonl (the escalation the fixture appended) stays dirty.
            self.assertEqual(_git(r.root, "status", "--porcelain", "--", "app.py",
                                  "new.py"), "")
            self.assertEqual(_git(r.root, "log", "-1", "--format=%s", sha),
                             f"chore(loop): {WU} carry blocked attempt 2 work")

    def test_a_conflicting_apply_is_refused_and_changes_nothing(self):
        with _Repo() as r:
            ref = r.save_attempt(1, {"app.py": "attempt\n"})
            (r.root / "app.py").write_text("moved on\n")
            _git(r.root, "commit", "-q", "-am", "main moved")
            before = _git(r.root, "rev-parse", "HEAD")
            os.chdir(r.root)

            with self.assertRaises(carry_attempt.CarryRefused) as ctx:
                carry_attempt.carry(ref, WU)

            self.assertIn("does not apply", str(ctx.exception))
            self.assertEqual(_git(r.root, "rev-parse", "HEAD"), before)
            self.assertEqual(_git(r.root, "status", "--porcelain", "--", "app.py"), "")
            self.assertEqual((r.root / "app.py").read_text(), "moved on\n")

    def test_an_uncommitted_edit_to_a_file_it_touches_is_refused(self):
        with _Repo() as r:
            ref = r.save_attempt(1, {"app.py": "attempt\n"})
            (r.root / "app.py").write_text("operator edit\n")
            os.chdir(r.root)

            with self.assertRaises(carry_attempt.CarryRefused):
                carry_attempt.carry(ref, WU)
            self.assertEqual((r.root / "app.py").read_text(), "operator edit\n")

    def test_unrelated_uncommitted_files_stay_out_of_the_commit(self):
        with _Repo() as r:
            ref = r.save_attempt(1, {"app.py": "attempt\n"})
            (r.root / "other.py").write_text("unrelated\n")
            _git(r.root, "add", "other.py")
            os.chdir(r.root)

            sha = carry_attempt.carry(ref, WU)

            self.assertEqual(_git(r.root, "show", "--name-only", "--format=", sha),
                             "app.py")
            self.assertIn("A  other.py", _git(r.root, "status", "--porcelain"))


if __name__ == "__main__":
    unittest.main()
