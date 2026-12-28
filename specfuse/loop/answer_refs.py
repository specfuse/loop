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
other than with exit 2) resolution is skipped with one `NOTE:` line.

A `standing` reference is accepted only in `re_arm_history[].answer_ref` (T03),
and only when the authorization covers `re-arm-non-code-failure`, was recorded
at or before the entry's `timestamp` T, was not revoked before T, the unit's
last `attempt_outcome` before T is `could_not_run` with `failure_class`
`sandbox` or `environment`, and the entry's `failure_evidence` has a non-empty
`command` and `output`. Its text is not compared with the field.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path

from . import _miniyaml

# Decision 2: INIT-YYYY-NNNN#needs_human/<slug> or #standing/<slug>.
ANSWER_REF_RE = re.compile(
    r"^(INIT-\d{4}-\d{4})#(needs_human|standing)/([a-z0-9][a-z0-9-]{0,63})$"
)

STATE_ENV = "SPECFUSE_ORCH_STATE"

STANDING_SCOPE = "re-arm-non-code-failure"
NON_CODE_CLASSES = ("sandbox", "environment")


def _is_orchestrated(feature_dir: Path) -> bool:
    from .lint_plan import read_frontmatter  # deferred: lint_plan imports this module's caller
    try:
        fm, _ = read_frontmatter(feature_dir / "PLAN.md")
    except (OSError, _miniyaml.MiniYAMLError):
        return False
    return str(fm.get("feature_id") or "").startswith("INIT-")


#: How long `specfuse pm answer show` may take before the lint stops waiting
#: and skips the resolution checks, as for an unreachable orchestrator (#3896).
#: A hung command (a locked state repo, a credential prompt) would otherwise
#: hang `specfuse lint` and every gate that runs it.
ANSWER_SHOW_TIMEOUT_SECONDS = 30


def resolve_answer(ref: str, state_root: str) -> dict | None:
    """Return the parsed `answer show --json` payload, or None when the
    reference does not resolve (exit 2). Raises OSError / ValueError for any
    other failure, a timeout included, so the caller can tell "unknown" from
    "could not ask"."""
    try:
        proc = subprocess.run(
            ["specfuse", "pm", "answer", "show", "--ref", ref, "--json",
             "--state-root", state_root],
            capture_output=True, text=True, check=False,
            timeout=ANSWER_SHOW_TIMEOUT_SECONDS,
        )
    except subprocess.TimeoutExpired as exc:
        raise OSError(f"specfuse pm answer show timed out after "
                      f"{ANSWER_SHOW_TIMEOUT_SECONDS} s") from exc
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


def _collect_fields(feature_dir: Path) -> list[tuple[str, str, object, object, object]]:
    """(file name, field label, text, answer_ref, re-arm context) for every
    human-only field present in the feature. `answer_ref` is the raw value,
    None when absent. The context is `(unit id, history entry)` for a
    `re_arm_history[].reason` and None for every other field."""
    from .lint_plan import read_frontmatter  # deferred: see _is_orchestrated

    found: list[tuple[str, str, object, object, object]] = []
    try:
        pfm, _ = read_frontmatter(feature_dir / "PLAN.md")
    except (OSError, _miniyaml.MiniYAMLError):
        pfm = {}
    if _judge_disabled(pfm):
        found.append(("PLAN.md", "judge_disabled_reason",
                      pfm.get("judge_disabled_reason"),
                      pfm.get("judge_disabled_answer_ref"), None))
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
                                  entry.get("reason"), entry.get("answer_ref"),
                                  (str(wfm.get("id") or ""), entry)))
        ack = wfm.get("judge_edit_acknowledged")
        if isinstance(ack, dict):
            found.append((wfile.name, "judge_edit_acknowledged.reason",
                          ack.get("reason"), ack.get("answer_ref"), None))
        if wfm.get("type") == "human" and "evidence" in wfm:
            found.append((wfile.name, "evidence",
                          wfm.get("evidence"), wfm.get("answer_ref"), None))
    return found


def _ref_field(field: str) -> str:
    """The label of the reference that sits next to `field`."""
    if field == "judge_disabled_reason":
        return "judge_disabled_answer_ref"
    if field == "evidence":
        return "answer_ref"
    return field.rsplit(".", 1)[0] + ".answer_ref" if "." in field else "answer_ref"


def _parse_time(value: object) -> datetime | None:
    """A timezone-aware datetime from an ISO-8601 string, None when it is not
    one. A value with no offset is read as UTC."""
    if isinstance(value, datetime):
        dt = value
    elif isinstance(value, str) and value.strip():
        try:
            dt = datetime.fromisoformat(value.strip().replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    return dt if dt.tzinfo is not None else dt.replace(tzinfo=timezone.utc)


def _last_attempt_before(feature_dir: Path, wu_id: str, when: datetime) -> dict | None:
    """The unit's last `attempt_outcome` payload with a timestamp before `when`,
    matched on `correlation_id`; None when there is none."""
    best: tuple[datetime, dict] | None = None
    try:
        lines = (feature_dir / "events.jsonl").read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("event_type") != "attempt_outcome" \
                or event.get("correlation_id") != wu_id:
            continue
        ts = _parse_time(event.get("timestamp"))
        payload = event.get("payload")
        if ts is None or ts >= when or not isinstance(payload, dict):
            continue
        if best is None or ts >= best[0]:
            best = (ts, payload)
    return best[1] if best else None


def _standing_evidence_errors(feature_dir: Path, ctx: tuple[str, dict]) -> list[str]:
    """Conditions on a standing re-arm that need no orchestrator: the prior
    attempt and the recorded evidence. Each message names its condition."""
    wu_id, entry = ctx
    problems: list[str] = []
    when = _parse_time(entry.get("timestamp"))
    if when is None:
        problems.append("its re-arm entry has no readable `timestamp`, so the "
                        "attempt it follows cannot be found")
    else:
        prior = _last_attempt_before(feature_dir, wu_id, when)
        if prior is None:
            problems.append(f"no `attempt_outcome` for {wu_id or 'the unit'} in "
                            f"events.jsonl before the re-arm at {entry.get('timestamp')}")
        elif prior.get("outcome") != "could_not_run":
            problems.append(f"the attempt the re-arm follows has outcome "
                            f"{prior.get('outcome')!r}, not `could_not_run`")
        elif prior.get("failure_class") not in NON_CODE_CLASSES:
            problems.append(f"the `could_not_run` attempt the re-arm follows has "
                            f"failure_class {prior.get('failure_class')!r}, not "
                            f"`sandbox` or `environment`")
    evidence = entry.get("failure_evidence")
    for key in ("command", "output"):
        value = evidence.get(key) if isinstance(evidence, dict) else None
        if not (isinstance(value, str) and value.strip()):
            problems.append(f"`failure_evidence.{key}` is missing or empty")
    return problems


def _standing_authorization_errors(payload: dict, ctx: tuple[str, dict]) -> list[str]:
    """Conditions on the resolved authorization itself: scope, `at` and revocation."""
    problems: list[str] = []
    when = _parse_time(ctx[1].get("timestamp"))
    scope = payload.get("scope")
    if not (isinstance(scope, list) and STANDING_SCOPE in scope):
        problems.append(f"its scope {scope!r} does not include `{STANDING_SCOPE}`")
    if when is None:
        return problems  # the entry's own timestamp is reported by the evidence checks
    at = _parse_time(payload.get("at"))
    if at is None:
        problems.append(f"its `at` {payload.get('at')!r} is not a readable time")
    elif at > when:
        problems.append(f"it was recorded at {payload.get('at')}, after the re-arm "
                        f"at {ctx[1].get('timestamp')}")
    if payload.get("revoked"):
        revoked_at = _parse_time(payload.get("revoked_at"))
        if revoked_at is None:
            problems.append("it is revoked and has no readable `revoked_at`")
        elif revoked_at <= when:
            problems.append(f"it was revoked at {payload.get('revoked_at')}, "
                            f"not after the re-arm at {ctx[1].get('timestamp')}")
    return problems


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

    for fname, field, text, ref, ctx in _collect_fields(feature_dir):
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
        standing = ANSWER_REF_RE.match(ref).group(2) == "standing"
        if standing and ctx is None:
            errs.append(
                f"ERROR: {where} {ref!r} is a standing reference; one is "
                f"accepted only in re_arm_history[].answer_ref"
            )
            continue
        if standing:
            for problem in _standing_evidence_errors(feature_dir, ctx):
                errs.append(f"ERROR: {where} {ref!r} cannot authorize this "
                            f"re-arm: {problem}")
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
        if standing:
            if not isinstance(payload, dict):
                payload = {}
            for problem in _standing_authorization_errors(payload, ctx):
                errs.append(f"ERROR: {where} {ref!r} cannot authorize this "
                            f"re-arm: {problem}")
            continue  # no text equality for a standing reference
        answer = payload.get("answer") if isinstance(payload, dict) else None
        answer_text = answer.get("text") if isinstance(answer, dict) else None
        if text != answer_text:
            errs.append(
                f"ERROR: {fname}: {field} is not byte-equal to the answer "
                f"recorded under {ref_field} {ref!r}; a human-only field must "
                f"hold the person's own words"
            )
    return errs
