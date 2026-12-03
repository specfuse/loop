#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3673 — a batched member that edits driver code it did not declare is refused.

`select_parallel_batch` keeps a unit out of a batch when a DECLARED `produces:`
path is on the driver's importable surface. A member whose session edits a
`specfuse/loop` module without declaring it was still squashed mid-batch, and
the driver-restart halt is deferred while a batch is being judged, so the
remaining members were judged by a process whose modules predated that edit.
A pinned run re-pins from the new tree anyway; an unpinned one does not.

In an unpinned run that member is now refused: its squash is rolled back (the
work kept under its attempt ref), its attempt_outcome is
`undeclared_driver_edit`, the other members are judged normally, and the run
halts before the next dispatch. The next run leaves it out of any batch, so its
retry is an ordinary serial attempt. A serial run is unchanged.
"""

from __future__ import annotations

import contextlib
import io
import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests._workspace import integration_workspace
from tests.test_parallel_dispatch_oracle import (
    _FEATURE_ID,
    _UNIT_IDS,
    _UNITS,
    _RunCase,
    _Sessions,
    _events,
    _git,
    _scaffold,
    _status,
    loop,
)

_HELPER = Path("specfuse") / "loop" / "helper.py"


def _editing_dispatch(sessions: _Sessions, calls: list):
    """T01's session writes a driver module it never declared."""
    def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
        calls.append((wu.wu_id, cwd is not None))
        if wu.wu_id == _UNIT_IDS[0]:
            helper = Path(cwd or Path.cwd()) / _HELPER
            helper.parent.mkdir(parents=True, exist_ok=True)
            helper.write_text("# driver edit\n")
        return sessions.dispatch(wu, failure_note, cost_tracking, cwd=cwd)
    return dispatch


class UndeclaredDriverEditInABatch(_RunCase):

    def _first_run(self, root: Path, calls: list):
        fdir = _scaffold(root, max_parallel_sessions=3,
                         units=("T01", "T02", "T03", "T04"),
                         depends_on={"T04": ("T01",)})
        sessions = _Sessions(root, 0.05)
        loop.dispatch = _editing_dispatch(sessions, calls)
        loop.verify = sessions.verify
        stdout = io.StringIO()
        with mock.patch.dict(os.environ), contextlib.redirect_stdout(stdout):
            os.environ.pop(loop.PINNED_BUILD_ENV_VAR, None)
            rc = loop.run(None, dry_run=False)
        return fdir, rc, stdout.getvalue()

    def test_the_member_is_refused_and_the_rest_of_the_batch_is_judged(self):
        calls: list = []
        with integration_workspace() as root:
            os.chdir(root)
            fdir, rc, out = self._first_run(root, calls)
            statuses = [_status(fdir, u) for u in (*_UNITS, "T04")]
            events = _events(fdir)
            helper_on_disk = (root / _HELPER).exists()
            landed = _git(root, "log", "--format=%s").splitlines()
            saved = subprocess.run(
                ["git", "-C", str(root), "show", "--name-only", "--format=",
                 f"refs/specfuse/attempts/{_UNIT_IDS[0]}/1"],
                capture_output=True, text=True, check=False).stdout
            os.chdir(self._cwd)

        self.assertEqual(rc, 1, out)
        self.assertEqual(statuses, ["pending", "done", "done", "pending"])
        self.assertFalse(helper_on_disk, "the refused edit must not stay in the tree")
        self.assertNotIn("feat: T01", landed)
        self.assertIn(_HELPER.as_posix(), saved)
        outcomes = {e["correlation_id"]: e["payload"] for e in events
                    if e["event_type"] == "attempt_outcome"}
        self.assertEqual(outcomes[_UNIT_IDS[0]]["outcome"], "undeclared_driver_edit")
        self.assertEqual(outcomes[_UNIT_IDS[0]]["driver_paths"], [_HELPER.as_posix()])
        self.assertEqual(outcomes[_UNIT_IDS[1]]["outcome"], "passed")
        # T04 (ready only after T01) was never dispatched.
        self.assertNotIn(f"{_FEATURE_ID}/T04", [c[0] for c in calls])
        self.assertIn("undeclared_driver_edit", out)

    def test_the_next_run_retries_it_serially(self):
        calls: list = []
        with integration_workspace() as root:
            os.chdir(root)
            fdir, _rc, _out = self._first_run(root, calls)
            calls.clear()
            with mock.patch.dict(os.environ):
                os.environ.pop(loop.PINNED_BUILD_ENV_VAR, None)
                loop.run(None, dry_run=False)
            excluded = [e["payload"]["excluded"] for e in _events(fdir)
                        if e["event_type"] == "parallel_batch"]
            os.chdir(self._cwd)

        self.assertIn((_UNIT_IDS[0], False), calls, "retried serially (no cwd)")
        self.assertNotIn((_UNIT_IDS[0], True), calls)
        self.assertFalse(any(
            ex.get("wu_id") == _UNIT_IDS[0] and ex.get("reason") != "undeclared_driver_edit"
            for batch in excluded for ex in batch))


class SelectionLeavesARefusedUnitOut(unittest.TestCase):

    def test_a_unit_named_serial_only_is_excluded_with_that_reason(self):
        units = [mock.Mock(wu_id=f"F/T0{i}", type="implementation",
                           produces=[f"src/t0{i}.py"], file=Path("x"))
                 for i in (1, 2, 3)]
        members, excluded = loop.select_parallel_batch(
            units, None, serial_only={"F/T01"})
        self.assertEqual([m.wu_id for m in members], ["F/T02", "F/T03"])
        self.assertEqual(excluded, [{"wu_id": "F/T01", "reason": "undeclared_driver_edit"}])


if __name__ == "__main__":
    unittest.main()
