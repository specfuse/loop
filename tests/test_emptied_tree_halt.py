"""#3966: a session or gate that empties the working tree halts the run cleanly.

A consumer's test teardown ran `rm -rf` on the repository during an attempt.
The driver carried on and crashed at the re-plan with
WorkUnitFileMissingError.
"""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_driver_integration import write_minimal_feature

loop = load_loop()

FEATURE = "FEAT-2026-9966"
SLUG = "emptied-tree"


def _git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True, check=True).stdout.strip()


class EmptiedTreeHaltTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._originals = {n: getattr(loop, n) for n in ("dispatch", "verify")}

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._originals.items():
            setattr(loop, name, original)

    def _run(self, *, during: str, victims):
        """Run one unit; delete `victims(fdir)` during the session or the gates."""
        with integration_workspace() as root:
            os.chdir(root)
            sources = [root / "src" / f"module_{i}.txt" for i in range(30)]
            sources[0].parent.mkdir()
            for path in sources:
                path.write_text("kept\n")
            fdir = write_minimal_feature(
                root, FEATURE, SLUG, "feat/test-emptied",
                [(f"{FEATURE}/T01", "implementation", "pending")])
            sessions = []

            def wipe():
                for path in victims(fdir, sources):
                    path.unlink(missing_ok=True)

            def fake_dispatch(wu, failure_note, cost_tracking=True):
                sessions.append(wu.wu_id)
                (root / "deliverable.txt").write_text("work\n")
                if during == "session":
                    wipe()
                return "(simulated agent output)\n"

            def fake_verify(wu, feature_dir, cfg=None):
                if during == "gates" and sessions:
                    wipe()
                return False, "(stub gate failure)"

            loop.dispatch = fake_dispatch
            loop.verify = fake_verify
            head = None
            out = io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
                rc = loop.run(None, dry_run=False)
            head = _git(root, "log", "-1", "--format=%s")
            deleted = _git(root, "ls-files", "--deleted").splitlines()
            return rc, sessions, out.getvalue(), head, deleted

    def _assert_halted(self, rc, sessions, out, head, deleted):
        self.assertEqual(rc, 1)
        self.assertEqual(len(sessions), 1, "no further session may be paid for")
        self.assertIn("WORKING TREE DAMAGED", out)
        self.assertIn("git ls-files -z --deleted", out)
        self.assertTrue(deleted, "the driver must not reset or commit the damage")
        self.assertNotIn("blocked_human", head)

    def test_session_emptying_the_tree_halts(self):
        self._assert_halted(*self._run(
            during="session", victims=lambda fdir, sources: sources))

    def test_gate_emptying_the_tree_halts(self):
        self._assert_halted(*self._run(
            during="gates", victims=lambda fdir, sources: sources))

    def test_missing_unit_file_halts_without_traceback(self):
        self._assert_halted(*self._run(
            during="session",
            victims=lambda fdir, sources: [fdir / "WU-T01.md"]))

    def test_deleting_a_few_files_is_ordinary_work(self):
        _rc, sessions, out, _head, _deleted = self._run(
            during="session", victims=lambda fdir, sources: sources[:3])
        self.assertNotIn("WORKING TREE DAMAGED", out)
        self.assertGreater(len(sessions), 1)


if __name__ == "__main__":
    unittest.main()
