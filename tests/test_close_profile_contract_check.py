#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""close-p, the planned-versus-shipped contract check — FEAT-LOOP-2026-0272/T04.

Under the `light` close profile each bullet of `## Consumer-visible contract
changes` ends `— planned: "<quote>"` (a quote the plan contains) or
`— unplanned`. A mis-tagged list fails `lint --closing` and the closing guard;
an `unplanned` change halts the terminal close for a person before the judge
unless the close unit's `contract_changes_acknowledged` names it.

Every fixture is a feature folder in a temporary git repository; nothing
dispatches an agent session.
"""

from __future__ import annotations

import os
import subprocess
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_close_profile_oracle import _Fixture
from tests.test_lifecycle_integration import (
    _fake_dispatch,
    _read_events,
    _read_frontmatter,
    _scaffold_feature,
)

from specfuse.loop import closing_requirements as creq

loop = load_loop()

HEADING = "## Consumer-visible contract changes"
PLAN_SENTENCE = "The `--quiet` flag is added to the report command."
GATE_SENTENCE = "Exit code 3 signals drift."


def _retro(*bullets: str, heading: bool = True) -> str:
    body = "# Retrospective\n\n## Measurements\n\n### feature_oracle: PASS\n\n"
    if heading:
        body += HEADING + "\n\n" + "\n".join(bullets) + "\n"
    return body


def _fixture(root: Path, retro: str, *, initiative: str | None) -> _Fixture:
    fx = _Fixture(root, initiative=initiative).build()
    with (fx.fdir / "PLAN.md").open("a") as fh:
        fh.write(f"\n{PLAN_SENTENCE}\n")
    with (fx.fdir / "GATE-01.md").open("a") as fh:
        fh.write(f"\n{GATE_SENTENCE}\n")
    (fx.fdir / "RETROSPECTIVE.md").write_text(retro)
    return fx


def _changelog_entry_present(testcase: unittest.TestCase) -> None:
    """close-k wants a changelog entry once the section is not the `n/a` line.
    The fixture's id (`FEAT-9999`) is not a valid changelog trace, so the
    reader both close-k paths share is stubbed; close-k is not under test."""
    for target in (creq, loop):
        patcher = mock.patch.object(
            target, "changelog_has_entry_for_feature", return_value=True)
        patcher.start()
        testcase.addCleanup(patcher.stop)


class ContractTaggingTest(unittest.TestCase):

    def setUp(self):
        _changelog_entry_present(self)

    def _check(self, retro: str, *, initiative: str | None = "INIT-2026-0001"):
        with integration_workspace() as root:
            fx = _fixture(root, retro, initiative=initiative)
            rc, out = fx.lint()
            ok, reason = fx.guard()
        return rc, out, ok, reason

    def test_planned_quote_absent_from_plan_fails(self):
        rc, out, ok, reason = self._check(_retro(
            '- Adds the `--loud` flag — planned: "a sentence no plan file carries"'))
        self.assertEqual(rc, 1, out)
        self.assertIn("close-p", out)
        self.assertIn("Adds the `--loud` flag", out)
        self.assertFalse(ok)
        self.assertIn("assert_contract_changes_planned", reason)
        self.assertIn("Adds the `--loud` flag", reason)

    def test_planned_quote_found_in_plan_passes(self):
        rc, out, ok, reason = self._check(_retro(
            '- Adds `--quiet` — planned: "the `--quiet` flag is added"'))
        self.assertEqual(rc, 0, out)
        self.assertEqual((ok, reason), (True, ""))

    def test_quote_match_collapses_whitespace_and_ignores_case(self):
        rc, out, ok, reason = self._check(_retro(
            '- Adds `--quiet` — planned: "THE  `--quiet`   Flag\tis added to"'))
        self.assertEqual(rc, 0, out)
        self.assertTrue(ok, reason)

    def test_planned_quote_found_in_a_gate_file_passes(self):
        rc, out, ok, reason = self._check(_retro(
            '- Drift exit code — planned: "exit code 3 signals drift"'))
        self.assertEqual(rc, 0, out)
        self.assertTrue(ok, reason)

    def test_planned_quote_found_in_a_non_closing_unit_file_passes(self):
        with integration_workspace() as root:
            fx = _fixture(root, _retro(
                '- Unit-only text — planned: "only the unit file says this"'),
                initiative="INIT-2026-0001")
            with (fx.fdir / "WU-01.md").open("a") as fh:
                fh.write("\nOnly the unit file says this.\n")
            rc, out = fx.lint()
            ok, reason = fx.guard()
        self.assertEqual(rc, 0, out)
        self.assertTrue(ok, reason)

    def test_quote_found_only_in_the_close_unit_file_fails(self):
        with integration_workspace() as root:
            fx = _fixture(root, _retro(
                '- Close-only text — planned: "only the close unit says this"'),
                initiative="INIT-2026-0001")
            with (fx.fdir / "WU-90.md").open("a") as fh:
                fh.write("\nOnly the close unit says this.\n")
            rc, out = fx.lint()
        self.assertEqual(rc, 1, out)
        self.assertIn("close-p", out)

    def test_untagged_bullet_fails_naming_the_bullet(self):
        rc, out, ok, reason = self._check(_retro("- Adds the `--loud` flag"))
        self.assertEqual(rc, 1, out)
        self.assertIn("close-p", out)
        self.assertIn("Adds the `--loud` flag", out)
        self.assertIn("untagged", out)
        self.assertFalse(ok)
        self.assertIn("untagged", reason)

    def test_absent_section_fails_naming_the_heading(self):
        rc, out, ok, reason = self._check(_retro(heading=False))
        self.assertEqual(rc, 1, out)
        self.assertIn("close-p", out)
        self.assertIn("Consumer-visible contract changes", out)
        self.assertFalse(ok)
        self.assertIn("Consumer-visible contract changes", reason)

    def test_n_a_line_passes(self):
        rc, out, ok, reason = self._check(_retro(
            "n/a — no consumer-visible contract change"))
        self.assertEqual(rc, 0, out)
        self.assertEqual((ok, reason), (True, ""))

    def test_full_profile_runs_no_close_p(self):
        retro = _retro("- Adds the `--loud` flag",
                       '- Other — planned: "a sentence no plan file carries"')
        rc, out, ok, reason = self._check(retro, initiative=None)
        self.assertNotIn("close-p", out)
        self.assertNotIn("assert_contract_changes_planned", reason)

    def test_registry_lists_close_p_for_light_only(self):
        light = [r.id for r in creq.requirements_for("close", "light")]
        full = [r.id for r in creq.requirements_for("close", "full")]
        self.assertIn("close-p", light)
        self.assertNotIn("close-p", full)
        self.assertEqual(
            creq.requirement_profiles("close", "assert_contract_changes_planned"),
            frozenset({"light"}))


class ParseContractChangesTest(unittest.TestCase):

    def test_tags_quotes_and_continuation_lines(self):
        section = (
            '\n- `a` added — planned: "adds a"\n'
            "- b removed — unplanned\n"
            "- c\n"
            "- long one that\n"
            "  wraps — planned: “curly quote”.\n"
        )
        self.assertEqual(creq.parse_contract_changes(section), [
            ("`a` added", "planned", "adds a"),
            ("b removed", "unplanned", None),
            ("c", None, None),
            ("long one that wraps", "planned", "curly quote"),
        ])

    def test_empty_quote_is_untagged(self):
        self.assertEqual(
            creq.parse_contract_changes('- x — planned: ""\n'),
            [('x — planned: ""', None, None)])

    def test_acknowledgement_names_by_collapsed_case_insensitive_substring(self):
        self.assertEqual(
            creq.unacknowledged_changes(["Drops the  `--old` flag", "Other"],
                                        ["drops the `--old` flag"]),
            ["Other"])
        self.assertEqual(creq.acknowledged_contract_changes({"x": 1}), [])
        self.assertEqual(
            creq.acknowledged_contract_changes(
                {"contract_changes_acknowledged": "not a list"}), [])


# --------------------------------------------------------------------------- #
# The halt                                                                    #
# --------------------------------------------------------------------------- #

FEATURE_ID = "FEAT-2026-9272"
UNPLANNED = "Drops the `--old` flag"
SECTION_UNPLANNED = (
    "# Retrospective\n\n## Measurements\n\n### feature_oracle: PASS\n\n"
    f"{HEADING}\n\n- {UNPLANNED} — unplanned\n"
)


def _scaffold_light(root: Path) -> Path:
    fdir = _scaffold_feature(
        root, feature_id=FEATURE_ID, slug="contract", branch=f"feat/{FEATURE_ID}-c",
        roadmap_status="active", plan_status="active", detail_section=True,
        auto_close_disabled=True, commit=False)
    plan = fdir / "PLAN.md"
    plan.write_text(plan.read_text().replace(
        "status: active\n", "status: active\ninitiative: INIT-2026-0001\n", 1))
    subprocess.run(["git", "-C", str(root), "add", "."], check=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "scaffold"],
                   check=True)
    return fdir


class UnplannedHaltTest(unittest.TestCase):

    def setUp(self):
        _changelog_entry_present(self)
        self._cwd = os.getcwd()
        self._patches = []
        self.dispatched = []
        self.judged = []

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in reversed(self._patches):
            setattr(loop, name, original)

    def _patch(self, name, replacement):
        self._patches.append((name, getattr(loop, name)))
        setattr(loop, name, replacement)

    def _stub_agent(self, retro: str):
        def _dispatch(wu, failure_note, cost_tracking=True):
            self.dispatched.append(wu.wu_id)
            if wu.type == "close":
                (wu.file.parent / "RETROSPECTIVE.md").write_text(retro)
                loop.write_frontmatter_field(wu.file, "verdict", "met")
                return "```result\nstatus: complete\n```\n"
            return _fake_dispatch(wu, failure_note, cost_tracking)

        def _judge(prompt, *, timeout=None):
            self.judged.append(prompt)
            return ("```result\nverdict: met\n```", None)

        self._patch("dispatch", _dispatch)
        self._patch("verify", lambda wu, fd, cfg=None: (True, "(stub)"))
        self._patch("run_judge_session", _judge)

    def _acknowledge(self, root: Path, fdir: Path, entry: str) -> None:
        close = fdir / "WU-G1-CLOSE.md"
        text = close.read_text().replace("status: blocked_human", "status: pending", 1)
        text = text.replace(
            "status: pending\n",
            "status: pending\ncontract_changes_acknowledged:\n"
            f"  - \"{entry}\"\n", 1)
        close.write_text(text)
        subprocess.run(["git", "-C", str(root), "add", "."], check=True)
        subprocess.run(["git", "-C", str(root), "commit", "-q", "-m", "ack"],
                       check=True)

    def test_unplanned_change_halts_before_the_judge(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold_light(root)
            self._stub_agent(SECTION_UNPLANNED)

            rc = loop.run(None, dry_run=False)

            self.assertNotEqual(rc, 0)
            self.assertEqual(self.judged, [], "the judge must not run")
            fm = _read_frontmatter(fdir / "WU-G1-CLOSE.md")
            self.assertEqual(fm.get("status"), "blocked_human")
            self.assertEqual(fm.get("attempts"), "0", "no attempt is consumed")
            events = _read_events(fdir / "events.jsonl")
            esc = [e for e in events if e["event_type"] == "human_escalation"
                   and e["payload"].get("reason") == "unplanned_contract_change"]
            self.assertEqual(len(esc), 1)
            self.assertEqual(esc[0]["payload"]["changes"], [UNPLANNED])
            self.assertIn(UNPLANNED, esc[0]["payload"]["message"])
            self.assertIn("contract_changes_acknowledged", esc[0]["payload"]["message"])
            self.assertFalse([e for e in events if e["event_type"] == "judged"])

    def test_acknowledged_change_proceeds_to_the_judge(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold_light(root)
            self._stub_agent(SECTION_UNPLANNED)
            self.assertNotEqual(loop.run(None, dry_run=False), 0)
            self._acknowledge(root, fdir, UNPLANNED)

            rc = loop.run(None, dry_run=False)

            self.assertEqual(rc, 0)
            self.assertEqual(len(self.judged), 1)
            events = _read_events(fdir / "events.jsonl")
            self.assertEqual(
                len([e for e in events if e["event_type"] == "human_escalation"
                     and e["payload"].get("reason") == "unplanned_contract_change"]),
                1)

    def test_planned_change_does_not_halt(self):
        retro = SECTION_UNPLANNED.replace(
            "— unplanned", '— planned: "drive the full lifecycle end to end"')
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold_light(root)
            self._stub_agent(retro)

            rc = loop.run(None, dry_run=False)

            self.assertEqual(rc, 0)
            self.assertEqual(len(self.judged), 1)

    def test_lint_exits_zero_with_a_note_naming_the_change(self):
        with integration_workspace() as root:
            fx = _fixture(root, SECTION_UNPLANNED, initiative="INIT-2026-0001")
            rc, out = fx.lint()
            self.assertEqual(rc, 0, out)
            self.assertIn("NOTE", out)
            self.assertIn(UNPLANNED, out)
            self.assertIn("contract_changes_acknowledged", out)
            self.assertEqual(fx.guard(), (True, ""))


if __name__ == "__main__":
    unittest.main()
