#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Answer references for human-only fields (FEAT-LOOP-2026-0268).

In an orchestrated feature (PLAN.md `feature_id` starting `INIT-`) a field that
must hold a person's own words can carry a sibling `answer_ref` naming the
orchestrator's recorded answer. `lint_answer_refs` resolves the reference with
`specfuse pm answer show --ref <ref> --json --state-root $SPECFUSE_ORCH_STATE`
and compares the field text with `answer.text` byte for byte.

All four human-only fields are checked (T02): `re_arm_history[].reason`,
`judge_edit_acknowledged.reason`, a `type: human` unit's `evidence`, and PLAN.md
`judge_disabled_reason`. A field with text and no reference prints one `WARN:`
line. A malformed reference is an error. When the orchestrator cannot be asked
(`SPECFUSE_ORCH_STATE` unset, no `specfuse` on PATH, or the command failing
other than with exit 2) resolution is skipped with one `NOTE:` line. Standing
references are a later unit.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

from . import _miniyaml

# Decision 2: INIT-YYYY-NNNN#needs_human/<slug> or #standing/<slug>.
ANSWER_REF_RE = re.compile(
    r"^(INIT-\d{4}-\d{4})#(needs_human|standing)/([a-z0-9][a-z0-9-]{0,63})$"
)

STATE_ENV = "SPECFUSE_ORCH_STATE"


def _is_orchestrated(feature_dir: Path) -> bool:
    from .lint_plan import read_frontmatter  # deferred: lint_plan imports this module's caller
    try:
        fm, _ = read_frontmatter(feature_dir / "PLAN.md")
    except (OSError, _miniyaml.MiniYAMLError):
        return False
    return str(fm.get("feature_id") or "").startswith("INIT-")


def resolve_answer(ref: str, state_root: str) -> dict | None:
    """Return the parsed `answer show --json` payload, or None when the
    reference does not resolve (exit 2). Raises OSError / ValueError for any
    other failure so the caller can tell "unknown" from "could not ask"."""
    proc = subprocess.run(
        ["specfuse", "pm", "answer", "show", "--ref", ref, "--json",
         "--state-root", state_root],
        capture_output=True, text=True, check=False,
    )
    if proc.returncode == 2:
        return None
    if proc.returncode != 0:
        raise ValueError(f"specfuse pm answer show exited {proc.returncode}")
    return json.loads(proc.stdout)


def _judge_disabled(plan_fm: dict) -> bool:
    """Same truthiness as `loop._judge_disabled` (not imported: loop.py is heavy)."""
    value = plan_fm.get("judge_disabled")
    if isinstance(value, bool):
        return value
    return isinstance(value, str) and value.strip().lower() == "true"


def _collect_fields(feature_dir: Path) -> list[tuple[str, str, object, object]]:
    """(file name, field label, text, answer_ref) for every human-only field
    present in the feature. `answer_ref` is the raw value, None when absent."""
    from .lint_plan import read_frontmatter  # deferred: see _is_orchestrated

    found: list[tuple[str, str, object, object]] = []
    try:
        pfm, _ = read_frontmatter(feature_dir / "PLAN.md")
    except (OSError, _miniyaml.MiniYAMLError):
        pfm = {}
    if _judge_disabled(pfm):
        found.append(("PLAN.md", "judge_disabled_reason",
                      pfm.get("judge_disabled_reason"),
                      pfm.get("judge_disabled_answer_ref")))
    for wfile in sorted(feature_dir.glob("WU-*.md")):
        try:
            wfm, _ = read_frontmatter(wfile)
        except (OSError, _miniyaml.MiniYAMLError):
            continue
        history = wfm.get("re_arm_history")
        if isinstance(history, list):
            for i, entry in enumerate(history):
                if isinstance(entry, dict):
                    found.append((wfile.name, f"re_arm_history[{i}].reason",
                                  entry.get("reason"), entry.get("answer_ref")))
        ack = wfm.get("judge_edit_acknowledged")
        if isinstance(ack, dict):
            found.append((wfile.name, "judge_edit_acknowledged.reason",
                          ack.get("reason"), ack.get("answer_ref")))
        if wfm.get("type") == "human" and "evidence" in wfm:
            found.append((wfile.name, "evidence",
                          wfm.get("evidence"), wfm.get("answer_ref")))
    return found


def _ref_field(field: str) -> str:
    """The label of the reference that sits next to `field`."""
    if field == "judge_disabled_reason":
        return "judge_disabled_answer_ref"
    if field == "evidence":
        return "answer_ref"
    return field.rsplit(".", 1)[0] + ".answer_ref" if "." in field else "answer_ref"


def lint_answer_refs(feature_dir: Path) -> list[str]:
    """Return errors for answer references in an orchestrated feature.

    Warnings and the skipped-resolution note are printed, not returned."""
    errs: list[str] = []
    if not _is_orchestrated(feature_dir):
        return errs
    state_root = os.environ.get(STATE_ENV)
    skip_cause: str | None = None
    if not state_root:
        skip_cause = f"{STATE_ENV} is not set"
    elif shutil.which("specfuse") is None:
        skip_cause = "no `specfuse` command on PATH"
    noted = False

    def note(cause: str) -> None:
        nonlocal noted
        if not noted:
            noted = True
            print(f"NOTE: answer-reference resolution skipped: {cause}; "
                  f"the pattern checks still ran")

    for fname, field, text, ref in _collect_fields(feature_dir):
        ref_field = _ref_field(field)
        where = f"{fname}: {ref_field}"
        if ref is None or ref == "":
            if isinstance(text, str) and text.strip():
                print(f"WARN: {fname}: {field} holds a person's words but has "
                      f"no {ref_field}; name the orchestrator's recorded answer "
                      f"it came from")
            continue
        if not isinstance(ref, str) or not ANSWER_REF_RE.match(ref):
            errs.append(
                f"ERROR: {where} {ref!r} does not match the answer-reference "
                f"pattern INIT-YYYY-NNNN#(needs_human|standing)/<slug>"
            )
            continue
        if ANSWER_REF_RE.match(ref).group(2) != "needs_human":
            continue  # T03: standing references
        if skip_cause is not None:
            note(skip_cause)
            continue
        try:
            payload = resolve_answer(ref, state_root)
        except (OSError, ValueError) as exc:
            skip_cause = f"asking the orchestrator failed ({exc})"
            note(skip_cause)
            continue
        if payload is None:
            errs.append(
                f"ERROR: {where} {ref!r} does not resolve: the orchestrator "
                f"has no recorded answer under that reference"
            )
            continue
        answer = payload.get("answer") if isinstance(payload, dict) else None
        answer_text = answer.get("text") if isinstance(answer, dict) else None
        if text != answer_text:
            errs.append(
                f"ERROR: {fname}: {field} is not byte-equal to the answer "
                f"recorded under {ref_field} {ref!r}; a human-only field must "
                f"hold the person's own words"
            )
    return errs
