#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""A unit that escalates on a retained tree leaves the tree clean (#3850).

A bookkeeping-guard refusal keeps the attempt's working tree so the next
attempt can repair in place (FEAT-2026-0103). When the unit then escalates to
`blocked_human` without another attempt -- `deterministic_refusal_repeat`
before the next dispatch, or attempt exhaustion (`spinning_detected`) after a
last guard refusal -- nothing reset that tree. The next unit the same run
dispatched started on top of it, and its squash commit swept the stuck unit's
edits in under its own message.

Every such escalation must end the way the `blocked` branch does (#3657):
save the retained edits under `refs/specfuse/attempts/<id>/<n>`, name the ref,
then reset to the unit's dispatch commit.

Drives a real `loop.run()` in a temp git repo with `dispatch` and `verify`
stubbed, as `tests/test_guard_repair_e2e.py` does.
"""

from __future__ import annotations

import json
import os
import subprocess
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace

loop = load_loop()

_REFUSED_RESULT = (
    "```result\nstatus: complete\n"
    "files_changed:\n"
    "  - src/foo.py\n"
    "  - src/extra.py\n"
    "```\n"
)


def _write_feature(root: Path, feature_id: str, max_attempts: int) -> Path:
    """T01 trips a guard every attempt; T02 is independent and passes."""
    fdir = root / f".specfuse/features/{feature_id}-retained"
    fdir.mkdir(parents=True)
    t01, t02, close = (f"{feature_id}/T01", f"{feature_id}/T02",
                       f"{feature_id}/G1-CLOSE")
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: {feature_id}\ntitle: Fixture\nslug: retained\n"
        f"branch: feat/retained\nroadmap_goal: test\nstatus: active\n---\n\n"
        f"# Plan\n\n```yaml\ngates:\n  - gate: 1\n    file: GATE-01.md\n"
        f"    work_units:\n"
        f"      - id: {t01}\n        file: WU-T01.md\n        depends_on: []\n"
        f"      - id: {t02}\n        file: WU-T02.md\n        depends_on: []\n"
        f"      - id: {close}\n        file: WU-close.md\n"
        f"        depends_on: [{t01}, {t02}]\n```\n"
    )
    (fdir / "GATE-01.md").write_text(
        "---\ngate: 1\nstatus: open\n---\n\n# Gate 1\n")
    body = (
        "\n\n**Context.** test\n\n**Acceptance criteria.** test\n\n"
        "**Do not touch.** test\n\n**Verification.** test\n\n"
        "**Escalation triggers.** test\n"
    )
    (fdir / "WU-T01.md").write_text(
        f"---\nid: {t01}\ntype: implementation\nmodel: sonnet\n"
        f"status: pending\nattempts: 0\nmax_attempts: {max_attempts}\n"
        f"produces:\n  - src/foo.py\n  - src/extra.py\n---\n\n# T01{body}")
    (fdir / "WU-T02.md").write_text(
        f"---\nid: {t02}\ntype: implementation\nmodel: sonnet\n"
        f"status: pending\nattempts: 0\n"
        f"produces:\n  - src/bar.py\n---\n\n# T02{body}")
    (fdir / "WU-close.md").write_text(
        f"---\nid: {close}\ntype: close\nmodel: opus\n"
        f"status: pending\nattempts: 0\n---\n\n# Close{body}")
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "scaffold"],
                   check=True)
    return fdir


def _git(root: Path, *args: str, check: bool = True) -> str:
    return subprocess.run(["git", "-C", str(root), *args],
                          capture_output=True, text=True, check=check).stdout


def _events(fdir: Path) -> list:
    path = fdir / "events.jsonl"
    if not path.exists():
        return []
    return [json.loads(ln) for ln in path.read_text().splitlines() if ln]


class EscalationResetsRetainedTreeTest(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._patches = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._patches:
            setattr(loop, name, original)

    def _patch(self, name, replacement):
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def _run(self, root: Path, feature_id: str, max_attempts: int,
             early_refusal: bool = False) -> Path:
        fdir = _write_feature(root, feature_id, max_attempts)

        def fake_dispatch(wu, failure_note, cost_tracking=True):
            Path("src").mkdir(exist_ok=True)
            if wu.wu_id.endswith("/T01"):
                # Writes one declared deliverable, never the other: the
                # files_changed guard refuses, and the tree is retained.
                Path("src/foo.py").write_text("T01 work\n")
                return _REFUSED_RESULT
            if wu.wu_id.endswith("/T02"):
                Path("src/bar.py").write_text("T02 work\n")
                return ("```result\nstatus: complete\n"
                        "files_changed:\n  - src/bar.py\n```\n")
            return "```result\nstatus: complete\n```\n"

        self._patch("dispatch", fake_dispatch)
        self._patch("verify", lambda wu, fd, cfg=None: (True, "(stub)"))
        if not early_refusal:
            # The absent src/extra.py would otherwise be refused early as
            # deliverable_missing; either guard retains the tree.
            self._patch("early_produces_refusal", lambda *a, **k: None)
        loop.run(None, dry_run=False)
        return fdir

    def _assert_settled(self, root: Path, fdir: Path, feature_id: str,
                        reason: str, saved_attempt: int) -> None:
        t01 = f"{feature_id}/T01"
        escalations = [e for e in _events(fdir)
                       if e["event_type"] == "human_escalation"
                       and e["correlation_id"] == t01]
        self.assertEqual([e["payload"]["reason"] for e in escalations],
                         [reason])

        # T02 ran after T01 escalated; its commit must hold only its own work.
        t02_commits = [ln.split()[0] for ln in
                       _git(root, "log", "--format=%H %s").splitlines()
                       if "T02" in ln and "feat" in ln.split(" ", 1)[1]]
        self.assertEqual(len(t02_commits), 1, _git(root, "log", "--oneline"))
        t02_files = _git(root, "show", "--name-only", "--format=",
                         t02_commits[0]).split()
        self.assertNotIn("src/foo.py", t02_files,
                         "T01's retained edit was swept into T02's commit")
        self.assertIn("src/bar.py", t02_files)

        # T01's work is not in the tree, but it is kept under a ref that the
        # escalation names.
        self.assertFalse((root / "src/foo.py").exists())
        ref = f"refs/specfuse/attempts/{t01}/{saved_attempt}"
        self.assertEqual(_git(root, "show", f"{ref}:src/foo.py"), "T01 work\n")
        self.assertEqual(escalations[0]["payload"].get("saved_ref"), ref)
        self.assertIn(ref, escalations[0]["payload"]["message"])

    def test_attempt_exhaustion_after_a_guard_refusal_resets_the_tree(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = self._run(root, "FEAT-2026-9611", max_attempts=1)
            self._assert_settled(root, fdir, "FEAT-2026-9611",
                                 "spinning_detected", saved_attempt=1)

    def test_deterministic_refusal_repeat_resets_the_tree(self):
        with integration_workspace() as root:
            os.chdir(root)
            # deliverable_missing twice, same summary, same touched set:
            # the third attempt is never dispatched (#597, #1415).
            fdir = self._run(root, "FEAT-2026-9612", max_attempts=3,
                             early_refusal=True)
            self._assert_settled(root, fdir, "FEAT-2026-9612",
                                 "deterministic_refusal_repeat",
                                 saved_attempt=2)


if __name__ == "__main__":
    unittest.main()
