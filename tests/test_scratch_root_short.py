"""#3974, #3961: the scratch root is short and outside any `.git` directory.

Under `<git-common-dir>/specfuse-tmp/`, a gate's `TMPDIR` overran macOS's
104-byte Unix socket limit (Terraform, tflint), and Vite and Vitest ignored
every file of an agent item worktree because its path held `/.git/`.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import loop, scratch

#: macOS `sun_path`, and the longest socket name a go-plugin makes.
_SUN_PATH = 104
_PLUGIN_SOCKET = "plugin1234567890"


class ShortScratchRootTest(unittest.TestCase):
    def setUp(self):
        loop._release_gate_tmpdir()
        self._tmp = tempfile.TemporaryDirectory()
        # Deep enough that anything under the repository's git dir is too long.
        self.repo = Path(self._tmp.name).resolve() / ("deep-" + "x" * 40) / "repo"
        self.repo.mkdir(parents=True)
        subprocess.run(["git", "init", "-q", "-b", "main", str(self.repo)], check=True)

    def tearDown(self):
        loop._release_gate_tmpdir()
        self._tmp.cleanup()

    def test_a_unix_socket_fits_in_the_gate_tmpdir(self):
        claimed = loop.claim_gate_tmpdir(self.repo)

        self.assertLess(len(os.fsencode(claimed / _PLUGIN_SOCKET)), _SUN_PATH)

    def test_the_root_is_not_under_a_git_directory(self):
        self.assertNotIn(".git", scratch.scratch_root(self.repo).parts)

    def test_the_root_is_private_to_the_user(self):
        root = scratch.scratch_root(self.repo)

        self.assertEqual(root.stat().st_mode & 0o077, 0)

    def test_two_repositories_get_different_roots(self):
        other = Path(self._tmp.name).resolve() / "other"
        subprocess.run(["git", "init", "-q", "-b", "main", str(other)], check=True)

        self.assertNotEqual(scratch.scratch_root(other), scratch.scratch_root(self.repo))


if __name__ == "__main__":
    unittest.main()
