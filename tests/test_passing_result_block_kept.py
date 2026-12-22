"""A passing attempt's RESULT block is kept where the close and judge read it (#3684).

The driver parsed the RESULT block and dropped its text: the squash commit
carries only `feat: <title>`, `events.jsonl` carries paths, and `work/` held
only failed attempts' notes. A criterion phrased "listed with its reason in
the RESULT" was therefore unverifiable at close, and the terminal judge
lowered a correct feature to `not_met`.

A passing attempt now writes its RESULT block to
`work/<unit>/attempt-N.result.md`, committed in the unit's own squash commit,
so it is in the gate diff the judge reads and on disk for the close.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests._workspace import integration_workspace, with_deliverable
from tests.test_backend import loop, write_minimal_feature

RESULT = (
    "```result\n"
    "status: complete\n"
    "summary: re-baselined two expectations\n"
    "notes: tests/test_x.py::test_a re-baselined because the API now rounds\n"
    "```\n"
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], check=True,
                          capture_output=True, text=True).stdout


class PassingResultBlockKeptTest(unittest.TestCase):

    def setUp(self):
        self._cwd = os.getcwd()
        self._saved = {n: getattr(loop, n) for n in ("dispatch", "verify")}

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._saved.items():
            setattr(loop, name, original)

    def test_a_passing_attempts_result_block_is_committed_with_its_work(self):
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".gitignore").write_text(".specfuse/**/work/\n")
            fdir = write_minimal_feature(
                root, "FEAT-2026-8201", "keep-result", "feat/keep-result",
                [("FEAT-2026-8201/T01", "implementation", "pending")])

            def fake_dispatch(wu, failure_note, cost_tracking=True):
                return "Done.\n\n" + RESULT

            loop.dispatch = with_deliverable(fake_dispatch)
            loop.verify = lambda wu, feature_dir, cfg=None: (True, "(stub)")

            loop.run(None, dry_run=False)

            rel = (fdir / "work" / "FEAT-2026-8201_T01" / "attempt-1.result.md"
                   ).relative_to(root).as_posix()
            self.assertIn(rel, _git(root, "ls-files").splitlines())
            commit = _git(root, "log", "--format=%H %s", "--", rel).split()
            self.assertTrue(commit, "the result file is in no commit")
            self.assertIn(
                rel, _git(root, "show", "--name-only", "--format=", commit[0]))
            self.assertIn("feat:", _git(root, "log", "-1", "--format=%s", commit[0]))
            text = (root / rel).read_text()
            self.assertIn("```result", text)
            self.assertIn("re-baselined because the API now rounds", text)


class SquashLeavesNoCommitForResultAloneTest(unittest.TestCase):
    """An attempt that changed nothing still squashes to no commit: the kept
    RESULT file is not, on its own, a change of the unit's."""

    def test_no_tree_change_still_means_no_commit(self):
        with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
            root = Path(tmp)
            cwd = os.getcwd()
            self.addCleanup(os.chdir, cwd)
            os.chdir(root)
            subprocess.run(["git", "init", "-q", "-b", "main"], check=True)
            for k, v in (("user.email", "test@example.com"), ("user.name", "Test"),
                         ("commit.gpgSign", "false")):
                subprocess.run(["git", "config", k, v], check=True)
            (root / ".gitignore").write_text("work/\n")
            subprocess.run(["git", "add", "."], check=True)
            subprocess.run(["git", "commit", "-q", "-m", "init"], check=True)
            head = _git(root, "rev-parse", "HEAD").strip()
            kept = root / "work" / "U_T01" / "attempt-1.result.md"
            kept.parent.mkdir(parents=True)
            kept.write_text(RESULT)
            wu = loop.WorkUnit.__new__(loop.WorkUnit)
            wu.wu_id, wu.title = "FEAT-2026-8202/T01", "nothing"

            sha = loop.squash_commit(wu, head, extra_paths=[kept])

            self.assertIsNone(sha)
            self.assertEqual(_git(root, "rev-parse", "HEAD").strip(), head)
            self.assertEqual(_git(root, "diff", "--cached", "--name-only"), "")


if __name__ == "__main__":
    unittest.main()
