#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Tests for answer references on human-only fields (FEAT-LOOP-2026-0268).

The lint resolves references through a fake `specfuse` executable put first on
PATH. The fake reads its answers from a JSON file named by an environment
variable and exits 2 for an unknown reference. No real orchestrator is needed.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from specfuse.loop import answer_refs
from tests._loop_loader import load_lint

lint_plan = load_lint()

REF = "INIT-2026-0001#needs_human/rearm-1"
TEXT = "Operator approved: the gh auth needs an unsandboxed run."

_FAKE = """\
#!{python}
import json, os, sys
argv = sys.argv[1:]
if argv[:3] != ["pm", "answer", "show"] or "--ref" not in argv or "--json" not in argv \\
        or "--state-root" not in argv:
    sys.exit(64)
ref = argv[argv.index("--ref") + 1]
root = argv[argv.index("--state-root") + 1]
if root != os.environ["FAKE_EXPECT_STATE"]:
    sys.exit(64)
with open(os.environ["FAKE_ANSWERS"]) as fh:
    answers = json.load(fh)
if ref not in answers:
    sys.exit(2)
print(json.dumps(answers[ref]))
"""

_PLAN = """\
---
feature_id: {fid}
title: answer refs fixture
branch: feat/answer-refs-fixture
roadmap_goal: exercise the answer-reference lint
status: active
---

# Plan

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: {fid}/T01
        file: WU-01-impl.md
        depends_on: []
```
"""

_BODY = """\
**Context.**
Fixture.

**Acceptance criteria.**
The code works.

**Do not touch.**
Nothing.

**Verification.**
code gates.

**Escalation triggers.**
Emit blocked if anything is wrong.
"""


def _answer(text: str) -> dict:
    return {
        "kind": "needs_human", "ref": REF, "initiative": "INIT-2026-0001",
        "id": "rearm-1", "what": "re-arm T01",
        "answer": {"text": text, "at": "2026-12-01T10:00:00+00:00", "via": "cli"},
    }


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        bindir = self.root / "bin"
        bindir.mkdir()
        fake = bindir / "specfuse"
        fake.write_text(_FAKE.format(python=sys.executable))
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.state = str(self.root / "orch-state")
        self.answers = self.root / "answers.json"
        self.answers.write_text(json.dumps({REF: _answer(TEXT)}))
        env = {
            "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
            "FAKE_ANSWERS": str(self.answers),
            "FAKE_EXPECT_STATE": self.state,
            "SPECFUSE_ORCH_STATE": self.state,
        }
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def feature(self, fid: str, reason: str, ref: str) -> Path:
        feature = self.root / "feature"
        feature.mkdir(exist_ok=True)
        (feature / "PLAN.md").write_text(_PLAN.format(fid=fid))
        (feature / "GATE-01.md").write_text("---\ngate: 1\nstatus: open\n---\n\n# Gate 1\n")
        (feature / "WU-01-impl.md").write_text(
            "---\n"
            f"id: {fid}/T01\n"
            "type: implementation\n"
            "status: draft\n"
            "attempts: 0\n"
            "planned_cost_usd: 0.50\n"
            "re_arm_count: 1\n"
            "re_arm_history:\n"
            "  -\n"
            "    timestamp: 2026-12-02T10:00:00+00:00\n"
            "    prior_status: blocked_human\n"
            "    prior_attempts: 1\n"
            f"    reason: {json.dumps(reason)}\n"
            f"    answer_ref: {ref}\n"
            "---\n\n" + _BODY
        )
        return feature

    def ref_errors(self, feature: Path) -> list[str]:
        return [e for e in lint_plan.lint(feature) if "answer_ref" in e or "re_arm_history" in e]


class ScopeTest(_Base):
    def test_standalone_feature_is_exempt(self):
        feature = self.feature("FEAT-2026-9999", TEXT, "INIT-2026-0001#needs_human/nope")
        self.assertEqual(self.ref_errors(feature), [])

    def test_orchestrated_feature_checks_unresolved_ref(self):
        missing = "INIT-2026-0001#needs_human/nope"
        feature = self.feature("INIT-2026-0001/F01", TEXT, missing)
        errs = self.ref_errors(feature)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("WU-01-impl.md", errs[0])
        self.assertIn("re_arm_history[0].answer_ref", errs[0])
        self.assertIn(missing, errs[0])


class NeedsHumanTest(_Base):
    def test_equal_text_passes(self):
        feature = self.feature("INIT-2026-0001/F01", TEXT, REF)
        self.assertEqual(self.ref_errors(feature), [])

    def test_one_character_changed_is_an_error(self):
        feature = self.feature("INIT-2026-0001/F01", TEXT.replace("gh", "gx"), REF)
        errs = self.ref_errors(feature)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("re_arm_history[0].reason", errs[0])
        self.assertIn(REF, errs[0])

    def test_malformed_reference_is_an_error(self):
        bad = "INIT-2026-0001#needs_human/Bad Slug"
        feature = self.feature("INIT-2026-0001/F01", TEXT, json.dumps(bad))
        errs = self.ref_errors(feature)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("re_arm_history[0].answer_ref", errs[0])


def _rewrite(path: Path, fn) -> None:
    path.write_text(fn(path.read_text()))


class _FieldsBase(_Base):
    """Feature with all four human-only fields, each with text; `ref` goes in all."""

    def build(self, ref: str | None, text: str = TEXT, fid: str = "INIT-2026-0001/F01") -> Path:
        feature = self.feature(fid, text, ref or "")
        refline = f"answer_ref: {ref}\n" if ref else ""
        plan = feature / "PLAN.md"
        _rewrite(plan, lambda t: t.replace(
            "status: active\n",
            "status: active\njudge_disabled: true\n"
            f"judge_disabled_reason: {json.dumps(text)}\n"
            + (f"judge_disabled_answer_ref: {ref}\n" if ref else ""), 1))
        wu = feature / "WU-01-impl.md"
        wu.write_text(wu.read_text().replace(
            "re_arm_count: 1\n",
            "re_arm_count: 1\njudge_edit_acknowledged:\n"
            "  paths: [specfuse/loop/lint_plan.py]\n"
            f"  reason: {json.dumps(text)}\n"
            + (f"  answer_ref: {ref}\n" if ref else ""), 1)
            .replace("    answer_ref: \n", ""))
        (feature / "WU-02-human.md").write_text(
            "---\n"
            f"id: {fid}/T02\n"
            "type: human\n"
            "status: done\n"
            f"evidence: {json.dumps(text)}\n"
            f"{refline}"
            "---\n\n# human\n"
        )
        return feature

    def lint(self, feature: Path) -> tuple[list[str], list[str]]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            errs = lint_plan.lint(feature)
        out = [ln for ln in buf.getvalue().splitlines()
               if ln.startswith(("WARN:", "NOTE:")) and "answer" in ln.lower()
               or ln.startswith("NOTE:")]
        # The fixture puts the acknowledgement on an implementation unit so one
        # folder holds all four fields; the unrelated placement error is dropped.
        errs = [e for e in errs if "only a `close` unit" not in e]
        return [e for e in errs if "answer_ref" in e or "re_arm_history" in e
                or "judge_" in e or "evidence" in e or "byte-equal" in e], out


FIELDS = ["re_arm_history[0].reason", "judge_edit_acknowledged.reason", "evidence",
          "judge_disabled_reason"]


class FieldsTest(_FieldsBase):
    def test_missing_reference_warns_once_per_field(self):
        errs, out = self.lint(self.build(None))
        self.assertEqual([e for e in errs if "answer_ref" in e], [])
        warns = [ln for ln in out if ln.startswith("WARN:")]
        for field in FIELDS:
            hits = [w for w in warns if field in w]
            self.assertEqual(len(hits), 1, (field, warns))
        self.assertIn("WU-01-impl.md", [w for w in warns if FIELDS[0] in w][0])
        self.assertIn("WU-02-human.md", [w for w in warns if "evidence" in w][0])
        self.assertIn("PLAN.md", [w for w in warns if "judge_disabled" in w][0])

    def test_matching_reference_passes_every_field(self):
        errs, out = self.lint(self.build(REF))
        self.assertEqual(errs, [])
        self.assertEqual([ln for ln in out if ln.startswith("WARN:")], [])

    def test_one_changed_character_is_an_error_in_every_field(self):
        errs, _ = self.lint(self.build(REF, text=TEXT.replace("gh", "gx")))
        for field in FIELDS:
            hits = [e for e in errs if field in e and REF in e]
            self.assertEqual(len(hits), 1, (field, errs))

    def test_standalone_feature_exempt(self):
        errs, out = self.lint(self.build(None, fid="FEAT-2026-9999"))
        self.assertEqual(errs, [])
        self.assertEqual([ln for ln in out if ln.startswith("WARN:") and "answer_ref" in ln], [])


class MalformedTest(_FieldsBase):
    BAD = "INIT-2026-0001#needs_human/Bad Slug"

    def test_malformed_is_an_error_in_every_field(self):
        errs, _ = self.lint(self.build(json.dumps(self.BAD)))
        for field in ("re_arm_history[0].answer_ref", "judge_edit_acknowledged.answer_ref",
                      "WU-02-human.md: answer_ref", "judge_disabled_answer_ref"):
            self.assertEqual(len([e for e in errs if field in e]), 1, (field, errs))

    def test_malformed_is_an_error_with_state_unset(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("SPECFUSE_ORCH_STATE")
            errs, _ = self.lint(self.build(json.dumps(self.BAD)))
        self.assertEqual(len([e for e in errs if "does not match" in e]), 4, errs)


class UnreachableTest(_FieldsBase):
    def check(self):
        errs, out = self.lint(self.build(REF))
        self.assertEqual(errs, [])
        notes = [ln for ln in out if ln.startswith("NOTE:")]
        self.assertEqual(len(notes), 1, out)
        return notes[0]

    def test_state_unset(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("SPECFUSE_ORCH_STATE")
            self.assertIn("SPECFUSE_ORCH_STATE", self.check())

    def test_no_specfuse_on_path(self):
        empty = self.root / "empty-bin"
        empty.mkdir()
        with mock.patch.dict(os.environ, {"PATH": str(empty)}):
            self.assertIn("specfuse", self.check())

    def test_command_fails_with_exit_one(self):
        fake = self.root / "bin" / "specfuse"
        fake.write_text(f"#!{sys.executable}\nimport sys\nsys.exit(1)\n")
        self.assertIn("exited 1", self.check())

    def test_a_hung_command_is_cut_off_and_skipped(self):
        """#3896: a hung orchestrator must not hang the plan lint."""
        fake = self.root / "bin" / "specfuse"
        fake.write_text(f"#!{sys.executable}\nimport time\ntime.sleep(30)\n")
        with mock.patch.object(answer_refs, "ANSWER_SHOW_TIMEOUT_SECONDS", 0.5):
            note = self.check()
        self.assertIn("timed out", note)

    def test_unknown_reference_is_still_an_error(self):
        unknown = "INIT-2026-0001#needs_human/nope"
        errs, _ = self.lint(self.build(unknown))
        self.assertEqual(len([e for e in errs if "does not resolve" in e]), 4, errs)


STANDING = "INIT-2026-0001#standing/rearm-sandbox"
T_ENTRY = "2026-12-02T10:00:00+00:00"


def _standing(**over) -> dict:
    payload = {
        "kind": "standing", "ref": STANDING, "initiative": "INIT-2026-0001",
        "id": "rearm-sandbox", "text": "Re-arm after a sandbox failure.",
        "at": "2026-12-01T09:00:00+00:00", "via": "cli",
        "scope": ["re-arm-non-code-failure"],
        "revoked": False, "revoked_at": None, "revoked_text": None,
    }
    payload.update(over)
    return payload


def _outcome(ts: str, outcome: str, failure_class, wu_id: str = "INIT-2026-0001/F01/T01") -> dict:
    return {"timestamp": ts, "correlation_id": wu_id, "event_type": "attempt_outcome",
            "source": "driver", "payload": {"attempt": 1, "outcome": outcome,
                                            "failure_class": failure_class}}


_GOOD_EVIDENCE = ('    failure_evidence:\n'
                  '      gate: tests\n'
                  '      command: "gh auth status"\n'
                  '      output: "error: not logged in"\n')


class _StandingBase(_Base):
    """Orchestrated feature whose only re-arm entry cites a standing reference."""

    FID = "INIT-2026-0001/F01"

    def build(self, *, answer=None, events=None, evidence=_GOOD_EVIDENCE,
              ref=STANDING, entry_ts=T_ENTRY) -> Path:
        self.answers.write_text(json.dumps({STANDING: answer or _standing()}))
        feature = self.feature(self.FID, "operator reason", ref)
        wu = feature / "WU-01-impl.md"
        text = wu.read_text()
        text = text.replace("    timestamp: 2026-12-02T10:00:00+00:00\n",
                            f"    timestamp: {entry_ts}\n")
        text = text.replace(f"    answer_ref: {ref}\n",
                            f"    answer_ref: {ref}\n{evidence}")
        wu.write_text(text)
        if events is None:
            events = [_outcome("2026-12-02T09:00:00+00:00", "could_not_run", "sandbox")]
        (feature / "events.jsonl").write_text(
            "".join(json.dumps(e) + "\n" for e in events))
        return feature

    def errs(self, feature: Path) -> list[str]:
        with contextlib.redirect_stdout(io.StringIO()):
            return [e for e in lint_plan.lint(feature)
                    if "answer_ref" in e or "re_arm_history" in e]

    def assertOneError(self, feature: Path, *needles: str) -> None:
        errs = self.errs(feature)
        self.assertEqual(len(errs), 1, errs)
        for needle in needles:
            self.assertIn(needle, errs[0])


class StandingPassTest(_StandingBase):
    def test_all_conditions_hold(self):
        self.assertEqual(self.errs(self.build()), [])

    def test_environment_class_passes(self):
        feature = self.build(events=[
            _outcome("2026-12-02T09:00:00+00:00", "could_not_run", "environment")])
        self.assertEqual(self.errs(feature), [])

    def test_revoked_after_entry_passes(self):
        feature = self.build(answer=_standing(
            revoked=True, revoked_at="2026-12-03T00:00:00+00:00"))
        self.assertEqual(self.errs(feature), [])

    def test_at_equal_to_entry_time_passes(self):
        feature = self.build(answer=_standing(at=T_ENTRY))
        self.assertEqual(self.errs(feature), [])

    def test_offsets_compare_as_instants(self):
        feature = self.build(answer=_standing(at="2026-12-02T11:00:00+02:00"))
        self.assertEqual(self.errs(feature), [])

    def test_reason_text_need_not_equal_standing_text(self):
        feature = self.build()
        self.assertNotEqual("operator reason", _standing()["text"])
        self.assertEqual(self.errs(feature), [])

    def test_last_outcome_before_entry_is_the_one_that_counts(self):
        feature = self.build(events=[
            _outcome("2026-12-02T08:00:00+00:00", "failed", "tests"),
            _outcome("2026-12-02T09:00:00+00:00", "could_not_run", "sandbox"),
            _outcome("2026-12-02T11:00:00+00:00", "failed", "tests"),
            _outcome("2026-12-02T09:30:00+00:00", "failed", "tests", wu_id="INIT-2026-0001/F01/T09"),
        ])
        self.assertEqual(self.errs(feature), [])


class StandingFailTest(_StandingBase):
    def test_scope_missing(self):
        self.assertOneError(self.build(answer=_standing(scope=["other"])),
                            "re-arm-non-code-failure", STANDING)

    def test_scope_absent(self):
        answer = _standing()
        del answer["scope"]
        self.assertOneError(self.build(answer=answer), "re-arm-non-code-failure")

    def test_at_after_entry(self):
        self.assertOneError(self.build(answer=_standing(at="2026-12-02T10:00:01+00:00")),
                            "after", STANDING)

    def test_revoked_before_entry(self):
        feature = self.build(answer=_standing(
            revoked=True, revoked_at="2026-12-02T09:59:59+00:00"))
        self.assertOneError(feature, "revoked", STANDING)

    def test_revoked_without_a_date(self):
        self.assertOneError(self.build(answer=_standing(revoked=True)), "revoked")

    def test_prior_attempt_failed_tests(self):
        feature = self.build(events=[_outcome("2026-12-02T09:00:00+00:00", "failed", "tests")])
        self.assertOneError(feature, "could_not_run")

    def test_prior_attempt_null_class(self):
        feature = self.build(events=[
            _outcome("2026-12-02T09:00:00+00:00", "could_not_run", None)])
        self.assertOneError(feature, "failure_class")

    def test_no_prior_attempt(self):
        self.assertOneError(self.build(events=[]), "attempt_outcome")

    def test_only_later_or_foreign_attempts(self):
        feature = self.build(events=[
            _outcome("2026-12-02T11:00:00+00:00", "could_not_run", "sandbox"),
            _outcome("2026-12-02T09:00:00+00:00", "could_not_run", "sandbox",
                     wu_id="INIT-2026-0001/F01/T09")])
        self.assertOneError(feature, "attempt_outcome")

    def test_events_file_missing(self):
        feature = self.build()
        (feature / "events.jsonl").unlink()
        self.assertOneError(feature, "attempt_outcome")

    def test_command_empty(self):
        evidence = _GOOD_EVIDENCE.replace('"gh auth status"', '""')
        self.assertOneError(self.build(evidence=evidence), "failure_evidence", "command")

    def test_output_missing(self):
        evidence = ('    failure_evidence:\n      gate: tests\n'
                    '      command: "gh auth status"\n')
        self.assertOneError(self.build(evidence=evidence), "failure_evidence", "output")

    def test_no_failure_evidence(self):
        errs = self.errs(self.build(evidence=""))
        self.assertEqual(len(errs), 2, errs)  # command and output, each named
        self.assertTrue(all("failure_evidence" in e for e in errs))

    def test_does_not_resolve(self):
        feature = self.build()
        self.answers.write_text("{}")
        self.assertOneError(feature, "does not resolve", STANDING)

    def test_failures_are_reported_together(self):
        feature = self.build(answer=_standing(scope=[]), evidence="", events=[])
        # scope, no prior attempt, and failure_evidence.command + .output
        self.assertEqual(len(self.errs(feature)), 4)

    def test_evidence_checked_even_when_orchestrator_unreachable(self):
        feature = self.build(evidence="")
        with mock.patch.dict(os.environ):
            os.environ.pop("SPECFUSE_ORCH_STATE")
            with contextlib.redirect_stdout(io.StringIO()):
                errs = [e for e in lint_plan.lint(feature) if "failure_evidence" in e]
        self.assertEqual(len(errs), 2, errs)


class StandingPlacementTest(_FieldsBase):
    def _standing_only_in(self, where: str) -> list[str]:
        feature = self.build(None)
        ref = STANDING
        if where == "ack":
            wu = feature / "WU-01-impl.md"
            wu.write_text(wu.read_text().replace(
                "  paths: [specfuse/loop/lint_plan.py]\n",
                f"  paths: [specfuse/loop/lint_plan.py]\n  answer_ref: {ref}\n", 1))
        elif where == "human":
            wu = feature / "WU-02-human.md"
            wu.write_text(wu.read_text().replace(
                "---\n\n# human", f"answer_ref: {ref}\n---\n\n# human", 1))
        else:
            plan = feature / "PLAN.md"
            plan.write_text(plan.read_text().replace(
                "judge_disabled: true\n",
                f"judge_disabled: true\njudge_disabled_answer_ref: {ref}\n", 1))
        errs, _ = self.lint(feature)
        return [e for e in errs if STANDING in e]

    def test_in_judge_edit_acknowledged(self):
        errs = self._standing_only_in("ack")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("judge_edit_acknowledged.answer_ref", errs[0])
        self.assertIn("re_arm_history", errs[0])

    def test_in_human_unit(self):
        errs = self._standing_only_in("human")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("WU-02-human.md: answer_ref", errs[0])

    def test_in_judge_disabled_answer_ref(self):
        errs = self._standing_only_in("plan")
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("judge_disabled_answer_ref", errs[0])

    def test_placement_error_with_state_unset(self):
        with mock.patch.dict(os.environ):
            os.environ.pop("SPECFUSE_ORCH_STATE")
            errs = self._standing_only_in("human")
        self.assertEqual(len(errs), 1, errs)


class PreviousScaffoldTest(unittest.TestCase):
    def test_previous_feature_lints_the_same_without_the_rule(self):
        repo = Path(__file__).resolve().parent.parent
        folders = sorted((repo / ".specfuse" / "features").glob("FEAT-LOOP-2026-0267-*"))
        if not folders:
            self.skipTest("FEAT-LOOP-2026-0267 folder not in this checkout")
        with contextlib.redirect_stdout(io.StringIO()):
            with_rule = lint_plan.lint(folders[0])
            with mock.patch("specfuse.loop.answer_refs.lint_answer_refs", return_value=[]):
                without = lint_plan.lint(folders[0])
        self.assertEqual(with_rule, without)


if __name__ == "__main__":
    unittest.main()
