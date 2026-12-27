#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""ids.confirm_free and `ids confirm` — FEAT-LOOP-2026-0081/T02."""

import contextlib
import io
import json
import subprocess
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import ids

REPO_ROOT = Path(__file__).resolve().parent.parent
FID = "FEAT-2026-0050"
OTHER = "FEAT-2026-0051"


def _tree(path, rows=()):
    root = Path(path)
    (root / ".specfuse" / "features").mkdir(parents=True, exist_ok=True)
    table = "".join(f"| {r} | t | planned | — | x |\n" for r in rows)
    (root / ".specfuse" / "roadmap.md").write_text("| Feature ID |\n|---|\n" + table)
    return root


def _cp(out="", rc=0, err=""):
    return subprocess.CompletedProcess([], rc, out, err)


class FakeGit:
    def __init__(self, worktrees=(), origin_rows=(), fetch_rc=0, remote="git@github.com:acme/widget.git"):
        self.worktrees = list(worktrees)
        self.origin_rows = origin_rows
        self.fetch_rc = fetch_rc
        self.remote = remote

    def __call__(self, argv, cwd=None):
        if argv[:3] == ["git", "worktree", "list"]:
            return _cp("".join(f"worktree {w}\nHEAD abc\n\n" for w in self.worktrees))
        if argv[:2] == ["git", "fetch"]:
            return _cp(rc=self.fetch_rc, err="fatal: no network")
        if argv[:2] == ["git", "show"]:
            return _cp("| Feature ID |\n|---|\n" + "".join(f"| {r} | t | planned |\n" for r in self.origin_rows))
        if argv[:3] == ["git", "remote", "get-url"]:
            return _cp(self.remote + "\n")
        raise AssertionError(argv)


class FakeGh:
    def __init__(self, items=(), rc=0, missing=False):
        self.items, self.rc, self.missing = list(items), rc, missing

    def __call__(self, argv, cwd=None):
        if self.missing:
            raise FileNotFoundError("gh")
        if self.rc:
            return _cp(rc=self.rc, err="HTTP 500")
        # claims only on the issues search; the prs search is empty
        return _cp(json.dumps(self.items if argv[2] == "issues" else []))


class Base(unittest.TestCase):
    def setUp(self):
        td = tempfile.TemporaryDirectory()
        self.addCleanup(td.cleanup)
        self.tmp = Path(td.name).resolve()
        self.root = _tree(self.tmp / "main")

    def confirm(self, git=None, gh=None, root=None):
        err = io.StringIO()
        res = ids.confirm_free(root or self.root, FID, git=git or FakeGit(), gh=gh or FakeGh(), err=err)
        return res, err.getvalue()


class TakenTest(Base):
    def test_this_tree(self):
        _tree(self.root, rows=[FID])
        res, _ = self.confirm()
        self.assertFalse(res.free)
        self.assertEqual([c.source for c in res.claims], ["this tree"])

    def test_this_tree_folder_name(self):
        (self.root / ".specfuse" / "features" / f"{FID}-slug").mkdir()
        res, _ = self.confirm()
        self.assertEqual([c.source for c in res.claims], ["this tree"])

    def test_sibling_worktree(self):
        sibling = _tree(self.tmp / "sibling", rows=[FID])
        res, _ = self.confirm(git=FakeGit(worktrees=[self.root, sibling]))
        self.assertEqual([(c.source, c.detail) for c in res.claims], [("worktree", str(sibling))])

    def test_origin_main(self):
        res, _ = self.confirm(git=FakeGit(origin_rows=[FID]))
        self.assertEqual([c.source for c in res.claims], ["origin/main"])

    def test_github(self):
        item = {"number": 77, "title": f"{FID}: thing", "body": ""}
        res, _ = self.confirm(gh=FakeGh(items=[item]))
        self.assertEqual([(c.source, c.detail) for c in res.claims], [("github", "issue #77")])

    def test_github_ignores_prefix_match(self):
        item = {"number": 78, "title": "FEAT-2026-00501 other", "body": ""}
        res, _ = self.confirm(gh=FakeGh(items=[item]))
        self.assertTrue(res.free)


class FreeTest(Base):
    def test_free_everywhere(self):
        sibling = _tree(self.tmp / "sibling", rows=[OTHER])
        res, err = self.confirm(git=FakeGit(worktrees=[self.root, sibling], origin_rows=[OTHER]))
        self.assertTrue(res.free)
        self.assertEqual(err, "")

    def _main(self, argv, git, gh):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            rc = ids.main(["--repo", str(self.root)] + argv, git=git, gh=gh)
        return rc, out.getvalue()

    def test_cli_free_exits_0(self):
        rc, out = self._main(["confirm", FID], FakeGit(), FakeGh())
        self.assertEqual((rc, out), (0, ""))

    def test_cli_taken_exits_1(self):
        rc, out = self._main(["confirm", FID], FakeGit(origin_rows=[FID]), FakeGh())
        self.assertEqual(rc, 1)
        self.assertIn("origin/main", out)
        self.assertEqual(len(out.strip().splitlines()), 1)


class DegradeTest(Base):
    def test_fetch_failure(self):
        res, err = self.confirm(git=FakeGit(fetch_rc=1))
        self.assertTrue(res.free)
        self.assertIn("warning", err)
        self.assertIn("fetch", err)

    def test_missing_gh(self):
        res, err = self.confirm(gh=FakeGh(missing=True))
        self.assertTrue(res.free)
        self.assertIn("warning", err)

    def test_gh_error(self):
        res, err = self.confirm(gh=FakeGh(rc=1))
        self.assertTrue(res.free)
        self.assertIn("gh search", err)


class SkillTest(unittest.TestCase):
    CANON = REPO_ROOT / "plugins/specfuse/skills/draft-feature/SKILL.md"
    COPY = REPO_ROOT / ".specfuse/skills/draft-feature/SKILL.md"

    def test_copies_identical(self):
        self.assertEqual(self.CANON.read_text(), self.COPY.read_text())

    def test_step6_confirms_before_write(self):
        text = self.CANON.read_text()
        step6 = text[text.index("### 6. Write only on accept"):]
        self.assertIn("ids confirm", step6)
        self.assertLess(step6.index("ids confirm"), step6.index("Create the feature folder"))
        self.assertIn("narrows the race window", step6)
        self.assertIn("does not close", step6)


if __name__ == "__main__":
    unittest.main()
