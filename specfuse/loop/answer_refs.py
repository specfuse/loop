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

T01 walking skeleton: only `re_arm_history[].reason` is checked, and only
`needs_human` references. The other fields, the missing-reference warnings, the
unreachable-orchestrator note and standing references are later units.
"""

from __future__ import annotations

import json
import os
import re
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


def lint_answer_refs(feature_dir: Path) -> list[str]:
    """Return errors for answer references in an orchestrated feature."""
    from .lint_plan import read_frontmatter  # deferred: see _is_orchestrated

    errs: list[str] = []
    if not _is_orchestrated(feature_dir):
        return errs
    state_root = os.environ.get(STATE_ENV)
    if not state_root:
        return errs  # T02: one note line for the skipped resolution checks

    for wfile in sorted(feature_dir.glob("WU-*.md")):
        try:
            wfm, _ = read_frontmatter(wfile)
        except (OSError, _miniyaml.MiniYAMLError):
            continue
        history = wfm.get("re_arm_history")
        if not isinstance(history, list):
            continue
        for i, entry in enumerate(history):
            if not isinstance(entry, dict):
                continue
            ref = entry.get("answer_ref")
            if not isinstance(ref, str) or not ref:
                continue  # T02: missing-reference warning
            field = f"re_arm_history[{i}].answer_ref"
            where = f"{wfile.name}: {field}"
            if not ANSWER_REF_RE.match(ref):
                errs.append(
                    f"ERROR: {where} {ref!r} does not match the answer-reference "
                    f"pattern INIT-YYYY-NNNN#(needs_human|standing)/<slug>"
                )
                continue
            if ANSWER_REF_RE.match(ref).group(2) != "needs_human":
                continue  # T03: standing references
            try:
                payload = resolve_answer(ref, state_root)
            except (OSError, ValueError):
                continue  # T02: unreachable orchestrator, one note line
            if payload is None:
                errs.append(
                    f"ERROR: {where} {ref!r} does not resolve: the orchestrator "
                    f"has no recorded answer under that reference"
                )
                continue
            text = (payload.get("answer") or {}).get("text")
            reason = entry.get("reason")
            if reason != text:
                errs.append(
                    f"ERROR: {wfile.name}: re_arm_history[{i}].reason is not "
                    f"byte-equal to the answer recorded under {field} {ref!r}; "
                    f"a human-only field must hold the person's own words"
                )
    return errs
