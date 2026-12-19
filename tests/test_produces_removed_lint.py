#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3767: WARN when a `produces:` path is one the unit moves, renames or deletes.

`produces:` can only say "this path exists after the unit". A unit whose job
was `git mv a/x.spec.ts b/x.spec.ts` listed both paths; the driver refused the
attempt with `declared deliverable absent: a/x.spec.ts`, the agent restored the
old file to satisfy the check, which defeated the move, and the unit blocked.
`specfuse lint` now warns about the old path at draft time.
"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import lint_plan

T01 = "FEAT-2026-9767/T01"
OLD = "web/src/a/x.spec.ts"
NEW = "web/src/b/x.spec.ts"


def _lint(body: str, produces=(OLD, NEW), status: str = "pending") -> str:
    with tempfile.TemporaryDirectory() as tmp:
        fdir = Path(tmp)
        listed = "".join(f"  - {p}\n" for p in produces)
        (fdir / "WU-T01.md").write_text(
            f"---\nid: {T01}\nstatus: {status}\nproduces:\n{listed}---\n\n{body}\n")
        gates = [{"gate": 1, "work_units": [{"id": T01, "file": "WU-T01.md"}]}]
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            lint_plan.check_produces_removed(fdir, gates)
        return out.getvalue()


class ProducesRemovedLintTest(unittest.TestCase):
    def test_the_source_of_a_git_mv_warns_and_the_destination_does_not(self):
        out = _lint(f"Move the spec: `git mv {OLD} {NEW}`.")

        self.assertIn("WARN:", out)
        self.assertIn(repr(OLD), out)
        self.assertNotIn(repr(NEW), out)
        self.assertIn("declared deliverable absent", out)

    def test_a_git_rm_target_warns(self):
        self.assertIn(repr(OLD), _lint(f"Run git rm {OLD} once the new spec passes."))

    def test_prose_that_moves_or_deletes_the_path_warns(self):
        for body in (f"Moved `{OLD}` to `{NEW}`.", f"Delete {OLD}.",
                     f"Rename '{OLD}' as part of the reshuffle.",
                     f"After this unit `{OLD}` no longer exists."):
            with self.subTest(body=body):
                self.assertIn(repr(OLD), _lint(body))

    def test_a_path_the_unit_only_edits_is_silent(self):
        self.assertEqual(_lint(f"Edit {OLD} and {NEW} to share one fixture."), "")

    def test_a_longer_path_sharing_the_prefix_is_silent(self):
        self.assertEqual(_lint(f"Delete {OLD}.bak, a stale copy.", produces=(OLD,)), "")

    def test_done_and_abandoned_units_are_silent(self):
        for status in ("done", "abandoned"):
            with self.subTest(status=status):
                self.assertEqual(_lint(f"git mv {OLD} {NEW}", status=status), "")

    def test_lint_runs_the_check(self):
        import inspect

        self.assertIn("check_produces_removed(feature_dir, gates)",
                      inspect.getsource(lint_plan._lint_impl))


if __name__ == "__main__":
    unittest.main()
