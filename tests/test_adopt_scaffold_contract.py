#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3685 — adopt_feature scaffolds a folder in the current contract's shape.

`adopt_feature` (loop 0.35.0) wrote a folder an adopter had to rewrite by hand
before it could run:

1. WU-01 said `**Objective.** TODO` above the pasted issue body;
2. gate 1 closed with the legacy RETRO/LESSONS/DOCS/PLAN sequence (lint WARN);
3. PLAN.md declared an empty gate 2 and a gate 3 whose file was never written;
4. every unit pinned a stale model (`claude-sonnet-4-6`, `claude-opus-4-7`);
5. PLAN.md and GATE-01.md lacked the planning-discipline sections (lint WARN).

Pinned here: one gate, WU-01 plus a terminal `close`, no model pins, the
discipline sections present, WU-01 explicitly marked as needing refinement
before arming, and none of those lint WARNs. The gate's `feature_oracle` WARN
stays: adopt cannot write an executable proof for an issue it has not read,
and lint already says the oracle is due before the feature goes active.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from specfuse.loop.adopt_feature import adopt_feature, _make_slug
from specfuse.loop.lint_plan import read_frontmatter

REPO_ROOT = Path(__file__).resolve().parent.parent

_BODY = (
    "**Context.**\n\nFour findings.\n\n"
    "**Acceptance criteria.**\n\n- Each finding fixed.\n\n"
    "**Do not touch.**\n\nNothing.\n\n"
    "**Verification.**\n\nRun tests.\n\n"
    "**Escalation triggers.**\n\nBlock on failure."
)

_CANDIDATE = {
    "feature_id": "INIT-2026-0001/F08",
    "title": "Archive widgets with their children",
    "initiative": "INIT-2026-0001",
    "task_type": "implementation",
    "autonomy": "review",
    "url": "https://github.com/example/repo/issues/9",
    "number": 9,
    "body": _BODY,
}


class AdoptedFolderMatchesTheContract(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.folder = adopt_feature(_CANDIDATE, Path(self._tmp.name))
        self.slug = _make_slug(_CANDIDATE["title"])

    def tearDown(self):
        self._tmp.cleanup()

    def _graph(self) -> dict:
        from specfuse.loop.lint_plan import _find_task_graph_block
        _, body = read_frontmatter(self.folder / "PLAN.md")
        return _find_task_graph_block(body)

    def test_one_gate_with_the_unit_and_a_terminal_close(self):
        gates = self._graph()["gates"]
        self.assertEqual([g["gate"] for g in gates], [1])
        ids = [wu["id"] for wu in gates[0]["work_units"]]
        self.assertEqual(ids, ["INIT-2026-0001/F08/T01", "INIT-2026-0001/F08/G1-CLOSE"])
        close = gates[0]["work_units"][1]
        fm, _ = read_frontmatter(self.folder / close["file"])
        self.assertEqual(fm["type"], "close")
        self.assertEqual(close["depends_on"], ["INIT-2026-0001/F08/T01"])

    def test_every_gate_file_the_plan_names_exists(self):
        for gate in self._graph()["gates"]:
            self.assertTrue((self.folder / gate["file"]).is_file(), gate["file"])
        self.assertEqual(sorted(p.name for p in self.folder.glob("GATE-*.md")),
                         ["GATE-01.md"])

    def test_no_unit_pins_a_model(self):
        for wu in self.folder.glob("WU-*.md"):
            fm, _ = read_frontmatter(wu)
            self.assertNotIn("model", fm, wu.name)

    def test_wu01_is_marked_for_refinement_not_todo(self):
        _, body = read_frontmatter(self.folder / f"WU-01-{self.slug}.md")
        self.assertNotIn("TODO", body)
        self.assertIn("before arming", body)
        self.assertIn(_CANDIDATE["url"], body)
        self.assertIn("Four findings.", body)

    def test_discipline_sections_are_present(self):
        plan = (self.folder / "PLAN.md").read_text()
        self.assertIn("## Existing-mechanism search", plan)
        self.assertIn("## Escalation-predicate satisfiability", plan)
        self.assertIn("## Arming discipline", (self.folder / "GATE-01.md").read_text())

    def test_lint_passes_without_the_reported_warnings(self):
        result = subprocess.run(
            [sys.executable, "-m", "specfuse.loop.lint_plan", str(self.folder)],
            capture_output=True, text=True, check=False, cwd=REPO_ROOT,
        )
        out = result.stdout + result.stderr
        self.assertEqual(result.returncode, 0, out)
        # _CANDIDATE has an initiative, so its close runs under `light` and
        # deliberately does not ask for `## Cost analysis`
        # (FEAT-LOOP-2026-0272/T06); lint_plan's guard-literal WARN is not
        # profile-aware yet and would name it.
        warns = [ln for ln in out.splitlines()
                 if "WARN" in ln and "## Cost analysis" not in ln]
        for needle in ("legacy", "RETRO", "Existing-mechanism", "Escalation-predicate",
                       "Arming discipline", "model", "auto_close_disabled"):
            self.assertFalse([w for w in warns if needle in w], f"{needle}: {warns}")


if __name__ == "__main__":
    unittest.main()
