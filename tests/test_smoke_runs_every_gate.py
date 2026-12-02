#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3681 — smoke-test.sh must run every gate, even when one reads stdin.

`scripts/smoke-test.sh` reads the gate list from `gate_commands` on the
loop's stdin and `eval`s each gate's command, which inherited that same
stdin. The first gate (`tests`) consumed it, the loop ended, and the script
printed `smoke test: OK` with seventeen gates unrun -- in CI too, since
`ci.yml` relies on this script for its gates.

`test_ci_runs_every_gate.py` (#592) checks that the declared set reaches the
runner's iteration; this checks that the iteration actually executes it. The
real script runs in a throwaway repository whose interpreter is a stub: its
`gate_commands` emits gates that drain stdin and then record that they ran.
"""

from __future__ import annotations

import os
import shutil
import stat
import subprocess
import tempfile
import unittest
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SMOKE = REPO_ROOT / "scripts" / "smoke-test.sh"

GATES = ("first", "second", "third")


def _executable(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)
    path.chmod(path.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)


@unittest.skipIf(shutil.which("bash") is None, "needs bash")
class SmokeTestRunsEveryGate(unittest.TestCase):

    def test_a_gate_reading_stdin_does_not_swallow_the_rest(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            ran = root / "ran"
            ran.mkdir()
            (root / "scripts").mkdir()
            shutil.copy(SMOKE, root / "scripts" / "smoke-test.sh")
            _executable(root / "scripts" / "smoke-stamp.sh", "#!/bin/sh\n")
            gate_lines = "".join(
                f"{name}\tcat >/dev/null; touch {ran}/{name}\\n"
                for name in GATES
            )
            # The stub interpreter: tooling import check, scaffold lint and
            # dry run succeed; `-m specfuse.loop.gate_commands` emits GATES.
            _executable(root / "python-stub", (
                "#!/usr/bin/env bash\n"
                'if [ "$1" = "-m" ] && [ "$2" = "specfuse.loop.gate_commands" ];'
                f" then printf '{gate_lines}'; fi\n"
                "exit 0\n"
            ))

            res = subprocess.run(
                ["bash", str(root / "scripts" / "smoke-test.sh")],
                cwd=root, capture_output=True, text=True, timeout=60,
                env={**os.environ, "PYTHON": str(root / "python-stub")},
                stdin=subprocess.DEVNULL, check=False,
            )

            self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
            self.assertEqual(
                sorted(p.name for p in ran.iterdir()), sorted(GATES),
                "gates the smoke test never ran:\n" + res.stdout,
            )


if __name__ == "__main__":
    unittest.main()
