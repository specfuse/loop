#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3694 — an initiative feature has no component roadmap row, by design.

A feature adopted from an orchestrator initiative (`initiative:` in PLAN.md
frontmatter, an `INIT-YYYY-NNNN/FNN` ID) is tracked by the orchestrator, and
`adopt_feature` writes no row for it in the component's `.specfuse/roadmap.md`.
Its terminal close passed (verdict `met`), yet the driver exited 1 with
`POST-PASS INVARIANT FAILED — roadmap_row_not_done` and auto-archive refused
`not found in roadmap`.

Decision recorded on #3694 (option 2): for such a feature the post-pass check
skips the roadmap-row and archive-anchor conditions, and the terminal flips
skip the row flip and auto-archive, saying so in one line. The gate condition
still applies, and a FEAT feature without a row still fails as before.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()

_WU_BODY = (
    "\n\n**Context.** test\n\n**Acceptance criteria.** test\n\n"
    "**Do not touch.** test\n\n**Verification.** test\n\n"
    "**Escalation triggers.** test\n"
)
_ROADMAP = (
    "# Roadmap\n\n| Feature ID | Title | Status | Folder | Detail |\n"
    "|---|---|---|---|---|\n"
    "| FEAT-2026-0001 | Other | planned | — | — |\n"
)


def _scaffold(root: Path, feature_id: str, initiative: str | None,
              gate_status: str = "awaiting_review") -> "tuple[Path, loop.WorkUnit]":
    specfuse = root / ".specfuse"
    specfuse.mkdir(parents=True, exist_ok=True)
    (specfuse / "roadmap.md").write_text(_ROADMAP)
    (specfuse / "roadmap-archive.md").write_text("# Archive\n")
    feature_dir = specfuse / "features" / (feature_id.replace("/", "-") + "-test")
    feature_dir.mkdir(parents=True)
    close_id = f"{feature_id}/G1-CLOSE"
    extra = f"initiative: {initiative}\n" if initiative else ""
    (feature_dir / "PLAN.md").write_text(
        f"---\nfeature_id: {feature_id}\ntitle: Test\nbranch: feat/test\n"
        f"roadmap_goal: test\nstatus: done\n{extra}---\n\n# Plan\n\n```yaml\n"
        "gates:\n  - gate: 1\n    file: GATE-01.md\n"
        f"    work_units:\n      - id: {close_id}\n        file: WU-close.md\n"
        "        depends_on: []\n```\n"
    )
    (feature_dir / "GATE-01.md").write_text(
        f"---\ngate: 1\nstatus: {gate_status}\n---\n\n# Gate 1\n"
    )
    (feature_dir / "WU-close.md").write_text(
        f"---\nid: {close_id}\ntype: close\nstatus: done\nattempts: 1\n"
        f"verdict: met\n---\n\n# Close{_WU_BODY}"
    )
    wu = loop.WorkUnit(
        wu_id=close_id, file=feature_dir / "WU-close.md", depends_on=[],
        type="close", model="opus", status="done", attempts=1, title="Close",
        body=_WU_BODY, verdict="met",
    )
    return feature_dir, wu


def _close(root: Path, feature_dir: Path, wu) -> "tuple[bool, str, str]":
    out = io.StringIO()
    with redirect_stdout(out):
        loop.fire_terminal_flips(wu, feature_dir, root)
        ok, reason = loop.assert_terminal_flips_fired(wu, feature_dir, root, "0" * 40)
    return ok, reason, out.getvalue()


class InitiativeFeatureHasNoRoadmapRow(unittest.TestCase):

    def test_a_passing_close_satisfies_the_invariant_without_a_row(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature_dir, wu = _scaffold(root, "INIT-2026-0012/F08", "INIT-2026-0012")

            ok, reason, out = _close(root, feature_dir, wu)

            self.assertTrue(ok, reason)
            self.assertIn("no component roadmap row by design", out)
            self.assertEqual((root / ".specfuse" / "roadmap.md").read_text(), _ROADMAP)
            self.assertEqual((root / ".specfuse" / "roadmap-archive.md").read_text(),
                             "# Archive\n")

    def test_the_gate_condition_still_applies(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature_dir, wu = _scaffold(root, "INIT-2026-0012/F08", "INIT-2026-0012",
                                        gate_status="open")

            ok, reason, _out = _close(root, feature_dir, wu)

            self.assertFalse(ok)
            self.assertIn("terminal_gate_not_passed", reason)

    def test_a_feat_feature_without_a_row_still_fails(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            feature_dir, wu = _scaffold(root, "FEAT-2026-0002", None)

            ok, reason, _out = _close(root, feature_dir, wu)

            self.assertFalse(ok)
            self.assertIn("roadmap_row_not_done", reason)


if __name__ == "__main__":
    unittest.main()
