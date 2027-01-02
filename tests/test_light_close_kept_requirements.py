#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The requirements a `light` close keeps (#3948, FEAT-LOOP-2026-0272 clause 3).

Criterion: under `light`, "close-a, close-c, close-d, close-k, close-m,
close-n, close-o and close-i still are [required]" — only the lesson
(close-b) is dropped.

Each test builds the `LightCloseEndToEndTest` fixture (an adopted feature,
on plan, resolved to `light`), omits one kept requirement's artifact and
asserts `lint --closing` fails naming that requirement, and, where the
driver's `assert_closing_deliverables` enforces it (close-a, close-c,
close-d, close-k, close-m), that the guard fails naming its assertion too.
close-n and close-o have no driver guard under either profile, so only
`lint --closing` can name them; close-h and close-i are post-pass and
appear as `lint --closing` NOTEs.
"""

from __future__ import annotations

import unittest

from tests._workspace import integration_workspace
from tests.test_close_profile_oracle import _BODY, _RETRO, _Fixture, _git

from specfuse.loop import close_profile
from specfuse.loop.criteria_state import (
    CriterionStateEntry,
    criteria_filename,
    render_criteria_state,
)

_INITIATIVE = "INIT-2026-0001"
_ORACLE_LINE = "### feature_oracle: PASS\n\n"
_NA_LINE = "n/a — no consumer-visible contract change\n"
# A real change, tagged `planned:` with a quote PLAN.md contains, so close-p
# (light only) passes and only close-k can fail on it.
_REAL_CHANGE = (
    '- New `--acme-widget` flag on the CLI — planned: "roadmap_goal: test"\n'
)


class _KeptFixture(_Fixture):
    """The adopted-feature fixture, with the close's verdict chosen by the test.

    `verdict=None` writes no `verdict:` line at all; the base fixture always
    writes `met`, in `build()` and again in `guard()`.
    """

    def __init__(self, root, *, verdict: str | None = "met"):
        super().__init__(root, initiative=_INITIATIVE)
        self.verdict = verdict

    def _write_close(self, *, status: str, verdict: str) -> None:
        line = f"verdict: {self.verdict}\n" if self.verdict is not None else ""
        (self.fdir / "WU-90.md").write_text(
            f"---\nid: FEAT-9999/G1-CLOSE\ntype: close\nstatus: {status}\n"
            f"attempts: 1\n{line}---\n{_BODY}"
        )

    def write_retro(self, text: str) -> None:
        (self.fdir / "RETROSPECTIVE.md").write_text(text)


class LightKeepsRequirementsTest(unittest.TestCase):

    def _build(self, root, **kw) -> _KeptFixture:
        fx = _KeptFixture(root, **kw).build()
        self.assertEqual(
            close_profile.effective_close_profile(fx.fdir, 1).profile, "light",
            "fixture must resolve to light, or the test proves nothing",
        )
        return fx

    def _assert_lint_names(self, fx: _KeptFixture, req_id: str) -> None:
        rc, out = fx.lint()
        self.assertEqual(rc, 1, out)
        self.assertIn(f"  - {req_id}: ", out)

    def _assert_guard_names(self, fx: _KeptFixture, assertion: str) -> None:
        ok, reason = fx.guard()
        self.assertFalse(ok, reason)
        self.assertIn(f"{assertion}:", reason)

    def test_close_a_no_retrospective(self):
        with integration_workspace() as root:
            fx = self._build(root)
            (fx.fdir / "RETROSPECTIVE.md").unlink()
            self._assert_lint_names(fx, "close-a")
            self._assert_guard_names(fx, "assert_retrospective_exists")

    def test_close_c_no_documentation_deliverable(self):
        with integration_workspace() as root:
            fx = self._build(root)
            # The retrospective already exists at HEAD, so neither the working
            # tree nor the squash touches a documentation file; close-a holds.
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "retro predates the close")
            fx.head_before = _git(root, "rev-parse", "HEAD")
            self._assert_lint_names(fx, "close-c")
            self._assert_guard_names(fx, "assert_doc_or_roadmap_diff")

    def test_close_d_no_verdict(self):
        with integration_workspace() as root:
            fx = self._build(root, verdict=None)
            self._assert_lint_names(fx, "close-d")
            self._assert_guard_names(fx, "assert_verdict_well_formed")

    def test_close_k_real_change_without_changelog_entry(self):
        with integration_workspace() as root:
            fx = self._build(root)
            fx.write_retro(_RETRO.replace(_NA_LINE, _REAL_CHANGE))
            (root / "CHANGELOG.md").write_text(
                "# Changelog\n\n## [Unreleased]\n\n### Added\n\n"
                "- Unrelated change (FEAT-0001)\n"
            )
            self._assert_lint_names(fx, "close-k")
            self._assert_guard_names(
                fx, "assert_changelog_entry_for_contract_changes",
            )

    def test_close_m_not_met_without_followups(self):
        with integration_workspace() as root:
            fx = self._build(root, verdict="not_met")
            self.assertFalse((fx.fdir / "FOLLOW-UPS.md").exists())
            self._assert_lint_names(fx, "close-m")
            self._assert_guard_names(fx, "assert_followups_recorded")

    def test_close_n_no_feature_oracle_verdict_line(self):
        with integration_workspace() as root:
            fx = self._build(root)
            self.assertIn("feature_oracle:", (fx.fdir / "GATE-01.md").read_text())
            fx.write_retro(_RETRO.replace(_ORACLE_LINE, ""))
            # Lint only: close-n has no driver guard under either profile.
            self._assert_lint_names(fx, "close-n")

    def test_close_o_carried_entry_without_carry_summary(self):
        with integration_workspace() as root:
            fx = self._build(root)
            (fx.fdir / criteria_filename(1)).write_text(render_criteria_state([
                CriterionStateEntry(
                    criterion_id="T01#1", criterion="test", oracle="true",
                    kind="narrow", state="pass", proved_at_sha="abc1234",
                    attempt="1", carried_from_attempt="1",
                ),
            ]))
            self.assertEqual(
                close_profile.effective_close_profile(fx.fdir, 1).profile, "light",
            )
            # Lint only: close-o has no driver guard under either profile.
            rc, out = fx.lint()
            self.assertEqual(rc, 1, out)
            self.assertIn("  - close-o: ", out)
            self.assertIn("carried forward: 1 criteria, re-measured: 0", out)
            self.assertNotIn("  - close-l: ", out)

    def test_close_h_and_close_i_print_as_post_pass_notes(self):
        with integration_workspace() as root:
            fx = self._build(root)
            rc, out = fx.lint()
            self.assertEqual(rc, 0, out)
            self.assertIn(
                "NOTE: close-h (assert_terminal_flips_fired) is checked post-pass", out,
            )
            self.assertIn(
                "NOTE: close-i (assert_learnings_staged_under_auto) is checked "
                "post-pass", out,
            )


if __name__ == "__main__":
    unittest.main()
