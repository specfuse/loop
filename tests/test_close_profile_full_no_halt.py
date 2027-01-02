#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The unplanned-contract-change halt does not run under `full` — #3950.

FEAT-LOOP-2026-0272, clause 5: "under `full`, close-p does not run". The
lint and closing-guard halves are pinned by
`ContractTaggingTest.test_full_profile_runs_no_close_p`; this module pins the
halt half. A standalone feature (no `initiative:`) closes under `full`, so a
terminal close whose `## Consumer-visible contract changes` section carries an
unacknowledged `— unplanned` bullet reaches the judge with no
`unplanned_contract_change` escalation.

The harness (stubbed dispatch, verify and judge session) is
`UnplannedHaltTest`'s, reused by reference so its own cases are not collected
a second time here.
"""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path

from tests import test_close_profile_contract_check as cp
from tests._workspace import integration_workspace
from tests.test_lifecycle_integration import (
    _RETRO_FULL,
    _read_events,
    _read_frontmatter,
    _scaffold_feature,
)

loop = cp.loop

# The full ceremony `_fake_dispatch` writes, plus the section with the one
# unacknowledged `— unplanned` bullet that halts the same close under `light`.
RETRO_FULL_UNPLANNED = (
    f"{_RETRO_FULL}\n{cp.HEADING}\n\n- {cp.UNPLANNED} — unplanned\n")


def _scaffold_standalone(root: Path) -> Path:
    """`_scaffold_light` without the `initiative:` line: a standalone feature,
    held to the `full` close profile."""
    fdir = _scaffold_feature(
        root, feature_id=cp.FEATURE_ID, slug="contract",
        branch=f"feat/{cp.FEATURE_ID}-c", roadmap_status="active",
        plan_status="active", detail_section=True, auto_close_disabled=True,
        commit=False)
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "scaffold"],
                   check=True)
    return fdir


class FullProfileUnplannedNoHaltTest(unittest.TestCase):

    setUp = cp.UnplannedHaltTest.setUp
    tearDown = cp.UnplannedHaltTest.tearDown
    _patch = cp.UnplannedHaltTest._patch
    _stub_agent = cp.UnplannedHaltTest._stub_agent

    def test_standalone_close_with_unplanned_change_reaches_the_judge(self):
        from specfuse.loop.close_profile import effective_close_profile

        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold_standalone(root)
            self.assertEqual(effective_close_profile(fdir, 1).profile, "full")
            self._stub_agent(RETRO_FULL_UNPLANNED)

            rc = loop.run(None, dry_run=False)

            self.assertEqual(rc, 0)
            self.assertEqual(len(self.judged), 1, "the judge must run")
            retro = (fdir / "RETROSPECTIVE.md").read_text()
            self.assertIn(f"- {cp.UNPLANNED} — unplanned", retro)
            fm = _read_frontmatter(fdir / "WU-G1-CLOSE.md")
            self.assertNotEqual(fm.get("status"), "blocked_human")
            self.assertNotIn("contract_changes_acknowledged", fm)
            events = _read_events(fdir / "events.jsonl")
            self.assertFalse(
                [e for e in events if e["event_type"] == "human_escalation"
                 and e["payload"].get("reason") == "unplanned_contract_change"])
            self.assertEqual(
                len([e for e in events if e["event_type"] == "judged"]), 1)


if __name__ == "__main__":
    unittest.main()
