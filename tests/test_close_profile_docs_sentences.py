#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3952 — FEAT-LOOP-2026-0272 clause 7, pinned by sentences, not needles.

Criterion: "`/draft-feature` (canonical and vendored copies) states the
decision-21 threshold and writes the key; `/arm-gate` runs that CLI.
`close-discipline.md` and its packaged copy name both profiles, what each
requires, the off-plan fallback and why."

`CloseProfileDocsTest` (tests/test_close_profile_docs.py) asserts single
needles, so the threshold could lose "one gate", the adopted-feature and
"larger features" sentences could go, `/arm-gate` could lose `--gate <N>`, and
the rule's paragraphs could lose their substance without a red test. These
tests assert each sentence whole (whitespace-normalised, so re-wrapping is
free) in every copy, and a two-gate CLI fixture pins the CLI's default gate
to the first gate not passed.
"""

from __future__ import annotations

import contextlib
import io
import re
import unittest
from pathlib import Path

from tests._workspace import integration_workspace
from tests.test_close_profile_oracle import _BODY, _git
from tests.test_gate_eval import _write_event

from specfuse.loop import close_profile

REPO_ROOT = Path(__file__).resolve().parent.parent
RULES = (
    REPO_ROOT / ".specfuse/rules/close-discipline.md",
    REPO_ROOT / "specfuse/loop/data/rules/close-discipline.md",
)
SKILL_BASES = ("plugins/specfuse/skills", ".specfuse/skills")

DRAFT_FEATURE_SENTENCES = (
    # The decision-21 threshold and the key it writes.
    "A standalone feature (no `initiative:`) with one gate and at most 5 "
    "substantive units: recommend the `light` close profile and, on accept, "
    "write `close_profile: light` in PLAN.md frontmatter.",
    "Larger features write no key (default `full`).",
    "Never write `close_profile:` for an adopted feature: it defaults to "
    "`light` from its `initiative:`.",
)

ARM_GATE_SENTENCES = (
    "`python3 -m specfuse.loop.close_profile <feature-dir> --gate <N>` for the "
    "gate being armed",
)

RULE_SENTENCES = (
    # Both profiles, and what `light` drops.
    "`full` is the ceremony §1–§5 describe.",
    "`light` drops one requirement and keeps the rest: `close-b` and "
    "`close-intermediate-b` (the lesson) are `full` only",
    # The minimum a `light` close still writes.
    "**Minimum `RETROSPECTIVE.md` under `light`.** The `verdict:`, "
    "`## Measurements` (§1) and `## Consumer-visible contract changes` (§3).",
    # The off-plan fallback.
    "A declared `light` becomes `full` for a gate when "
    "`loop.reflection_required` reports the gate off plan",
    # Why.
    "**Why.** On adopted features (#3936) the lesson and the per-clause "
    "retrospective were written on gates that stayed on plan",
    "the off-plan fallback keeps the full ceremony for the gates that earn it.",
)


def _flat(path: Path) -> str:
    return re.sub(r"\s+", " ", path.read_text())


def _skill(base: str, name: str) -> Path:
    return REPO_ROOT / base / name / "SKILL.md"


class CloseProfileDocSentencesTest(unittest.TestCase):

    def _assert_sentences(self, path: Path, sentences: tuple[str, ...]) -> None:
        text = _flat(path)
        for sentence in sentences:
            with self.subTest(path=str(path.relative_to(REPO_ROOT)), sentence=sentence):
                self.assertIn(sentence, text)

    def test_draft_feature_states_threshold_and_key_rules(self):
        for base in SKILL_BASES:
            self._assert_sentences(_skill(base, "draft-feature"), DRAFT_FEATURE_SENTENCES)

    def test_arm_gate_runs_the_cli_for_the_gate(self):
        for base in SKILL_BASES:
            self._assert_sentences(_skill(base, "arm-gate"), ARM_GATE_SENTENCES)

    def test_rule_and_packaged_copy_state_each_paragraph(self):
        for rule in RULES:
            self._assert_sentences(rule, RULE_SENTENCES)


FEATURE = "FEAT-9999"


def _two_gate_feature(root: Path) -> Path:
    """An adopted feature: gate 1 passed but off plan (a replan), gate 2 open and on plan."""
    fdir = root / ".specfuse" / "features" / f"{FEATURE}-test"
    fdir.mkdir(parents=True)
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: {FEATURE}\ntitle: Test\nbranch: feat/test\n"
        "roadmap_goal: test\nstatus: active\ninitiative: INIT-2026-0001\n---\n\n"
        "# Plan\n\n```yaml\ngates:\n"
        "  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
        f"      - id: {FEATURE}/T01\n        file: WU-01.md\n        depends_on: []\n"
        f"      - id: {FEATURE}/G1-CLOSE\n        file: WU-90.md\n"
        f"        depends_on: [{FEATURE}/T01]\n"
        "  - gate: 2\n    file: GATE-02.md\n    work_units:\n"
        f"      - id: {FEATURE}/T02\n        file: WU-02.md\n        depends_on: []\n"
        f"      - id: {FEATURE}/G2-CLOSE\n        file: WU-91.md\n"
        f"        depends_on: [{FEATURE}/T02]\n```\n"
    )
    for n, status in ((1, "passed"), (2, "open")):
        (fdir / f"GATE-0{n}.md").write_text(
            f"---\ngate: {n}\nstatus: {status}\nfeature_oracle: \"true\"\n---\n\n"
            f"# Gate {n}\n"
        )
    for name, wu_id, wu_type, status in (
        ("WU-01.md", "T01", "implementation", "done"),
        ("WU-90.md", "G1-CLOSE", "close", "done"),
        ("WU-02.md", "T02", "implementation", "pending"),
        ("WU-91.md", "G2-CLOSE", "close", "pending"),
    ):
        (fdir / name).write_text(
            f"---\nid: {FEATURE}/{wu_id}\ntype: {wu_type}\nstatus: {status}\n"
            f"attempts: 0\n---\n{_BODY}"
        )
    _write_event(fdir, f"{FEATURE}/T01", "task_completed")
    _write_event(fdir, f"{FEATURE}/T01", "replan")
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "base")
    return fdir


class MultiGateCliTest(unittest.TestCase):

    def _run(self, fdir: Path, *extra: str) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = close_profile.main([str(fdir), *extra])
        return rc, buf.getvalue()

    def test_default_gate_is_the_first_not_passed(self):
        with integration_workspace() as root:
            fdir = _two_gate_feature(root)
            rc, out = self._run(fdir)
        self.assertEqual(rc, 0)
        self.assertEqual(
            out.strip(),
            "close profile: light (initiative INIT-2026-0001; gate 2 on plan)",
        )

    def test_explicit_gate_reaches_the_passed_off_plan_gate(self):
        with integration_workspace() as root:
            fdir = _two_gate_feature(root)
            rc, out = self._run(fdir, "--gate", "1")
        self.assertEqual(rc, 0)
        self.assertIn("close profile: full", out)
        self.assertIn("gate 1 off plan", out)


if __name__ == "__main__":
    unittest.main()
