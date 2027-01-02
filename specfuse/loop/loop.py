#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""
Specfuse loop driver — single-repo, exploded-layout edition.

A "dumb driver, smart spec" loop in the Ralph tradition. Intelligence lives in the
work-unit files and the verification gates, never here. Per feature, per gate, the
driver:

  1. reads the task GRAPH from PLAN.md (gate order, WU membership, dependencies),
  2. finds the next ready work units in the current gate,
  3. dispatches each as a FRESH `claude -p` session with its declared model,
     handing it the WU file's prompt body,
  4. acts as the exit oracle by running the WU's verification ITSELF,
  5. on pass: makes one squashed, trailer-carrying commit per WU,
  6. on fail: re-dispatches a fresh session carrying the failure evidence, up to
     MAX_ATTEMPTS, then escalates (blocked_human) and halts the gate,
  7. when every WU in the gate is done — including the closing sequence
     (retrospective -> lessons -> docs -> plan-next) — marks the gate
     awaiting_review and stops for human reflection.

Ownership (one fact, one home):
  - PLAN.md  owns the SHAPE   : gates, which WUs are in them, dependency edges.
  - GATE-NN  owns the GATE    : gate status + definition of done + reflection.
  - WU-*.md  owns ITSELF      : type, model, status, attempts + the prompt body.

Durable state lives in those files, git history, and the per-feature event log —
never in a context window. Each dispatch is a fresh session. That is the Ralph
property, kept at work-unit granularity because units are crafted to land in one pass.

Two things differ in the orchestrator and are isolated behind `Backend`:
  - STATE BACKEND : status in WU/GATE files here; GitHub issue labels + registry there.
  - DISPATCH      : subprocess here; inbox + polling loop there.
Swap those; everything else is portable.
"""

from __future__ import annotations

import argparse
import atexit
import concurrent.futures
import contextlib
import datetime as dt
import fnmatch
import functools
import glob
import hashlib
import inspect
import json
import logging
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import tempfile
import threading
import time
import traceback
import types
import uuid
from dataclasses import dataclass, field, replace as _dataclass_replace
from pathlib import Path

from . import _filelock
from . import _miniyaml
from . import _wu_sections
from . import criteria_state
from . import herdr as _herdr
from . import progress as _progress
from . import ids as _ids
from . import scaffold as _scaffold
from . import scratch as _scratch
from . import session_profile
from . import stop_rules
from .changelog import ENTRY_CLASSES
from .closing_requirements import (
    CHANGELOG_PATH,
    CONSUMER_VISIBLE_HEADING,
    CONTRACT_CHANGES_ACKNOWLEDGED_KEY,
    COST_ANALYSIS_HEADING,
    COST_ANALYSIS_HEADING_RE,
    DOCS_PREFIX,
    FAILURE_CLASS_HEADING_MARKDOWN,
    FAILURE_CLASS_HEADING_RE,
    FOLLOW_UP_LABEL,
    FOLLOW_UPS_FILENAME,
    LEARNINGS_PATH,
    LEARNINGS_PENDING_FILENAME,
    LEGACY_VERDICT_VALUES,
    NO_FAILURES_SENTINEL,
    NOTHING_GENERALIZES_PHRASE,
    POST_MERGE_CHECKLIST_HEADING,
    POST_MERGE_CHECKLIST_HEADING_RE,
    POST_MERGE_LABEL,
    RETROSPECTIVE_FILENAME,
    ROADMAP_PATH,
    VERDICT_MIGRATION_NOTE,
    VERDICT_VALUES,
    acknowledged_contract_changes,
    changelog_exists,
    changelog_has_entry_for_feature,
    consumer_visible_section_is_na,
    contract_change_problems,
    find_consumer_visible_section,
    find_post_merge_checklist_section,
    gate_review_filename,
    gate_section_heading_re,
    is_followup_grouping,
    learnings_staging_is_required,
    plan_text_corpus,
    unacknowledged_changes,
    parse_followup_entries,
)
from .escalation import (
    _correlation_marker as _escalation_correlation_marker,
    _PART_HEADINGS as ESCALATION_PART_HEADINGS,
    CREATED_NUMBER_UNKNOWN,
    emit_issue_with_body,
    issue_title,
)
from .gate_eval import (
    evaluate_auto_close,
    evaluate_off_plan_signal,
    AutoCloseDecision,
    NON_SUBSTANTIVE_TYPES,
)
from .judge import (
    JUDGE_MAX_EVIDENCE_CHARS,
    decide_driver_oracle,
    DriverOracleRecord,
    LongSuiteRecord,
    build_judge_bundle,
    parse_judge_result,
    render_judge_prompt,
)
from .arm_eval import (
    ACKNOWLEDGED_REASON_PREFIX,
    evaluate_arm_predicate,
    evaluate_terminal_judge_editing,
    terminal_judge_edit_ack_keys,
    terminal_judge_edit_acknowledgement,
)
from .arm_txn import apply_arm_transaction, plan_arm_transaction
from .build_provenance import head_tree_hash
from .cost import unit_cost_rows, unsettled_attempts, wu_lifetime_cost_usd
from .driver_edit import (
    changed_paths_for_commit, driver_paths_in, is_driver_module_path,
)
from .plan_baseline import load_plan_graph, write_baseline_if_absent

SPECFUSE_DIR = Path(".specfuse")
REPO_ROOT = SPECFUSE_DIR.parent
FEATURES_DIR = SPECFUSE_DIR / "features"
VERIFICATION_PATH = SPECFUSE_DIR / "verification.yml"
DRIVER_VERSION = "0.38.0"
# Oldest scaffold layout this driver can drive. init.sh stamps the scaffold's own
# version into `.specfuse/VERSION`; check_scaffold_version() fails loud at startup if
# the consumer's scaffold is older than this, pointing at `specfuse upgrade`. Bump
# this only when a scaffold-format change makes an older `.specfuse/` undriveable.
MIN_SCAFFOLD_VERSION = "0.2.0"
SCAFFOLD_VERSION_PATH = SPECFUSE_DIR / "VERSION"
#: Fallback attempt ceiling. Read through `resolve_max_attempts`, never
#: directly at a dispatch site — a work unit's own `max_attempts`, then the
#: project's `defaults.max_attempts` in verification.yml, take precedence
#: (#2651).
MAX_ATTEMPTS = 3  # spinning threshold: 3 failed verification cycles -> escalate


def resume_command_for(feature_id: str, start: "Path | None" = None) -> str:
    """The command that resumes *feature_id* against THIS build (#2642).

    In a checkout carrying its own source, `specfuse` resolves to the
    installed build, so telling an operator to run it resumes against
    different code than the halt came from — silently, because the run then
    looks normal. `build_provenance` already detects that condition and
    already recommends the module form; this reads the same source rather
    than restating a literal that contradicts it.

    Outside a source tree the console script is correct and is what is
    returned.
    """
    from specfuse.loop import build_provenance

    if build_provenance.source_tree_package_dir(start) is not None:
        return f"python3 -m specfuse.loop.loop --feature {feature_id}"
    return f"specfuse run --feature {feature_id}"


#: Word cap on the `.claude/CLAUDE.md` binding block, `scaffold.py:227`'s
#: comment made blocking by `check_binding_block_budget` (FEAT-2026-0111/T04).
BINDING_BLOCK_WORD_CAP = 2500

#: Relative path `binding_block_word_count`'s `files` dict keys the rules-local
#: distillate on, wired by FEAT-2026-0111/T01.
LEARNINGS_DISTILLED_RULE_PATH = ".specfuse/rules-local/learnings-distilled.md"

#: Sub-budget for `LEARNINGS_DISTILLED_RULE_PATH` within `BINDING_BLOCK_WORD_CAP`
#: (FEAT-2026-0111/T04), sized off #3272's hand-curated 47-line distillate.
#: T03's accept step cuts its ranked proposal at this word count, not at an
#: entry count.
LEARNINGS_DISTILLED_WORD_CAP = 500

_BINDING_RULES_HEADING = "## Specfuse binding rules"


def binding_block_word_count(claude_md: "Path | None" = None) -> dict:
    """Word count of every `@`-referenced file in the binding rules block.

    Parses the "## Specfuse binding rules" section of *claude_md* (default
    `REPO_ROOT/.claude/CLAUDE.md`) for its `@<path>` lines, resolves each path
    relative to `REPO_ROOT`, and sums each referenced file's word count.
    Reads the block's actual references rather than a hardcoded file list —
    a consuming project's block carries `rules-local` lines this repo's own
    block may not.

    Returns `{"total": int, "cap": BINDING_BLOCK_WORD_CAP,
    "files": {relpath: word_count, ...}}`, `files` in block order.
    """
    path = claude_md if claude_md is not None else REPO_ROOT / ".claude" / "CLAUDE.md"
    text = path.read_text(encoding="utf-8")

    refs: list[str] = []
    in_block = False
    for line in text.splitlines():
        if line.startswith(_BINDING_RULES_HEADING):
            in_block = True
            continue
        if not in_block:
            continue
        stripped = line.strip()
        if stripped.startswith("@"):
            refs.append(stripped[1:])
        else:
            # The block is a contiguous run of `@` lines right after the
            # heading; anything else (blank line, HTML comment, next
            # heading) ends it — including a comment's own example `@` text.
            break

    files: dict[str, int] = {}
    for rel in refs:
        target = REPO_ROOT / rel
        files[rel] = len(target.read_text(encoding="utf-8").split())

    return {"total": sum(files.values()), "cap": BINDING_BLOCK_WORD_CAP, "files": files}


def check_binding_block_budget(claude_md: "Path | None" = None) -> dict:
    """Blocking form of `binding_block_word_count` (FEAT-2026-0111/T04).

    Raises `AssertionError` if the rules-local distillate exceeds
    `LEARNINGS_DISTILLED_WORD_CAP`, or the block's total exceeds
    `BINDING_BLOCK_WORD_CAP`. The sub-budget is checked first so a bloated
    distillate is named directly rather than folded into the generic total
    failure. Returns the same dict as `binding_block_word_count` on success.
    """
    result = binding_block_word_count(claude_md)
    distilled_count = result["files"].get(LEARNINGS_DISTILLED_RULE_PATH, 0)
    if distilled_count > LEARNINGS_DISTILLED_WORD_CAP:
        raise AssertionError(
            f"{LEARNINGS_DISTILLED_RULE_PATH} is {distilled_count} words, "
            f"over its {LEARNINGS_DISTILLED_WORD_CAP}-word sub-budget"
        )
    if result["total"] > result["cap"]:
        raise AssertionError(
            f"binding block is {result['total']} words, over its "
            f"{result['cap']}-word cap"
        )
    return result


def binding_block_advisory(claude_md: "Path | None" = None) -> str | None:
    """A one-line report when the binding block is over budget, or None (#3320).

    `check_binding_block_budget` shipped in FEAT-2026-0111/T04 with **no
    caller** — its only callers were its own tests, so the cap it describes as
    enforcement enforced exactly as much as the comment it replaced. This is
    that caller.

    Advisory rather than blocking, on measurement rather than preference.
    Across 17 real projects carrying a binding block on 2026-09-14, **15 were
    over the cap** — the generator at 12,187 words against 2,500, nearly 5x.
    Wiring the check as a gate would have failed almost every consuming project
    on upgrade for a condition none of them introduced, which is the
    unsatisfiable-predicate defect `planning-discipline.md` §2 names: a rule
    that fires on inputs already in their intended final state. #3320 said not
    to ship a blocking form before that was measured across consumers.

    That every project is over says something the cap's own evidence
    anticipated: it was set because a 7,213-word block was measured being read
    past (FEAT-2026-0084/T01), and most projects are now past that. Whether the
    answer is a bigger cap or smaller rules is FEAT-2026-0112's to decide, and
    this line exists so the number is visible while it is undecided.

    Never raises: a missing or unreadable CLAUDE.md returns None. A driver that
    refuses to dispatch because it could not count words would be a worse
    failure than the one this reports.
    """
    try:
        check_binding_block_budget(claude_md)
    except AssertionError as over:
        return (
            f"   NOTE: {over}. Every dispatched session pays for this block; "
            f"see FEAT-2026-0112 for the allocation decision."
        )
    except (OSError, ValueError):
        return None
    return None


#: Stated on every `score_learnings_entries` result (FEAT-2026-0111/T02) so the
#: bias travels with the artifact a human reviews, not only in PLAN.md prose.
LEARNINGS_REACH_TIEBREAK_CAVEAT = (
    "reach is a tiebreaker, not the primary signal: it counts citations in "
    "planning documents, and planning agents cite what they have already read "
    "in LEARNINGS.md, so visibility inflates its own count. It also favors "
    "OLDER entries, which have had more features' worth of planning sessions "
    "in which to be cited."
)

_LEARNINGS_FEAT_ID_RE = re.compile(r"^(" + _ids.FEATURE_ID_PATTERN + r")")


# Past this many entries in LEARNINGS.md, the close suggests `/learnings-curate`
# (#3272): the threshold the reporting consumer re-distils at. The file is
# append-only and nothing bounds it otherwise; the skill merges and archives,
# and writes only on the operator's accept.
LEARNINGS_CURATE_HINT_ENTRIES = 50
_LEARNINGS_ENTRY_LINE_RE = re.compile(r"^- \[")


def count_learnings_entries(text: str) -> int:
    """Entries in a LEARNINGS.md body: lines opening `- [`, outside fenced
    code blocks and HTML comments (the format example and the scaffold's
    notes are not entries)."""
    count = 0
    in_fence = False
    in_comment = False
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if in_comment:
            if "-->" in line:
                in_comment = False
            continue
        if stripped.startswith("<!--") and "-->" not in stripped:
            in_comment = True
            continue
        if _LEARNINGS_ENTRY_LINE_RE.match(line):
            count += 1
    return count


def learnings_curate_hint(learnings_path: "Path | None" = None) -> "str | None":
    """The line a close prints when LEARNINGS.md holds more than
    `LEARNINGS_CURATE_HINT_ENTRIES` entries, or None (#3272)."""
    path = learnings_path if learnings_path is not None else REPO_ROOT / LEARNINGS_PATH
    try:
        text = Path(path).read_text(encoding="utf-8")
    except OSError:
        return None
    entries = count_learnings_entries(text)
    if entries <= LEARNINGS_CURATE_HINT_ENTRIES:
        return None
    return (
        f"LEARNINGS.md has {entries} entries, above {LEARNINGS_CURATE_HINT_ENTRIES}: "
        "consider /learnings-curate to merge duplicates and archive superseded "
        "entries (it writes only on your accept)."
    )


def score_learnings_entries(
    learnings_path: "Path | None" = None,
    features_dir: "Path | None" = None,
) -> dict:
    """Rank `LEARNINGS.md` entries by `failure_signature` attempt-cost.

    Primary signal: `cost_usd`, summed across every non-`passed` `attempt_outcome`
    event in `events.jsonl` for each feature the entry's `[tag]` names — the cost
    of the failures the entry describes. Events carry no gate-level attribution
    (`correlation_id` is a WU id, not a gate id), so attribution is scoped to the
    named feature as a whole, its finest resolvable grain.

    Tiebreaker: `reach`, the count of *other* files under `features_dir` that cite
    the entry's tag, **excluding** files under the entry's own feature folder(s) —
    an entry citing itself from its own feature's files scores zero reach. A tag
    with no `FEAT-YYYY-NNNN` prefix (e.g. a `meta/...` entry) has no owning
    folder to exclude and no events to cost, so it scores `cost_usd=0.0` and an
    unexcluded reach count.

    Returns `{"entries": [...], "reach_caveat": LEARNINGS_REACH_TIEBREAK_CAVEAT}`.
    Each entry dict carries every input a human needs to disagree with the
    ranking: `tag`, `text`, `cost_usd`, `reach`, `failure_signatures` (sorted,
    deduped), and `feature_ids` (the tags' resolved `FEAT-YYYY-NNNN` owners).
    Sorted by `(-cost_usd, -reach, tag)`.
    """
    from .learnings_query import parse_entries

    lpath = learnings_path if learnings_path is not None else REPO_ROOT / LEARNINGS_PATH
    fdir = features_dir if features_dir is not None else FEATURES_DIR

    raw_entries = parse_entries(lpath.read_text(encoding="utf-8"))

    all_files = [p for p in fdir.rglob("*") if p.is_file()] if fdir.is_dir() else []
    file_texts: dict[Path, str] = {}
    for p in all_files:
        try:
            file_texts[p] = p.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue

    scored: list[dict] = []
    for entry in raw_entries:
        tag = entry["tag"]
        parts = [p.strip() for p in tag.split(";") if p.strip()]

        feature_ids: list[str] = []
        for part in parts:
            m = _LEARNINGS_FEAT_ID_RE.match(part)
            if m and m.group(1) not in feature_ids:
                feature_ids.append(m.group(1))

        own_dirs = {
            d for fid in feature_ids for d in fdir.glob(f"{fid}-*") if d.is_dir()
        } if fdir.is_dir() else set()

        cost_usd = 0.0
        failure_signatures: set[str] = set()
        for fid in feature_ids:
            for feature_dir in (fdir.glob(f"{fid}-*") if fdir.is_dir() else []):
                events_path = feature_dir / "events.jsonl"
                if not events_path.is_file():
                    continue
                for line in events_path.read_text(encoding="utf-8").splitlines():
                    line = line.strip()
                    if not line:
                        continue
                    try:
                        event = json.loads(line)
                    except ValueError:
                        continue
                    if event.get("event_type") != "attempt_outcome":
                        continue
                    if not str(event.get("correlation_id", "")).startswith(fid + "/"):
                        continue
                    payload = event.get("payload") or {}
                    if payload.get("outcome") == "passed":
                        continue
                    cost_usd += float(payload.get("cost_usd") or 0.0)
                    sig = payload.get("failure_signature")
                    if sig:
                        failure_signatures.add(str(sig))

        cited_files: set[Path] = set()
        for part in parts:
            for path, text in file_texts.items():
                if path in own_dirs or any(
                    own in path.parents for own in own_dirs
                ):
                    continue
                if part in text:
                    cited_files.add(path)
        reach = len(cited_files)

        scored.append({
            "tag": tag,
            "text": entry["text"],
            "cost_usd": round(cost_usd, 2),
            "reach": reach,
            "failure_signatures": sorted(failure_signatures),
            "feature_ids": feature_ids,
        })

    scored.sort(key=lambda e: (-e["cost_usd"], -e["reach"], e["tag"]))

    return {"entries": scored, "reach_caveat": LEARNINGS_REACH_TIEBREAK_CAVEAT}


#: Review prompt carried on every proposed distillate entry (FEAT-2026-0111/T03).
#: Only 7 of 234 LEARNINGS.md entries name a guard or lint literally, so
#: whether a rule is already mechanically enforced can't be computed -- it is
#: surfaced for the human at accept time instead of filtered automatically.
LEARNINGS_GUARD_REVIEW_PROMPT = (
    "this may already be enforced by a guard or lint — check before "
    "spending dispatch words on it"
)


def propose_distilled_learnings(
    learnings_path: "Path | None" = None,
    features_dir: "Path | None" = None,
    word_cap: int = LEARNINGS_DISTILLED_WORD_CAP,
) -> dict:
    """Rank `LEARNINGS.md` via `score_learnings_entries` and cut the ranking
    at *word_cap* words -- the budget the dispatch path actually pays --
    rather than at an entry count.

    Walks the ranking in order, accumulating each entry's word count; the
    first entry that would push the running total over *word_cap* and every
    entry after it (already lower-ranked) go to `cut` instead of `proposed`.
    Each proposed entry carries the score's own evidence (`cost_usd`, `reach`,
    `failure_signatures`) plus `word_count` and `guard_review_prompt`
    (`LEARNINGS_GUARD_REVIEW_PROMPT`) -- everything a human needs to accept,
    edit, or reject it without re-deriving the score.

    Read-only: nothing here writes to `LEARNINGS_DISTILLED_RULE_PATH`. Only
    `apply_distilled_decisions` writes, and only on explicit per-entry accept.
    """
    scored = score_learnings_entries(learnings_path=learnings_path, features_dir=features_dir)

    proposed: list[dict] = []
    cut: list[dict] = []
    running = 0
    entries = scored["entries"]
    for i, entry in enumerate(entries):
        word_count = len(entry["text"].split())
        if running + word_count > word_cap:
            cut.extend(entries[i:])
            break
        running += word_count
        proposed.append({
            **entry,
            "word_count": word_count,
            "guard_review_prompt": LEARNINGS_GUARD_REVIEW_PROMPT,
        })

    return {
        "proposed": proposed,
        "cut": cut,
        "word_cap": word_cap,
        "reach_caveat": scored["reach_caveat"],
    }


def apply_distilled_decisions(
    decisions: "list[dict]",
    *,
    rules_local_path: "Path | None" = None,
) -> dict:
    """Write accepted/edited entries to `LEARNINGS_DISTILLED_RULE_PATH`; the
    only path by which anything reaches that file (FEAT-2026-0111/T03).

    *decisions* is one dict per reviewed proposal entry: `tag`, `action`
    (`"accept"`, `"edit"`, or `"reject"`), and `text` -- the original wording
    for an accept, the human's replacement wording for an edit. A `reject`
    contributes nothing; a *decisions* list with no `accept`/`edit` entries at
    all leaves the file untouched -- byte-identical, no line appended.

    Pure and deterministic: no prompt, no stdin read, so it is safe to call
    from a headless dispatch with no human present -- it writes only what
    *decisions* explicitly names, never more.

    Returns `{"written": [...], "path": path}`; `written` lists the tags
    actually appended, empty when nothing was accepted.
    """
    path = (
        rules_local_path if rules_local_path is not None
        else REPO_ROOT / LEARNINGS_DISTILLED_RULE_PATH
    )

    to_write = [d for d in decisions if d.get("action") in ("accept", "edit")]
    if not to_write:
        return {"written": [], "path": path}

    new_lines = [f"- [{d['tag']}] {d['text']}" for d in to_write]

    existing = path.read_text(encoding="utf-8") if path.is_file() else ""
    separator = "" if existing == "" or existing.endswith("\n") else "\n"
    path.write_text(existing + separator + "\n".join(new_lines) + "\n", encoding="utf-8")

    return {"written": [d["tag"] for d in to_write], "path": path}


class ScaffoldVersionSkew(RuntimeError):
    """The working tree's scaffold is newer than the installed one (#2643).

    Raised by `auto_sync` and turned into a non-zero exit by `main`. A
    distinct type rather than a bare RuntimeError so a caller embedding the
    driver can catch exactly this and decide for itself, without also
    swallowing unrelated runtime failures.
    """


def _coerce_max_attempts(value, where: str) -> int:
    """Validate one `max_attempts` value, or raise naming *where* it came from.

    A malformed value is a CONFIGURATION ERROR, never a silent fallback. A
    `max_attempts: 0` quietly becoming 3 would run a unit its author meant to
    run once, and a typo quietly becoming 3 would hide the typo forever —
    the "detect a condition and act on it" rule this repository records as
    `[meta/six-bug-sweep/detecting-a-condition-is-not-handling-it]`.

    `bool` is rejected explicitly: it is an `int` subclass in Python, so a
    stray `max_attempts: true` would otherwise mean "1 attempt".
    """
    if isinstance(value, bool) or not isinstance(value, int):
        # ValueError, not TypeError (ruff TRY004): every other malformed-
        # frontmatter raise in this module is a ValueError — `effort`,
        # `oracles`, `prep` — and a caller catching one config error should
        # not have to catch two exception types depending on which key was
        # wrong. Consistency with the surrounding contract beats the generic
        # preference here.
        raise ValueError(  # noqa: TRY004
            f"{where}: max_attempts must be a positive integer, "
            f"got {value!r}")
    if value < 1:
        raise ValueError(
            f"{where}: max_attempts must be >= 1, got {value!r}")
    return value


#: Consecutive non-improving attempts a convergent unit may take before it
#: escalates. Two, not one: a single stalled iteration is common when an
#: agent explores a wrong branch and backs out, while two in a row means the
#: unit has stopped converging and the ceiling exists for exactly that.
CONVERGENCE_PLATEAU_LIMIT = 2

#: The metric a convergent unit's validator is contracted to emit. Declared
#: by the validator rather than inferred by the driver: a raw failure count
#: is not comparable across attempts when the tree differs, and guessing
#: from one is the proxy-reading recorded as
#: `[meta/six-bug-sweep/detecting-a-condition-is-not-handling-it]`.
_FINDINGS_RE = re.compile(r"^FINDINGS:\s*(\d+)\s*$", re.MULTILINE)


def parse_convergence_findings(stdout: str) -> "int | None":
    """The declared findings count from *stdout*, or None when absent.

    None means "could not tell", which is deliberately NOT zero — reading an
    absent metric as "nothing is wrong" would retain a tree no one has
    measured. The last occurrence wins: a validator that reports per phase
    ends with the tally describing the tree as it now stands.
    """
    matches = _FINDINGS_RE.findall(stdout or "")
    return int(matches[-1]) if matches else None


@dataclass
class ConvergenceState:
    """Best-so-far findings and the run of attempts that did not improve it."""

    best_findings: "int | None" = None
    plateau: int = 0


def decide_convergence_action(
    findings: "int | None", state: ConvergenceState,
) -> "tuple[str, ConvergenceState]":
    """What to do after a convergent unit's failed attempt.

    Returns one of:

    ``retain``
        The tree improved (or is the first measurement). Keep it and let the
        next attempt continue in place; its `oracles` set re-runs the
        validator, so the prompt opens with current findings.
    ``restore``
        The tree did not improve. Roll back to the best tree seen so far, so
        a worse iteration cannot destroy a better one — the per-attempt
        reset's original purpose (bugs #71/#74) kept rather than abandoned.
    ``escalate``
        Non-improving for `CONVERGENCE_PLATEAU_LIMIT` attempts running. The
        unit has stopped converging and further attempts buy nothing.
    ``reset``
        The validator emitted no metric, so convergence cannot be judged.
        Falls back to the discard behaviour rather than retaining a tree
        nobody has measured, and still counts toward the plateau so an
        oracle that never emits the metric cannot iterate to the ceiling
        with no progress signal.
    """
    if findings is None:
        return "reset", ConvergenceState(state.best_findings, state.plateau + 1)
    if state.best_findings is None or findings < state.best_findings:
        return "retain", ConvergenceState(findings, 0)
    plateau = state.plateau + 1
    if plateau >= CONVERGENCE_PLATEAU_LIMIT:
        return "escalate", ConvergenceState(state.best_findings, plateau)
    return "restore", ConvergenceState(state.best_findings, plateau)


def resolve_max_attempts(wu, verification_cfg: dict) -> int:
    """The attempt ceiling for *wu*: unit, then project, then the constant.

    The unit wins because its author knows that unit's oracle — a discovery
    unit whose shape is unknown wants 1, so a human sees the wall instead of
    paying to rediscover it twice, while a unit iterating against a
    convergent validator (#2650) wants far more than 3. Same
    declared-by-the-party-with-the-context contract as
    `[FEAT-2026-0059/G1-CLOSE/classify-beats-prose]`.
    """
    declared = getattr(wu, "max_attempts", None)
    if declared is not None:
        return _coerce_max_attempts(
            declared, getattr(wu, "wu_id", "work unit"))
    project = (verification_cfg or {}).get("defaults") or {}
    if "max_attempts" in project:
        return _coerce_max_attempts(
            project["max_attempts"], "verification.yml defaults")
    return MAX_ATTEMPTS


def resolve_retain_on_guard_refusal(verification_cfg: dict) -> bool:
    """Whether a bookkeeping-guard refusal keeps the working tree (FEAT-2026-0103).

    Reads `defaults.retain_on_guard_refusal` from verification.yml — the same
    `defaults` block `resolve_max_attempts` reads. Defaults to True: a guard
    refusal (`deliverable_missing`, `no_deliverable_files`,
    `produces_not_in_diff`, `files_changed_mismatch`) uncommits the squash and
    leaves the tree as the attempt left it, so the next attempt repairs in
    place instead of re-authoring from scratch.
    """
    project = (verification_cfg or {}).get("defaults") or {}
    return bool(project.get("retain_on_guard_refusal", True))


def resolve_fail_fast_deliverables(verification_cfg: dict) -> bool:
    """Whether the diff-only deliverable refusals run before verification
    (FEAT-LOOP-2026-0251/T02).

    Reads `defaults.fail_fast_deliverables` from verification.yml. Defaults to
    True. False is for a project whose gates write a declared deliverable:
    `deliverable_missing`, `no_deliverable_files` and `produces_not_in_diff`
    then run only after verification.
    """
    project = (verification_cfg or {}).get("defaults") or {}
    return bool(project.get("fail_fast_deliverables", True))


def resolve_max_parallel(verification_cfg: dict) -> int:
    """How many gates of one set may run at once (FEAT-LOOP-2026-0253/T01).

    Reads `defaults.max_parallel` from verification.yml. Defaults to 1, which
    runs the set one gate at a time. Anything that is not an integer >= 1
    means 1.
    """
    value = ((verification_cfg or {}).get("defaults") or {}).get("max_parallel", 1)
    if type(value) is not int or value < 1:
        return 1
    return value


def resolve_max_parallel_sessions(verification_cfg: dict) -> int:
    """How many agent sessions may run at once (FEAT-LOOP-2026-0105/T01).

    Reads `defaults.max_parallel_sessions` from verification.yml. Defaults to
    1, which dispatches one work unit at a time. Anything that is not an
    integer >= 1 means 1. Distinct from `defaults.max_parallel`, which runs
    one gate set's verification gates concurrently.
    """
    value = ((verification_cfg or {}).get("defaults") or {}).get(
        "max_parallel_sessions", 1)
    if type(value) is not int or value < 1:
        return 1
    return value


def _max_parallel_kwargs(verification_cfg: dict) -> dict:
    """The `_run_gate_set` keyword for *verification_cfg*: empty at 1, so a
    caller that did not opt in makes the same call as before."""
    limit = resolve_max_parallel(verification_cfg)
    return {"max_parallel": limit} if limit > 1 else {}


def resolve_heartbeat_seconds(verification_cfg: dict) -> int:
    """How often the status file is refreshed while an attempt runs
    (FEAT-LOOP-2026-0252/T02).

    Reads `defaults.heartbeat_seconds` from verification.yml. 30 when the key
    is missing, not an integer or not positive.
    """
    project = (verification_cfg or {}).get("defaults") or {}
    value = project.get("heartbeat_seconds")
    if type(value) is int and value > 0:
        return value
    return 30


def resolve_dispatch_skills(verification_cfg: dict) -> bool:
    """Whether a dispatched session gets the project's skills index (#3423).

    Reads `defaults.dispatch_skills` from verification.yml — the same
    `defaults` block `resolve_max_attempts` reads. Defaults to False: a
    dispatched work unit invokes no skill (the narrow-tier instructions are in
    the preamble and unit bodies name skill files by path, for reading), so
    the index — 34 skills and 1,534 words of descriptions in this repository —
    is fixed context carried in every turn's cache read for nothing. Set true
    for a project whose units do invoke `/skill-name` in-session.
    """
    project = (verification_cfg or {}).get("defaults") or {}
    return bool(project.get("dispatch_skills", False))


@functools.lru_cache(maxsize=None)
def claude_supports_flag(flag: str) -> bool:
    """Whether the installed Claude Code CLI accepts *flag* (#3432).

    Probed once per driver run from `claude --help`. A CLI that cannot be run
    reads as not supporting anything: the dispatch then omits the flag and
    fails on its own terms, not on an unknown option.
    """
    try:
        proc = subprocess.run(
            resolve_claude_cmd(["claude", "--help"]), capture_output=True,
            text=True, check=False, timeout=30,
            env=child_env_without_pin_marker(),
        )
    except Exception:  # noqa: BLE001 - a missing or broken CLI is "no"
        return False
    out = "".join(s for s in (proc.stdout, proc.stderr) if isinstance(s, str))
    return flag in out


_FLAG_WARNED: set[str] = set()


def _warn_flag_unsupported(flag: str, consequence: str) -> None:
    if flag in _FLAG_WARNED:
        return
    _FLAG_WARNED.add(flag)
    print(f"   WARN: this Claude Code CLI does not accept {flag}; {consequence}")


def resolve_post_merge_issue(verification_cfg: dict) -> bool:
    """Whether a `met` terminal close files the post-merge checklist as an issue (#3424).

    Reads `defaults.post_merge_issue` from verification.yml. Defaults to False:
    across this repository and its heaviest consumer, ten such issues were
    filed and eight were never actioned — the checklist is a measurement note
    for the operator, not a work item. The record survives instead under the
    feature's archived detail section (`auto_archive_feature`).
    """
    project = (verification_cfg or {}).get("defaults") or {}
    return bool(project.get("post_merge_issue", False))


# Per-gate-command wall-clock ceiling. A gate that exceeds it is killed and the gate
# FAILS (not hangs) — so a deadlocked command (e.g. a test blocked on input()) can't
# stall the whole driver indefinitely. The default for a gate that does not declare
# its own `timeout_seconds:` in verification.yml (`_gate_timeout`).
GATE_TIMEOUT_SECONDS = 900


def _gate_timeout(gate: dict) -> int:
    """*gate*'s wall-clock ceiling: its `timeout_seconds`, else the default.

    `order_gate_set` rejects a malformed value as a CONFIGURATION ERROR before
    any gate runs, so a value reaching here is an integer >= 1 or absent.
    """
    return gate.get("timeout_seconds") or GATE_TIMEOUT_SECONDS

# How to launch a fresh agent. {model} and {effort} are filled per WU; prompt is piped on stdin.
CLAUDE_CMD = ["claude", "-p", "--model", "{model}", "--effort", "{effort}"]

VALID_EFFORT = frozenset({"low", "medium", "high", "xhigh", "max"})

# Family aliases accepted in WU frontmatter's `model:` field.
# The CLI resolves them to the latest concrete model at dispatch time;
# the loop passes the value verbatim — no expansion here.
MODEL_ALIASES = frozenset({"sonnet", "opus", "haiku"})

# Defaults applied by load_wu when `model` or `effort` are absent from WU frontmatter.
# A WU that declares either field explicitly overrides these. Keys cover every VALID_TYPES value.
MODEL_BY_TYPE = {
    "implementation":    "sonnet",
    "retrospective":     "sonnet",
    "lessons":           "sonnet",
    "docs":              "sonnet",
    # #3425: closing sessions on sonnet. Opus was 56% of all spend while
    # implementation ran on sonnet; the judge (JUDGE_MODEL, itself sonnet,
    # lower-only, ~$0.46 per close) is the independent check on a close's
    # measurements and lowered 9 of 54 verdicts correctly, so the close does
    # not need a bigger model than the session that checks it. A unit's own
    # `model:` still overrides; `judged` events carry `close_model` so
    # agreement can be split by model.
    "plan-next":         "sonnet",
    "close":             "sonnet",
    "close-intermediate": "sonnet",
}
EFFORT_BY_TYPE = {
    "implementation":    "medium",
    "retrospective":     "low",
    "lessons":           "low",
    "docs":              "low",
    "plan-next":         "high",
    "close":             "high",
    "close-intermediate": "high",
}

# Which verification gate set (a key in verification.yml) applies to each WU type.
GATES_FOR_TYPE = {
    "implementation": "code",
    "retrospective": "doc",
    "lessons": "doc",
    "docs": "doc",
    "plan-next": "plannext",
    # `close` collapses the four closing ceremonies into one session for any terminal gate
    # (single- or multi-gate); `close-intermediate` is the equivalent for non-terminal gates,
    # leaving `plan-next` as a separate dispatch.
    # Both reuse the `plannext` gate set: lint_plan.py verifies structural integrity post-close.
    "close": "plannext",
    "close-intermediate": "plannext",
}


# The work-unit type the driver never dispatches (FEAT-2026-0085/T04). A step
# only a person can perform — reply, click, sign, run something interactively.
# Deliberately absent from MODEL_BY_TYPE, EFFORT_BY_TYPE and GATES_FOR_TYPE
# above: there is no model to pick and no gate set to run, because no session
# is ever spawned. Sixteen features in the corpus performed such a step
# out-of-band and recorded it afterwards as a softened verdict; a `human` unit
# records it BEFORE the close, as evidence the close can quote.
HUMAN_WU_TYPE = "human"

# Statuses the driver will dispatch. `draft` is excluded on purpose: plan-next
# writes the next gate's WUs as drafts, and a human must arm them first.
DISPATCHABLE = {"pending", "ready"}
DONE = "done"


def terminal_gate_message(gate_number: int, verdict: str | None) -> str:
    """The operator-facing message for a terminal gate whose PLAN.md is not `done`.

    Four states look identical from `PLAN.md` alone, and reporting them the same
    way is #1416:

    - **`met`** but the flips did not fire — a genuine defect, and what the
      original message was written for.
    - **`not_met`** — the flips were withheld *because* the close said so. That
      is the verdict-coupling rule working, and telling the operator to
      hand-flip `PLAN.md` is advice to violate the contract
      `fire_terminal_flips` just enforced. The next step is the follow-up list,
      not an acceptance.
    - **a retired value** (`met_locally` / `partially_met`) — readable, not
      writable. The close predates FEAT-2026-0085; the operator's route is the
      migration note, not a hand-flip and not an acceptance skill.
    - **no usable verdict** — absent, empty, or unrecognised. A close that
      recorded no verdict did not finish its job, and softening that into a
      reassuring message would hide it.

    Both the flip predicate and the legacy set are imported rather than
    re-derived, so this message can never disagree with the gate that produced
    the state it describes.
    """
    header = (
        f"\nGate {gate_number} complete (retro, lessons, docs, plan-next); "
    )
    if verdict_permits_terminal_flips(verdict):
        return (
            header + "terminal gate but PLAN.md not yet `done`.\n"
            "Inconsistency: the close recorded a verdict that permits the "
            "terminal flips, but PLAN.md is not `done`. Inspect "
            "RETROSPECTIVE.md / events.jsonl. Likely fix: manually flip PLAN.md "
            "`status: active -> done`, then `/wrap-feature`."
        )
    if verdict == "not_met":
        return (
            header + "terminal gate, PLAN.md deliberately left `active`.\n"
            "The close recorded verdict `not_met`, which does not permit the "
            "terminal flips, so the gate, the roadmap row and PLAN.md were all "
            "left un-flipped on purpose. This is the verdict-coupling rule "
            "working, not a defect — do NOT hand-flip PLAN.md.\n"
            f"Next: read `{FOLLOW_UPS_FILENAME}` in the feature directory for "
            "the tracked follow-up behind each failed criterion. A `not_met` "
            "close is not accepted; it is discharged by doing the work those "
            "follow-ups name and closing the feature again."
        )
    if verdict in LEGACY_VERDICT_VALUES:
        return (
            header + "terminal gate, PLAN.md deliberately left `active`.\n"
            f"The close recorded verdict `{verdict}`, a value retired by "
            "FEAT-2026-0085. The flips were withheld, which is correct — but "
            "this close predates the binary verdict and cannot be re-checked "
            "as-is.\n"
            f"Next: follow {VERDICT_MIGRATION_NOTE} to restate it as `met` or "
            "`not_met`. Do NOT hand-flip PLAN.md."
        )
    shown = verdict if verdict else "none recorded"
    return (
        header + "terminal gate but PLAN.md not yet `done`.\n"
        f"Inconsistency: the close recorded verdict `{shown}`, which is not a "
        f"value the close contract recognises ({sorted(VERDICT_VALUES)}), so "
        "the terminal flips were withheld and there is no follow-up list to "
        "read. A close that records no usable verdict has not finished its "
        "job. Inspect RETROSPECTIVE.md / events.jsonl before flipping anything "
        "by hand."
    )


def verdict_permits_terminal_flips(verdict: str | None) -> bool:
    """Return True iff verdict == 'met'; False for every other value including None."""
    return verdict == "met"


# --------------------------------------------------------------------------- #
# Data model                                                                  #
# --------------------------------------------------------------------------- #


@dataclass
class WorkUnit:
    wu_id: str
    file: Path
    depends_on: list[str]      # from the PLAN.md graph
    type: str                  # from the WU file frontmatter
    model: str
    status: str
    attempts: int
    title: str
    body: str                  # the prompt handed to the session
    effort: str = "medium"     # low|medium|high|xhigh|max — passed as --effort to claude -p
    # OPTIONAL sandbox-escape. When `unsandboxed: true` in WU frontmatter,
    # driver appends `--dangerously-skip-permissions` to the claude -p
    # invocation. Requires `unsandboxed_rationale` string in same frontmatter
    # (one-line justification, written to events.jsonl as the audit signal).
    # load_wu refuses to load a WU with unsandboxed=True and no rationale.
    unsandboxed: bool = False
    unsandboxed_rationale: str = ""
    verdict: str | None = None
    produces_driver_helper: list[str] = field(default_factory=list)
    # The unit's re-arm cycle, read from frontmatter so every event of the
    # cycle carries it, `attempt_outcome` included (#3865).
    re_arm_count: int = 0
    # OPTIONAL author-declared deliverable contract. Names the file path(s) this
    # WU is contracted to yield. Distinct from `files_changed` (RESULT-block
    # runtime claim) and `produces_driver_helper` (driver symbols, lint-only):
    # `produces` names files and IS machine-enforced by FEAT-2026-0022/T02's
    # presence gate (each path must exist and be non-empty at completion).
    produces: list[str] = field(default_factory=list)
    # OPTIONAL test paths this unit runs but need not change
    # (FEAT-LOOP-2026-0254/T01). Joins `produces:` in the per-attempt test
    # selection; see `resolve_narrow_selection`.
    runs_tests: list[str] = field(default_factory=list)
    # OPTIONAL extra verification gate sets, unioned onto the WU-type-selected set
    # by verify(). Names index into verification.yml the same way the type sets do
    # (e.g. `extra_gates: [live-verify]`). A name absent from verification.yml is a
    # CONFIGURATION ERROR, never a silent pass. See issue #62.
    extra_gates: list[str] = field(default_factory=list)
    # OPTIONAL pre-dispatch sets (FEAT-2026-0057/T04), resolved against
    # verification.yml the same way extra_gates is. `prep` runs fail-fast
    # before the session is dispatched; `oracles` runs capture-all and its
    # output is appended to the session's prompt. See
    # specfuse/loop/prerun.py for the runner, prerun_capture.py for the
    # capture formatter.
    prep: list[str] = field(default_factory=list)
    oracles: list[str] = field(default_factory=list)
    # OPTIONAL per-unit attempt ceiling (#2651). `None` means "not declared",
    # which is NOT the same as 3: the project's `defaults.max_attempts` gets
    # its turn before `MAX_ATTEMPTS` does, and baking the constant in here
    # would make that tier unreachable. Resolved by `resolve_max_attempts`.
    max_attempts: "int | None" = None
    # OPTIONAL opt-in to convergent iteration (#2650). When true, a failed
    # attempt that IMPROVED the declared `FINDINGS:` count keeps its working
    # tree, so the next attempt continues in place instead of restarting from
    # a clean one. Opt-in per unit because only the author knows whether
    # partial progress is meaningful for that unit's oracle — a genuinely
    # broken tree compounds, which is what the per-attempt reset protects
    # against (bugs #71/#74).
    iterate_on_failure: bool = False
    # OPTIONAL operator-written record of a step the driver cannot perform
    # (FEAT-2026-0085/T04). Only meaningful on a `human` unit: the operator
    # does the thing, writes what they did here, and flips the unit to `done`.
    # `lint_plan` makes a `done` human unit without it an ERROR, and the close
    # quotes it — so the step is on the record before the verdict is written
    # instead of softening the verdict after the fact.
    evidence: str = ""
    # INTERNAL, never frontmatter: the parsed RESULT block of the attempt
    # `execute_unit_attempt` just ran, so guards that fire after the squash
    # (`resolve_produces_refusal`'s site in run()) can read what the agent
    # claimed — the per-path `produces_unchanged:` justification the contract
    # promises to honour (#3268). None until a session has run.
    result_block: "dict | None" = None
    # INTERNAL, never frontmatter: the raw text of that RESULT block, kept so
    # a passing attempt can commit it under work/ (#3684). None when the
    # session printed no RESULT block.
    result_text: "str | None" = None
    # Per-gate results of the latest verify() call (FEAT-LOOP-2026-0250/T01):
    # side channel so the attempt loop can emit `gate_result` events without
    # changing the verify_fn call signature. Reset before each attempt.
    last_gate_results: list = field(default_factory=list)
    # Set by auto_repair_files_changed (FEAT-2026-0103/T03) when a passed
    # attempt's RESULT named untouched paths outside `produces:` that got
    # silently dropped from files_changed. None on every other attempt.
    auto_repaired_files_changed: "list[str] | None" = None
    # VESTIGIAL tracer-bullet opt-in (FEAT-2026-0104/T01). Parsed for
    # backward compatibility with fixtures that still declare it, but no
    # longer read by the dispatch loop — T02's `should_replan_instead_of_retry`
    # applies to every unit unconditionally, so this flag no longer gates
    # anything.
    replan_stub_trigger: bool = False
    # OPTIONAL wait on the world (FEAT-LOOP-2026-0263): a block mapping with
    # `not_before` (ISO-8601 with an offset). A unit whose dependencies are done
    # but whose wait is unsatisfied is parked `waiting`, not dispatched. None
    # when the unit declares no `waits:`.
    waits: "dict | None" = None
    # When the driver first parked the unit `waiting`; written once, the
    # start of `give_up_after`'s clock. Empty until then.
    waiting_since: str = ""
    # When the driver last ran this unit's `waits.check`; the clock of `every`
    # across runs. Empty until the first run.
    wait_checked_at: str = ""
    # What the last `waits.check` run exited with (`timeout` when it timed out
    # or could not start); the brief a give-up prints. Empty until a check ran.
    wait_check_exit: str = ""


@dataclass
class GateNode:
    number: int
    file: Path
    status: str                # from the GATE file frontmatter
    refs: list[dict] = field(default_factory=list)  # [{id, file, depends_on}]


# --------------------------------------------------------------------------- #
# Frontmatter helpers                                                         #
# --------------------------------------------------------------------------- #

FM = re.compile(r"^---\s*$")


def read_frontmatter(path: Path) -> tuple[dict, str]:
    """Return (frontmatter_dict, body_text).

    A parse failure is re-raised with the file path attached and the line
    clarified as frontmatter-relative (add 1 for the file line, since the
    opening `---` is line 1). Without this a `_miniyaml.MiniYAMLError` carries
    only a block-relative line number, so locating the offending file across
    many feature folders meant grepping by hand (#177).
    """
    lines = path.read_text().splitlines()
    if not lines or not FM.match(lines[0]):
        return {}, path.read_text()
    j = 1
    while j < len(lines) and not FM.match(lines[j]):
        j += 1
    if j >= len(lines):
        # Unterminated block: an opening `---` with no closing one. Without
        # this check the scan runs off the end, the whole document is parsed
        # as frontmatter, and the failure is reported against whatever body
        # line happens to be first — which sent #306 chasing an HTML comment
        # that was never the problem. Name the actual defect instead.
        raise _miniyaml.MiniYAMLError(
            f"{path}: frontmatter block opened with `---` on line 1 but is "
            f"never closed — add a `---` line to end it. Every line after it "
            f"was read as frontmatter, so no check could evaluate this file."
        )
    try:
        fm = _miniyaml.parse("\n".join(lines[1:j])) or {}
    except _miniyaml.MiniYAMLError as exc:
        raise _miniyaml.MiniYAMLError(
            f"{path}: {exc} (line is relative to the frontmatter block; "
            f"add 1 for the file line)"
        ) from exc
    body = "\n".join(lines[j + 1 :])
    return fm, body


class WorkUnitFileMissingError(RuntimeError):
    """Raised when a frontmatter write targets a file that has vanished.

    Crash-hardening for #71: a per-attempt `git reset --hard` can delete an
    untracked-then-swept feature folder mid-run, after which the driver's next
    `set_wu(...)` → `write_frontmatter_field(...)` hit a bare FileNotFoundError
    (unhandled traceback, no diagnosis). This carries an actionable message —
    the likely cause (reset removed an uncommitted folder) and the reflog
    recovery — instead. The pre-flight untracked-folder guard normally prevents
    reaching this state; this is the defense-in-depth diagnostic.
    """


class WorkingTreeDamagedError(RuntimeError):
    """A session or gate removed the tree the run is working in (#3966)."""


#: Below this many missing tracked files, deletions are read as ordinary work
#: however small the repository is.
_EMPTIED_TREE_MIN_DELETED = 10


def require_tree_intact(wu_file: "Path | None") -> None:
    """Halt when the unit file is gone or most tracked files left the disk.

    Anything the run does next -- a reset, a squash, a re-plan, another
    session -- would act on the damaged tree. Only unstaged deletions count, so
    a unit that removes files with `git rm` is not affected.
    """
    def _listed(*args: str) -> int:
        # The loop's own folders can outlive the rest of the tree (#3966), so
        # they are left out of the share.
        out = subprocess.run(
            ["git", "ls-files", "-z", *args, "--", ":/",
             ":(top,exclude).specfuse", ":(top,exclude).claude"],
            capture_output=True, text=True, check=True).stdout
        return out.count("\0")

    deleted = _listed("--deleted")
    emptied = (deleted >= _EMPTIED_TREE_MIN_DELETED
               and 2 * deleted > _listed())
    if not emptied and (wu_file is None or wu_file.exists()):
        return
    what = (f"{deleted} tracked files are deleted" if emptied
            else f"the work-unit file {wu_file} is gone")
    raise WorkingTreeDamagedError(
        f"WORKING TREE DAMAGED -- {what}. An agent session or a gate command "
        f"removed files during this attempt. The run stopped without resetting "
        f"or committing anything.\n"
        f"Restore the deleted tracked files from the repository root:\n"
        f"  git ls-files -z --deleted | xargs -0 git checkout --\n"
        f"Untracked and ignored files (env files, build output) cannot be "
        f"restored by git. Find the command that removed them before re-running."
    )


def halt_on_damaged_tree(fn):
    """Turn `WorkingTreeDamagedError` into a message and exit status 1."""
    @functools.wraps(fn)
    def _halting(*args, **kwargs):
        try:
            return fn(*args, **kwargs)
        except WorkingTreeDamagedError as exc:
            print(f"\n{exc}", file=sys.stderr)
            return 1
    return _halting


def write_frontmatter_field(path: Path, key: str, value) -> None:
    """Replace (or insert) a single key in a file's YAML frontmatter, leaving the
    body untouched. This is the whole reason the exploded layout is nicer than one
    shared file: status writes are clean single-file edits, not regex surgery."""
    if not path.exists():
        raise WorkUnitFileMissingError(
            f"frontmatter file {path} is gone — the feature folder may have been "
            f"removed by `git reset` mid-run (was it committed before the run?). "
            f"Recover the folder from the reflog "
            f"(`git checkout <squash-sha> -- {path.parent}`), reset the in-flight "
            f"WU's status, and commit it before re-running the loop."
        )
    lines = path.read_text().splitlines()
    if not lines or not FM.match(lines[0]):
        raise ValueError(f"{path} has no frontmatter")
    j = 1
    while j < len(lines) and not FM.match(lines[j]):
        j += 1
    block = lines[1:j]
    rendered = _render_frontmatter_scalar(value)
    pat = re.compile(rf"^{re.escape(key)}:")
    for idx, line in enumerate(block):
        if pat.match(line):
            block[idx] = f"{key}: {rendered}"
            break
    else:
        block.append(f"{key}: {rendered}")
    new = ["---", *block, "---", *lines[j + 1 :]]
    path.write_text("\n".join(new) + "\n")


def write_wu_body(path: Path, new_body: str) -> None:
    """Replace a work-unit file's body, leaving its frontmatter untouched.

    Sibling of `write_frontmatter_field`, which does the opposite half (a
    frontmatter key, body untouched). Used by the re-plan turn (FEAT-2026-0104)
    to rewrite a spinning unit's own prompt ahead of its last attempt.
    """
    if not path.exists():
        raise WorkUnitFileMissingError(
            f"work-unit file {path} is gone — cannot write its re-planned body."
        )
    lines = path.read_text().splitlines()
    if not lines or not FM.match(lines[0]):
        raise ValueError(f"{path} has no frontmatter")
    j = 1
    while j < len(lines) and not FM.match(lines[j]):
        j += 1
    block = lines[1:j]
    new = ["---", *block, "---", "", *new_body.strip().splitlines()]
    path.write_text("\n".join(new) + "\n")


#: A bare scalar starting with one of these is YAML syntax, not text, to
#: `_miniyaml` (and to PyYAML): flow list, flow mapping, quotes, comment,
#: anchor/alias, tag, block scalar, directive, reserved.
_YAML_SIGNIFICANT_START = tuple('[{"\'#&*!|>%@`')


def _render_frontmatter_scalar(value) -> str:
    """Render one frontmatter value so `read_frontmatter` reads back what was
    written (#3085).

    The writer carries two kinds of value. Most are YAML the driver means
    literally — `attempts: 0`, `auto_close: true`, `auto_close_reasons: []`,
    a status word, a timestamp — and those stay bare. The rest are free
    text sourced from captured process output: an escalation's
    `failure_signature` is the first line of a failing gate's output, which
    under any SLF4J/Maven default starts with `[main] INFO …`, and a bare
    leading `[` reads back as an unclosed flow list that makes the whole
    feature unloadable. Such a string is double-quoted with the two escapes
    `_miniyaml` supports (see `_yaml_double_quote`).

    A string is quoted when a bare rendering would be misread: it starts
    with a YAML-significant character (unless it is a complete flow list
    like `[]`, which callers write on purpose), contains `: ` or ` #`
    (mapping / comment separators mid-line), or has leading or trailing
    whitespace. Everything else — including numbers, booleans and the empty
    string, which callers rely on reading back as their YAML types or as
    absent — is written exactly as before.
    """
    if not isinstance(value, str):
        return str(value)
    text = value
    if text == "":
        return text
    if text.startswith("[") and text.endswith("]"):
        return text  # a deliberate flow list, e.g. `auto_close_reasons: []`
    needs_quote = (
        text.startswith(_YAML_SIGNIFICANT_START)
        or ": " in text
        or " #" in text
        or text != text.strip()
        or "\n" in text
        or "\r" in text
    )
    return _yaml_double_quote(text) if needs_quote else text


def write_frontmatter_block(path: Path, key: str, block_lines: list[str]) -> None:
    """Replace (or insert) a multi-line YAML block value under `key` in a
    file's frontmatter, leaving every other line untouched.

    `block_lines` is the fully rendered `key:` line followed by its indented
    child lines, exactly as the frontmatter should read (2-space steps, per
    `_miniyaml`'s documented subset). An existing occurrence of `key` — its
    `key:` line plus every following line indented deeper than `key`'s own
    line — is spliced out and replaced; everything else in the frontmatter
    block keeps its original text and order. This is the block-value sibling
    of `write_frontmatter_field`'s single-scalar replace (FEAT-2026-0051/T02):
    same no-reflow guarantee, needed because `baseline:` is a nested mapping,
    not a scalar.
    """
    if not path.exists():
        raise WorkUnitFileMissingError(
            f"frontmatter file {path} is gone — the feature folder may have been "
            f"removed by `git reset` mid-run (was it committed before the run?). "
            f"Recover the folder from the reflog "
            f"(`git checkout <squash-sha> -- {path.parent}`), reset the in-flight "
            f"WU's status, and commit it before re-running the loop."
        )
    lines = path.read_text().splitlines()
    if not lines or not FM.match(lines[0]):
        raise ValueError(f"{path} has no frontmatter")
    j = 1
    while j < len(lines) and not FM.match(lines[j]):
        j += 1
    block = lines[1:j]
    pat = re.compile(rf"^{re.escape(key)}:")
    start = None
    for idx, line in enumerate(block):
        if pat.match(line):
            start = idx
            break
    if start is None:
        new_block = block + block_lines
    else:
        key_indent = len(block[start]) - len(block[start].lstrip(" "))
        end = start + 1
        while end < len(block):
            candidate = block[end]
            if candidate.strip() == "":
                end += 1
                continue
            cur_indent = len(candidate) - len(candidate.lstrip(" "))
            if cur_indent <= key_indent:
                break
            end += 1
        new_block = block[:start] + block_lines + block[end:]
    new = ["---", *new_block, "---", *lines[j + 1 :]]
    path.write_text("\n".join(new) + "\n")


# --------------------------------------------------------------------------- #
# Plan / gate / WU loading                                                    #
# --------------------------------------------------------------------------- #


_FEATURE_ID_RE = _ids.FEATURE_ID_RE

# An initiative feature's folder prefix: `INIT-YYYY-NNNN/FNN` is stored as
# `INIT-YYYY-NNNN-FNN-<slug>` (adopt_feature's encoding) (#3884).
_INIT_WU_ID_RE = re.compile(r"^(INIT-\d{4}-\d{4})/(F\d{2})(?:/|$)")
_INIT_FOLDER_PREFIX_RE = re.compile(r"^INIT-\d{4}-\d{4}-F\d{2}$")


def _feature_arg_for_wu_id(wu_id: str) -> str:
    """The feature argument a work-unit id names: `FEAT-2026-0039` for
    `FEAT-2026-0039/T02`, and `INIT-2026-0036-F12` for
    `INIT-2026-0036/F12/T07`, whose folder is `INIT-2026-0036-F12-<slug>`
    (#3884)."""
    m = _INIT_WU_ID_RE.match(wu_id)
    if m:
        return f"{m.group(1)}-{m.group(2)}"
    return wu_id.split("/", 1)[0]


def _resolve_feature_dir(arg: str) -> Path:
    """Resolve *arg* to a feature directory.

    Accepts the full folder name (`FEAT-LOOP-2026-0039-monitoring-schema`) or the
    bare correlation ID (`FEAT-2026-0039`). The ID is the identifier in the
    roadmap row, in PLAN.md frontmatter, in every WU id, in every correlation
    ID, and in commit subjects — the folder name is the one place it is *not*,
    so reaching for the ID first is the natural move (#244).

    Prefix matching is anchored to the FEAT-ID shape: an arbitrary substring
    like `monitoring` must not resolve, or a typo could dispatch a feature the
    operator never named.
    """
    direct = FEATURES_DIR / arg
    if (direct / "PLAN.md").exists():
        return direct

    if _FEATURE_ID_RE.match(arg):
        arg = _ids.resolve(REPO_ROOT, arg)

    if _INIT_WU_ID_RE.match(arg):
        arg = _feature_arg_for_wu_id(arg)

    if not (_FEATURE_ID_RE.match(arg) or _INIT_FOLDER_PREFIX_RE.match(arg)):
        sys.exit(f"No PLAN.md under {direct}{_feature_hint()}")

    matches = sorted(
        p for p in FEATURES_DIR.glob(f"{arg}-*") if (p / "PLAN.md").exists()
    ) if FEATURES_DIR.is_dir() else []
    if len(matches) == 1:
        return matches[0]
    if len(matches) > 1:
        names = ", ".join(p.name for p in matches)
        sys.exit(
            f"--feature {arg} is ambiguous — {len(matches)} folders match: "
            f"{names}\nPass the full folder name."
        )

    sys.exit(f"No feature {arg} under {FEATURES_DIR}{_feature_hint()}")


def _feature_hint(limit: int = 8) -> str:
    """Newest-first sample of available features, for an unresolvable --feature.

    Capped: this repo already carries 35 feature folders, and a wall of every
    one is barely more useful than no hint at all. Newest-first because a
    mistyped ID is almost always for recent work.
    """
    if not FEATURES_DIR.is_dir():
        return ""
    names = sorted(
        (p.name for p in FEATURES_DIR.glob("*") if (p / "PLAN.md").exists()),
        reverse=True,
    )
    if not names:
        return ""
    shown = ", ".join(names[:limit])
    more = len(names) - limit
    return (f"\nAvailable features (newest first): {shown}"
            + (f", +{more} more" if more > 0 else ""))


def find_feature(arg: str | None) -> Path:
    if arg:
        if arg.startswith("."):
            d = Path(arg)
            if not (d / "PLAN.md").exists():
                sys.exit(f"No PLAN.md under {d}")
        else:
            d = _resolve_feature_dir(arg)
        plan = d / "PLAN.md"
        # A `deferred` feature is parked — non-dispatchable by contract (the
        # gate-status skill documents it as "non-dispatchable but resumable;
        # the loop does not auto-resume it"). Refuse an explicit --feature
        # targeting one instead of dispatching it anyway (#183). Malformed
        # frontmatter is left to fail later where the graph is parsed.
        try:
            _fm, _ = read_frontmatter(plan)
        except _miniyaml.MiniYAMLError:
            _fm = {}
        if _fm.get("status") == "deferred":
            sys.exit(
                f"{d.name} is deferred (parked) — the loop does not dispatch "
                f"deferred features. Flip its PLAN.md status back to `active` "
                f"when the blocker clears, then re-run."
            )
        # A `blocked` feature waits on a named unmet dependency (an ADR or an
        # upstream feature — see its roadmap `**Blocked by.**` block). Like
        # `deferred` it is non-dispatchable; refuse an explicit --feature
        # targeting one rather than dispatching it anyway.
        if _fm.get("status") == "blocked":
            sys.exit(
                f"{d.name} is blocked — the loop does not dispatch blocked "
                f"features. Clear its blocker(s), then run "
                f"`/block-feature {_fm.get('feature_id', d.name)} --unblock` "
                f"(or flip its PLAN.md status back to `active`) and re-run."
            )
        return d
    actives = []
    done_pending_wrap = []
    deferred = []
    blocked = []
    for d in sorted(FEATURES_DIR.glob("*/")):
        plan = d / "PLAN.md"
        if plan.exists():
            try:
                fm, _ = read_frontmatter(plan)
            except _miniyaml.MiniYAMLError as exc:
                # One feature's malformed frontmatter must not block dispatch of
                # every OTHER feature. Feature lookup is the earliest and least
                # relevant failure point; skip the bad candidate with a warning
                # rather than aborting the whole scan (#177).
                print(f"warning: skipping {d.name} — unparseable PLAN.md "
                      f"frontmatter: {exc}", file=sys.stderr)
                continue
            if fm.get("status") == "active":
                actives.append(d)
            elif fm.get("status") == "done":
                # Surface done features that may not have been wrapped yet.
                # Conservative heuristic: a RETROSPECTIVE.md exists (close
                # ceremony ran). Operator decides via /wrap-feature whether
                # push + PR are pending.
                if (d / "RETROSPECTIVE.md").is_file():
                    done_pending_wrap.append(d)
            elif fm.get("status") == "deferred":
                # Parked — non-dispatchable (#183). Never enters `actives`, so
                # a bare invocation won't pick it up; surfaced below so a lone
                # deferred feature reads as parked, not silently absent.
                deferred.append(d)
            elif fm.get("status") == "blocked":
                # Waiting on a named unmet dependency — non-dispatchable, same
                # as deferred. Surfaced below so a lone blocked feature reads as
                # parked-on-a-blocker, not silently absent.
                blocked.append(d)
    if len(actives) == 1:
        return actives[0]
    if not actives:
        msg = "No active feature. Set a feature's PLAN.md status to 'active'.\n"
        if deferred:
            names = ", ".join(d.name for d in deferred[-3:])
            msg += (
                f"  - {len(deferred)} deferred (parked) feature(s), skipped: "
                f"{names}\n"
                f"                    Flip one's PLAN.md status to `active` to "
                f"resume it.\n"
            )
        if blocked:
            names = ", ".join(d.name for d in blocked[-3:])
            msg += (
                f"  - {len(blocked)} blocked feature(s), skipped: {names}\n"
                f"                    Clear the blocker, then /block-feature "
                f"<id> --unblock to resume.\n"
            )
        if done_pending_wrap:
            names = ", ".join(d.name for d in done_pending_wrap[-3:])
            msg += (
                f"  - /wrap-feature   finalize a recently-closed feature "
                f"(push branch + open PR + merge advisory).\n"
                f"                    Candidates: {names}\n"
            )
        msg += (
            "  - /pick-feature   choose a 'planned' feature from the roadmap and activate it\n"
            "  - /draft-feature  scaffold a new feature (gates + gate-1 work units)\n"
            "  - /arm-gate       if a feature halted at a gate boundary awaiting review"
        )
        sys.exit(msg)
    sys.exit(f"Multiple active features; pass --feature. Found: "
             f"{[d.name for d in actives]}")


def load_graph(feature_dir: Path) -> tuple[dict, list[GateNode]]:
    """Parse PLAN.md: feature frontmatter + the `gates` graph block."""
    fm, body = read_frontmatter(feature_dir / "PLAN.md")
    m = re.search(r"```ya?ml\s*\n(.*?)\n```", body, re.DOTALL)
    if not m:
        sys.exit("PLAN.md has no ```yaml graph block.")
    graph = _miniyaml.parse(m.group(1)) or {}
    gates: list[GateNode] = []
    for g in graph.get("gates", []):
        gate_file = feature_dir / g["file"]
        gfm, _ = read_frontmatter(gate_file) if gate_file.exists() else ({}, "")
        gates.append(
            GateNode(
                number=g["gate"],
                file=gate_file,
                status=gfm.get("status", "open"),
                refs=g.get("work_units", []) or [],
            )
        )
    return fm, gates


def _int_or_zero(value) -> int:
    """A frontmatter counter as an int; absent or malformed reads as 0."""
    try:
        return int(value or 0)
    except (TypeError, ValueError):
        return 0


def load_wu(feature_dir: Path, ref: dict) -> WorkUnit:
    path = feature_dir / ref["file"]
    fm, body = read_frontmatter(path)
    title_m = re.search(r"^#\s+(.*)$", body, re.MULTILINE)
    wu_type = fm.get("type", "implementation")
    effort = fm.get("effort")
    if effort is None:
        effort = EFFORT_BY_TYPE.get(wu_type, "medium")
    elif effort not in VALID_EFFORT:
        raise ValueError(
            f"{path}: invalid effort '{effort}' — must be one of "
            f"{sorted(VALID_EFFORT)}"
        )
    wu_model = fm.get("model")
    if wu_model is None:
        wu_model = MODEL_BY_TYPE.get(wu_type, "claude-sonnet-4-6")
    unsandboxed = bool(fm.get("unsandboxed", False))
    unsandboxed_rationale = str(fm.get("unsandboxed_rationale", "") or "").strip()
    if unsandboxed and not unsandboxed_rationale:
        raise ValueError(
            f"{path}: `unsandboxed: true` requires a non-empty "
            f"`unsandboxed_rationale` in the same frontmatter. Sandbox-escape "
            f"is auditable; the rationale is the audit signal."
        )
    verdict: str | None = None
    if wu_type in {"close", "close-intermediate"}:
        verdict = fm.get("verdict") or None
    raw_pdh = fm.get("produces_driver_helper")
    if raw_pdh is None:
        produces_driver_helper: list[str] = []
    elif isinstance(raw_pdh, str):
        produces_driver_helper = [raw_pdh]
    elif isinstance(raw_pdh, list):
        produces_driver_helper = raw_pdh
    else:
        raise ValueError(
            f"{path}: `produces_driver_helper` must be a string or list of strings, "
            f"got {type(raw_pdh).__name__!r}"
        )
    raw_produces = fm.get("produces")
    if raw_produces is None:
        produces: list[str] = []
    elif isinstance(raw_produces, str):
        produces = [raw_produces]
    elif isinstance(raw_produces, list):
        produces = raw_produces
    else:
        raise ValueError(
            f"{path}: `produces` must be a string or list of strings, "
            f"got {type(raw_produces).__name__!r}"
        )
    raw_extra_gates = fm.get("extra_gates")
    if raw_extra_gates is None:
        extra_gates: list[str] = []
    elif isinstance(raw_extra_gates, str):
        extra_gates = [raw_extra_gates]
    elif isinstance(raw_extra_gates, list):
        extra_gates = [str(g) for g in raw_extra_gates]
    else:
        raise ValueError(
            f"{path}: `extra_gates` must be a string or list of strings, "
            f"got {type(raw_extra_gates).__name__!r}"
        )
    raw_prep = fm.get("prep")
    if raw_prep is None:
        prep: list[str] = []
    elif isinstance(raw_prep, str):
        prep = [raw_prep]
    elif isinstance(raw_prep, list):
        prep = [str(g) for g in raw_prep]
    else:
        raise ValueError(
            f"{path}: `prep` must be a string or list of strings, "
            f"got {type(raw_prep).__name__!r}"
        )
    raw_oracles = fm.get("oracles")
    if raw_oracles is None:
        oracles: list[str] = []
    elif isinstance(raw_oracles, str):
        oracles = [raw_oracles]
    elif isinstance(raw_oracles, list):
        oracles = [str(g) for g in raw_oracles]
    else:
        raise ValueError(
            f"{path}: `oracles` must be a string or list of strings, "
            f"got {type(raw_oracles).__name__!r}"
        )
    raw_runs_tests = fm.get("runs_tests")
    if raw_runs_tests is None:
        runs_tests: list[str] = []
    elif isinstance(raw_runs_tests, str):
        runs_tests = [raw_runs_tests]
    elif isinstance(raw_runs_tests, list):
        for item in raw_runs_tests:
            if not isinstance(item, str):
                raise ValueError(  # noqa: TRY004 -- as the other parse errors
                    f"{path}: `runs_tests` must be a string or list of "
                    f"strings: list item {item!r} is not a string"
                )
        runs_tests = list(raw_runs_tests)
    else:
        raise ValueError(
            f"{path}: `runs_tests` must be a string or list of strings, "
            f"got {type(raw_runs_tests).__name__!r}"
        )
    raw_iterate = fm.get("iterate_on_failure")
    if raw_iterate is None:
        iterate_on_failure = False
    elif isinstance(raw_iterate, bool):
        iterate_on_failure = raw_iterate
    else:
        raise ValueError(
            f"{path}: `iterate_on_failure` must be a boolean, "
            f"got {type(raw_iterate).__name__!r}"
        )
    raw_max_attempts = fm.get("max_attempts")
    if raw_max_attempts is None:
        max_attempts: "int | None" = None
    else:
        # Validated at resolve time, not here, so a work unit and a project
        # default fail the same way with the same message.
        max_attempts = raw_max_attempts
    replan_stub_trigger = bool(fm.get("replan_stub_trigger", False))
    raw_waits = fm.get("waits")
    if raw_waits is not None and not isinstance(raw_waits, dict):
        raise ValueError(
            f"{path}: `waits` must be a block mapping (`not_before: ...` on "
            f"an indented line), got {type(raw_waits).__name__!r}"
        )
    return WorkUnit(
        wu_id=ref["id"],
        file=path,
        depends_on=list(ref.get("depends_on", []) or []),
        type=wu_type,
        model=wu_model,
        effort=effort,
        status=fm.get("status", "pending"),
        attempts=int(fm.get("attempts", 0)),
        title=title_m.group(1).strip() if title_m else ref["id"],
        body=body.strip(),
        unsandboxed=unsandboxed,
        unsandboxed_rationale=unsandboxed_rationale,
        verdict=verdict,
        produces_driver_helper=produces_driver_helper,
        re_arm_count=_int_or_zero(fm.get("re_arm_count")),
        produces=produces,
        extra_gates=extra_gates,
        prep=prep,
        oracles=oracles,
        runs_tests=runs_tests,
        max_attempts=max_attempts,
        iterate_on_failure=iterate_on_failure,
        evidence=str(fm.get("evidence", "") or "").strip(),
        replan_stub_trigger=replan_stub_trigger,
        waits=dict(raw_waits) if raw_waits else None,
        waiting_since=str(fm.get("waiting_since", "") or "").strip(),
        wait_checked_at=str(fm.get("wait_checked_at", "") or "").strip(),
        wait_check_exit=str(fm.get("wait_check_exit", "") or "").strip(),
    )


def should_replan_instead_of_retry(wu: WorkUnit, attempt: int,
                                    wu_max_attempts: int) -> bool:
    """Whether *attempt*, having just failed, should re-plan rather than retry (FEAT-2026-0104/T02).

    Fires exactly when the NEXT attempt would be the last one this unit is
    permitted (`attempt == wu_max_attempts - 1`, so attempt+1 == wu_max_attempts),
    at the default ceiling that is "after two failures" the roadmap names.
    The ceiling is `resolve_max_attempts`'s per-unit result, not the bare
    constant — a unit that declared its own `max_attempts` (#2650) keeps its
    own budget, both wider and narrower. `wu_max_attempts >= 2` excludes a
    one-attempt unit, which has no "second-to-last" attempt to re-plan from
    and must simply fail.

    `iterate_on_failure` units are exempt outright: they fail on purpose
    against a convergent validator (#2650), and reading that as spinning
    would be a defect, not a rescue.

    Replaces T01's `replan_stub_trigger` opt-in — this predicate applies to
    every unit, not only ones that declared the tracer flag.
    """
    if wu.iterate_on_failure:
        return False
    if wu_max_attempts < 2:
        return False
    return attempt == wu_max_attempts - 1


class ReplanUnchangedError(RuntimeError):
    """A re-plan turn's rewritten body was byte-identical to its input (T03).

    Dispatching the unit's last permitted attempt against a body it already
    failed under twice cannot do better than a coin flip — refuse instead so
    the caller can escalate to a human.
    """


_REPLAN_BRIEF_MARKER = "## RE-PLAN BRIEF (FEAT-2026-0104/T03)"


def synthesize_replan_brief(wu: WorkUnit, failure_history: list[dict]) -> str:
    """Build the prompt for the fresh re-plan session (FEAT-2026-0104/T03).

    `failure_history` is one dict per prior failed attempt, newest last, each
    carrying `attempt`, `failure_class`, `failure_signature`, and `note` — the
    full retained evidence text for that attempt, not a summary of it. This
    is the turn's whole value: a fresh planner sees what every cold attempt
    actually hit, which the attempts themselves never could.

    Neighbouring surface: `synthesize_retry_directive` builds a short lead
    for the SAME session to keep retrying with; this builds the brief for a
    DIFFERENT session whose job is to rewrite the unit, not attempt it.
    """
    parts = [
        _REPLAN_BRIEF_MARKER,
        f"`{wu.wu_id}` has failed {len(failure_history)} attempt(s) and has "
        "exactly one attempt left. Read what each attempt actually hit "
        "below, then rewrite the unit body into a NARROWER unit: tighten "
        "the objective, scope the acceptance criteria to what a single "
        "attempt can carry, and add at least one explicit non-goal drawn "
        "from what these attempts proved hard.",
        "Keep all five mandatory sections present and non-empty: Context, "
        "Acceptance criteria, Do not touch, Verification, Escalation "
        "triggers. Do not author new work units and do not touch "
        "`depends_on` — the unit graph is PLAN.md's, out of scope here.",
        "Reply with ONLY the rewritten unit body (the Markdown that follows "
        "the frontmatter and title) — no commentary, no frontmatter, no "
        "RESULT block.",
    ]
    for entry in failure_history:
        parts.append(
            f"### Attempt {entry.get('attempt')} — "
            f"failure_class={entry.get('failure_class')} "
            f"failure_signature={entry.get('failure_signature')}\n\n"
            f"{entry.get('note', '')}"
        )
    parts.append("### Current unit body\n\n" + wu.body)
    return "\n\n".join(parts)


def assert_replan_changed_body(old_body: str, new_body: str) -> None:
    """Raise `ReplanUnchangedError` iff `new_body` doesn't differ from `old_body`.

    A re-plan turn that changes nothing has produced a body that already
    failed under the SAME text twice; dispatching the last attempt against
    it is not a re-plan, it's a third try at an unchanged prompt.
    """
    if new_body.strip() == (old_body or "").strip():
        raise ReplanUnchangedError(
            "re-plan turn returned a body byte-identical to its input — "
            "refusing to dispatch an attempt that cannot differ from the "
            "one before it"
        )


def run_replan_turn(wu: WorkUnit, failure_history: list[dict]) -> dict:
    """Dispatch a fresh session to re-plan `wu` after two failed attempts (T03).

    Replaces T01's stub (a driver-side marker append, no session dispatched)
    with the real turn: a fresh `claude -p` session — the SAME `dispatch()`
    boundary every real attempt goes through, not a second vocabulary for it
    — reads `synthesize_replan_brief`'s brief and returns a rewritten body.

    Returns `{"body": str, "usage": dict | None, "transcript": str}`. The
    session's raw output IS both the transcript and the source of the
    rewritten body (stripped) — the rewrite is that session's output, not a
    function of the input body alone. Raises `ReplanUnchangedError` when the
    rewritten body doesn't differ from `wu.body`; callers must not write it
    back or dispatch against it.
    """
    brief = synthesize_replan_brief(wu, failure_history)
    session_wu = _dataclass_replace(wu, body=brief)
    result = dispatch(session_wu, None, cost_tracking=True)
    # Same backward-compatible contract execute_unit_attempt's dispatch call
    # honours: a stub (or a future dispatch() change) may return plain text
    # instead of (text, usage).
    if isinstance(result, tuple):
        transcript, usage = result
    else:
        transcript, usage = result, None
    new_body = transcript.strip()
    assert_replan_changed_body(wu.body, new_body)
    return {"body": new_body, "usage": usage, "transcript": transcript}


def reload_unit_after_replan(units: list[WorkUnit], feature_dir: Path,
                              old_wu: WorkUnit) -> WorkUnit:
    """Re-read a re-planned unit's file and splice it back into `units`.

    `run()`'s `units = [load_wu(feature_dir, ref) for ref in gate.refs]`
    (loop.py:9202-ish) snapshots every unit's body once, before the dispatch
    loop starts, and never calls `load_wu` again — so a re-plan turn's
    rewritten body is invisible to the rest of the gate unless something
    re-reads it and hands the fresh object back to both the caller's local
    `wu` binding AND the `units` list `ready()` and the end-of-gate
    `stranded` check both iterate. Splicing into `units` only (leaving the
    caller holding the stale object) is exactly the bug this closes: a unit
    that went on to pass would flip status on the fresh object while `units`
    still held the stale one at `in_progress`, and the stale entry would
    still show up in `stranded` — "never became ready" — after the gate
    otherwise finished clean.
    """
    ref = {"id": old_wu.wu_id,
           "file": str(old_wu.file.relative_to(feature_dir)),
           "depends_on": old_wu.depends_on}
    fresh = load_wu(feature_dir, ref)
    for idx, u in enumerate(units):
        if u.wu_id == old_wu.wu_id:
            units[idx] = fresh
            break
    return fresh


def parse_blocked_next(result_block: "dict | None") -> "dict | None":
    """Extract a validated `blocked_next:` fix-unit descriptor from a blocked
    RESULT block (FEAT-2026-0115/T01).

    Returns `{"kind": "fix_unit", "file": str, "id": str}` only when
    `result_block["blocked_next"]` is shaped exactly that way. Anything
    else — no block, no `blocked_next`, a `kind` other than `fix_unit`, a
    missing `file`/`id` — returns None, and the caller falls through to
    today's escalation.
    """
    if not isinstance(result_block, dict):
        return None
    blocked_next = result_block.get("blocked_next")
    if not isinstance(blocked_next, dict):
        return None
    if blocked_next.get("kind") != "fix_unit":
        return None
    file = blocked_next.get("file")
    unit_id = blocked_next.get("id")
    if not file or not unit_id:
        return None
    return {"kind": "fix_unit", "file": str(file), "id": str(unit_id)}


def resolve_fix_unit_insertion(cfg: "dict | None" = None) -> bool:
    """Whether a blocked RESULT's `blocked_next:` may insert a fix unit
    instead of escalating (FEAT-2026-0115/T01).

    Reads `verification.yml` `defaults.fix_unit_insertion` — default True,
    same precedence shape as `resolve_max_attempts`'s project-default tier.
    """
    if cfg is None:
        cfg = load_verification()
    return (cfg.get("defaults") or {}).get("fix_unit_insertion", True) is not False


def resolve_max_fix_units_per_unit(cfg: "dict | None" = None) -> int:
    """Cap on `fix_unit_inserted` insertions per blocked unit
    (FEAT-2026-0115/T02). Reads `verification.yml` `defaults.
    max_fix_units_per_unit` — default 2, same project-default precedence
    tier as `resolve_fix_unit_insertion`."""
    if cfg is None:
        cfg = load_verification()
    val = (cfg.get("defaults") or {}).get("max_fix_units_per_unit", 2)
    return val if isinstance(val, int) and not isinstance(val, bool) else 2


class FixUnitInsertionError(ValueError):
    """Raised by `insert_fix_unit` when the drafted fix unit, or PLAN.md's
    graph, fails validation (FEAT-2026-0115/T01). Callers must fall back to
    today's escalation rather than leave PLAN.md or the draft half-edited —
    every raise site here fires before any write happens."""


_PLAN_GATE_LINE_RE = re.compile(r"^(\s*)- gate:\s*(\d+)\s*$")
_PLAN_ENTRY_ID_RE = re.compile(r"^(\s*)- id:\s*(\S+)\s*$")
_PLAN_WORK_UNITS_RE = re.compile(r"^(\s*)work_units:\s*$")
_PLAN_DEPENDS_ON_RE = re.compile(r"^(\s*)depends_on:\s*(\[.*\])\s*$")


def _insert_plan_graph_entry(
    plan_text: str, gate_number: int, blocked_id: str,
    new_id: str, new_file: str,
) -> str:
    """Insert a new work-unit entry ahead of `blocked_id` in gate
    `gate_number`'s `work_units:` list, and append `new_id` onto
    `blocked_id`'s own `depends_on:` (FEAT-2026-0115/T01).

    Targeted line surgery, mirroring `arm_txn.py`'s `_flip_status_field`:
    every OTHER line in the file — every other entry, every comment, every
    gate — is copied through byte-for-byte. Raises FixUnitInsertionError
    (naming what could not be found) rather than falling back to a full
    YAML round-trip, which would reorder/reformat everything else in the
    graph: the escalation trigger this work unit's brief names.
    """
    lines = plan_text.splitlines()
    n = len(lines)

    gate_start = None
    gate_indent = None
    for i, line in enumerate(lines):
        m = _PLAN_GATE_LINE_RE.match(line)
        if m and int(m.group(2)) == gate_number:
            gate_start = i
            gate_indent = len(m.group(1))
            break
    if gate_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md graph has no '- gate: {gate_number}' entry")

    gate_end = n
    for i in range(gate_start + 1, n):
        m = _PLAN_GATE_LINE_RE.match(lines[i])
        if m and len(m.group(1)) <= gate_indent:
            gate_end = i
            break

    wu_start = None
    for i in range(gate_start, gate_end):
        if _PLAN_WORK_UNITS_RE.match(lines[i]):
            wu_start = i
            break
    if wu_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md gate {gate_number} has no 'work_units:' key")

    entry_indent = None
    blocked_entry_start = None
    blocked_entry_end = None
    i = wu_start + 1
    while i < gate_end:
        m = _PLAN_ENTRY_ID_RE.match(lines[i])
        if m and (entry_indent is None or len(m.group(1)) == entry_indent):
            entry_indent = len(m.group(1))
            entry_start = i
            j = i + 1
            while j < gate_end:
                jm = _PLAN_ENTRY_ID_RE.match(lines[j])
                if jm and len(jm.group(1)) == entry_indent:
                    break
                j += 1
            if m.group(2) == blocked_id:
                blocked_entry_start, blocked_entry_end = entry_start, j
            i = j
        else:
            i += 1

    if blocked_entry_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md gate {gate_number} has no entry for {blocked_id}")

    depends_on_idx = None
    for k in range(blocked_entry_start, blocked_entry_end):
        dm = _PLAN_DEPENDS_ON_RE.match(lines[k])
        if dm:
            depends_on_idx = k
            dm_indent, dm_value = dm.group(1), dm.group(2)
            break
    if depends_on_idx is None:
        raise FixUnitInsertionError(
            f"PLAN.md entry for {blocked_id} has no single-line "
            f"'depends_on: [...]' field — cannot append {new_id} to it "
            f"without a YAML round-trip"
        )

    inner = dm_value[1:-1].strip()
    items = [it.strip() for it in inner.split(",") if it.strip()] if inner else []
    items.append(new_id)
    new_depends_line = f"{dm_indent}depends_on: [{', '.join(items)}]"

    indent_str = " " * entry_indent
    field_indent_str = " " * (entry_indent + 2)
    new_entry_lines = [
        f"{indent_str}- id: {new_id}",
        f"{field_indent_str}file: {new_file}",
        f"{field_indent_str}depends_on: []",
    ]

    out_lines = list(lines)
    out_lines[depends_on_idx] = new_depends_line
    out_lines[blocked_entry_start:blocked_entry_start] = new_entry_lines
    rendered = "\n".join(out_lines)
    return rendered + ("\n" if plan_text.endswith("\n") else "")


def _remove_plan_graph_entry(
    plan_text: str, gate_number: int, blocked_id: str, new_id: str,
) -> str:
    """Reverse of `_insert_plan_graph_entry` (FEAT-2026-0115/T02): drop
    `new_id`'s own entry from gate `gate_number`'s `work_units:` list, and
    strip `new_id` back out of `blocked_id`'s `depends_on:` list.

    Used when `evaluate_fix_unit_insertion` refuses a draft that was already
    written into the graph — the draft file itself is left untouched
    (`status: draft`), only the graph edit made ahead of evaluation is undone.
    Same targeted line-surgery approach as the function it reverses, so every
    other line in the file is copied through unchanged.
    """
    lines = plan_text.splitlines()
    n = len(lines)

    gate_start = None
    gate_indent = None
    for i, line in enumerate(lines):
        m = _PLAN_GATE_LINE_RE.match(line)
        if m and int(m.group(2)) == gate_number:
            gate_start = i
            gate_indent = len(m.group(1))
            break
    if gate_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md graph has no '- gate: {gate_number}' entry")

    gate_end = n
    for i in range(gate_start + 1, n):
        m = _PLAN_GATE_LINE_RE.match(lines[i])
        if m and len(m.group(1)) <= gate_indent:
            gate_end = i
            break

    wu_start = None
    for i in range(gate_start, gate_end):
        if _PLAN_WORK_UNITS_RE.match(lines[i]):
            wu_start = i
            break
    if wu_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md gate {gate_number} has no 'work_units:' key")

    entry_indent = None
    blocked_entry_start = None
    blocked_entry_end = None
    new_entry_start = None
    new_entry_end = None
    i = wu_start + 1
    while i < gate_end:
        m = _PLAN_ENTRY_ID_RE.match(lines[i])
        if m and (entry_indent is None or len(m.group(1)) == entry_indent):
            entry_indent = len(m.group(1))
            entry_start = i
            j = i + 1
            while j < gate_end:
                jm = _PLAN_ENTRY_ID_RE.match(lines[j])
                if jm and len(jm.group(1)) == entry_indent:
                    break
                j += 1
            if m.group(2) == blocked_id:
                blocked_entry_start, blocked_entry_end = entry_start, j
            elif m.group(2) == new_id:
                new_entry_start, new_entry_end = entry_start, j
            i = j
        else:
            i += 1

    if blocked_entry_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md gate {gate_number} has no entry for {blocked_id}")
    if new_entry_start is None:
        raise FixUnitInsertionError(
            f"PLAN.md gate {gate_number} has no entry for {new_id}")

    depends_on_idx = None
    for k in range(blocked_entry_start, blocked_entry_end):
        dm = _PLAN_DEPENDS_ON_RE.match(lines[k])
        if dm:
            depends_on_idx = k
            dm_indent, dm_value = dm.group(1), dm.group(2)
            break
    if depends_on_idx is None:
        raise FixUnitInsertionError(
            f"PLAN.md entry for {blocked_id} has no single-line "
            f"'depends_on: [...]' field — cannot remove {new_id} from it "
            f"without a YAML round-trip"
        )

    inner = dm_value[1:-1].strip()
    items = [it.strip() for it in inner.split(",") if it.strip()] if inner else []
    items = [it for it in items if it != new_id]
    new_depends_line = f"{dm_indent}depends_on: [{', '.join(items)}]"

    out_lines = list(lines)
    out_lines[depends_on_idx] = new_depends_line
    del out_lines[new_entry_start:new_entry_end]
    rendered = "\n".join(out_lines)
    return rendered + ("\n" if plan_text.endswith("\n") else "")


def write_fix_unit_draft_entry(
    feature_dir: Path,
    plan_path: Path,
    gate: "GateNode",
    blocked_wu: WorkUnit,
    draft: dict,
) -> dict:
    """Step 1 of drafted fix-unit insertion (FEAT-2026-0115/T02, splitting
    T01's `insert_fix_unit`): write the draft into `gate`'s PLAN.md graph
    ahead of `blocked_wu`, appending its id onto `blocked_wu`'s
    `depends_on:`. The draft file itself is untouched — `status: draft`
    stays — and `blocked_wu` is not re-armed yet; both happen only once
    `evaluate_fix_unit_insertion` returns `ok`, in `finalize_fix_unit_insertion`.

    `draft` is `parse_blocked_next`'s return: `{kind, file, id}`. Validates
    the draft file exists in `feature_dir` with a matching `id:` and
    `status: draft` before any write — structural failures the evaluator has
    no business judging. Provenance is deliberately NOT checked here: an
    empty `provenance:` is the evaluator's `missing_provenance` class to
    catch, with the graph entry already in place so `evaluate_arm_predicate`
    can see it.

    Returns the draft's frontmatter dict. Raises FixUnitInsertionError on any
    validation failure, before any write.
    """
    draft_path = feature_dir / draft["file"]
    if not draft_path.is_file():
        raise FixUnitInsertionError(
            f"blocked_next names {draft['file']}, which does not exist in "
            f"{feature_dir}"
        )
    draft_fm, _ = read_frontmatter(draft_path)
    if draft_fm.get("id") != draft["id"]:
        raise FixUnitInsertionError(
            f"{draft['file']}: frontmatter id {draft_fm.get('id')!r} does "
            f"not match blocked_next id {draft['id']!r}"
        )
    if draft_fm.get("status") != "draft":
        raise FixUnitInsertionError(
            f"{draft['file']}: status is {draft_fm.get('status')!r}, must "
            f"be 'draft'"
        )

    plan_text = plan_path.read_text()
    new_plan_text = _insert_plan_graph_entry(
        plan_text, gate.number, blocked_wu.wu_id, draft["id"], draft["file"])
    plan_path.write_text(new_plan_text)

    return draft_fm


def revert_fix_unit_draft_entry(
    plan_path: Path,
    gate: "GateNode",
    blocked_wu: WorkUnit,
    draft: dict,
) -> None:
    """Undo `write_fix_unit_draft_entry` after `evaluate_fix_unit_insertion`
    refuses (FEAT-2026-0115/T02): remove the draft's graph entry and its
    `depends_on` edge on `blocked_wu` again. The draft file stays on disk,
    `status: draft` unchanged.
    """
    plan_text = plan_path.read_text()
    new_plan_text = _remove_plan_graph_entry(
        plan_text, gate.number, blocked_wu.wu_id, draft["id"])
    plan_path.write_text(new_plan_text)


def finalize_fix_unit_insertion(
    feature_dir: Path,
    blocked_wu: WorkUnit,
    draft: dict,
) -> dict:
    """Step 3 of drafted fix-unit insertion (FEAT-2026-0115/T02): flip the
    draft `draft -> pending` and re-arm `blocked_wu` (`status: pending`,
    `re_arm_count` incremented) once `evaluate_fix_unit_insertion` has
    returned `ok`. Formerly the tail of T01's `insert_fix_unit`.

    Returns `{"fix_unit_id", "file", "insertion_count"}`.
    """
    draft_path = feature_dir / draft["file"]
    write_frontmatter_field(draft_path, "status", "pending")

    blocked_fm, _ = read_frontmatter(blocked_wu.file)
    prior_re_arm = blocked_fm.get("re_arm_count", 0)
    if not isinstance(prior_re_arm, int) or isinstance(prior_re_arm, bool):
        prior_re_arm = 0
    new_re_arm = prior_re_arm + 1
    write_frontmatter_field(blocked_wu.file, "re_arm_count", new_re_arm)
    # `re_arm_history`'s last entry is what the dispatch-top code (this
    # module, the `_is_rearm` block ahead of `task_started`) reads as the
    # NEXT dispatch's `re_arm_dispatched` reason — so that event fires with
    # `fix_unit_inserted` when this unit is actually re-dispatched, not
    # duplicated here at insertion time.
    prior_history = blocked_fm.get("re_arm_history")
    history = list(prior_history) if isinstance(prior_history, list) else []
    history.append({"reason": "fix_unit_inserted"})
    write_frontmatter_block(
        blocked_wu.file, "re_arm_history",
        ["re_arm_history:"] + [f"  - reason: {e.get('reason', '')}" for e in history
                                if isinstance(e, dict)],
    )
    write_frontmatter_field(blocked_wu.file, "status", "pending")

    return {
        "fix_unit_id": draft["id"],
        "file": draft["file"],
        "insertion_count": new_re_arm,
    }


_ARM_PREDICATE_STOP_CLASSES = (
    "missing_provenance",
    "judge_editing",
    "decision_class_paths",
    "drift_caps",
    "plan_next_lint",
)


def evaluate_fix_unit_insertion(
    feature_dir: Path,
    gate: "GateNode",
    blocked_wu: WorkUnit,
    draft: dict,
    cfg: "dict | None" = None,
) -> tuple:
    """Judge a drafted fix unit already written into the graph
    (FEAT-2026-0115/T02) the way a gate arm would, after
    `write_fix_unit_draft_entry` but before `finalize_fix_unit_insertion`.

    Runs, in order: `plan_baseline.write_baseline_if_absent` so the arm
    predicate is evaluable; `lint_plan._lint_impl`, refusing with class
    `lint` when any returned line names the draft's file or id;
    `arm_eval.evaluate_arm_predicate(feature_dir, gate.number - 1)` — which,
    with the draft already in the graph, collects it as gate `gate.number`'s
    drafted successor — refusing with the first non-`clean` class among
    `_ARM_PREDICATE_STOP_CLASSES`, or class `baseline_missing` when every one
    of those is `not_evaluable`; the count of prior `fix_unit_inserted`
    events for `blocked_wu` against `max_fix_units_per_unit` (class
    `max_fix_units_per_unit`); and the draft's `planned_cost_usd` plus the
    gate's spend against the gate's `cost_budget_usd`, when declared (class
    `cost_budget`).

    Returns `(ok, refusing_class, reason)` — `refusing_class` and `reason`
    are both `None` when `ok` is True.
    """
    if cfg is None:
        cfg = load_verification()

    plan_path = feature_dir / "PLAN.md"
    plan = load_plan_graph(feature_dir)
    write_baseline_if_absent(feature_dir, plan)

    from .lint_plan import _lint_impl  # deferred: lint_plan imports loop.py

    lint_findings = _lint_impl(feature_dir)
    lint_hits = [
        line for line in lint_findings
        if draft["file"] in line or draft["id"] in line
    ]
    if lint_hits:
        return False, "lint", "; ".join(lint_hits)

    decision = evaluate_arm_predicate(feature_dir, gate.number - 1)
    not_evaluable = []
    for class_name in _ARM_PREDICATE_STOP_CLASSES:
        verdict = decision.classes.get(class_name)
        if verdict is None:
            continue
        if verdict.status == "not_evaluable":
            not_evaluable.append(class_name)
        elif verdict.status != "clean":
            return False, class_name, verdict.reason
    if len(not_evaluable) == len(_ARM_PREDICATE_STOP_CLASSES):
        return False, "baseline_missing", "; ".join(
            f"{name}: {decision.classes[name].reason}" for name in not_evaluable
        )

    events_path = feature_dir / "events.jsonl"
    prior_insertions = 0
    if events_path.exists():
        for line in events_path.read_text().splitlines():
            if not line.strip():
                continue
            ev = json.loads(line)
            if (ev.get("event_type") == "fix_unit_inserted"
                    and ev.get("correlation_id") == blocked_wu.wu_id):
                prior_insertions += 1
    max_fix_units = resolve_max_fix_units_per_unit(cfg)
    if prior_insertions >= max_fix_units:
        return False, "max_fix_units_per_unit", (
            f"{blocked_wu.wu_id} already has {prior_insertions} prior "
            f"fix_unit_inserted event(s), at cap {max_fix_units}"
        )

    gate_budget = gate_budget_usd(gate.file)
    if gate_budget is not None:
        gate_dict = next(
            (g for g in plan.get("gates", []) or [] if g.get("gate") == gate.number),
            None,
        )
        feat_fm, _ = read_frontmatter(plan_path)
        spent = gate_spent_usd(feat_fm, gate_dict or {}, feature_dir)
        draft_fm, _ = read_frontmatter(feature_dir / draft["file"])
        draft_cost = draft_fm.get("planned_cost_usd") or 0.0
        projected = spent + draft_cost
        if projected > gate_budget:
            return False, "cost_budget", (
                f"projected spend ${projected:.2f} (spent ${spent:.2f} + "
                f"draft planned ${draft_cost:.2f}) exceeds gate {gate.number}'s "
                f"cost_budget_usd ${gate_budget:.2f}"
            )

    return True, None, None


# --------------------------------------------------------------------------- #
# State backend seam                                                          #
# --------------------------------------------------------------------------- #


class Backend:
    """All status mutation goes through here. The orchestrator subclasses this to
    write GitHub issue labels and registry frontmatter instead of these files —
    nothing above this line changes."""

    def set_wu(self, wu: WorkUnit, key: str, value) -> None:
        write_frontmatter_field(wu.file, key, value)
        setattr(wu, "status" if key == "status" else key, value)  # keep memory in sync
        if key == "status":
            _progress.refresh_outlook()  # `plan`/`halt_at` follow the outcome
            if value in ("blocked_human", "blocked"):
                # `escalation.event_command` (FEAT-LOOP-2026-0262/T09): the
                # status-write site of `unit_blocked`, after the refresh so
                # it carries the new `halt_at`.
                _progress.report_event("unit_blocked", wu.wu_id)

    def set_gate(self, gate: GateNode, status: str) -> None:
        # Materialize the gate file if missing — PLAN.md may reference a gate
        # whose markdown was never authored (e.g. plan-next drafted an empty
        # follow-up gate that the human never filled in). Without this, the
        # first set_gate on a missing file crashes write_frontmatter_field
        # with FileNotFoundError and the whole feature halts unrecoverably.
        if not gate.file.is_file():
            gate.file.parent.mkdir(parents=True, exist_ok=True)
            gate.file.write_text(
                f"---\ngate: {gate.number}\nstatus: {status}\n---\n\n"
                f"# Gate {gate.number}\n\n"
                f"_Stub created by loop.set_gate because PLAN.md referenced "
                f"this gate but no markdown file existed. Body intentionally "
                f"minimal; edit if you want a real Definition of Done._\n"
            )
            gate.status = status
            _progress.refresh_outlook()
            return
        write_frontmatter_field(gate.file, "status", status)
        gate.status = status
        _progress.refresh_outlook()  # `plan`/`halt_at` follow the gate write

    def on_feature_start(self, feature_id: str, feat_fm: dict) -> None:
        """Called once per run(), before any dispatch, even on no-op polls."""

    def on_gate_passed(self, feature_id: str, gate_number: int) -> None:
        """Called after a gate's WUs are all done and the gate flips to awaiting_review."""

    def on_feature_complete(self, feature_id: str) -> None:
        """Called when all gates are passed and the feature is fully complete."""


def make_backend(feat_fm: dict) -> Backend:
    """Factory: returns GitHubBackend when source_issue_url is a GitHub issue URL."""
    source_url = feat_fm.get("source_issue_url", "") or ""
    # Pattern: https://github.com/<owner>/<repo>/issues/<number>
    _m = re.match(r"^https://github\.com/([^/]+/[^/]+)/issues/(\d+)$", source_url)
    if _m:
        from .gh_backend import GitHubBackend
        return GitHubBackend(repo=_m.group(1), issue_number=int(_m.group(2)))
    return Backend()


# --------------------------------------------------------------------------- #
# Event log (per feature)                                                      #
# --------------------------------------------------------------------------- #


def build_event(event_type: str, correlation_id: str, payload: dict) -> dict:
    """Build a single event record. Pure — no I/O. Buffered in memory during a
    WU's lifecycle and flushed to disk at outcome time so a `git reset --hard`
    between attempts doesn't silently lose events that were appended."""
    return {
        "timestamp": dt.datetime.now(dt.timezone.utc).isoformat(),
        "correlation_id": correlation_id,
        "event_type": event_type,
        "source": "driver",
        "source_version": DRIVER_VERSION,
        "payload": payload,
    }


def build_arm_predicate_event(feature_dir: Path, feature_id: str, gate_number: int) -> dict:
    """Build the shadow `arm_predicate_evaluated` event for a gate close (T04).

    Pure w.r.t. control flow: evaluation failures degrade to an
    `evaluation_error` payload field rather than propagating, so a defect in
    the predicate (T03) or the baseline reader (T01) can never crash a gate
    close. Validated by validate_event.py via fall-through: `arm_predicate_evaluated`
    is sanctioned in the driver-local registry (specfuse/loop/data/schemas/
    driver-event.schema.json), alongside `gate_reached` and `attempt_outcome`
    (FEAT-2026-0060).
    """
    try:
        decision = evaluate_arm_predicate(feature_dir, gate_number)
        payload = {
            "gate": gate_number,
            "would_arm": decision.would_arm,
            "predicate_version": decision.predicate_version,
            "classes": {
                name: {"status": v.status, "reason": v.reason}
                for name, v in decision.classes.items()
            },
        }
    except Exception as exc:  # noqa: BLE001 - shadow trail must never crash a gate close
        payload = {
            "gate": gate_number,
            "would_arm": None,
            "evaluation_error": f"{type(exc).__name__}: {exc}",
        }
    return build_event("arm_predicate_evaluated", feature_id, payload)


# Matches macOS ("/Users/" + "<name>/") and Linux ("/home/" + "<name>/") home
# prefixes, plus the Windows shape ("C:" + "\Users\" + "<name>" + "\" or "/",
# any drive letter, case-insensitive), at runtime without containing a literal
# "/Users/" substring in source, so this file's own staged diff never re-trips
# the structural leak-scan.
_HOME_PATH_RE = re.compile(r"/(?:Users|home)/[^/\s]+/")
_WIN_HOME_PATH_RE = re.compile(r"[A-Za-z]:\\Users\\[^\\/\s]+[\\/]", re.IGNORECASE)
_HOME_PATH_PLACEHOLDER = "<redacted-home>/"


def _redact_home_paths(value):
    """Recursively redact absolute home-directory prefixes from a JSON-ish value.

    Walks dict/list/str/scalar and replaces every "/Users/" + "<name>/",
    "/home/" + "<name>/", or Windows "<drive>:\\Users\\" + "<name>" + "\\"/"/"
    match in string leaves with a stable placeholder. Other text is preserved
    verbatim; idempotent (a second pass is a no-op).
    """
    if isinstance(value, str):
        value = _HOME_PATH_RE.sub(_HOME_PATH_PLACEHOLDER, value)
        return _WIN_HOME_PATH_RE.sub(_HOME_PATH_PLACEHOLDER, value)
    if isinstance(value, dict):
        return {k: _redact_home_paths(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_redact_home_paths(v) for v in value]
    return value


def unit_wall_seconds(events_path, wu_id: str, re_arm_count: int,
                      buffered: list) -> float:
    """Seconds from the unit's first dispatch (earliest `task_started` of the
    current re-arm in events.jsonl, else this run's buffered one) to now.
    Never raises; always >= 0."""
    now = dt.datetime.now(dt.timezone.utc)
    stamps = []

    def _take(evt):
        try:
            if (evt.get("event_type") == "task_started"
                    and evt.get("correlation_id") == wu_id
                    and int((evt.get("payload") or {}).get("re_arm_count")
                            or 0) == re_arm_count):
                stamp = dt.datetime.fromisoformat(evt["timestamp"])
                if stamp.tzinfo is None:
                    stamp = stamp.replace(tzinfo=dt.timezone.utc)
                stamps.append(stamp)
        except Exception:  # noqa: BLE001
            return

    try:
        with Path(events_path).open(encoding="utf-8") as fh:
            for raw in fh:
                try:
                    _take(json.loads(raw))
                except Exception:  # noqa: BLE001
                    continue
    except Exception:  # noqa: BLE001
        stamps = []
    if not stamps:
        for evt in buffered or []:
            if isinstance(evt, dict):
                _take(evt)
    if not stamps:
        return 0.0
    return round(max(0.0, (now - min(stamps)).total_seconds()), 3)


def flush_events(events_path: Path, events: list) -> None:
    """Append a batch of buffered events to the JSONL log."""
    if not events:
        return
    with events_path.open("a") as fh:
        for evt in events:
            fh.write(json.dumps(_redact_home_paths(evt)) + "\n")
    # The escalation site of `unit_blocked` (FEAT-LOOP-2026-0262/T09): a
    # `human_escalation` that names a unit, by correlation id or, at the
    # feature level, by `next_wu_id`. Sent once per attempt, so a unit whose
    # status write already sent it is not reported twice.
    for evt in events:
        if isinstance(evt, dict) and evt.get("event_type") == "human_escalation":
            unit = str(evt.get("correlation_id") or "")
            if "/" not in unit:
                unit = str((evt.get("payload") or {}).get("next_wu_id") or "")
            if unit:
                _progress.report_event("unit_blocked", unit)


# --------------------------------------------------------------------------- #
# Attempt-outcome event helpers (FEAT-2026-0016/T01)                         #
# --------------------------------------------------------------------------- #


# Known signatures of a gate whose oracle SILENTLY DEGRADED — the command
# exits 0 while its analyzer measured a strict subset of the real check, so a
# green gate is a hollow pass (issue #134). Each entry is (compiled pattern,
# human reason). A gate whose output matches while exiting 0 is forced to FAIL
# so the driver blocks honestly instead of certifying `met` on a subset oracle.
# These are language/tool-specific data, not detection logic — extend the list
# as new silent-degradation modes surface; the matching in verify() is generic.
DEGRADED_ORACLE_MARKERS: list[tuple["re.Pattern[str]", str]] = [
    # Flutter/Dart custom_lint: the analyzer plugin can't resolve/build (e.g.
    # network to pub.dev blocked in the sandbox), so `flutter analyze` drops to
    # core lints only and still exits 0 — every custom_lint/riverpod_lint rule
    # is invisible. Observed on FEAT-2026-0005 (28 warnings CI caught, loop 0).
    (re.compile(r"error occurred while setting up the analyzer plugin",
                re.IGNORECASE),
     "custom_lint analyzer plugin did not load — 'flutter analyze' degraded to "
     "core lints only; the warnings oracle measured a subset of the real check "
     "and cannot certify zero warnings in this environment"),
]


def detect_degraded_oracle(stdout: str) -> str | None:
    """Return an honest reason string if gate output shows a silently degraded
    oracle, else None. Matches against DEGRADED_ORACLE_MARKERS (issue #134)."""
    for pattern, reason in DEGRADED_ORACLE_MARKERS:
        if pattern.search(stdout):
            return reason
    return None


# Environment markers: output of a FAILING gate that shows the session's sandbox
# or environment refused something the gate needs, not that the code is wrong
# (FEAT-LOOP-2026-0267, #3870). Each entry is (compiled pattern, label,
# failure class); the class is `sandbox` (the sandbox refused an operation) or
# `environment` (something outside the code was unreachable). Read only when a
# gate has already failed — a passing gate is never reclassified.
ENVIRONMENT_MARKERS: "list[tuple[re.Pattern[str], str, str]]" = [
    (re.compile(r"\blisten EPERM\b"), "listen EPERM", "sandbox"),
    # bind/mkdir/mktemp refused: the verb and the refusal on one line, either
    # order. `\b` keeps a test named `test_bind` (underscore is a word
    # character) from matching.
    (re.compile(r"\b(?:bind|mkdir|mktemp)\b.*(?:Operation not permitted|\bEACCES\b)"
                r"|(?:Operation not permitted|\bEACCES\b).*\b(?:bind|mkdir|mktemp)\b"),
     "bind/mkdir/mktemp refused (Operation not permitted or EACCES)",
     "sandbox"),
    # A refused connection to this machine only: a non-local host refusing
    # is an ordinary failure of the code under test.
    (re.compile(
        r"(?i)connection refused.*(?:(?<![\w.])localhost(?![\w-]|\.\w)|(?<![\w.])127\.0\.0\.1(?!\d)"
        r"|(?<![\w:])::1(?![\w:]))"
        r"|(?:(?<![\w.])localhost(?![\w-]|\.\w)|(?<![\w.])127\.0\.0\.1(?!\d)"
        r"|(?<![\w:])::1(?![\w:])).*connection refused"),
     "connection refused to localhost", "environment"),
    (re.compile(r"\bECONNREFUSED\b"), "ECONNREFUSED", "environment"),
    (re.compile(r"Cannot connect to the Docker daemon"),
     "Cannot connect to the Docker daemon", "environment"),
]

ENVIRONMENT_MARKER_CLASSES = ("sandbox", "environment")


def resolve_environment_markers(
        verification_cfg: dict) -> "list[tuple[re.Pattern[str], str, str]]":
    """Project markers from `defaults.environment_markers` (FEAT-LOOP-2026-0267/T02).

    Each entry is `{pattern, class}`: `pattern` a regular expression, `class`
    `sandbox` or `environment`. Returns `(compiled, pattern text, class)` in
    declaration order; no key means an empty list. A malformed entry raises
    `ValueError` naming it, as `resolve_max_attempts` does for its own key.
    """
    project = (verification_cfg or {}).get("defaults") or {}
    entries = project.get("environment_markers")
    if entries is None:
        return []
    if not isinstance(entries, list):
        raise ValueError(  # noqa: TRY004 — the contract is ValueError
            "verification.yml defaults.environment_markers must be a list of "
            f"{{pattern, class}} entries, got {entries!r}")
    markers: "list[tuple[re.Pattern[str], str, str]]" = []
    for index, entry in enumerate(entries):
        where = f"verification.yml defaults.environment_markers[{index}]"
        if not isinstance(entry, dict):
            raise ValueError(  # noqa: TRY004 — the contract is ValueError
                f"{where} must be a {{pattern, class}} entry, got {entry!r}")
        pattern = entry.get("pattern")
        if not isinstance(pattern, str) or not pattern:
            raise ValueError(
                f"{where} has no pattern (entry {entry!r})")
        klass = entry.get("class")
        if klass not in ENVIRONMENT_MARKER_CLASSES:
            raise ValueError(
                f"{where} has class {klass!r}, expected `sandbox` or "
                f"`environment` (entry {entry!r})")
        try:
            compiled = re.compile(pattern)
        except re.error as exc:
            raise ValueError(
                f"{where} pattern {pattern!r} does not compile: {exc}"
            ) from exc
        markers.append((compiled, pattern, klass))
    return markers


_GATE_FAIL_HEADER_RE = re.compile(r"^### ([\w-]+): FAIL", re.MULTILINE)
_GATE_ANY_HEADER_RE = re.compile(r"^### ", re.MULTILINE)


def detect_could_not_run(report: str,
                         verification_cfg: "dict | None" = None
                         ) -> "dict | None":
    """Return the evidence when a failing gate's output matches an environment
    marker, else None (FEAT-LOOP-2026-0267/T01, T02).

    *report* is the verify() output. Each `### <gate>: FAIL` section is
    searched in turn, so a marker in a passing gate's section is ignored.
    Project markers (`defaults.environment_markers` in *verification_cfg*) are
    tried before the built-in catalogue. The result carries `gate`, `command`
    (the section's `$ ` line), `marker`, `failure_class` and `output` (the
    first line that matched, trimmed to one line: a re-arm entry goes through
    a front-matter parser with no block scalars).
    """
    if not isinstance(report, str):
        return None
    markers = resolve_environment_markers(verification_cfg or {}) \
        + ENVIRONMENT_MARKERS
    headers = list(_GATE_FAIL_HEADER_RE.finditer(report))
    sections: "list[tuple[str, str]]" = []
    for m in headers:
        nxt = _GATE_ANY_HEADER_RE.search(report, m.end())
        sections.append((m.group(1),
                         report[m.end():nxt.start() if nxt else len(report)]))
    if not sections:
        sections = [("unknown", report)]
    for gate, body in sections:
        lines = body.splitlines()
        for pattern, label, failure_class in markers:
            for line in lines:
                # The `$ ` line is the command, not its output.
                if line.startswith("$ ") or not pattern.search(line):
                    continue
                command = next(
                    (ln[2:].strip() for ln in lines if ln.startswith("$ ")),
                    "")
                return {
                    "gate": gate,
                    "command": command,
                    "marker": label,
                    "failure_class": failure_class,
                    "output": " ".join(line.split())[:300],
                }
    return None


def format_could_not_run_brief(wu: "WorkUnit", evidence: dict,
                               resume_command: str) -> str:
    """The halt message for a gate that could not run: names the gate and the
    marker, quotes the matching output line and gives the re-run command."""
    return (
        f"## {wu.wu_id}: could not run: {evidence['gate']}, "
        f"{evidence['marker']}\n\n"
        f"The `{evidence['gate']}` gate failed because the session's "
        f"{evidence['failure_class']} refused something it needs, not because "
        f"of the code. The attempt was not charged and is not retried here: "
        f"the same refusal would meet every retry.\n\n"
        f"Matching output:\n\n    {evidence['output']}\n\n"
        f"Re-run outside the sandbox (a person decides where it runs):\n\n"
        f"    {resume_command}\n"
    )


# A failure signature carries no distinguishing content when it is a bare
# code/markdown fence, whitespace-only, or pure ANSI. Non-Python gate output
# (e.g. a TypeScript `tests` gate) matches none of the Python-specific
# _SIG_PATTERNS below and used to fall through to the first line after the
# marker — often a ``` fence — collapsing genuinely different failures to one
# value and false-firing spinning_signature_repeat (#167).
_FENCE_RE = re.compile(r"^[`~]{3,}[\w.+-]*$")
_ANSI_RE = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
# Sentinel returned when every line after the FAIL marker is non-informative.
# Distinct from `no_gate_marker` (a marker WAS found) and treated as
# non-informative by `_is_noninformative_signature`.
NO_SIGNATURE = "no_signature"


def _is_noninformative_signature(sig: "str | None") -> bool:
    """True when *sig* cannot distinguish one failure from another.

    Covers None, whitespace-only, bare fences (``` / ~~~, optionally with a
    language tag), pure-ANSI strings, and the NO_SIGNATURE sentinel. The spin
    detector and the extraction fallback both consult this so a content-free
    signature neither becomes a WU's identity nor trips escalation (#167).
    """
    if sig is None or sig == NO_SIGNATURE:
        return True
    stripped = _ANSI_RE.sub("", sig).strip()
    if not stripped:
        return True
    return bool(_FENCE_RE.match(stripped))


# Maven surefire failing-test line: "[ERROR]   SomeClassTest.method:123 ..."
# (also matches the IT / Tests naming conventions). Group 1 is Class.method —
# the per-test identity a retry can act on (#207).
_SUREFIRE_FAILING_TEST_RE = re.compile(
    r"^\[ERROR\]\s+([A-Z]\w*(?:Test|Tests|IT)\w*\.\w+)", re.MULTILINE,
)

#: Logger chatter that is identical across runs and therefore can never be a
#: failure signature (#3222): SLF4J/Logback `[thread] LEVEL logger - msg` and
#: Maven `[LEVEL] msg`, for the non-error levels.
_LOG_NOISE_RE = re.compile(
    r"^\[(?:[\w.-]+\]\s+(?:TRACE|DEBUG|INFO|WARN|WARNING)\b|(?:TRACE|DEBUG|INFO|WARNING)\])",
)

#: A test file the runner could not load or compile (#3866). Its first
#: occurrence is the cause; exceptions after it (a listener failing to clean
#: up, a runner crashing on teardown) are fallout, so it wins over them.
_LOAD_FAILURE_RE = re.compile(
    r"\bFailed to (?:load|decode|compile)\b|\bCompilation failed\b"
    r"|^\S+:\d+:\d+: Error: |\b(?:ModuleNotFoundError|ImportError|SyntaxError)\b"
    r"|\berror CS\d{4}\b",
)

#: A line that names a failure, preferred over the first non-noise line.
_FAILURE_KEYWORD_RE = re.compile(
    r"^\[ERROR\]|\bFAIL(?:ED|URE)?\b|\bERROR\b|\bException\b|^Traceback\b"
    r"|\bAssertionError\b|\berror:|^not ok\b",
)


# Per-runner failing-test-id line shapes (FEAT-2026-0116/T01). Each is
# matched against ONE line at a time (`.match`, not `re.MULTILINE` search) so
# the anchor is always that line's own start.
_FAILING_TEST_UNITTEST_RE = re.compile(r"^(?:FAIL|ERROR): (\S+) \(([\w.]+)\)")
# `FAIL: <anything>` (#2885) generalized to any post-processed name, not only
# the parenthesized unittest shape above — same line-shape the `tests`
# fallback regex table has matched on since #2885, kept here so this runner
# still wins over an unrelated surefire line noticed in the same report
# (#207's stated priority: pytest/unittest first, then Maven surefire). The
# negative lookahead is the #3414 fix: `FAIL: Tests run: …` is a run-level
# summary, not a test name, and must never satisfy this pattern.
_FAILING_TEST_BARE_FAIL_RE = re.compile(r"^FAIL: (?!Tests run:)(\S+)")
_FAILING_TEST_PYTEST_RE = re.compile(r"^FAILED (\S+)")
# Package-qualified surefire line: lowercase-leading packages
# (`dev.acme.FooTest.testBar`) are a valid Java class id too, unlike
# `_SUREFIRE_FAILING_TEST_RE` above (which requires an uppercase-led class
# name, since it also has to reject the run-level `[ERROR] Tests run: …`
# summary — the dot requirement here does that job instead).
_FAILING_TEST_SUREFIRE_RE = re.compile(r"^\[ERROR\]\s+([\w.$]+\.\w+)(?::\d+)?")
_FAILING_TEST_JEST_SYMBOL_RE = re.compile(r"^\s*[✕×] (.+)$")
_FAILING_TEST_JEST_FAIL_RE = re.compile(r"^FAIL (\S+)")
# `dotnet test` names a failed test fully qualified (`Failed Ns.Class.Test
# [10 ms]`). The dot is required: without it any prose line opening with
# "Failed" (`Failed to load "x.png": …`) yielded a failing test named `to`
# (#3866).
_FAILING_TEST_DOTNET_RE = re.compile(r"^\s*Failed ([^\s.]+\.\S+)")
_FAILING_TEST_DART_RE = re.compile(r"^(.+) \[E\]$")
_FAILING_TEST_BATS_RE = re.compile(r"^not ok \d+ (.+)$")


def _failing_tests_python_stage(lines: "list[str]") -> "set[str]":
    ids: set[str] = set()
    for raw in lines:
        line = raw.rstrip("\n")
        m = _FAILING_TEST_UNITTEST_RE.match(line)
        if m:
            name, module_class = m.group(1), m.group(2)
            # A module_class that already ends in `.<name>` is already a full
            # id (a post-processor emitted it pre-joined) — appending name
            # again would duplicate the suffix instead of naming the test.
            if not (module_class == name or module_class.endswith("." + name)):
                ids.add(f"{module_class}.{name}")
            continue
        m = _FAILING_TEST_BARE_FAIL_RE.match(line)
        if m:
            ids.add(m.group(1))
            continue
        m = _FAILING_TEST_PYTEST_RE.match(line)
        if m:
            ids.add(m.group(1))
            continue
    return ids


def _failing_tests_surefire_stage(lines: "list[str]") -> "set[str]":
    ids: set[str] = set()
    for raw in lines:
        m = _FAILING_TEST_SUREFIRE_RE.match(raw.rstrip("\n"))
        if m:
            ids.add(m.group(1))
    return ids


def _failing_tests_jest_stage(lines: "list[str]") -> "set[str]":
    ids: set[str] = set()
    for raw in lines:
        line = raw.rstrip("\n")
        m = _FAILING_TEST_JEST_SYMBOL_RE.match(line)
        if m:
            ids.add(m.group(1).strip())
            continue
        m = _FAILING_TEST_JEST_FAIL_RE.match(line)
        if m:
            ids.add(m.group(1))
    return ids


def _failing_tests_dotnet_stage(lines: "list[str]") -> "set[str]":
    ids: set[str] = set()
    for raw in lines:
        m = _FAILING_TEST_DOTNET_RE.match(raw.rstrip("\n"))
        if m:
            ids.add(m.group(1))
    return ids


def _failing_tests_dart_stage(lines: "list[str]") -> "set[str]":
    ids: set[str] = set()
    for raw in lines:
        m = _FAILING_TEST_DART_RE.match(raw.rstrip("\n"))
        if m:
            ids.add(m.group(1))
    return ids


def _failing_tests_bats_stage(lines: "list[str]") -> "set[str]":
    ids: set[str] = set()
    for raw in lines:
        m = _FAILING_TEST_BATS_RE.match(raw.rstrip("\n"))
        if m:
            ids.add(m.group(1))
    return ids


# Tried in this order (#207): pytest/unittest first, then Maven surefire,
# then the remaining runners. A report comes from ONE runner, so the first
# stage that finds anything wins outright rather than pooling ids across
# runners — otherwise an incidental `[ERROR]` noise line in a Python report
# (or vice versa) would join an unrelated id onto the real failing set.
_FAILING_TEST_STAGES = (
    _failing_tests_python_stage,
    _failing_tests_surefire_stage,
    _failing_tests_jest_stage,
    _failing_tests_dotnet_stage,
    _failing_tests_dart_stage,
    _failing_tests_bats_stage,
)


def extract_failing_tests(lines: "list[str]") -> "list[str]":
    """Return a sorted, de-duplicated list of failing test ids from *lines*.

    Recognises unittest, pytest, Maven surefire, vitest/jest, dotnet, dart,
    and bats failure-line shapes (FEAT-2026-0116/T01). A run-level summary
    line (`FAIL: Tests run: …`, `Tests run: … <<< FAILURE!`) never matches
    any of these — each pattern requires the per-test identity shape the
    summary line lacks.
    """
    for stage in _FAILING_TEST_STAGES:
        ids = stage(lines)
        if ids:
            return sorted(ids)
    return []


def signature_from_failing_tests(ids: "list[str]") -> str:
    """Join failing test ids into a signature, capped at 100 chars.

    A truncated signature gets an 8-hex stable hash of the FULL joined
    string appended, so two different failing-test sets that happen to share
    a common 100-char prefix still get distinct signatures (FEAT-2026-0116/T01).
    """
    joined = ", ".join(ids)
    if len(joined) <= 100:
        return joined
    digest = hashlib.sha1(joined.encode("utf-8"), usedforsecurity=False).hexdigest()[:8]
    suffix = "…" + digest
    head = joined[:100 - len(suffix)]
    return head + suffix


_FULL_OUTPUT_PATH_RE = re.compile(r"^full output: (.+)$", re.MULTILINE)


def failing_tests_for_gate_report(stdout: str) -> "list[str]":
    """Return the per-runner failing test ids for a `### <gate>: FAIL` report.

    Tries `extract_failing_tests` over the lines after the marker first, and
    when that yields nothing, over the full log named by the report's
    `full output: <path>` line (`persist_gate_output`, #3300). Returns `[]`
    when there is no FAIL marker, no ids either place, or the log path is
    unreadable. Factored out of `parse_gate_failure_signature` so a caller
    that already has (failure_class, failure_signature) can also record the
    failing set on `attempt_outcome` without re-deriving it (FEAT-2026-0116/T01).
    """
    marker_re = re.compile(r"^### ([\w-]+): FAIL", re.MULTILINE)
    m = marker_re.search(stdout)
    if not m:
        return []
    after_lines = stdout[m.end():].splitlines()[:50]
    ids = extract_failing_tests(after_lines)
    if ids:
        return ids
    log_match = _FULL_OUTPUT_PATH_RE.search(stdout)
    if not log_match:
        return []
    try:
        log_lines = Path(log_match.group(1)).read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return []
    return extract_failing_tests(log_lines)


def parse_gate_failure_signature(stdout: str) -> tuple[str, str]:
    """Extract (failure_class, failure_signature) from gate runner stdout.

    Scans for '### <gate>: FAIL' markers and maps them to a failure class.
    Returns ('other', 'no_gate_marker') when no marker is found.
    Both returned values are non-empty strings.
    """
    _GATE_CLASS_MAP = {
        "tests": "tests",
        "lint": "lint",
        "security": "security",
        "coverage": "coverage",
        # A driver-side refusal written in the gate-report shape (#3293):
        # the produced document's verdict contradicted the RESULT.
        "produced-document-verdict": "guard_refusal",
    }
    # `[\w-]`, not `\w` (#2557). The marker is written with the gate's raw
    # name (see the emitters below), and gate names are hyphenated far more
    # often than not -- 16 of this repo's 20 are. `\w` excludes `-`, so those
    # 16 missed the search and fell through to the no-marker return, reporting
    # the sentinel that means *no gate failed* for a gate that plainly did.
    # The retry then got `no_gate_marker` instead of the failing gate's name.
    # Every gate name across the shipped verification files is `[A-Za-z0-9_-]`,
    # so this matches the emitter rather than merely widening by one character.
    marker_re = re.compile(r"^### ([\w-]+): FAIL", re.MULTILINE)
    m = marker_re.search(stdout)
    if not m:
        return "other", "no_gate_marker"
    gate_name = m.group(1)
    failure_class = _GATE_CLASS_MAP.get(gate_name, "other")
    after_lines = stdout[m.end():].splitlines()[:50]
    after_text = "\n".join(after_lines)
    # `tests` first tries the per-runner failing-test-id extractor over the
    # report's own lines, then — when that finds nothing, e.g. the report
    # tail carries only the run-level summary — over the full log named by
    # this report's `full output: <path>` line (`persist_gate_output`,
    # #3300). Only when NEITHER yields an id does this fall to the regex
    # table below (FEAT-2026-0116/T01): a signature that names the actual
    # failing test(s) is strictly better than the first informative line.
    if failure_class == "tests":
        ids = failing_tests_for_gate_report(stdout)
        if ids:
            return failure_class, signature_from_failing_tests(ids)
    # Per-class patterns, tried in order (#207): pytest/unittest first, then
    # Maven surefire — whose failures previously fell through to the first-
    # informative-line heuristic and collapsed onto a generic Maven line,
    # identical across distinct failing-test sets.
    _SIG_PATTERNS: dict[str, list[re.Pattern[str]]] = {
        "tests": [
            # `FAIL: <name>` for any name, not only `test_*` (#2885): a
            # project that post-processes surefire output into
            # `FAIL: <class>.<method> <<< FAILURE!` lines was missed by the
            # `test_` anchor, and the signature fell to a passing per-class
            # `[INFO] Tests run: … Failures: 0` line instead. The negative
            # lookahead excludes `FAIL: Tests run: …` — a run-level summary,
            # not a test name (FEAT-2026-0116/T01) — from ever satisfying
            # this pattern.
            re.compile(r"^FAIL: (?!Tests run:)(\S+)", re.MULTILINE),
            _SUREFIRE_FAILING_TEST_RE,
        ],
        "lint": [re.compile(r"\b([A-Z]\d{3,4})\b")],
        "security": [re.compile(r"Issue: \[(B\d+)")],
        "coverage": [re.compile(r"^([^\s]+\.py)\s+\d+\s+\d+", re.MULTILINE)],
        # bats TAP (#2557). Every hyphenated gate classifies as `other`, and
        # six of this repo's are bats suites; without a pattern they fall to
        # the line heuristic below and key off the command echo, which is the
        # same string for every failure of a given gate.
        "other": [re.compile(r"^not ok \d+ (.+)$", re.MULTILINE)],
    }
    for pattern in _SIG_PATTERNS.get(failure_class, []):
        sm = pattern.search(after_text)
        if sm:
            sig = sm.group(1)
            return failure_class, sig if sig else "unknown"
    load_failure = _first_load_failure(after_lines, stdout)
    if load_failure:
        return failure_class, _truncate_signature(load_failure)
    candidates: list[str] = []
    for line in after_lines:
        stripped = line.strip()
        # Skip non-informative lines (bare fences, whitespace, pure ANSI):
        # keying the signature off one would collapse distinct failures (#167).
        if _is_noninformative_signature(stripped):
            continue
        # The command echo the emitter writes as the first line inside the
        # fence is non-informative for the same reason (#2557): it is byte-
        # identical across every failure of a given gate, so keying off it
        # collapses distinct faults onto one signature and can false-fire
        # spinning_signature_repeat. Unreachable before the marker fix,
        # because these gates never matched the marker at all.
        if stripped.startswith("$ "):
            continue
        # A logger's INFO/DEBUG line is the same in every run (#3222): under
        # any SLF4J/Logback or Maven default the first line after the marker
        # is `[main] INFO …` or `[INFO] …`, so keying off it collapsed
        # distinct failures onto one signature and asked the operator to
        # "reproduce" a log line at re-arm.
        if _LOG_NOISE_RE.match(stripped):
            continue
        candidates.append(stripped)
    # Prefer the first line that names a failure over the first line that
    # merely is not noise: the error usually comes after the chatter.
    for stripped in candidates:
        if _FAILURE_KEYWORD_RE.search(stripped):
            return failure_class, _truncate_signature(stripped)
    if candidates:
        return failure_class, _truncate_signature(candidates[0])
    return failure_class, NO_SIGNATURE


def _first_load_failure(report_lines: "list[str]", stdout: str) -> "str | None":
    """The first load or compile failure (`_LOAD_FAILURE_RE`) in the full
    log a gate report names, else in the report's own lines, or None (#3866).

    The full log comes first: the report keeps only the output's tail, and
    the load failure is usually ahead of it, followed by the teardown
    fallout the tail does keep.
    """
    sources: list[list[str]] = []
    log_match = _FULL_OUTPUT_PATH_RE.search(stdout)
    if log_match:
        try:
            sources.append(Path(log_match.group(1)).read_text(
                encoding="utf-8", errors="replace").splitlines())
        except OSError:
            pass
    sources.append(report_lines)
    for lines in sources:
        for line in lines:
            stripped = line.strip()
            if stripped.startswith("$ "):
                continue
            if _LOAD_FAILURE_RE.search(stripped):
                return stripped
    return None


def _truncate_signature(line: str, limit: int = 100) -> str:
    """Bound a signature line without erasing what distinguishes it (#3222).

    A plain head cut kept only the constant prefix of a long line — every
    Maven `[ERROR] Failed to execute goal <plugin> on project <name>: …`
    truncated to the same 100 characters — so distinct failures collapsed
    into one signature. Keep the head and the tail; the tail is where the
    message is.
    """
    if len(line) <= limit:
        return line
    head = limit - 40
    return line[:head] + "…" + line[-(limit - head - 1):]


def detect_spinning_signature_repeat(
    current: tuple[str | None, str | None],
    prior: tuple[str | None, str | None] | None,
    current_failing_tests: "list[str] | None" = None,
    prior_failing_tests: "list[str] | None" = None,
    current_excerpt: "str | None" = None,
    prior_excerpt: "str | None" = None,
) -> bool:
    """Return True iff a repeat is the SAME failing set, not just a signature.

    Returns False when prior is None (first failure — nothing to compare).
    Returns False when either element of current is None.
    Returns False when current or prior is the no_gate_marker sentinel to
    avoid false-positive halts on parser-opaque failures (AC4).
    Returns False when either signature is non-informative — a bare fence,
    whitespace, pure ANSI, or the NO_SIGNATURE sentinel — since such values
    collapse distinct failures and would false-fire the spin halt (#167).

    Past those guards: when both `*_failing_tests` sets are non-empty, a
    repeat is the sets being equal (as sets — order doesn't matter) — the
    authoritative signal, since two attempts that fail different tests are
    progress even when a truncated signature happens to collide (FEAT-2026-0116/
    T02). When either set is empty (no runner-recognised per-test id), fall
    back to today's (failure_class, failure_signature) equality AND an equal
    `failure_excerpt` — the cheaper alternative #3414 names — since signature
    equality alone can collapse two different failures onto one generic
    first line.
    """
    _SENTINEL = ("other", "no_gate_marker")
    if prior is None:
        return False
    if current[0] is None or current[1] is None:
        return False
    if current == _SENTINEL or prior == _SENTINEL:
        return False
    if (_is_noninformative_signature(current[1])
            or _is_noninformative_signature(prior[1])):
        return False
    if current_failing_tests and prior_failing_tests:
        return set(current_failing_tests) == set(prior_failing_tests)
    return current == prior and current_excerpt == prior_excerpt


def detect_deterministic_refusal_repeat(
    summary: "str | None",
    prior_summary: "str | None",
    files_touched: "list[str] | None",
    prior_files_touched: "list[str] | None" = None,
) -> bool:
    """Return True iff a guard refusal repeated on a provably untouched tree (#597).

    A guard refusal whose inputs are static frontmatter cannot be fixed by
    retrying — the agent cannot edit its own frontmatter — yet the driver
    retried to MAX_ATTEMPTS before escalating. A real feature paid $6.42 across
    three byte-identical `deliverable_missing` refusals; $3.96 of that bought
    nothing.

    Both conditions are required and the second is load-bearing:

    * the refusal summary repeats exactly (compared stripped: trailing
      whitespace is not a real difference and a retry cannot fix it either),
      and
    * ``files_touched`` is empty, which is what says the session changed
      nothing so the next run has no new input.

    Identical summary ALONE is deliberately not enough: a work unit can fail
    the same guard twice while making real progress toward passing it. An
    identical summary with an identical non-empty ``files_touched`` set is
    not progress either (#1415): the attempt reproduced the prior one, and
    when ``prior_files_touched`` is supplied that fires too.

    Returns False when there is no prior refusal to compare, and when either
    summary is blank — a non-informative summary collapses distinct refusals
    into one bucket and would false-fire the halt, the same defence
    `_is_noninformative_signature` gives the signature-repeat check.

    Distinct from `detect_spinning_signature_repeat`, which compares failure
    (class, signature) on the GATE-failure path. This is narrower and stricter,
    and fires earlier — before the next session is dispatched, not after.
    """
    if prior_summary is None or summary is None:
        return False
    current = summary.strip()
    prior = prior_summary.strip()
    if not current or not prior:
        return False
    if current != prior:
        return False
    if not files_touched:
        return True
    # #1415: the tree was touched, but identically to the prior attempt — the
    # same declared subset written, the same path missing. That is a
    # reproduction, not progress, and the next session would buy nothing.
    if prior_files_touched is not None and sorted(files_touched) == sorted(prior_files_touched):
        return True
    return False


def extract_failure_excerpt(stdout: str, max_chars: int = 500) -> str:
    """Return the last max_chars of failure-relevant lines from gate stdout.

    Relevant lines contain FAIL, Error, Exception, or Traceback.
    Falls back to the last max_chars of all stdout when no such lines exist.
    Trims to a UTF-8 safe boundary.
    """
    _KW = re.compile(r"FAIL|Error|Exception|Traceback", re.IGNORECASE)
    # The report echoes the gate's own command as `$ <command>`; a command
    # that mentions FAIL in its text (a surefire grep fallback, say) would
    # otherwise be the excerpt's head and eat half its budget (#3293).
    lines = stdout.splitlines()
    keep: set[int] = set()
    for i, ln in enumerate(lines):
        if _KW.search(ln) and not ln.lstrip().startswith("$ "):
            keep.add(i)
        # A gate that exited non-zero with no recognisable summary (#3603):
        # its own last lines, which `select_gate_report_lines` put just above
        # this note, are the failure reason even when no keyword matches them
        # (an oracle's `RED: ...` lines). Walk back to the command echo.
        if _NONZERO_EXIT_NOTE_RE.match(ln.strip()):
            j = i - 1
            while j >= 0:
                prev = lines[j].strip()
                if prev.startswith(("$ ", "### ")) or _FENCE_RE.match(prev):
                    break
                keep.add(j)
                j -= 1
    relevant = [lines[i] for i in sorted(keep)]
    # Hoist surefire failing-test lines to the front (#207): Maven emits
    # dozens of boilerplate [ERROR] wrapper lines that all pass the keyword
    # filter, so the head+tail budget reliably crowded out the actual
    # failing-test list — five consecutive FEAT-2026-0049/T06 retries carried
    # the identical information-free Maven tail while the failing tests sat
    # mid-output. The list is the one part a retry can act on; put it first.
    surefire = [ln for ln in relevant if _SUREFIRE_FAILING_TEST_RE.match(ln)]
    if surefire:
        rest = [ln for ln in relevant if not _SUREFIRE_FAILING_TEST_RE.match(ln)]
        relevant = surefire + rest
    text = "\n".join(relevant) if relevant else stdout
    encoded = text.encode("utf-8")
    if len(encoded) <= max_chars:
        return text
    # Head+tail, not tail-only (#175): build-tool output puts the actionable
    # part (the list of offending files) up top and boilerplate (help URLs,
    # stack-trace hints) at the bottom. A tail-only slice reliably keeps the
    # noise; splitting the budget preserves both ends.
    marker = "\n...\n"
    budget = max_chars - len(marker.encode("utf-8"))
    if budget <= 0:
        return encoded[-max_chars:].decode("utf-8", errors="ignore")
    head_bytes = budget // 2
    tail_bytes = budget - head_bytes
    head = encoded[:head_bytes].decode("utf-8", errors="ignore")
    tail = encoded[-tail_bytes:].decode("utf-8", errors="ignore")
    return head + marker + tail


# Forward-looking retry directives keyed by failure_class (#175 fix 1). The
# gate output replayed into a retry describes files the per-attempt reset
# already discarded, and reads as stale advice about a prior attempt. These
# reframe it as a standing requirement for the fresh attempt and name the
# mechanical remedy per class — no per-tool knowledge.
_RETRY_CLASS_HINT: dict[str, str] = {
    "lint": "This was a lint/format gate — its fix is mechanical: run the "
            "formatter / linter's fix command over your changes and re-run the "
            "gate before declaring done, rather than only rewriting the code.",
    "tests": "Run the failing tests and make them pass before declaring done.",
    "coverage": "Add tests covering the new or changed code to clear the "
                "coverage gate before declaring done.",
    "security": "Resolve the flagged security findings (or add a narrowly "
                "scoped, justified suppression) before declaring done.",
    "guard_refusal": "The guard's fix is mechanical: touch (create or modify) "
                      "at least one declared deliverable file before "
                      "declaring done.",
    "files_changed_mismatch": "Declare only files you actually changed under "
                               "`files_changed` — omit any path you did not "
                               "edit — before declaring done.",
    "produces_not_in_diff": "Make the declared `produces:` change this "
                            "attempt, or justify it as already satisfied "
                            "under `produces_unchanged:` in the RESULT block, "
                            "before declaring done.",
}

# Both `produces:` repair escape hatches, shaped exactly as result-contract.md
# and `produces_amendments` parse them, with the attempt's own first unmatched
# path substituted in (#1415 fix). The `_RETRY_CLASS_HINT["produces_not_in_diff"]`
# hint above names the two keys but shows no shape — nine repair attempts
# across six units never used `produces_unchanged:`, so the note now shows the
# fence, not just the field name.
PRODUCES_REPAIR_EXAMPLE = (
    "```result\n"
    "produces_unchanged:\n"
    "  - path: {path}\n"
    "    justification: <the command you ran and its output showing the "
    "deliverable already holds>\n"
    "produces_amended:\n"
    "  - path: {path}\n"
    "    reason: <why this WU no longer needs this produces: path>\n"
    "```"
)

# The three bookkeeping-guard failure_class values (FEAT-2026-0103): a
# retained tree under one of these was kept because verify() already passed
# on it, not because a convergence unit is mid-iteration — the retained=True
# lead below must say so, distinctly from the convergent-unit lead.
_GUARD_FAILURE_CLASSES = frozenset(
    {"guard_refusal", "files_changed_mismatch", "produces_not_in_diff"})


def synthesize_retry_directive(failure_class: "str | None", *,
                               retained: bool = False,
                               verification_ran: bool = True) -> str:
    """Return a forward-looking retry instruction for *failure_class* (#175).

    Prepended to the failure note fed into the next attempt. The note itself
    is raw gate output about files the reset discarded; without this lead a
    fresh session reads it as stale advice and reproduces the same omission
    (e.g. never running the formatter), failing identically until attempts
    exhaust. The lead reframes the output as a standing requirement and the
    per-class hint names the remedy generically.
    """
    if retained:
        if failure_class in _GUARD_FAILURE_CLASSES and not verification_ran:
            # Refused before verification (FEAT-LOOP-2026-0251): the retained
            # edits were never checked, and the missing deliverable is the
            # unit's real work, not a mechanical fix-up.
            lead = ("A deliverable guard refused this attempt before the "
                    "verification gates ran. The previous attempt's edits "
                    "are STILL PRESENT in the working tree but have NOT been "
                    "verified. Keep what is correct, then do the missing "
                    "deliverable work named above and re-emit the RESULT "
                    "block in full. ")
        elif failure_class in _GUARD_FAILURE_CLASSES:
            # A bookkeeping guard refused the pass (FEAT-2026-0103), not a
            # convergent unit mid-iteration: the tree is retained because
            # verify() already PASSED on it, and the one thing to avoid is
            # re-authoring work that is already correct.
            lead = ("A bookkeeping guard refused this attempt's pass. The "
                    "previous attempt's edits are STILL PRESENT in the "
                    "working tree, and verification already PASSED on them "
                    "— re-authoring them is the one thing not to do. Apply "
                    "only the mechanical fix below, then re-emit the RESULT "
                    "block in full. ")
        else:
            # A convergent unit (#2650) keeps its tree between attempts, so
            # the standing "was DISCARDED" lead is false — and acting on it
            # means re-authoring from scratch, the exact opposite of
            # iterating.
            lead = ("Your previous attempt's work is STILL PRESENT in the "
                    "working tree — it was not discarded. The gate output "
                    "below describes that tree as it now stands. Continue "
                    "from it: fix what the output reports rather than "
                    "starting over. ")
    else:
        lead = ("The previous attempt's work was DISCARDED before this retry, "
                "so the gate output below refers to files that no longer "
                "exist. Do not read it as stale advice about a past attempt — "
                "treat it as a standing requirement for THIS fresh attempt. ")
    hint = _RETRY_CLASS_HINT.get(
        failure_class or "",
        "Satisfy every declared gate before declaring done.")
    if not verification_ran and not retained:
        lead = "The attempt was refused early: verification did not run. " + lead
    return lead + hint


def compose_guard_repair_note(
    failure_class: "str | None", complaint: str,
    retained_diff: "str | None", retained: bool,
    verification_ran: bool = True,
) -> str:
    """Build the retry note for a bookkeeping-guard refusal (FEAT-2026-0103).

    Order matters: the guard's own *complaint* leads (it is the one thing
    that names what actually failed), then `synthesize_retry_directive`'s
    lead+hint carries the retained/discarded framing and the mechanical
    remedy, then the retained diff last — it is evidence for the fix above,
    not the instruction itself.
    """
    note = complaint + "\n\n" + synthesize_retry_directive(
        failure_class, retained=retained, verification_ran=verification_ran)
    if retained and retained_diff:
        note += (
            "\n\nRetained diff (your tree is still here):\n\n"
            "```diff\n" + retained_diff + "\n```\n"
        )
    return note


def emit_attempt_outcome(
    wu: WorkUnit,
    attempt: int,
    outcome: str,
    usage: dict,
    *,
    failure_class: str | None = None,
    failure_signature: str | None = None,
    failure_excerpt: str | None = None,
    files_touched: list[str] | None = None,
    agent_status: str | None = None,
    agent_blocked_reason: str | None = None,
    failing_tests: list[str] | None = None,
    extras: dict | None = None,
) -> dict:
    """Build a standardized attempt_outcome event dict (v1 payload shape).

    # T01's own events lack standardized payload; bootstrap gap

    Caller appends the returned dict to wu_events; flush_events runs at
    the existing flush point.  This helper does NOT call flush_events
    itself — preserves the 'one flush per outcome-cycle' invariant.

    extras: optional additional fields merged into the payload last.
    Used to preserve outcome-specific fields (e.g. assertion, summary)
    that are not part of the standard schema.
    """
    payload: dict = {
        "attempt": attempt,
        "outcome": outcome,
        "duration_seconds": usage.get("duration_seconds", 0.0),
        "agent_seconds": usage.get("agent_seconds", 0.0),
        "verify_seconds": usage.get("verify_seconds", 0.0),
        "cost_usd": usage.get("cost_usd", 0.0),
        "input_tokens": usage.get("input_tokens", 0),
        "output_tokens": usage.get("output_tokens", 0),
        "cache_read_input_tokens": usage.get("cache_read_input_tokens", 0),
        "cache_creation_input_tokens": usage.get("cache_creation_input_tokens", 0),
        "model": wu.model,
        "effort": wu.effort,
        "failure_class": failure_class,
        "failure_signature": failure_signature,
        "failure_excerpt": failure_excerpt,
        "files_touched": files_touched if files_touched is not None else [],
        "agent_status": agent_status,
        "agent_blocked_reason": agent_blocked_reason,
        "re_arm_count": getattr(wu, "re_arm_count", 0),
        "failing_tests": failing_tests if failing_tests is not None else [],
    }
    # FEAT-LOOP-2026-0259 (#3817): the calls a session profile denied ride
    # in the attempt's usage; carry them into the event when present, and add
    # no key for a run without a profile.
    denials = usage.get("permission_denials")
    if denials:
        payload["permission_denials"] = list(denials)
    # FEAT-LOOP-2026-0271: a session whose usage was not read in full says so.
    # Both keys are absent otherwise, as `permission_denials` is.
    if usage.get("usage_partial"):
        payload["usage_partial"] = True
        payload["usage_partial_reason"] = usage.get("usage_partial_reason")
    if extras:
        payload.update(extras)
    return build_event("attempt_outcome", wu.wu_id, payload)


# --------------------------------------------------------------------------- #
# Git                                                                          #
# --------------------------------------------------------------------------- #


def git(*args: str) -> str:
    return subprocess.run(["git", *args], capture_output=True, text=True,
                          check=True).stdout.strip()


def git_diff_names(head_before: str, head_after: str, *,
                   worktree: bool = False,
                   exclude: "tuple[Path | str, ...]" = ()) -> list[str]:
    """Return file paths changed between two refs via git diff --name-only.

    When head_after is 'HEAD', also appends untracked files from
    git ls-files --others --exclude-standard (per [driver/files_changed-guard]
    LEARNINGS). Returns an empty list on any git error.

    Drops `PROGRESS_FILENAME` regardless of basename depth: driver-managed
    bookkeeping (FEAT-2026-0106/T01), like `events.jsonl`'s existing
    invisibility to this signal (never written to disk until an attempt's
    outcome is already known, so it never appears here either). Without this,
    a guard-refusal attempt's own progress note — written on the `passed`
    path even when a LATER guard rejects the pass and `retain_on_guard_refusal`
    keeps the tree — resurfaces as a new untracked file on the NEXT attempt's
    measurement, breaking `detect_deterministic_refusal_repeat`'s "provably
    untouched tree" signal (#597) for every retried guard refusal.

    *worktree* (only with ``head_after == "HEAD"``) also counts uncommitted
    edits to tracked files, which the two-ref diff cannot see: an attempt's
    work is not committed until the squash, so without it an attempt that only
    edited tracked files reads as an untouched tree (FEAT-LOOP-2026-0251).
    *exclude* drops driver-written paths, such as the unit file whose
    `attempts:` the driver bumps before dispatch.
    """
    try:
        diff_args = ([head_before] if worktree and head_after == "HEAD"
                     else [head_before, head_after])
        names = subprocess.run(
            ["git", "diff", "--name-only", *diff_args],
            capture_output=True, text=True, check=True,
        ).stdout.strip().splitlines()
        if head_after == "HEAD":
            untracked = subprocess.run(
                ["git", "ls-files", "--others", "--exclude-standard"],
                capture_output=True, text=True, check=True,
            ).stdout.strip().splitlines()
            names = names + [f for f in untracked if f]
        skip = {Path(os.path.relpath(p)).as_posix() if Path(p).is_absolute()
                else Path(p).as_posix() for p in exclude}
        return [f for f in names
                if f and not is_driver_note(f) and f not in skip]
    except subprocess.CalledProcessError:
        return []


def require_git_ready() -> None:
    """Driver squashes per WU on top of HEAD, so the repo needs an initial commit."""
    in_repo = subprocess.run(["git", "rev-parse", "--is-inside-work-tree"],
                             capture_output=True, text=True, check=False)
    if in_repo.returncode != 0:
        sys.exit("Not a git repository. Run `git init` from the repo root first.")
    has_head = subprocess.run(["git", "rev-parse", "HEAD"],
                              capture_output=True, text=True, check=False)
    if has_head.returncode != 0:
        sys.exit("Git repository has no commits yet. The driver squashes per work "
                 "unit on top of HEAD; create an initial commit first "
                 "(e.g., `git commit --allow-empty -m 'init'`).")


class FeatureBranchError(RuntimeError):
    """Raised when the feature branch cannot be entered safely.

    Carries an actionable, human-readable message — including git's own
    captured stderr when a checkout fails — instead of letting a bare
    subprocess.CalledProcessError (which swallows stderr) escape main().
    """


def untracked_paths() -> set[str]:
    """Repo-relative paths git reports as untracked, honoring .gitignore.

    Snapshotted per-WU immediately before dispatch so `squash_commit` can tell
    "the operator already had this file" from "this run created it" — only the
    latter belongs in the WU's commit. See issue #150 and `squash_commit`.

    Read NUL-separated (`-z`): line output C-quotes a non-ASCII name under
    git's default `core.quotePath`, and a quoted name passed back to git as a
    pathspec matches nothing (#3616).
    """
    out = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        capture_output=True, text=True, check=True,
    ).stdout
    return {p for p in out.split("\0") if p}


def _path_state(path: str) -> "tuple[int, str] | None":
    """What a file is on disk, for telling whether an attempt changed it:
    its type and executable bits (what git records of the mode) and a digest
    of its bytes, or of its target for a symlink. None when it is absent or
    unreadable."""
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            data = os.readlink(path).encode()
        else:
            data = Path(path).read_bytes()
    except OSError:
        return None
    return (stat.S_IFMT(st.st_mode) | (st.st_mode & 0o111),
            hashlib.sha256(data).hexdigest())


def _paths_differing_from(head: str, *,
                          env: "dict | None" = None) -> "set[str] | None":
    """Every path whose working-tree state differs from *head*: tracked
    changes, staged or not, by both their old and new names (no rename
    pairing), plus untracked files. Names are read NUL-separated, so git
    does not quote non-ASCII ones. None on any git error. *env* replaces
    git's environment."""
    try:
        tracked = subprocess.run(
            ["git", "diff", "--no-renames", "--name-only", "-z", head],
            capture_output=True, text=True, check=True, env=env).stdout
        untracked = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard", "-z"],
            capture_output=True, text=True, check=True, env=env).stdout
    except (OSError, subprocess.CalledProcessError):
        return None
    return {p for p in (tracked + untracked).split("\0") if p}


@contextlib.contextmanager
def set_run_activity(activity: str):
    """Report *activity* in the status file for the block, then restore the
    previous one. Reports only; never changes control flow."""
    previous = _progress.set_activity(activity)
    try:
        yield
    finally:
        if previous is not None:
            _progress.set_activity(previous)


def heartbeat_files_touched(head: str,
                            bookkeeping: "tuple[Path, ...]") -> "list | None":
    """`_paths_differing_from(head)` less the driver's *bookkeeping* files,
    matched by full path. None when git cannot list the tree.

    It runs beside the session and the driver, and `git diff` rewrites a stale
    index under `index.lock`. So git reads a scratch copy of the index, and
    their own git calls never find the lock taken by this one.
    """
    try:
        index = Path(git("rev-parse", "--git-path", "index")).resolve()
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp) / "index"
            if index.exists():
                # copy2 keeps the mtime git's racy-index check relies on.
                shutil.copy2(index, scratch)
            paths = _paths_differing_from(
                head, env={**os.environ, "GIT_INDEX_FILE": str(scratch)})
    except (OSError, subprocess.CalledProcessError):
        return None
    if paths is None:
        return None
    skip = {Path(p).resolve() for p in bookkeeping}
    return sorted(p for p in paths if Path(p).resolve() not in skip)


@dataclass(frozen=True)
class AttemptStart:
    """The working tree as an attempt found it (#3612, #3614): the commit it
    started from and the state of every path that already differed from it."""
    head: str
    states: dict


def snapshot_dirty_tree(head_before: str) -> "AttemptStart | None":
    """Record the tree before an attempt is dispatched.

    A refused attempt can keep its tree (`retain_on_guard_refusal`), so the
    next attempt starts with the earlier attempt's edits on disk and the diff
    its guards judge still names them. `attempt_own_paths` compares this
    record with the tree at the refusal to name what the attempt itself
    changed. None when git cannot list the tree.
    """
    paths = _paths_differing_from(head_before)
    if paths is None:
        return None
    return AttemptStart(head_before, {p: _path_state(p) for p in paths})


def attempt_own_paths(changed: list,
                      tree_before: "AttemptStart | None") -> list:
    """The paths this attempt changed.

    Every path that differs from the attempt's starting commit now, or did
    when the attempt started, is compared by state (`_path_state`) across the
    attempt; a path clean at the start and dirty now changed in it. That
    covers a kept earlier edit left alone (not listed, #3612), a kept file
    deleted or reverted (listed, #3613), both names of a rename, a mode-only
    change and non-ASCII names (#3614). *changed*, the diff the guard
    judged, is used as is only when there is no snapshot or git cannot list
    the tree now.
    """
    if tree_before is None:
        return list(changed)
    now = _paths_differing_from(tree_before.head)
    if now is None:
        return list(changed)
    before = tree_before.states
    return [p for p in sorted(now | set(before))
            if p not in before or _path_state(p) != before[p]]


def ignored_paths() -> set[str]:
    """Repo-relative paths git reports as IGNORED, file by file.

    Twin of :func:`untracked_paths`, snapshotted per-WU at dispatch so the
    attempt-failure path can tell "this ignored file was already here" from
    "this attempt produced it" (#3330). A `git reset --hard` restores tracked
    content and leaves ignored files in place, so without this the baseline
    attribution probe measures the failed attempt's own build output and
    reports the failure as pre-existing.

    `--ignored` is deliberately paired with `ls-files` rather than read off
    `git status --porcelain --ignored`: status collapses a wholly-ignored
    directory to a single entry, so `!! out/` is byte-identical before and
    after an attempt adds files underneath it. That is precisely the reported
    case -- `out/` already existed and the attempt wrote 11 new files into it --
    and a snapshot diff over the status listing would have seen nothing.

    Can be large on a repository carrying vendored dependency trees, so it is
    called only on the failure path that actually probes, where it is cheap
    beside the full gate-set run it precedes.
    """
    out = subprocess.run(
        ["git", "ls-files", "--others", "--ignored", "--exclude-standard"],
        capture_output=True, text=True, check=True,
    ).stdout
    return {line.strip() for line in out.splitlines() if line.strip()}


def _tracked_dirty_paths() -> set[str]:
    """Paths with TRACKED, uncommitted changes (staged or unstaged), repo-relative.

    Untracked files (porcelain `??`) are excluded: they never block a create
    (`checkout -B`), so counting them would spuriously flag a leftover
    events.jsonl as an "unexpected" change. The dirty-tree failure in #48 is
    tracked local modifications ("your local changes would be overwritten by
    checkout"), which is exactly what this set captures.

    This exclusion means untracked files DO carry onto a freshly created feature
    branch. That is safe only because `squash_commit` refuses to stage untracked
    paths that pre-date the WU's dispatch (#150) — before that fix, its
    `git add -A` committed them, so this guard was strictly narrower than the
    commit that followed it.
    """
    out = subprocess.run(
        ["git", "status", "--porcelain"],
        capture_output=True, text=True, check=True,
    ).stdout
    paths: set[str] = set()
    for line in out.splitlines():
        if not line.strip():
            continue
        if line[:2] == "??":
            continue  # untracked — carries harmlessly, never blocks checkout
        path = line[3:]
        if " -> " in path:  # rename: "old -> new"
            path = path.split(" -> ", 1)[1]
        paths.add(path.strip().strip('"'))
    return paths


def untracked_feature_files(feature_dir: "Path") -> list[str]:
    """Untracked, non-ignored files under *feature_dir* (repo-relative paths).

    `git ls-files --others --exclude-standard` lists files git knows nothing
    about, honoring .gitignore — so the driver-managed gitignored paths
    (`work/`, etc.) are excluded while genuinely uncommitted feature content
    (a freshly drafted PLAN/GATE/WU set) is surfaced. Empty list = the folder
    is fully tracked/committed. See `require_feature_folder_committed`.
    """
    out = subprocess.run(
        ["git", "ls-files", "--others", "--exclude-standard", "--", str(feature_dir)],
        capture_output=True, text=True, check=True,
    ).stdout
    return [ln.strip() for ln in out.splitlines() if ln.strip()]


def _current_branch() -> str:
    """The checked-out branch name ('' when detached)."""
    return git("branch", "--show-current")


def run_identity() -> dict:
    """Branch and repo root for the status file's identity, read once as the
    run begins (FEAT-LOOP-2026-0262/T01). None for a value git cannot give."""
    try:
        branch = _current_branch() or None
    except Exception:  # noqa: BLE001 — reporting never fails a run
        branch = None
    try:
        root = git("rev-parse", "--show-toplevel") or None
    except Exception:  # noqa: BLE001
        root = None
    return {"branch": branch, "repo_root": root}


def _default_branch() -> "str | None":
    """The repo's default branch, or None if undeterminable.

    Prefers origin's HEAD symref (`origin/main` -> `main`); falls back to a
    local `main`/`master` when there is no remote. None when neither resolves —
    callers then treat the current branch as non-default (auto_sync commits its
    scaffold sync rather than leaving it dangling).
    """
    ref = subprocess.run(
        ["git", "symbolic-ref", "--short", "refs/remotes/origin/HEAD"],
        capture_output=True, text=True, check=False,
    )
    if ref.returncode == 0 and ref.stdout.strip():
        name = ref.stdout.strip()
        return name[len("origin/"):] if name.startswith("origin/") else name
    for cand in ("main", "master"):
        if subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", cand],
            capture_output=True, text=True, check=False,
        ).returncode == 0:
            return cand
    return None


def resolve_base(feat_fm: dict) -> "str | None":
    """The ref a feature's branch/PR should sit on top of.

    Frontmatter `base` wins when set and non-empty (after stripping
    whitespace). Absent, empty, or whitespace-only falls back to
    `_default_branch()`; if that too is undeterminable, falls back to the
    current branch. Callers (T02, T03) are responsible for wiring this in —
    this function only resolves the name, it does not touch git state.
    """
    base = feat_fm.get("base")
    if isinstance(base, str) and base.strip():
        return base.strip()
    default = _default_branch()
    if default:
        return default
    return _current_branch()


class BaseBranchError(RuntimeError):
    """Raised when a feature's declared `base` ref cannot be made available.

    Carries an actionable, human-readable message distinguishing a probable
    typo (remote confirms the ref does not exist) from an unreachable remote
    (network/auth failure — the ref's existence is simply unknown), so the two
    cases are never mistaken for each other.
    """


def ensure_base_ref(base: str) -> None:
    """Make sure git ref *base* is resolvable locally, fetching it if needed.

    No-ops (no network call) when `git rev-parse --verify base` already
    succeeds locally. Otherwise asks origin via `git ls-remote --exit-code`:
    if origin has it, fetches it and prints one line naming what and why; if
    origin explicitly does not have it, raises BaseBranchError naming likely
    local-branch candidates (probable typo); if ls-remote itself fails
    (offline/auth), raises a distinctly-worded BaseBranchError instead of
    conflating "does not exist" with "could not check".
    """
    local = subprocess.run(
        ["git", "rev-parse", "--verify", base],
        capture_output=True, text=True, check=False,
    )
    if local.returncode == 0:
        return
    remote = subprocess.run(
        ["git", "ls-remote", "--exit-code", "origin", base],
        capture_output=True, text=True, check=False,
    )
    if remote.returncode == 0:
        subprocess.run(["git", "fetch", "origin", base], capture_output=True, text=True, check=True)
        print(f"ensure_base_ref: fetched '{base}' from origin (declared feature base, not present locally).")
        return
    if remote.returncode == 2:
        # ls-remote's documented exit code for "ref not found on that remote".
        branches = subprocess.run(
            ["git", "branch", "--list", "--format=%(refname:short)"],
            capture_output=True, text=True, check=False,
        ).stdout.splitlines()
        candidates = [b.strip() for b in branches if b.strip()]
        listed = ", ".join(sorted(candidates)) if candidates else "(no local branches)"
        raise BaseBranchError(
            f"base '{base}' does not exist locally or on origin — probable typo. "
            f"Local branches: {listed}"
        )
    stderr = remote.stderr.strip() or remote.stdout.strip() or "(no git output)"
    raise BaseBranchError(
        f"base '{base}' could not be verified against origin — remote unreachable "
        f"(offline or auth failure), not confirmed missing: {stderr}"
    )


def freshen_base(base: str) -> str:
    """The ref to cut or sync a feature branch from: *base*, or origin's newer copy (#3686).

    `ensure_base_ref` returns as soon as *base* resolves locally, and a local
    default branch that lags origin is the normal state when it is checked out
    in another worktree or simply not pulled. A branch cut from it runs, and is
    reviewed, on a stale base, and the staleness check that compares against
    the same local ref cannot see it.

    When *base* is a local branch and origin has one of the same name, fetch it
    and compare:

    * the same commit: *base*;
    * local is behind origin: `origin/<base>`, said in one line;
    * local holds commits origin lacks: *base*, with a WARNING, since those
      commits may be what the feature needs;
    * the fetch fails (offline, auth): *base*, with a WARNING naming git's
      error -- a stale base is worse than a fresh one but not worth a halt.

    Anything else (no origin, a tag, a SHA, a local-only branch) is returned
    unchanged without a network call.
    """
    def _ok(*args: str) -> bool:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=False,
        ).returncode == 0

    if not (_ok("show-ref", "--verify", "--quiet", f"refs/heads/{base}")
            and _ok("remote", "get-url", "origin")):
        return base
    try:
        fetched = subprocess.run(
            ["git", "fetch", "--quiet", "origin", base],
            capture_output=True, text=True, check=False, timeout=120,
            env={**os.environ, "GIT_TERMINAL_PROMPT": "0"},
        )
        err = (fetched.stderr.strip() or fetched.stdout.strip()
               or f"exit {fetched.returncode}")
        failed = fetched.returncode != 0
    except subprocess.TimeoutExpired:
        failed, err = True, "timed out after 120s"
    if failed:
        if "couldn't find remote ref" in err:
            return base  # origin has no such branch: nothing fresher to use
        print(f"WARNING: could not fetch '{base}' from origin ({err}); using the "
              f"local '{base}', which may be behind origin.")
        return base
    remote = f"origin/{base}"
    if not _ok("rev-parse", "--verify", "--quiet", f"refs/remotes/{remote}"):
        return base
    if git("rev-parse", base) == git("rev-parse", remote):
        return base
    if _ok("merge-base", "--is-ancestor", base, remote):
        print(f"Local '{base}' is behind '{remote}'; using '{remote}' as the base.")
        return remote
    print(f"WARNING: local '{base}' has commits that '{remote}' does not; using "
          f"the local '{base}' as the base. Push or drop them if that is wrong.")
    return base


# Paths the scaffold overlay owns — auto_sync writes these on upgrade. They are
# the driver's, not the user's edits: they may carry onto a feature branch and
# are folded into the --prepare scaffold commit. Mirrors scaffold.py's versioned
# overlay set (templates/, rules/, docs/, schemas/) plus the meta files.
_SCAFFOLD_MANAGED_PREFIXES: tuple[str, ...] = (
    ".specfuse/templates/", ".specfuse/rules/",
    ".specfuse/docs/", ".specfuse/schemas/",
)
_SCAFFOLD_MANAGED_EXACT: frozenset[str] = frozenset({
    ".specfuse/VERSION", ".specfuse/.scaffold-manifest",
    ".specfuse/verification.yml.example",
})


def _is_scaffold_managed(path: str) -> bool:
    return (path in _SCAFFOLD_MANAGED_EXACT
            or any(path.startswith(p) for p in _SCAFFOLD_MANAGED_PREFIXES))


def _scaffold_managed_dirty() -> set[str]:
    """Tracked-dirty paths the scaffold overlay owns (subset of the dirty set)."""
    return {p for p in _tracked_dirty_paths() if _is_scaffold_managed(p)}


def _target_is_cwd_repo(target: Path) -> bool:
    """True when *target* is inside the same git repo the process is cwd'd into.

    `_scaffold_managed_dirty()` and `commit_bookkeeping` both operate on the
    CURRENT WORKING DIRECTORY — neither takes a target. `auto_sync`, by
    contrast, operates on whatever `repo` it was handed. When those agree
    (the driver's real shape) nothing is wrong. When they diverge, the
    persistence step commits a repository nobody pointed it at (#290).

    That is not hypothetical: `tests/test_autosync.py` passes a temp dir as the
    target without chdir'ing into it, and produced three real commits in this
    repo's history — each sweeping a deliberate release-time edit to
    `.specfuse/VERSION` into a `chore(loop): sync scaffold to 0.2.0` commit
    (0.2.0 being the value those tests patch `scaffold_version` to return).

    Compared by git toplevel rather than path equality so a subdirectory of the
    cwd repo still counts as the same repository.
    """
    def _toplevel(cwd: Path | None) -> str | None:
        try:
            return subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                capture_output=True, text=True, check=True,
                cwd=str(cwd) if cwd else None,
            ).stdout.strip()
        except (subprocess.CalledProcessError, OSError):
            return None

    here = _toplevel(None)
    there = _toplevel(target if target.is_dir() else None)
    return here is not None and here == there


# Subject of the commit `_persist_scaffold_sync` writes. `gate_changed_paths`
# reads it back: paths only such commits changed are the driver's, not a unit's
# (#3769).
SCAFFOLD_SYNC_SUBJECT_PREFIX = "chore(loop): sync scaffold to "


def _persist_scaffold_sync(installed: str, target: Path | None = None) -> None:
    """After auto_sync overlays a newer scaffold, keep the tree clean for the
    rest of the run. On a non-default branch, commit the scaffold-managed
    changes (`chore(loop): sync scaffold to X.Y.Z`). On the DEFAULT branch, leave
    them and print guidance — committing scaffold churn onto the default branch
    is undesirable; --prepare (or the next ensure_feature_branch) carries them
    onto the feature branch and folds them into its scaffold commit instead.

    Refuses entirely when *target* is not the cwd repository (#290): the commit
    would land somewhere nobody asked for. Leaving the overlay uncommitted is
    always recoverable; committing into the wrong repository is not.
    """
    if target is not None and not _target_is_cwd_repo(target):
        print(
            f"auto_sync: scaffold upgraded to {installed} in {target}, but that "
            f"is not the current working directory's repository — leaving the "
            f"overlay uncommitted rather than committing into the wrong repo.",
            file=sys.stderr,
        )
        return
    dirty = _scaffold_managed_dirty()
    if not dirty:
        return
    branch = _current_branch()
    on_default = (not branch) or branch == _default_branch()
    if on_default:
        print(
            f"auto_sync: scaffold upgraded to {installed}; leaving "
            f"{len(dirty)} scaffold file(s) uncommitted on default branch "
            f"'{branch or '(detached)'}'. --prepare will carry them onto the "
            f"feature branch, or commit them yourself.",
            file=sys.stderr,
        )
        return
    commit_bookkeeping(sorted(dirty), f"{SCAFFOLD_SYNC_SUBJECT_PREFIX}{installed}")
    print(
        f"auto_sync: scaffold upgraded to {installed}; committed "
        f"{len(dirty)} scaffold file(s) on '{branch}'.",
        file=sys.stderr,
    )


def _branch_prep_hint(feature_dir: "Path", feat_fm: dict, feature_id: str) -> str:
    """Actionable next-step block for the two pre-flight guards.

    `draft-feature` writes the feature folder but neither creates the feature's
    branch nor commits — so the loop refuses to start. The fix is two steps when
    you're not yet on the feature's branch (create it, then commit), and the
    `--prepare` flag does both for you. Build a hint that names the real branch
    and only includes the checkout line when it's actually needed.
    """
    branch = feat_fm.get("branch") or f"feat/{feature_id}"
    on_branch = _current_branch() == branch
    lines = [
        "",
        "Easiest — let the loop create the branch and commit for you:",
        "    specfuse run --prepare        # …then run",
        "    specfuse run --prepare-only   # …then stop, so you can review first",
        "",
        "Or do it manually:",
    ]
    if not on_branch:
        lines.append(f"    git checkout -b {branch}")
    lines.append(f"    git add {feature_dir}")
    lines.append(f"    git commit -m 'chore: scaffold feature {feature_id}'")
    return "\n".join(lines)


def _session_env_root() -> "Path":
    """Where a dispatched `claude -p` session creates its own session directory.

    Isolated so the preflight can probe the real location rather than a guess,
    and so a test can point it somewhere harmless.
    """
    return Path(os.path.expanduser("~")) / ".claude" / "session-env"


def require_session_env_writable(root: "Path | None" = None) -> None:
    """Hard-stop if a dispatched session could not create its session dir (#1414).

    A `specfuse run` launched from a sandboxed shell whose deny-list covers
    `~/.claude/session-env` dispatches happily — the PARENT process has a working
    shell. Every `claude -p` session it spawns then fails on

        EPERM: operation not permitted, mkdir '.../session-env/<session-id>'

    and that session's Bash tool is dead for the entire attempt. Nothing in the
    driver's output suggests an environment problem, and the agent can still use
    Write, so `files_touched` comes back non-empty and the run reads as ordinary
    work-unit trouble. Observed cost before this guard: **$7.85 across two
    attempts**, the second of which correctly diagnosed the EPERM itself and
    reported `blocked` — a good outcome for $7.20 that a `mkdir` could have
    produced for free.

    The probe is a create-and-remove of a throwaway subdirectory. An absent root
    is created rather than refused: a first-ever run has no session-env
    directory, and refusing there would halt every clean machine.
    """
    root = root if root is not None else _session_env_root()
    probe = root / f".specfuse-preflight-probe-{os.getpid()}-{threading.get_ident()}"
    try:
        root.mkdir(parents=True, exist_ok=True)
        probe.mkdir(exist_ok=True)
    except OSError as exc:
        sys.exit(
            f"loop.py: cannot create a directory under '{root}' ({exc.strerror}). "
            f"Every dispatched `claude -p` session creates its session directory "
            f"there, so each one would start with a dead Bash tool and burn a full "
            f"attempt before failing — the parent shell working is not evidence "
            f"that the children will. This is usually a sandbox deny-list covering "
            f"the path: re-run outside the sandbox, or allow writes to '{root}'.\n"
        )
    finally:
        try:
            probe.rmdir()
        except OSError:
            pass


def require_feature_folder_committed(
    feature_dir: "Path", feat_fm: dict, feature_id: str,
) -> None:
    """Hard-stop if the dispatched feature folder has untracked files (#71).

    The per-attempt `git reset --hard head_before` rolls tracked files back to
    the pre-attempt base. A brand-new feature folder (all files untracked —
    `draft-feature` does not commit) passes the tracked-only dirty check, gets
    swept into the first WU's squash (becoming tracked), and is then DELETED by
    the next failed attempt's `reset --hard` (the folder is absent from
    head_before) — taking the WU markdown the driver is mid-read of with it, and
    crashing on the next frontmatter write. Refuse to start instead: a committed
    folder is part of head_before and survives every reset.
    """
    untracked = untracked_feature_files(feature_dir)
    if untracked:
        listed = "\n  ".join(sorted(untracked))
        sys.exit(
            f"loop.py: feature folder '{feature_dir}' has untracked files — "
            f"create the feature branch and commit them before running, or the "
            f"per-attempt `git reset --hard` will delete the folder mid-run (and "
            f"the driver will crash reading a WU file that no longer exists). "
            f"Untracked:\n  {listed}\n"
            + _branch_prep_hint(feature_dir, feat_fm, feature_id)
        )


def _expected_flip_paths(feature_dir: "Path | None") -> set[str]:
    """The paths /pick-feature legitimately leaves dirty before the loop runs:
    `.specfuse/roadmap.md` and the active feature's `PLAN.md`.
    """
    expected = {".specfuse/roadmap.md"}
    if feature_dir is not None:
        try:
            top = subprocess.run(
                ["git", "rev-parse", "--show-toplevel"],
                capture_output=True, text=True, check=True,
            ).stdout.strip()
            rel = (Path(feature_dir) / "PLAN.md").resolve().relative_to(
                Path(top).resolve()
            )
            expected.add(str(rel))
        except (subprocess.CalledProcessError, ValueError):
            pass  # can't resolve PLAN path — fall back to roadmap-only
    return expected


def feature_folder_tracked_modifications(feature_dir: "Path") -> list[str]:
    """Tracked, uncommitted modifications under *feature_dir* (repo-relative).

    Excludes untracked files (`??` — a separate concern) and the paths the
    driver itself manages or that /pick-feature legitimately leaves dirty:
    `PLAN.md` (pick-feature's status flip), `events.jsonl` (driver-managed,
    explicitly preserved across the per-attempt reset), and anything under a
    gitignored `work/` dir. What remains is human/skill edits to WU and GATE
    files — exactly arm-gate's status flips and acceptance-criteria revisions.
    """
    out = subprocess.run(
        ["git", "status", "--porcelain", "--", str(feature_dir)],
        capture_output=True, text=True, check=True,
    ).stdout
    mods: list[str] = []
    for line in out.splitlines():
        if not line.strip() or line[:2] == "??":
            continue  # untracked carries separately; not this guard's concern
        path = line[3:]
        if " -> " in path:  # rename: "old -> new"
            path = path.split(" -> ", 1)[1]
        path = path.strip().strip('"')
        name = Path(path).name
        if name in ("PLAN.md", "events.jsonl"):
            continue
        if "/work/" in f"/{path}":
            continue
        mods.append(path)
    return mods


def require_feature_folder_unmodified(
    feature_dir: "Path", feat_fm: dict, feature_id: str,
) -> None:
    """Hard-stop on uncommitted arm-gate / WU-revision edits before dispatch (#74).

    arm-gate (and any manual WU-body revision at a gate boundary) writes
    UNCOMMITTED working-tree changes: WU status flips (draft → pending), the
    completed gate's status flip (awaiting_review → passed), and edited
    acceptance criteria. If the operator then runs the loop and the first
    dispatched WU's attempt fails, the per-attempt `git reset --hard
    head_before` DISCARDS those edits — the gate silently reverts to drafts and
    any AC revision is lost. Refuse to start until they are committed (mirrors
    #71's pre-flight): a committed arm is part of head_before and survives every
    reset, making the human checkpoint durable.
    """
    mods = feature_folder_tracked_modifications(feature_dir)
    if mods:
        listed = "\n  ".join(sorted(mods))
        sys.exit(
            f"loop.py: feature folder '{feature_dir}' has uncommitted changes — "
            f"commit them before running the loop, or the per-attempt "
            f"`git reset --hard` will discard them (your armed WU statuses and "
            f"any acceptance-criteria revisions would silently revert). "
            f"Modified:\n  {listed}\n"
            + _branch_prep_hint(feature_dir, feat_fm, feature_id)
        )


def prepare_feature(feat_fm: dict, feature_dir: "Path", feature_id: str) -> None:
    """`--prepare`: put the feature folder on its declared branch and commit it.

    `draft-feature` leaves the folder uncommitted on whatever branch you were on
    (usually the default). This creates/checks out the feature's branch (from
    PLAN.md `branch:`, carrying the untracked folder along) and commits the
    folder, so the pre-flight guards pass and the run can start. Idempotent: a
    no-op commit when there is nothing to commit.
    """
    branch = feat_fm.get("branch")
    ensure_feature_branch(feat_fm, feature_dir)
    # Stage the feature folder AND the roadmap surfaces draft-feature wrote but
    # left uncommitted (#127). The roadmap row is part of the feature's initial
    # state; if it isn't folded into this scaffold commit, the first WU's
    # per-attempt `git reset --hard head_before` discards it and terminal close
    # fails with roadmap_row_not_done ~20 minutes later. ensure_feature_branch
    # has already vetted the dirty set down to the expected /pick-feature flips.
    repo_root = Path(git("rev-parse", "--show-toplevel"))
    add_paths = [str(feature_dir)]
    for rel in (".specfuse/roadmap.md", ".specfuse/roadmap-archive.md"):
        if (repo_root / rel).exists():
            add_paths.append(str(repo_root / rel))
    # Fold auto_sync's scaffold overlay into this commit too. On the default
    # branch auto_sync leaves those uncommitted (see _persist_scaffold_sync);
    # committing them here lands the upgrade on the feature branch, clean.
    for rel in sorted(_scaffold_managed_dirty()):
        add_paths.append(str(repo_root / rel))
    git("add", "--", *add_paths)
    staged = git("status", "--porcelain", "--", *add_paths)
    if staged:
        # --no-verify: driver-authored scaffold commit, same trust context as
        # the WU squash (issue #156) — gated by `--all` + CI, not the pre-commit.
        git("commit", "--no-verify", "-m", f"chore: scaffold feature {feature_id}")
        print(f"Prepared: committed feature folder on branch '{branch}'.")
    else:
        print(f"Prepare: feature folder already committed on branch '{branch}'.")


def _checked_checkout(checkout_args: list[str], action: str) -> str:
    """Run a `git checkout ...` guarded: on non-zero exit raise FeatureBranchError
    carrying git's stderr, instead of a bare CalledProcessError that hides it.
    """
    proc = subprocess.run(
        ["git", *checkout_args], capture_output=True, text=True, check=False,
    )
    if proc.returncode != 0:
        stderr = proc.stderr.strip() or proc.stdout.strip() or "(no git output)"
        raise FeatureBranchError(f"{action} failed: {stderr}")
    return proc.stdout.strip()


def _feature_plan_missing_on_base(feature_dir: "Path | None", base: str) -> "str | None":
    """Repo-relative PLAN.md path when it is committed at HEAD but absent from
    *base*, else None (#3601). None too when it cannot be resolved: this guard
    only ever adds a refusal, never a new way to fail."""
    if feature_dir is None:
        return None
    try:
        top = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            capture_output=True, text=True, check=True,
        ).stdout.strip()
        rel = (Path(feature_dir) / "PLAN.md").resolve().relative_to(
            Path(top).resolve()
        ).as_posix()
    except (subprocess.CalledProcessError, ValueError):
        return None

    def _present(rev: str) -> bool:
        return subprocess.run(
            ["git", "cat-file", "-e", f"{rev}:{rel}"],
            capture_output=True, check=False,
        ).returncode == 0

    if _present("HEAD") and not _present(base):
        return rel
    return None


def ensure_feature_branch(feat_fm: dict, feature_dir: "Path | None" = None) -> None:
    """Ensure HEAD is on the feature's declared branch, creating it if needed.

    The methodology assigns each feature its own branch (PLAN.md frontmatter's
    `branch` field). Without this, per-WU squash commits land on whatever
    branch the user happened to be on, violating per-feature isolation.

    Idempotent: no-op if already on the declared branch. If the branch
    doesn't exist locally, creates it from the current HEAD (`git checkout -B`),
    which carries the expected /pick-feature flips (roadmap.md + PLAN.md) onto
    the new branch.

    Robust to the two real-world states that used to crash with a bare
    CalledProcessError (#48):

    * **Dirty tree.** Tracked changes confined to the expected /pick-feature
      flips are carried onto a freshly created branch. Tracked changes to any
      OTHER path stop the driver with a message naming them (silently moving
      unrelated edits onto a feature branch is worse than failing loudly).
    * **Stale divergent branch.** A pre-existing branch that is not an ancestor
      of HEAD is surfaced rather than silently checked out; resolution policy
      (reuse / recreate / abort) is left to the human.

    Any checkout failure raises FeatureBranchError carrying git's stderr.
    """
    branch = feat_fm.get("branch")
    if not branch:
        return  # not declared — defensive (lint_plan normally requires it)
    current = subprocess.run(
        ["git", "branch", "--show-current"],
        capture_output=True, text=True, check=False,
    ).stdout.strip()
    if current == branch:
        return
    # A declared `base` (T01's resolve_base/ensure_base_ref) is the branch's
    # true starting point, not wherever HEAD happens to be standing. Resolving
    # and fetching it here — before any checkout — lets both branch creation
    # and the staleness check below anchor on the base instead of HEAD.
    # BaseBranchError is intentionally left to propagate uncaught: the base
    # cause must reach the operator, not be reshaped into a FeatureBranchError.
    base = resolve_base(feat_fm)
    if base:
        ensure_base_ref(base)
        base = freshen_base(base)
    else:
        base = current
    exists = subprocess.run(
        ["git", "rev-parse", "--verify", branch],
        capture_output=True, text=True, check=False,
    ).returncode == 0
    if exists:
        # Surface a branch built on a STALE base, without refusing healthy
        # in-progress work (#2186).
        #
        # This used to ask `merge-base --is-ancestor <branch> <base>`, which
        # exits 0 only when the base already CONTAINS the branch -- true only
        # once the feature is merged. Every feature branch carrying unmerged
        # work failed it by construction, so the driver refused to resume any
        # feature that had done anything.
        #
        # It was masked for a long time: `specfuse-agent` used to leave the
        # working tree ON the feature branch, so the next run hit the
        # `current == branch` early return above and never reached here.
        # Restoring the operator's branch at run end (#2055) removed that
        # accident and exposed the guard.
        #
        # Worse, the refusal told the operator to `git rebase <base>` -- which
        # cannot satisfy an is-ancestor test in that direction. Rebasing makes
        # the BRANCH contain the base; the test wanted the base to contain the
        # branch. A branch rebased exactly as instructed was refused again.
        #
        # The question the guard actually wants to ask is "is this branch
        # built on the current base?", which is what comparing its merge-base
        # against the base's tip answers. A rebased or freshly-created branch
        # passes; a branch forked from an older tip does not.
        # A feature branch falls behind its base every time anything else
        # merges. That is the normal life of a feature branch, not a fault --
        # and refusing it made the driver unable to advance ANY in-flight
        # feature after any merge, which for an unattended agent is a deadlock
        # generator rather than a safety property.
        #
        # This guard's stated purpose is that a pre-existing branch "is
        # surfaced rather than silently checked out" (#48). Surfaced, not
        # refused. The hazard is silently reusing a branch from a DIFFERENT
        # lineage; a branch the driver has been committing to, merely behind
        # its base, is not that.
        #
        # So: bring it up to date the way a human would, and refuse only when
        # that cannot be done automatically. `merge` rather than `rebase`
        # deliberately -- the branch may already be pushed, and rewriting its
        # history would force every consumer to recover from a force-push to
        # fix a condition that is not their fault.
        counts = subprocess.run(
            ["git", "rev-list", "--left-right", "--count", f"{base}...{branch}"],
            capture_output=True, text=True, check=False,
        )
        behind = 0
        if counts.returncode == 0:
            parts = counts.stdout.split()
            if len(parts) == 2:
                behind = int(parts[0])

        _checked_checkout(["checkout", branch], f"checkout of existing branch '{branch}'")

        if behind:
            merged = subprocess.run(
                ["git", "merge", "--no-edit", base],
                capture_output=True, text=True, check=False,
            )
            if merged.returncode != 0:
                # Warn and carry on, rather than halting (#2556).
                #
                # Halting here contradicted the reasoning recorded directly
                # above: falling behind is "the normal life of a feature
                # branch, not a fault", and refusing one is "a deadlock
                # generator rather than a safety property". That argument does
                # not stop applying because the catch-up happens to conflict.
                #
                # It is not a rare case either. Under a squash-merge policy a
                # squash commit is NOT an ancestor of the branch it came from,
                # so every feature branch falls behind on every merge, and the
                # replay conflicts on whatever files the two features share --
                # by construction, not by accident. `specfuse run` could not
                # start at all in such a repository, and no operator action
                # fixed it: the prescribed `git merge <base>` is the command
                # that just failed, so following the instruction reproduced the
                # refusal. That is the same self-defeating-remedy shape this
                # guard already shipped once with `git rebase <base>`.
                #
                # Bringing the branch up to date was a convenience the auto-sync
                # change (#2186) added; failing at a convenience must not be
                # fatal. The conflict is real and still has to be resolved, but
                # the moment to resolve it is at the pull request, where a human
                # is present -- not on a driver run that has work it could be
                # doing. The merge is aborted first, so the branch is left
                # exactly as it was and the tree stays clean for the next
                # squash commit.
                subprocess.run(
                    ["git", "merge", "--abort"],
                    capture_output=True, text=True, check=False,
                )
                print(
                    f"WARNING: '{branch}' is {behind} commit(s) behind '{base}' "
                    f"and could not be brought up to date automatically -- "
                    f"merging '{base}' into it conflicts. The merge was aborted "
                    f"and the branch left exactly as it was; work continues on "
                    f"it as-is. This is expected in a squash-merge repository, "
                    f"where the base is never an ancestor of the branch it came "
                    f"from. Resolve before the pull request:\n"
                    f"  git checkout {branch} && git merge {base}\n"
                    f"git's own report:\n{(merged.stdout + merged.stderr).strip()}"
                )
            else:
                print(
                    f"Brought '{branch}' up to date with '{base}' "
                    f"({behind} commit(s) behind)."
                )
        print(f"Switched to feature branch '{branch}' (was on '{current}').")
    else:
        # A feature folder committed on the current branch but absent from the
        # base would not exist on a branch cut from that base: the next read of
        # PLAN.md would crash with the operator already moved off their branch
        # (#3601). Refuse before switching. An untracked folder is unaffected
        # -- `checkout -B` carries it along, which is what --prepare relies on.
        plan_rel = _feature_plan_missing_on_base(feature_dir, base)
        if plan_rel:
            raise FeatureBranchError(
                f"feature branch '{branch}' does not exist, and its base "
                f"'{base}' does not contain '{plan_rel}': a branch cut from "
                f"'{base}' would not hold this feature. The feature is "
                f"committed on '{current}'. Either create the branch from here "
                f"(`git branch {branch}`) or merge the feature into '{base}' "
                f"first, then re-run. Nothing was switched; you are still on "
                f"'{current}'."
            )
        # Create-from-base carries the working tree onto the new branch. Only
        # the expected /pick-feature flips may ride along; anything else stops.
        dirty = _tracked_dirty_paths()
        # Scaffold-overlay files (auto_sync's own upgrade writes) ride along too:
        # they are driver-owned, and prepare_feature folds them into the scaffold
        # commit. Only genuinely-unrelated edits remain "unexpected" (#prepare).
        allowed = _expected_flip_paths(feature_dir) | _scaffold_managed_dirty()
        unexpected = dirty - allowed
        if unexpected:
            raise FeatureBranchError(
                "working tree has uncommitted changes to unexpected paths: "
                + ", ".join(sorted(unexpected))
                + f". Refusing to carry them onto new branch '{branch}'. "
                "Commit or stash them first, then re-run."
            )
        # --no-track: cut from `origin/<base>`, git would otherwise make the
        # base the branch's upstream, and a bare push would land on it.
        _checked_checkout(["checkout", "--no-track", "-B", branch, base],
                          f"create of branch '{branch}'")
        print(f"Created feature branch '{branch}' from '{base}'.")


def acquire_tree_lock(specfuse_dir: Path):
    """Open .specfuse/.loop.lock and acquire a non-blocking exclusive lock.

    Delegates to `_filelock`, which selects fcntl.flock (POSIX) or
    msvcrt.locking (Windows) by sys.platform. See `_filelock` for why the
    kernel-auto-release property this preserves rules out pidfiles.
    Raises BlockingIOError if another process already holds the lock.
    """
    return _filelock.acquire_tree_lock(specfuse_dir)


def write_cost_to_wu(backend, wu: WorkUnit, cum_usage: dict) -> None:
    """Write cumulative cost/token/duration fields to the WU's frontmatter at
    outcome time. duration_seconds is always written when present; cost/token
    fields are written only when a positive cost_usd or non-zero token counts
    were captured. cost_settled_through is always stamped."""
    if "duration_seconds" in cum_usage:
        backend.set_wu(wu, "duration_seconds",
                       round(cum_usage["duration_seconds"], 3))
    # Every attempt flushed before this instant is now in this unit's fields
    # (FEAT-LOOP-2026-0271 decision 1). `seed_recovered_usage` reads it back
    # so a restart counts only attempts newer than this. Stamped even when
    # there is no cost to write.
    backend.set_wu(wu, "cost_settled_through",
                   dt.datetime.now(dt.timezone.utc).isoformat())
    if cum_usage.get("cost_usd", 0) <= 0 and not cum_usage.get("input_tokens") \
            and not cum_usage.get("output_tokens"):
        return
    backend.set_wu(wu, "cost_usd", round(cum_usage["cost_usd"], 6))
    backend.set_wu(wu, "input_tokens", cum_usage["input_tokens"])
    backend.set_wu(wu, "output_tokens", cum_usage["output_tokens"])


def seed_recovered_usage(wu: WorkUnit, events_path: Path) -> tuple[dict, list[dict]]:
    """Seed a dispatch's usage with what the unit's current cycle already spent.

    Returns `(usage, recovered)`. `usage` is a `cum_usage`-shaped dict: the
    unit's committed per-cycle fields (`cost_usd`, tokens, `duration_seconds`)
    plus its unsettled `attempt_outcome` events, those a dead driver process
    flushed. `recovered` lists only the latter, each as `{timestamp, attempt,
    outcome, cost_usd}`. Writes nothing, so every restart before the unit
    settles re-derives the same result (FEAT-LOOP-2026-0271 decision 1).

    The committed fields count only when `cost_settled_through` exists. The
    marker says what they cover; without it (a unit last settled by an older
    driver) the events alone are read, so nothing is counted twice.
    """
    usage = {"cost_usd": 0.0, "input_tokens": 0, "output_tokens": 0,
             "duration_seconds": 0.0}
    fm, _ = read_frontmatter(wu.file)
    marker = fm.get("cost_settled_through") or None

    def _num(source: dict, key: str) -> float:
        val = source.get(key)
        if isinstance(val, bool) or not isinstance(val, (int, float)):
            return 0.0
        return float(val)

    def _add(source: dict) -> None:
        usage["cost_usd"] += _num(source, "cost_usd")
        usage["input_tokens"] += int(_num(source, "input_tokens"))
        usage["output_tokens"] += int(_num(source, "output_tokens"))
        usage["duration_seconds"] = round(
            usage["duration_seconds"] + _num(source, "duration_seconds"), 3)

    if marker is not None:
        _add(fm)
    recovered: list[dict] = []
    for payload in unsettled_attempts(events_path, wu.wu_id, marker):
        _add(payload)
        recovered.append({
            "timestamp": payload.get("timestamp"),
            "attempt": payload.get("attempt"),
            "outcome": payload.get("outcome"),
            "cost_usd": round(_num(payload, "cost_usd"), 6),
        })
    return usage, recovered


def record_judge_cost_fold(
    backend, wu: "WorkUnit", attempt_usage: dict, cum_usage: dict,
    judged: dict, feature_id: str,
) -> None:
    """Fold a judge session's spend into a close's usage, write it, commit it (#3296).

    The fold happens AFTER the close's squash commit — the block that follows
    this call re-reads the WU frontmatter precisely because the squash has
    already run. So the write `write_cost_to_wu` makes here reaches the working
    tree and nothing else picks it up: `_fire_and_verify_terminal_flips` commits
    only `flip_paths` (the gate file, the roadmap row, `PLAN.md`), and the only
    other `commit_bookkeeping` after the fold sits on the `not_met` /
    `revert_terminal_surfaces` path. A `met` close therefore finished with the
    write still uncommitted: the driver ended on a dirty tree — which
    `/wrap-feature` refuses to push from — and the committed frontmatter
    under-reported the close by exactly the judge's spend, which is the one
    number FEAT-2026-0100 introduced a separate judge session to make
    attributable.

    Committing here rather than in either verdict branch is deliberate: the fold
    runs BEFORE the verdict is branched on, so a commit attached to one branch
    would leave the other exactly as broken.

    Both usage dicts are folded because they feed different readers —
    `attempt_usage` the `attempt_outcome` event, `cum_usage` the frontmatter.
    A judge with no usage envelope (plain-text reply, disabled, skipped) has no
    spend to record: nothing is written and no empty commit is made.
    """
    judge_usage = judged.get("usage")
    if not isinstance(judge_usage, dict):
        return
    judged["judge_cost_usd"] = round(float(judge_usage.get("cost_usd", 0.0)), 6)
    fold_judge_usage(attempt_usage, judged)
    fold_judge_usage(cum_usage, judged)
    write_cost_to_wu(backend, wu, cum_usage)
    commit_bookkeeping(
        [wu.file],
        f"chore(loop): {wu.wu_id} judge cost fold"
        f"\n\nFeature: {feature_id}",
    )


def fold_judge_usage(attempt_usage: dict, judge_envelope: dict | None) -> dict:
    """Fold a judge session's usage into a close attempt's usage, in place.

    `judge_envelope` is the `judged` event payload `judge_close` returns;
    its `usage` key is populated only when the judge's session parsed a
    `--output-format json` envelope with cost/token fields (`judge_close`
    sets it from `run_judge_session`'s return, the same shape `dispatch`
    produces). Absent or non-dict `usage` — no envelope, a plain-text judge
    reply, a disabled/skipped judge — leaves `attempt_usage` untouched, so
    the judge's spend only ever adds to the close's, never invents it.
    """
    usage = (judge_envelope or {}).get("usage")
    if not isinstance(usage, dict):
        return attempt_usage
    attempt_usage["cost_usd"] = (
        attempt_usage.get("cost_usd", 0.0) + float(usage.get("cost_usd", 0.0)))
    for key in ("input_tokens", "output_tokens",
                "cache_read_input_tokens", "cache_creation_input_tokens"):
        attempt_usage[key] = attempt_usage.get(key, 0) + int(usage.get(key, 0))
    return attempt_usage


def detect_rearm_dispatch(wu: WorkUnit) -> bool:
    """Return True when wu is a re-arm dispatch whose prior cycle has not yet
    been folded into the cumulative accumulators.

    Reads re_arm_count and folded_through_re_arm from the WU's on-disk
    frontmatter because load_wu does not load those fields into the
    WorkUnit object. A fold is owed when re_arm_count > folded_through_re_arm;
    fold_cumulative_on_rearm stamps folded_through_re_arm = re_arm_count as
    part of the same write set it uses for the accumulators, so this is a
    marker comparison, not an inference from a value that a fold can also
    produce as a side effect (FEAT-2026-0067/T01).

    Returns False for first-time dispatches (re_arm_count absent or 0) and for
    re-arms already folded (folded_through_re_arm == re_arm_count).

    Exposure left for FEAT-2026-0067/T02: a WU re-armed under the prior
    cost_usd-based guard has no folded_through_re_arm field at all, so it
    reads as 0 here — indistinguishable from "never folded" even when it was.
    This WU does not add a value-inferring fallback to paper over that; T02
    owns the migration of existing WU shapes.
    """
    fm, _ = read_frontmatter(wu.file)
    re_arm_count = fm.get("re_arm_count", 0)
    if not isinstance(re_arm_count, int) or isinstance(re_arm_count, bool) \
            or re_arm_count <= 0:
        return False
    folded_through = fm.get("folded_through_re_arm", 0)
    if not isinstance(folded_through, int) or isinstance(folded_through, bool):
        folded_through = 0
    return re_arm_count > folded_through


def rearm_reproduction_gate(wu: WorkUnit) -> tuple[bool, str]:
    """Refuse re-dispatch of a spinning-escalated WU without reproduction (#200).

    After a spinning_signature_repeat escalation the driver used to re-dispatch
    a re-armed WU with no evidence the escalated failure was ever reproduced in
    full — FEAT-2026-0049/WU-06 was re-armed twice on test-subset diagnoses;
    the third re-arm, the first to reproduce the full suite, found the real
    defect immediately. Before dispatching a WU whose frontmatter carries
    ``escalation_reason: spinning_signature_repeat`` (stamped at escalation
    time) with ``re_arm_count > 0``, require one of:

      - ``reproduced_signature`` equal to ``escalation_failure_signature`` —
        the operator attests the exact escalated failure was reproduced before
        re-arming, or
      - ``re_arm_override: true`` — an explicit operator bypass.

    Returns (True, "") when the WU may dispatch (including every WU that never
    escalated on spinning, and first-time dispatches). Returns (False, reason)
    when the dispatch must be refused; the caller re-blocks the WU.
    """
    if not wu.file.is_file():
        return True, ""
    fm, _ = read_frontmatter(wu.file)
    if fm.get("escalation_reason") != "spinning_signature_repeat":
        return True, ""
    re_arm_count = fm.get("re_arm_count", 0)
    if not isinstance(re_arm_count, int) or isinstance(re_arm_count, bool) \
            or re_arm_count <= 0:
        return True, ""
    if fm.get("re_arm_override") in (True, "true", "True"):
        return True, ""
    signature = str(fm.get("escalation_failure_signature") or "")
    reproduced = str(fm.get("reproduced_signature") or "")
    if signature and reproduced == signature:
        return True, ""
    return False, (
        f"WU escalated on spinning_signature_repeat "
        f"(signature: {signature or '<unrecorded>'}) and was re-armed without "
        f"reproduction evidence. Reproduce the exact failure and set "
        f"`reproduced_signature: {signature or '<signature>'}` in the WU "
        f"frontmatter, or set `re_arm_override: true` to bypass explicitly."
    )


def fold_cumulative_on_rearm(wu: WorkUnit, backend: Backend) -> None:
    """Fold the prior dispatch cycle's cost/token/duration into cumulative fields.

    Called once per re-arm before the new cycle's attempt loop begins.
    Reads per-cycle fields (cost_usd, duration_seconds, input_tokens,
    output_tokens) written by the prior write_cost_to_wu call, accumulates
    them into cumulative_* counterparts (initialising to 0 when absent), then
    resets the per-cycle fields so the new cycle's write_cost_to_wu starts
    from zero.

    Backward-compatible: existing WUs with no cumulative_* fields initialise
    from 0 — no KeyError on first re-arm of a WU that pre-dates this contract.

    Idempotent: a second call for the same re-arm reads cost_usd/duration_seconds/
    input_tokens/output_tokens back as 0 (this call already reset them), so it
    adds 0 to each cumulative_* accumulator and re-stamps the same
    folded_through_re_arm value. Two calls for one re-arm produce the same
    accumulators as one (FEAT-2026-0067/T01).
    """
    fm, _ = read_frontmatter(wu.file)
    prior_cost = float(fm.get("cost_usd") or 0)
    prior_duration = float(fm.get("duration_seconds") or 0)
    prior_input = int(fm.get("input_tokens") or 0)
    prior_output = int(fm.get("output_tokens") or 0)

    cum_cost = float(fm.get("cumulative_cost_usd") or 0) + prior_cost
    cum_duration = float(fm.get("cumulative_duration_seconds") or 0) + prior_duration
    cum_input = int(fm.get("cumulative_input_tokens") or 0) + prior_input
    cum_output = int(fm.get("cumulative_output_tokens") or 0) + prior_output

    backend.set_wu(wu, "cumulative_cost_usd", round(cum_cost, 6))
    backend.set_wu(wu, "cumulative_duration_seconds", round(cum_duration, 3))
    backend.set_wu(wu, "cumulative_input_tokens", cum_input)
    backend.set_wu(wu, "cumulative_output_tokens", cum_output)

    # Lifetime attempts (#199). unblock-wu resets `attempts: 0` BEFORE this
    # fold runs, so the prior cycle's count is unrecoverable from `attempts`
    # itself — it survives only in re_arm_history[].prior_attempts. Recompute
    # (not increment) the sum so the write is idempotent across re-entries,
    # matching the fold's cost-fold idempotence contract. Entries a pre-#199
    # unblock-wu wrote without prior_attempts contribute 0.
    history = fm.get("re_arm_history") or []
    cum_attempts = 0
    if isinstance(history, list):
        for entry in history:
            if isinstance(entry, dict):
                prior = entry.get("prior_attempts")
                if isinstance(prior, int) and not isinstance(prior, bool):
                    cum_attempts += prior
    backend.set_wu(wu, "cumulative_attempts", cum_attempts)

    # Reset per-cycle fields so the new cycle's write_cost_to_wu starts clean.
    backend.set_wu(wu, "cost_usd", 0.0)
    backend.set_wu(wu, "duration_seconds", 0.0)
    backend.set_wu(wu, "input_tokens", 0)
    backend.set_wu(wu, "output_tokens", 0)

    # Explicit fold marker (FEAT-2026-0067/T01): stamped in the same write set
    # as the accumulators above so detect_rearm_dispatch can tell "folded" from
    # "cost was zero" without inferring it from cost_usd's value.
    re_arm_count = fm.get("re_arm_count", 0)
    if not isinstance(re_arm_count, int) or isinstance(re_arm_count, bool):
        re_arm_count = 0
    backend.set_wu(wu, "folded_through_re_arm", re_arm_count)

    # A re-armed close starts without the previous cycle's verdict (#3826).
    # Left in place, a judge-lowered `not_met` survives the re-arm, and a
    # re-armed session that does not write `verdict:` again has close-d accept
    # the stale value as its own. An empty value reads back as absent.
    if wu.type in {"close", "close-intermediate"}:
        backend.set_wu(wu, "verdict", "")
        wu.verdict = None


def gate_budget_usd(gate_file: Path) -> float | None:
    """Return the optional cumulative-cost ceiling declared on a GATE.md.

    Reads `cost_budget_usd` from the GATE file's frontmatter. Returns the float
    when set, None when the field is absent. A present-but-non-numeric value is
    a configuration error and raises TypeError naming the gate file — the
    fail-loud posture matches verify()'s missing-gate-set treatment.
    """
    fm, _ = read_frontmatter(gate_file)
    if "cost_budget_usd" not in fm:
        return None
    val = fm["cost_budget_usd"]
    if isinstance(val, bool) or not isinstance(val, (int, float)):
        raise TypeError(
            f"{gate_file}: cost_budget_usd must be numeric, got {val!r}"
        )
    return float(val)


def gate_spent_usd(plan: dict, gate: dict, feature_dir: Path) -> float:
    """Sum lifetime recorded cost across ALL of the gate's WUs.

    Delegates to `wu_lifetime_cost_usd` (FEAT-2026-0062/T01) per WU: it sums
    `payload.cost_usd` across that WU's `attempt_outcome` events in
    `events.jsonl`, the primary source, and falls back to
    `cost_usd + cumulative_cost_usd` from the WU's frontmatter only when the
    WU has no event history at all. This replaces the pre-#199-era frontmatter
    summation directly (#199, #219) — regardless of WU status, since
    write_cost_to_wu records cost on every outcome (pass, blocked, spinning),
    so cost on a non-done WU is real spend, not an estimate. `plan` is the
    feature frontmatter dict and is accepted for signature symmetry with the
    broader gate-budget helpers; the spent total is derived from WU files and
    `events.jsonl` alone.
    """
    del plan  # signature symmetry — sum is derived from WU files only
    events_path = feature_dir / "events.jsonl"
    total = 0.0
    for ref in gate.get("work_units") or []:
        wu_file = ref.get("file")
        if not wu_file:
            continue
        wu_path = feature_dir / wu_file
        if not wu_path.exists():
            continue
        total += wu_lifetime_cost_usd(wu_path, events_path)
    return total


def _should_halt_for_budget(plan: dict, gate: dict, feature_dir: Path) -> bool:
    """Run-loop predicate: should the per-gate budget brake fire before the
    next WU dispatch? True when a budget is declared and the gate's spent
    total has reached or exceeded it. False otherwise (including no budget)."""
    gate_file = feature_dir / gate["file"]
    budget = gate_budget_usd(gate_file)
    if budget is None:
        return False
    # The comparison is P4's, in stop_rules (FEAT-LOOP-2026-0262/T05).
    return stop_rules.budget_exceeded(
        budget, gate_spent_usd(plan, gate, feature_dir))


# Sanctioned name for the two-invocation-split halt (FEAT-2026-0075/T05).
# Not a WU status and not a gate status — the halt flips neither, so no
# vocabulary change is needed in lint_plan.py's VALID_STATUS or any of the
# per-type tables. `2` is already taken by the unarmed-drafts check above;
# a shared exit code would make the two halts indistinguishable to any
# script reading the process's exit status.
HALT_REASON_DRIVER_RESTART = "driver_restart_required"
EXIT_DRIVER_RESTART_REQUIRED = 3


def _halt_for_driver_restart(
    gate_number: int,
    feature_id: str,
    events_path: Path,
    wu_id: str,
    driver_paths: list,
    remaining_wu_ids: list,
    resume_command: str,
) -> int:
    """Run-loop brake: the sanctioned halt a driver performs on itself when a
    squash it just made edits the driver's own importable surface and the
    gate still has units left to dispatch (FEAT-2026-0075/T05).

    Sibling of `_should_halt_for_budget` at the same `for wu in pending`
    seam — this unit builds the mechanism, `T06` builds the predicate that
    decides when to call it. Deliberately flips NO gate status and NO WU
    status: the run is suspended, not concluded, so a fresh process must see
    the same `open` gate and the same `pending` units `ready()` would have
    handed to this one. Durability is via the existing `commit_bookkeeping`
    path (same as the budget brake), so the event survives even if the
    operator does not restart immediately.
    """
    message = format_driver_restart_halt(
        wu_id, driver_paths, remaining_wu_ids, resume_command)
    flush_events(events_path, [build_event(
        "driver_staleness_detected", feature_id, {
            "gate": gate_number,
            "wu_id": wu_id,
            "driver_paths": driver_paths,
            "halted": True,
            "reason": HALT_REASON_DRIVER_RESTART,
            "remaining_wu_ids": remaining_wu_ids,
            "resume_command": resume_command,
        })])
    commit_bookkeeping(
        [events_path],
        f"chore(loop): gate {gate_number} halted for driver restart "
        f"({wu_id})\n\nFeature: {feature_id}",
    )
    print(f"\n{message}")
    return EXIT_DRIVER_RESTART_REQUIRED


# Sanctioned name for the human-step halt (FEAT-2026-0085/T04). Sibling of
# HALT_REASON_DRIVER_RESTART above, and — unlike it — a `blocked_human`
# escalation, because the run is not resumable by restarting a process: a
# person has to do something first. Exit code stays 1 (the driver's existing
# "work unit needs human attention" code); a `human` unit is that condition
# by construction, not a new one.
HALT_REASON_HUMAN_STEP = "human_step_required"


def format_human_unit_brief(
    wu: "WorkUnit",
    gate_number: int,
    done_wu_ids: list,
    remaining_wu_ids: list,
    resume_command: str,
) -> str:
    """Render the six-part operator brief for a `human` work unit.

    Shape is `.specfuse/rules/operator-escalation.md`'s six parts, in order,
    under that rule's own heading strings — imported from `escalation.py`
    rather than restated, so the printed brief and the escalation-issue body
    can never disagree about what the six parts are called.

    Every part is answerable without inventing text. Parts 2 and 3 come from
    the unit's own sections (its title and its **Objective**, which is what a
    human unit's objective *is*: the decision or action only a person can
    take). Part 1 is run state. Part 4 names this mechanism. Parts 5 and 6 are
    this halt's fixed remediation vocabulary — do the step and record it,
    abandon the unit, or stop — not a judgement about this particular unit.
    """
    objective = _wu_sections.slice_wu_section(wu.body, "Objective").strip()
    if not objective:
        # `lint_plan` requires Objective on a dispatchable human unit, so this
        # is the un-linted-fixture path. Fall back to the title rather than
        # printing an empty part: a brief missing a part is worse than a terse
        # one, and the title is still the unit's own words.
        objective = wu.title
    criteria = _wu_sections.slice_acceptance_criteria(wu.body).strip()
    done_list = ", ".join(done_wu_ids) if done_wu_ids else "(none yet)"
    remaining = ", ".join(remaining_wu_ids) if remaining_wu_ids else "(none)"

    lines = [
        f"HUMAN STEP REQUIRED — {wu.wu_id} ({wu.title})",
        "",
        f"## {ESCALATION_PART_HEADINGS[0]}",
        f"Gate {gate_number} is open. Work units finished so far: {done_list}. "
        f"Nothing has been dispatched for {wu.wu_id} — the driver stopped in "
        f"front of it.",
        "",
        f"## {ESCALATION_PART_HEADINGS[1]}",
        f"{wu.wu_id} is a work unit only a person can perform — a reply, a "
        f"click, a signature, something run interactively. It is on the plan "
        f"so the step is recorded before the gate closes, instead of being "
        f"done out-of-band and explained away in the verdict afterwards.",
        "",
        f"## {ESCALATION_PART_HEADINGS[2]}",
        objective,
        "",
        f"Work units still waiting behind it: {remaining}.",
        "",
        f"## {ESCALATION_PART_HEADINGS[3]}",
        "Nothing failed. Work units of this type are never dispatched: there "
        "is no model and no verification gate set for a step performed "
        "outside this machine, so the driver has nothing it could run and "
        "nothing it could check.",
        "",
        f"## {ESCALATION_PART_HEADINGS[4]}",
        "1. **Do the step, then record it** — perform the action, then run "
        "`/unblock-wu --done --evidence \"<what you did>\"` on this unit. "
        "Pros: the run resumes where it stopped and the close quotes your "
        "evidence, so the record says what actually happened. Cons: the run "
        "is stopped until you get to it.",
        "2. **Abandon the unit** — run `/unblock-wu` and choose abandon. "
        "Pros: the rest of the gate proceeds without waiting on you. Cons: "
        "anything depending on this unit is stranded, and any acceptance "
        "criterion that needed the step closes unmet.",
        "3. **Do nothing** — leave it. Pros: no decision needed now. Cons: "
        "every re-run stops at this same point, so the gate cannot finish.",
        "",
        f"## {ESCALATION_PART_HEADINGS[5]}",
        "Option 1. The step is on the plan because the gate's outcome depends "
        "on it; abandoning it buys progress by removing the thing that was "
        "being verified.",
    ]
    if criteria:
        lines += ["", "What counts as done, from the unit itself:", criteria]
    lines += [
        "",
        f"Resume after recording your evidence:\n  {resume_command}",
        "",
        "More on request: the unit's full text, the gate's event log.",
    ]
    return "\n".join(lines)


# Flag-scope table (FEAT-2026-0104/T07, `.specfuse/rules/planning-discipline.md`
# §3): every `blocked_human` escalation `reason` string in this module
# (`grep -n '"reason": "' specfuse/loop/loop.py`), each mapped to whether the
# spin-out brief may offer re-planning the remaining gate as an option, and
# why. `replan_option_applies` is the single predicate the brief consults, so
# the scope is testable per reason rather than on one sampled path.
REPLAN_OPTION_SCOPE = {
    "spinning_detected": (True,
        "the unit met its own oracle three times and lost; a narrower unit "
        "is the remedy"),
    "spinning_signature_repeat": (True,
        "same failure twice — the unit's shape, not the attempt"),
    "convergence_plateau": (True,
        "progress stopped short of the oracle; re-scoping is what moves it"),
    "replan_unchanged_body": (True,
        "the unit-scoped re-plan produced nothing; widening is the next "
        "step, and only a human can authorise it"),
    "all_attempts_zero_token": (False,
        "no session ever ran — a CLI, quota or connectivity fault; "
        "re-planning fixes nothing"),
    "deterministic_refusal_repeat": (False,
        "GATE-01.md's \"What this gate must not break\" binds this to "
        "escalate where it does"),
    "produces_shape_invalid": (False,
        "pre-dispatch frontmatter refusal; nothing was attempted"),
    "judge_editing_terminal": (False,
        "the gate's own units change the code or config that grades it, so "
        "a model-authored verdict over those edits cannot be trusted to "
        "close the feature unreviewed"),
    "unplanned_contract_change": (False,
        "the close shipped a consumer-visible change the plan never named; "
        "re-running the same close would only list it again"),
    "spinning_reproduction_missing": (False,
        "a re-arm gate, not a failure; the operator is mid-decision already"),
    "prep_halted": (False,
        "pre-dispatch halt, no session spawned"),
    "agent_reported_blocked": (False,
        "the session named a boundary; its own blocked_reason is the "
        "better lead"),
    "human_step_required": (False,
        "not a spin-out; format_human_unit_brief owns it"),
    "could_not_run": (False,
        "the environment refused the gate, not the code; a narrower unit "
        "fixes nothing, and a person decides where it runs"),
}


def replan_option_applies(reason: str) -> bool:
    """Whether *reason* may offer re-planning the remaining gate (T07).

    Decides `REPLAN_OPTION_SCOPE` above. Unknown reasons default to `False`
    — an escalation this module has never named gets the conservative
    answer, not a guess.
    """
    scoped = REPLAN_OPTION_SCOPE.get(reason)
    return scoped[0] if scoped is not None else False


def _format_judge_editing_terminal_brief(
    wu: "WorkUnit",
    gate_number: int,
    done_list: str,
    hits: list,
    resume_command: str,
    ack_keys: "list | None" = None,
) -> str:
    """Six-part brief for the `judge_editing_terminal` halt (FEAT-2026-0246/T03).

    Reached only through `format_spinout_escalation_brief`, so the framing,
    headings and correlation marker stay shared with every per-unit halt. Plain
    English first; the unit and path evidence is named, the clearing steps are
    spelled out. `ack_keys` (T06) are the exact `paths` entries that clear
    every hit -- `produces_driver_helper` included -- shown as a paste-ready
    block whose `reason` stays a placeholder: the operator writes their own.
    """
    scope_why = REPLAN_OPTION_SCOPE["judge_editing_terminal"][1]
    edits = "; ".join(hits) if hits else "(none recorded)"
    ack_block = (
        ["", "Paste into the frontmatter of the close unit, with your own reason:",
         "", "```yaml", "judge_edit_acknowledged:", "  paths:"]
        + [f"    - {key}" for key in ack_keys]
        + ['  reason: "<why these edits are sound, in your own words>"', "```"]
    ) if ack_keys else []
    lines = [
        f"ESCALATED — {wu.wu_id} ({wu.title})",
        "",
        f"## {ESCALATION_PART_HEADINGS[0]}",
        f"Gate {gate_number} is the last gate and its work is finished. Work "
        f"units done: {done_list}. Nothing has been closed, flipped or "
        f"archived yet.",
        "",
        f"## {ESCALATION_PART_HEADINGS[1]}",
        "One or more finished units changed files that the judge relies on to "
        f"grade this feature. Unit and path: {edits}.",
        "",
        f"## {ESCALATION_PART_HEADINGS[2]}",
        "Someone must decide whether those judge-surface edits are sound "
        "before the feature closes, because the close verdict would otherwise "
        "be written by the same model that made the edits.",
        "",
        f"## {ESCALATION_PART_HEADINGS[3]}",
        f"The safety catch fired as designed, nothing broke: {scope_why}. "
        "It stops the close however the feature was started and whatever its "
        "autonomy level.",
        "",
        f"## {ESCALATION_PART_HEADINGS[4]}",
        "1. **Acknowledge the edits** — review the paths above, then write "
        f"`judge_edit_acknowledged` (the paths and your own reason) in the "
        f"frontmatter of {wu.wu_id}, then run `/unblock-wu`. Pros: the close "
        "proceeds and your reason is on the record. Cons: you must read the "
        "edits first; the acknowledgement covers only the paths it names, so "
        "a path added later stops the close again. A "
        "`produces_driver_helper` hit is covered by that literal entry, not "
        "by a file path.",
        *ack_block,
        "2. **Reject the edits** — fix or revert them in the producing units. "
        "Pros: the judge stays independent. Cons: reopens finished work.",
        "",
        f"## {ESCALATION_PART_HEADINGS[5]}",
        "Option 1 once you have read the edits and they are sound; option 2 "
        "if any of them weakens the check that grades this feature.",
        "",
        "Reply with the number of your choice, or prose if none fit:",
        "1. Acknowledge the edits",
        "2. Reject the edits",
        "",
        f"Resume after deciding:\n  {resume_command}",
        "",
        _escalation_correlation_marker(wu.wu_id),
    ]
    return "\n".join(lines)


def _format_unplanned_contract_change_brief(
    wu: "WorkUnit",
    gate_number: int,
    done_list: str,
    changes: list,
    resume_command: str,
) -> str:
    """Six-part brief for the `unplanned_contract_change` halt
    (FEAT-LOOP-2026-0272/T04). Names every unplanned change and the exact
    frontmatter that acknowledges it; the reason is the operator's to write."""
    scope_why = REPLAN_OPTION_SCOPE["unplanned_contract_change"][1]
    listed = "\n".join(f"  - {c}" for c in changes) or "  - (none recorded)"
    ack_block = (
        ["", "Paste into the frontmatter of the close unit:", "",
         "```yaml", f"{CONTRACT_CHANGES_ACKNOWLEDGED_KEY}:"]
        + [f"  - {json.dumps(c)}" for c in changes] + ["```"])
    lines = [
        _escalation_correlation_marker(wu.wu_id),
        "",
        f"ESCALATED — {wu.wu_id} ({wu.title})",
        "",
        f"## {ESCALATION_PART_HEADINGS[0]}",
        f"Gate {gate_number} is the last gate and its close passed every "
        f"closing guard. Work units done: {done_list}. The terminal judge has "
        f"not run and nothing has been flipped or archived yet; this halt "
        f"consumed no attempt.",
        "",
        f"## {ESCALATION_PART_HEADINGS[1]}",
        "The close's 'Consumer-visible contract changes' section tags these "
        f"changes `unplanned` — the plan never named them:\n{listed}",
        "",
        f"## {ESCALATION_PART_HEADINGS[2]}",
        "Someone must decide whether the feature may ship what it did not "
        "plan, because a close that grades its own surprises would approve "
        "them unreviewed.",
        "",
        f"## {ESCALATION_PART_HEADINGS[3]}",
        f"The safety catch fired as designed, nothing broke: {scope_why}. "
        "It stops a `light` close only; a `full` close has no such check.",
        "",
        f"## {ESCALATION_PART_HEADINGS[4]}",
        f"1. **Acknowledge the changes** — write "
        f"`{CONTRACT_CHANGES_ACKNOWLEDGED_KEY}` naming them in the frontmatter "
        f"of {wu.wu_id}, then run `/unblock-wu`. Pros: the close proceeds to "
        "the judge and the decision is on the record. Cons: you must read "
        "the changes first; the list covers only what it names.",
        *ack_block,
        "2. **Reject the changes** — revert them, or amend the plan if they "
        "belong in it, then run `/unblock-wu`. Pros: what ships matches what "
        "was planned. Cons: reopens finished work.",
        "",
        f"## {ESCALATION_PART_HEADINGS[5]}",
        "Option 1 once you have read the changes and they are intended; "
        "option 2 if any of them is a surprise.",
        "",
        "Reply with the number of your choice, or prose if none fit:",
        "1. Acknowledge the changes",
        "2. Reject the changes",
        "",
        f"Resume after deciding:\n  {resume_command}",
    ]
    return "\n".join(lines)


def format_spinout_escalation_brief(
    wu: "WorkUnit",
    gate_number: int,
    done_wu_ids: list,
    remaining_wu_ids: list,
    reason: str,
    wu_max_attempts: int,
    attempt_outcomes: list,
    replanned: bool,
    resume_command: str,
    insertion_refused: "dict | None" = None,
    judge_hits: "list | None" = None,
    judge_ack_keys: "list | None" = None,
    contract_changes: "list | None" = None,
) -> str:
    """Render the six-part operator brief for a spun-out unit (FEAT-2026-0104/T06).

    This gate's tracer bullet: wires a real six-part brief onto the
    attempt-exhaustion halt so `feature_oracle` can observe one, following
    `format_human_unit_brief`'s pattern — same `ESCALATION_PART_HEADINGS`, so
    the printed brief and an eventual escalation issue can never disagree on
    part names — plus the one thing that sibling omits: the
    `<!-- specfuse:escalation id=... -->` correlation marker, keyed on
    `wu.wu_id`, so `escalation.validate_escalation_body` accepts this brief.
    Option 1 and the recommendation (T07) are driven by
    `replan_option_applies`: re-planning the remaining gate when the
    escalation `reason` is in scope, naming `/unblock-wu` — the command that
    actually resets `attempts` and re-arms — over inventing a new one; a
    plain re-arm, with the reason the table excludes it, otherwise. Neither
    branch flips anything itself: the brief only recommends.

    `insertion_refused` (FEAT-2026-0115/T03) is `None` for every escalation
    that never named a `blocked_next` fix unit, which keeps this function's
    output byte-identical to before T03 for those. When set —
    `{"draft_file", "class", "reason"}`, `class` `None` meaning the feature
    is under `review` rather than a refused draft — option 1 additionally
    names the draft, the refusing class and reason (or "review mode"), and
    the `/arm-gate` command that flips it `draft -> pending` before resuming.
    """
    done_list = ", ".join(done_wu_ids) if done_wu_ids else "(none yet)"
    remaining = ", ".join(remaining_wu_ids) if remaining_wu_ids else "(none)"
    if reason == HALT_REASON_UNPLANNED_CONTRACT_CHANGE:
        return _format_unplanned_contract_change_brief(
            wu, gate_number, done_list, contract_changes or [], resume_command)
    if reason == "judge_editing_terminal":
        return _format_judge_editing_terminal_brief(
            wu, gate_number, done_list, judge_hits or [], resume_command,
            judge_ack_keys or [])
    outcomes = ", ".join(
        f"attempt {i}: {o}" for i, o in enumerate(attempt_outcomes, start=1)
    ) or "(no attempt produced a recorded outcome)"
    # T10 widened this function to every per-unit reason, not just the two
    # for-else shapes (spinning_detected, all_attempts_zero_token) it was
    # written for -- those two are the only ones where "the attempt budget is
    # exhausted" is actually true, so the dispatch count and the why-not-auto
    # line below both branch on it rather than asserting it unconditionally.
    dispatch_summary = (
        f"was dispatched {len(attempt_outcomes)} time(s): {outcomes}"
        if attempt_outcomes else
        "was not dispatched — refused or halted before any attempt ran"
    )
    replan_line = (
        "The automatic re-plan fired before the last attempt, and already "
        "failed: a fresh session rewrote the unit body after the earlier "
        "failures, and the rewritten body still did not pass."
        if replanned else
        "The automatic re-plan did not fire during this run."
    )

    offers_replan = replan_option_applies(reason)
    _scoped = REPLAN_OPTION_SCOPE.get(reason)
    scope_why = _scoped[1] if _scoped is not None else (
        "this escalation reason is not in the flag-scope table")
    replan_targets = ", ".join([wu.wu_id] + list(remaining_wu_ids))

    if offers_replan:
        already_spent = (
            "the automatic re-plan already ran once against "
            f"{wu.wu_id} and that rewritten attempt already failed"
            if replanned else
            "no automatic re-plan ran during this run"
        )
        option_1 = (
            "1. **Re-plan the remaining gate** — run `/unblock-wu` on "
            f"{replan_targets}, choosing re-arm (retry-as-is) for each. "
            "Re-arming resets each unit's `attempts` to 0, so the driver's "
            f"automatic re-plan trigger — {already_spent} — becomes "
            f"reachable again for every re-armed unit in gate {gate_number}, "
            "not just the one that spun out. Pros: widens a remedy that "
            "already produced a rewrite once, without inventing a new "
            "mechanism. Cons: it is the same remedy that already failed for "
            f"{wu.wu_id}; if nothing about scope or shape changes first, "
            "the re-plan may reproduce the same rewrite."
        )
        recommendation = (
            f"Option 1. {scope_why[0].upper()}{scope_why[1:]}, and the "
            f"remedy is already named and one command away — {already_spent}, "
            "so this is widening it rather than proposing anything new."
        )
    else:
        option_1 = (
            "1. **Re-arm the unit** — run `/unblock-wu` on "
            f"{wu.wu_id}, choosing re-arm (retry-as-is). Re-planning the "
            f"remaining gate is not offered for `{reason}`: {scope_why}. "
            "Pros: another automatic pass may succeed once the underlying "
            "condition changes; cons: repeats the same dispatch if nothing "
            "about the unit or its environment changed."
        )
        recommendation = (
            f"Option 1. `{reason}` is not in the re-plan scope table "
            f"because {scope_why}, so re-arming as-is is the next "
            "available step rather than a wider re-scope."
        )

    if insertion_refused is not None:
        _draft_file = insertion_refused.get("draft_file", "")
        _class = insertion_refused.get("class")
        _ir_reason = insertion_refused.get("reason", "")
        _why = f"class `{_class}` ({_ir_reason})" if _class else "review mode"
        option_1 += (
            f" A drafted fix unit ({_draft_file}) named in the blocked "
            f"RESULT was not inserted — {_why}. To arm it, flip its "
            "frontmatter `status: draft` to `pending` (`/arm-gate`), then "
            f"resume: {resume_command}."
        )

    lines = [
        _escalation_correlation_marker(wu.wu_id),
        "",
        f"ESCALATED — {wu.wu_id} ({wu.title})",
        "",
        f"## {ESCALATION_PART_HEADINGS[0]}",
        f"Gate {gate_number} is open. Work units finished so far: {done_list}. "
        f"{wu.wu_id} {dispatch_summary}. "
        f"{replan_line}",
        "",
        f"## {ESCALATION_PART_HEADINGS[1]}",
        f"{wu.wu_id} has escalated for a human decision ({reason}) and no "
        f"further automatic attempt will be dispatched until one is made.",
        "",
        f"## {ESCALATION_PART_HEADINGS[2]}",
        f"Someone must choose how {wu.wu_id} proceeds, because the driver "
        f"has run out of ways to choose for it: "
        # The exhaustion clause is true only where the budget actually ran
        # out. T10 widened this brief from the attempt-exhaustion `for-else`
        # to every per-unit escalation site, and at the other nine the budget
        # is untouched — an `agent_reported_blocked` unit stops after one
        # attempt of three. Claiming exhaustion there contradicts part 1's own
        # attempt record, which is a claim the artifact refutes rather than
        # supports. Same two-reason test part 4 below already applies.
        + (f"every attempt its budget ({wu_max_attempts}) allowed has been "
           f"dispatched and has failed"
           if reason in ("spinning_detected", "all_attempts_zero_token") else
           f"it stopped short of its attempt budget ({wu_max_attempts}) for a "
           f"reason no further attempt would change ({reason})")
        + ", and "
        + ("the one automatic remedy available — re-planning the unit into "
           "a narrower one — has already been applied once and its attempt "
           "failed too. "
           if replanned else
           "no automatic re-plan applies to this unit. ")
        + f"The options below are the only ways gate {gate_number} moves "
        f"again. Until one is chosen nothing further is dispatched: "
        + (f"the {len(remaining_wu_ids)} work unit(s) waiting behind this "
           f"one stay blocked, and the gate cannot close."
           if remaining_wu_ids else
           "this gate cannot close."),
        "",
        f"Work units still waiting behind it: {remaining}.",
        "",
        f"## {ESCALATION_PART_HEADINGS[3]}",
        (
            f"Every dispatched attempt failed its own verification and the "
            f"unit's attempt budget ({wu_max_attempts}) is exhausted, so no "
            f"further automatic attempt is possible."
            if reason in ("spinning_detected", "all_attempts_zero_token") else
            f"No further automatic attempt is available for `{reason}`: "
            f"{scope_why}."
        ),
        "",
        f"## {ESCALATION_PART_HEADINGS[4]}",
        option_1,
        "2. **Abandon the unit** — pros: unblocks the rest of the gate; "
        "cons: anything depending on this unit, and everything named in "
        "option 1 if it was re-armed instead, is stranded.",
        "",
        f"## {ESCALATION_PART_HEADINGS[5]}",
        recommendation,
        "",
        "Reply with the number of your choice, or prose if none fit:",
        "1. " + ("Re-plan the remaining gate" if offers_replan
                  else "Re-arm the unit"),
        "2. Abandon the unit",
        "",
        f"Resume after deciding:\n  {resume_command}",
    ]
    return "\n".join(lines)


def escalate_unit(
    wu: "WorkUnit",
    gate_number: int,
    done_wu_ids: list,
    remaining_wu_ids: list,
    reason: str,
    resume_command: str,
    wu_max_attempts: int,
    attempt_outcomes: list,
    replanned: bool = False,
    insertion_refused: "dict | None" = None,
    judge_hits: "list | None" = None,
    judge_ack_keys: "list | None" = None,
    contract_changes: "list | None" = None,
) -> str:
    """Render the six-part operator brief for ANY per-unit `blocked_human`
    escalation -- the single call every `human_escalation` site keyed on
    `wu.wu_id` makes for its `message` field (FEAT-2026-0104/T10).

    Thin wrapper over `format_spinout_escalation_brief`, which T06/T07
    already made reason-generic (it consults `replan_option_applies`, not a
    hardcoded reason). Widening the brief to every per-unit reason was a
    matter of calling it from every per-unit site rather than only the
    attempt-exhaustion one -- this is that one call, named for what it does
    so a reason added later gets a brief by construction instead of by
    remembering to wire one in. Gate-level halts (`human_escalation` keyed on
    `feature_id`) do not call this: a gate-level halt has no single unit to
    brief about.
    """
    return format_spinout_escalation_brief(
        wu, gate_number, done_wu_ids, remaining_wu_ids, reason,
        wu_max_attempts, attempt_outcomes, replanned, resume_command,
        insertion_refused=insertion_refused, judge_hits=judge_hits,
        judge_ack_keys=judge_ack_keys, contract_changes=contract_changes,
    )


def halt_for_human_unit(
    wu: "WorkUnit",
    backend: "Backend",
    gate_number: int,
    feature_id: str,
    events_path: Path,
    done_wu_ids: list,
    remaining_wu_ids: list,
    resume_command: str,
) -> int:
    """Run-loop brake: stop in front of a `human` work unit (FEAT-2026-0085/T04).

    Sibling of `_halt_for_driver_restart` at the same `for wu in pending`
    seam, with one deliberate difference: this one DOES flip the unit's
    status, to `blocked_human`. The driver-restart halt suspends a run a fresh
    process will pick up unchanged; this one is waiting on a person, and
    `blocked_human` is the status the operator surfaces (`/attention`,
    `/gate-status`, `/unblock-wu`) already read. The emitted
    `human_escalation` also disables auto-close for the gate — a gate carrying
    an unperformed human step must not close itself — which is why
    `evaluate_auto_close` needs no change.

    `attempts` is left at 0 on purpose: nothing was attempted. The unit costs
    nothing and, once the operator marks it `done` with `evidence:`, it enters
    the done-set the same way any finished unit does.
    """
    message = format_human_unit_brief(
        wu, gate_number, done_wu_ids, remaining_wu_ids, resume_command)
    backend.set_wu(wu, "status", "blocked_human")
    flush_events(events_path, [build_event(
        "human_escalation", wu.wu_id, {
            "reason": HALT_REASON_HUMAN_STEP,
            "gate": gate_number,
            "wu_type": HUMAN_WU_TYPE,
            "remaining_wu_ids": remaining_wu_ids,
            "resume_command": resume_command,
            "message": message,
        })])
    commit_bookkeeping(
        [wu.file, events_path],
        f"chore(loop): gate {gate_number} halted for human step "
        f"({wu.wu_id})\n\nFeature: {feature_id}",
    )
    print(f"\n{message}")
    return 1


HALT_REASON_JUDGE_EDITING_TERMINAL = "judge_editing_terminal"

#: A `light` terminal close listed a consumer-visible change the plan did not
#: (FEAT-LOOP-2026-0272/T04, close-p).
HALT_REASON_UNPLANNED_CONTRACT_CHANGE = "unplanned_contract_change"

#: A terminal close recorded `met` but its judge gave no verdict (#3620).
HALT_REASON_JUDGE_UNAVAILABLE_TERMINAL = "judge_unavailable_terminal"


def judge_unavailable_message(gate_number: int, judge_reason: str) -> str:
    """What the operator reads when a terminal `met` was left unjudged."""
    return (
        f"\nGate {gate_number} complete, terminal flips withheld "
        f"({HALT_REASON_JUDGE_UNAVAILABLE_TERMINAL}).\n"
        "The close recorded verdict `met`, but the judge that reviews a "
        f"terminal close gave no verdict: {judge_reason}. An unreviewed `met` "
        "does not finish the feature, so the gate, the roadmap row and PLAN.md "
        "were left un-flipped. The close's verdict is kept as written.\n"
        "Next, either:\n"
        "  - re-run the close so the judge runs again: re-arm the close unit "
        "(/unblock-wu) and `specfuse run`; or\n"
        "  - accept the close without a judge: set `judge_disabled: true` in "
        "PLAN.md frontmatter with your own reason, re-arm the close and run."
    )


def gate_changed_paths(feature_dir: Path, gate_number: int) -> "list[str] | None":
    """Paths the gate's own commits changed: `git diff --name-only` from the
    gate's start sha (`resolve_gate_start_sha`, the range the judge's gate diff
    uses), or from the merge-base with the integration branch when that is
    newer, to HEAD. None when no start sha resolves or git fails; the terminal
    judge-editing check then falls back to declared `produces:` only (#3651).
    """
    gate_file = Path(feature_dir) / f"GATE-{gate_number:02d}.md"
    start_sha, _ = resolve_gate_start_sha(gate_file, Path(feature_dir))
    if not start_sha:
        return None
    # What the branch already shares with the integration branch is not the
    # gate's own edit: when the merge-base descends from the gate's start (the
    # branch was re-cut from, or merged, the integration branch), diff from
    # there instead (#3739). So too when the start is not in HEAD's history at
    # all: the gate's earlier work was squash-merged and the branch re-cut from
    # the integration branch, so `start..HEAD` would be a diff of two unrelated
    # trees. A merge-base at HEAD means the work sits on the integration branch
    # itself (nothing to subtract), so the start stands.
    def _ancestor(older: str, newer: str) -> bool:
        return subprocess.run(
            ["git", "merge-base", "--is-ancestor", older, newer],
            capture_output=True, text=True, check=False).returncode == 0

    _, merge_base = _feature_integration_merge_base(Path(feature_dir))
    head = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True,
                          text=True, check=False).stdout.strip()
    if merge_base and merge_base not in (start_sha, head) and (
            _ancestor(start_sha, merge_base) or not _ancestor(start_sha, "HEAD")):
        start_sha = merge_base
    result = subprocess.run(
        ["git", "diff", "--name-only", "--no-renames", f"{start_sha}..HEAD"],
        capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return None
    paths = [line for line in result.stdout.splitlines() if line]
    sync_only = _scaffold_sync_only_paths(f"{start_sha}..HEAD")
    return [p for p in paths if p not in sync_only]


def _scaffold_sync_only_paths(rev_range: str) -> "set[str]":
    """Paths in *rev_range* that only the driver's scaffold-sync commits changed.

    The sync commit (`SCAFFOLD_SYNC_SUBJECT_PREFIX`) lays the released scaffold
    over the tree; it is the driver's edit, not a unit's, so the terminal
    judge-editing check must not ask an operator to acknowledge it (#3769). A
    path any other commit also changed stays in the gate's diff. Empty when git
    fails, so the check falls back to the full diff.
    """
    result = subprocess.run(
        ["git", "log", "--no-renames", "--name-only", "--format=%x00%s", rev_range],
        capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return set()
    sync_paths: "set[str]" = set()
    other_paths: "set[str]" = set()
    for entry in result.stdout.split("\0")[1:]:
        subject, _, names = entry.partition("\n")
        bucket = (sync_paths if subject.startswith(SCAFFOLD_SYNC_SUBJECT_PREFIX)
                  else other_paths)
        bucket.update(line for line in names.splitlines() if line)
    return sync_paths - other_paths


def stop_for_terminal_judge_edit(
    wu: "WorkUnit",
    backend: "Backend",
    feature_dir: Path,
    feature_id: str,
    gate_number: int,
    events_path: Path,
    done_ids: "set | None" = None,
) -> bool:
    """Halt in front of the terminal close when a done unit edited a judge
    surface (FEAT-2026-0246/T01). True means the close was stopped.

    The one seat for both terminal-close paths: the in-loop auto-close branch
    and the dispatched close both reach it, so a verdict the model authored over
    its own judge-path edits cannot close the feature unreviewed. Evaluates
    `arm_eval.evaluate_terminal_judge_editing` once and emits
    `terminal_judge_editing_evaluated` on every terminal gate; only `fired`
    stops. An evaluation failure is recorded on that event and does not stop,
    the same posture as `build_arm_predicate_event`.

    A clean verdict resting on the close unit's operator-authored
    `judge_edit_acknowledged` field also emits
    `terminal_judge_editing_acknowledged`. The halt message is the six-part
    brief from `escalate_unit`.
    """
    try:
        changed = gate_changed_paths(feature_dir, gate_number)
        verdict = evaluate_terminal_judge_editing(feature_dir, gate_number, changed)
    except Exception as exc:  # noqa: BLE001 - a raise is not a verdict
        flush_events(events_path, [build_event(
            "terminal_judge_editing_evaluated", feature_id, {
                "gate": gate_number,
                "status": "not_evaluable",
                "evaluation_error": f"{type(exc).__name__}: {exc}",
            })])
        return False
    evaluated = build_event(
        "terminal_judge_editing_evaluated", feature_id, {
            "gate": gate_number,
            "status": verdict.status,
            "reason": verdict.reason,
        })
    if verdict.status != "fired":
        events = [evaluated]
        ack = (terminal_judge_edit_acknowledgement(feature_dir, gate_number)
               if verdict.reason.startswith(ACKNOWLEDGED_REASON_PREFIX) else None)
        if ack is not None:
            events.append(build_event(
                "terminal_judge_editing_acknowledged", feature_id, {
                    "gate": gate_number,
                    "close_unit": wu.wu_id,
                    "paths": ack["paths"],
                    "reason": ack["reason"],
                }))
        flush_events(events_path, events)
        return False
    hits = verdict.reason.split("; ")
    message = escalate_unit(
        wu, gate_number, sorted(done_ids or ()), [], HALT_REASON_JUDGE_EDITING_TERMINAL,
        resume_command_for(feature_id), resolve_max_attempts(wu, load_verification()),
        [], judge_hits=hits,
        judge_ack_keys=terminal_judge_edit_ack_keys(feature_dir, gate_number, changed),
    )
    backend.set_wu(wu, "status", "blocked_human")
    flush_events(events_path, [evaluated, build_event(
        "human_escalation", wu.wu_id, {
            "reason": HALT_REASON_JUDGE_EDITING_TERMINAL,
            "gate": gate_number,
            "hits": hits,
            "message": message,
        })])
    commit_bookkeeping(
        [wu.file, events_path],
        f"chore(loop): {wu.wu_id} blocked (judge-editing terminal gate)"
        f"\n\nFeature: {feature_id}",
    )
    print(f"\n{message}")
    return True


def unplanned_contract_changes(
    wu: "WorkUnit", feature_dir: Path, gate_number: int,
) -> list:
    """The unplanned §3 changes of a `light` close that no operator
    acknowledgement names (FEAT-LOOP-2026-0272/T04, close-p). Empty under
    `full`, with no section, or when every unplanned change is acknowledged.
    Malformed bullets are not this function's concern: the closing guard
    refuses them before the halt is reached."""
    from .close_profile import effective_close_profile

    if effective_close_profile(feature_dir, gate_number).profile != "light":
        return []
    retro = Path(feature_dir) / RETROSPECTIVE_FILENAME
    if not retro.is_file():
        return []
    _, unplanned = contract_change_problems(
        retro.read_text(), plan_text_corpus(feature_dir))
    if not unplanned:
        return []
    fm, _ = read_frontmatter(wu.file)
    return unacknowledged_changes(unplanned, acknowledged_contract_changes(fm))


def halt_for_unplanned_contract_change(
    wu: "WorkUnit",
    backend: "Backend",
    feature_dir: Path,
    feature_id: str,
    gate_number: int,
    events_path: Path,
    changes: list,
    done_ids: "set | None" = None,
    *,
    attempts_charged: int = 0,
    pending_events: "list | None" = None,
) -> str:
    """Stop a `light` terminal close in front of the judge: `blocked_human`
    with a six-part escalation naming *changes*. Returns the message.

    Same seat shape as `stop_for_terminal_judge_edit`, entered after the
    closing guards pass. No attempt is consumed: `attempts` is left at
    *attempts_charged* (the attempts before this one). *pending_events* are the
    attempt loop's buffered events, flushed with the escalation.
    """
    message = escalate_unit(
        wu, gate_number, sorted(done_ids or ()), [],
        HALT_REASON_UNPLANNED_CONTRACT_CHANGE,
        resume_command_for(feature_id), resolve_max_attempts(wu, load_verification()),
        [], contract_changes=list(changes),
    )
    backend.set_wu(wu, "attempts", attempts_charged)
    backend.set_wu(wu, "status", "blocked_human")
    backend.set_wu(wu, "escalation_reason", HALT_REASON_UNPLANNED_CONTRACT_CHANGE)
    flush_events(events_path, [*(pending_events or []), build_event(
        "human_escalation", wu.wu_id, {
            "reason": HALT_REASON_UNPLANNED_CONTRACT_CHANGE,
            "gate": gate_number,
            "changes": list(changes),
            "message": message,
        })])
    commit_bookkeeping(
        [wu.file, events_path],
        f"chore(loop): {wu.wu_id} blocked_human (unplanned contract change, "
        f"no attempt charged)\n\nFeature: {feature_id}",
    )
    print(f"\n{message}")
    return message


def _should_report_budget_breach(plan: dict, gate: dict, feature_dir: Path) -> bool:
    """Run-loop predicate: sibling of `_should_halt_for_budget`, evaluated
    AFTER a work unit's outcome resolves rather than before the next dispatch.
    Catches the case the pre-dispatch check structurally cannot: an overrun
    incurred by a gate's own final work unit, where no subsequent dispatch
    exists to halt in front of. True when a budget is declared and the gate's
    spent total has reached or exceeded it. False otherwise (including no
    budget). Reports only — the caller decides whether/how to emit; this WU
    does not add a pre-dispatch refusal on projected cost (see PLAN.md)."""
    gate_file = feature_dir / gate["file"]
    budget = gate_budget_usd(gate_file)
    if budget is None:
        return False
    return gate_spent_usd(plan, gate, feature_dir) >= budget


def _report_post_dispatch_budget_breach_if_final(
    plan: dict, gate: dict, feature_dir: Path, gate_number: int,
    units: list, done_ids: set, wu, events_path: Path,
) -> None:
    """Call once a WU reaches ANY terminal outcome — `done` or
    `blocked_human` alike (#2174) — so the report fires whether the gate's
    last WU passes or spins out, not only on the all-`done` shape the
    original guard assumed. `wu` need not be in `done_ids`: a WU is this
    gate's last one to finish once every OTHER unit is already done.

    Must be called AFTER the caller's own `flush_events(events_path,
    wu_events)` for this WU's outcome — `gate_spent_usd` sums
    `attempt_outcome` events from `events.jsonl` on disk, so calling this
    before that flush undercounts by the finishing WU's own cost (#2174).
    """
    if not all(u.wu_id in done_ids or u.wu_id == wu.wu_id for u in units):
        return
    if not _should_report_budget_breach(plan, gate, feature_dir):
        return
    budget = gate_budget_usd(feature_dir / gate["file"])
    spent = gate_spent_usd(plan, gate, feature_dir)
    flush_events(events_path, [build_event(
        "human_escalation", wu.wu_id.split("/")[0], {
            "reason": "gate_budget_exceeded_post_dispatch",
            "gate": gate_number,
            "budget_usd": budget,
            "spent_usd": round(spent, 6),
            "final_wu_id": wu.wu_id,
        })])
    print(f"\nGate {gate_number} budget exceeded "
          f"(post-dispatch): spent ${spent:.4f} "
          f">= budget ${budget:.4f}. Reported after {wu.wu_id}.")


class BookkeepingCommitError(RuntimeError):
    """Raised when commit_bookkeeping's `git commit` is rejected (non-zero exit).

    Sibling of SquashCommitError (issue #51) for the driver's bookkeeping
    commits (gate status flips + events.jsonl audit). Before this, the
    bookkeeping commit used `check=True` and a pre-commit hook rejection escaped
    run()/main() as a bare CalledProcessError with git's stderr swallowed — an
    unhandled traceback. It now raises this readable error carrying git's
    stderr instead. Surfaced FEAT-2026-0024: a leak-scan FINDINGS line quoting
    `git@github.com` was captured into events.jsonl and re-tripped the hook on
    the awaiting_review bookkeeping commit (the address is now allowlisted; this
    guard remains so a genuine bookkeeping leak fails loud, not cryptic).
    """


#: Seconds to wait before each retry of a bookkeeping `git add` that git
#: refused on an index lock (#3890). A background `git gc --auto` after the
#: commits just before can hold the lock for a moment; a stale lock does not
#: clear, so the retries are few and short.
BOOKKEEPING_ADD_RETRY_DELAYS: "tuple[float, ...]" = (1.0, 3.0)


def _bookkeeping_add(paths: list) -> None:
    """`git add -f` *paths*, retrying an index lock; raise BookkeepingCommitError.

    A failed add used to escape as a bare CalledProcessError with git's
    stderr swallowed, crashing the driver before the terminal flips (#3890).
    """
    for delay in (*BOOKKEEPING_ADD_RETRY_DELAYS, None):
        try:
            git("add", "-f", *paths)
            return
        except subprocess.CalledProcessError as exc:
            stderr = (exc.stderr or "").strip()
            if delay is None or "index.lock" not in stderr:
                raise BookkeepingCommitError(
                    f"bookkeeping `git add` failed (exit {exc.returncode})"
                    f" for {', '.join(paths)}.\n"
                    f"--- git stderr ---\n{stderr}"
                ) from exc
            time.sleep(delay)


def commit_bookkeeping(paths: list, message: str) -> str | None:
    """Stage specific paths and create a chore(loop) bookkeeping commit.

    Used for state we want durable that is NOT part of a WU's squash commit:
    the WU's `blocked_human` status flip, the events.jsonl append for that
    block, the gate's `awaiting_review` status flip, and (on spinning) the
    per-attempt failure notes flushed out of memory.

    The bug this exists to prevent: writes to the working tree don't survive
    a subsequent `git reset --hard`. Status flips written but not committed
    silently revert. Anything that should persist must be committed.

    No-op if nothing to commit (path missing or no diff).
    """
    existing = [str(p) for p in paths if Path(p).exists()]
    if not existing:
        return None
    # -f: caller curates the path list (driver-managed bookkeeping state); some
    # paths intentionally live under `.specfuse/**/work/` which the scaffold
    # gitignores. Force-add bypasses the ignore for these known paths only.
    _bookkeeping_add(existing)
    if not git("status", "--porcelain"):
        return None  # all paths were already in their committed state
    # --no-verify: internal driver commits belong to the `--all` scan trust
    # context (denylist + gitleaks), NOT the human-oriented structural
    # pre-commit hook (issue #156). The structural regexes are deliberately
    # excluded from `--all` as too noisy for agent-authored / fixture-heavy
    # content; running them on the driver's own commits produces false-positive
    # blocks. `leak_scan.py --all` + the pre-push/PR surfaces remain the gates.
    res = subprocess.run(
        ["git", "commit", "--no-verify", "-m", message],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise BookkeepingCommitError(
            f"bookkeeping commit was rejected (exit {res.returncode}) — "
            f"usually a pre-commit hook rejecting the staged bookkeeping state.\n"
            f"--- git stderr ---\n{res.stderr.strip()}\n"
            f"--- git stdout ---\n{res.stdout.strip()}"
        )
    return git("rev-parse", "HEAD")


def _prune_emptied_dirs(root: Path, deleted: Path) -> None:
    """Remove *deleted*'s parent directories that its deletion left empty.

    Walks up from the deleted file's directory and stops at the first one
    that still holds anything, or at *root*, which is never removed. A
    directory that still holds a tracked file, a file the operator had before
    dispatch, or a kept ignored path is not empty, so it stays (#3679).
    """
    parent = deleted.parent
    while parent != root and root in parent.parents:
        try:
            parent.rmdir()
        except OSError:
            return
        parent = parent.parent


def _clean_attempt_untracked(
    untracked_before: "set[str] | frozenset[str]", events_path: Path,
) -> None:
    """Delete untracked files that appeared since the *untracked_before* snapshot.

    Helper for `reset_preserving_events`; see its docstring for why. Each
    directory a deletion leaves empty is removed too (`_prune_emptied_dirs`,
    #3679): git does not track directories, but a gate that scans for ones it
    does not expect does, and an attempt's leftover empty folder failed the
    baseline probe and was blamed on the integration branch.

    Never deletes: paths in *untracked_before* (the operator's, per #150),
    *events_path* (driver-managed, and untracked on a fresh branch), any file
    whose basename matches `criteria_state.CRITERIA_FILENAME_RE`
    (driver-managed per-criterion close state — FEAT-2026-0056/T05), or
    gitignored paths (`untracked_paths` honors .gitignore, so a feature's
    `work/` scratch dir never enters the delete set).

    Best-effort: any git or filesystem error is swallowed. A failure to clean
    reverts to the old leftover behavior, which must not crash the run.
    """
    try:
        root = Path(git("rev-parse", "--show-toplevel"))
        candidates = untracked_paths() - set(untracked_before)
    except (subprocess.CalledProcessError, OSError):
        return
    try:
        keep = events_path.resolve()
    except OSError:
        keep = None
    for rel in sorted(candidates):
        target = root / rel
        try:
            if keep is not None and target.resolve() == keep:
                continue
            if criteria_state.CRITERIA_FILENAME_RE.match(target.name):
                continue
            if target.is_file() or target.is_symlink():
                target.unlink()
                _prune_emptied_dirs(root, target)
        except OSError:
            continue


#: Ignored path prefixes the attempt-ignored clean never deletes. `work/` holds
#: the per-attempt verify-output notes `persist_attempt_notes` writes (#168) --
#: gitignored, and written AFTER the reset, so at the next attempt's reset they
#: look exactly like the build output this clean exists to remove. The snapshot
#: is taken once per WU rather than per attempt, so without this keep-list
#: attempt 2 would delete attempt 1's evidence.
IGNORED_CLEAN_KEEP_PREFIXES = ("work/", ".specfuse/")


def _clean_attempt_ignored(
    ignored_before: "set[str] | frozenset[str]", events_path: Path,
) -> None:
    """Delete gitignored files that appeared since the *ignored_before* snapshot.

    Defect 1 of #3330. `_clean_attempt_untracked` above deliberately leaves
    ignored paths alone, and that carve-out is load-bearing -- the driver's own
    gitignored `work/` notes have to survive the reset. But it also leaves the
    failed attempt's build output on disk, and the baseline attribution probe
    then runs against it: in the reported incident a unit's own generated files
    failed the probe, and the driver concluded the failure predated the feature
    and halted a green branch.

    Only files that appeared SINCE the snapshot are removed, which is what makes
    this safe for the expensive case raised on #3371: a build cache present at
    dispatch is in the snapshot and is never touched. Only what this attempt
    produced goes.

    Never deletes: paths in *ignored_before*, anything under
    `IGNORED_CLEAN_KEEP_PREFIXES`, *events_path*, or a per-criterion close-state
    file -- the same exclusions its untracked twin honours.

    Best-effort: any git or filesystem error is swallowed, reverting to the old
    leftover behaviour rather than crashing the run.
    """
    try:
        root = Path(git("rev-parse", "--show-toplevel"))
        candidates = ignored_paths() - set(ignored_before)
    except (subprocess.CalledProcessError, OSError):
        return
    try:
        keep = events_path.resolve()
    except OSError:
        keep = None
    for rel in sorted(candidates):
        if any(rel.startswith(p) or f"/{p}" in rel
               for p in IGNORED_CLEAN_KEEP_PREFIXES):
            continue
        target = root / rel
        try:
            if keep is not None and target.resolve() == keep:
                continue
            if criteria_state.CRITERIA_FILENAME_RE.match(target.name):
                continue
            if target.is_file() or target.is_symlink():
                target.unlink()
                _prune_emptied_dirs(root, target)
        except OSError:
            continue


def reset_preserving_events(
    head_before: str,
    events_path: Path,
    untracked_before: "set[str] | frozenset[str] | None" = None,
    ignored_before: "set[str] | frozenset[str] | None" = None,
) -> None:
    """`git reset --hard <head_before>` without losing events.jsonl content.

    The hard-reset is the methodology's "wipe agent's edits before we write our
    bookkeeping" move. But events.jsonl can carry flushed-but-not-yet-committed
    entries from a PRIOR WU whose flush happened after its squash commit (the
    passed path flushes events AFTER the squash). Those entries sit on disk
    waiting for the NEXT WU's `commit_bookkeeping` to capture them. A bare
    `git reset --hard` between WUs rolls events.jsonl back to its last-
    committed state, silently dropping the prior WU's lifecycle events.

    Surfaced FEAT-2026-0015/T02 (commits 52a176a / 74d1911): T02 ran clean,
    its task_started + task_completed events were flushed post-squash, then
    T03 blocked → bare hard-reset wiped them. Same loss recurred when T02H
    completed clean and T03 was re-armed.

    This helper:
      1. Reads events.jsonl content (if any) into memory.
      2. Performs the hard-reset (drops the agent's working-tree edits).
      3. Writes the preserved events.jsonl back to disk.

    Subsequent `flush_events` calls then append to the preserved content;
    `commit_bookkeeping` captures the full history.

    `untracked_before` (#162) is the per-WU untracked snapshot taken at
    dispatch. When supplied, untracked files that appeared SINCE it are
    deleted after the reset. A hard reset rolls back tracked content but
    leaves untracked files on disk, and the snapshot is taken once per WU
    (outside the attempt loop) — so without this, attempt 1's new files
    survive into attempt 2, where they are indistinguishable from attempt 2's
    own work: `verify_files_changed` passes them and `squash_commit` commits
    them, letting an attempt pass on its predecessor's leftovers.

    Absence is inert BY DESIGN. An empty set would read as "the operator had
    nothing untracked" and delete the entire untracked working tree; `None`
    means "no snapshot available, do not clean" and preserves the pre-#162
    behavior for callers that cannot supply one.

    `ignored_before` (#3330 defect 1) does the same for GITIGNORED paths, and
    is supplied by the one call site whose reset is followed by the baseline
    attribution probe. Same inert-on-`None` contract. It is not passed on every
    reset: the listing it diffs walks ignored trees, which is cheap beside the
    gate-set run the probe performs and not worth paying where nothing probes.
    """
    saved = events_path.read_text() if events_path.is_file() else None
    git("reset", "--hard", head_before)
    if saved is not None:
        events_path.write_text(saved)
    if untracked_before is not None:
        _clean_attempt_untracked(untracked_before, events_path)
    if ignored_before is not None:
        _clean_attempt_ignored(ignored_before, events_path)


def attempt_work_ref(wu_id: str, attempt: int) -> str:
    """Where `save_attempt_work` keeps a blocked attempt's tree (#3657)."""
    return f"refs/specfuse/attempts/{wu_id}/{attempt}"


def save_attempt_work(head_before: str, ref: str, paths: list,
                      message: str) -> bool:
    """Commit *paths* as they stand on disk to *ref*, parented on *head_before*.

    Runs before the `reset --hard` that ends a blocked attempt (#3657). That
    reset discards everything the session wrote, and a session that blocks
    after doing real work usually says its changes are "in the working tree"
    for the operator. This keeps them: `git diff <head_before> <ref>` shows
    the work and `git diff <head_before> <ref> | git apply` puts it back.

    Git reads and writes a scratch index, so the real index, HEAD and the
    working tree are untouched. Returns False, saving nothing, when there is
    nothing to save or git fails: losing the copy must never stop the
    escalation it is attached to.
    """
    if not paths:
        return False
    try:
        with tempfile.TemporaryDirectory() as tmp:
            env = {**os.environ, "GIT_INDEX_FILE": str(Path(tmp) / "index")}

            def _git(*args: str) -> str:
                return subprocess.run(
                    ["git", "--literal-pathspecs", *args], capture_output=True,
                    text=True, check=True, env=env).stdout.strip()

            _git("read-tree", head_before)
            _git("add", "-A", "--", *paths)
            tree = _git("write-tree")
            commit = _git("commit-tree", tree, "-p", head_before, "-m", message)
        git("update-ref", ref, commit)
    except (OSError, subprocess.CalledProcessError):
        return False
    return True


def settle_tree_before_escalation(
    wu_id: str, attempt: int, head_before: str, events_path: Path,
    wu_file: Path,
    untracked_before: "set[str] | frozenset[str] | None" = None,
) -> "str | None":
    """Save and reset a tree a unit is escalating on; return the saved ref.

    A guard refusal keeps the attempt's tree for the next attempt to repair
    (FEAT-2026-0103), and a convergent unit keeps its best tree (#2650). When
    the unit then escalates without another attempt -- a repeated refusal,
    attempt exhaustion, a convergence plateau -- that tree was left in place
    and the next unit the run dispatched started on top of it, so its squash
    swept the stuck unit's edits in under its own message (#3850).

    Ends those escalations the way the `blocked` branch does (#3657): keep
    the edits under `attempt_work_ref`, then `reset_preserving_events` to the
    dispatch commit. A tree with nothing outside the driver's own bookkeeping
    is left alone and returns None, as does a save git refuses (the reset
    still happens: losing the copy must never leave the tree dirty).
    """
    touched = [
        p for p in git_diff_names(head_before, "HEAD", worktree=True,
                                  exclude=(wu_file, events_path))
        if p not in (untracked_before or ())]
    if not touched:
        return None
    ref = attempt_work_ref(wu_id, attempt)
    saved = save_attempt_work(
        head_before, ref, touched,
        f"{wu_id} attempt {attempt} (escalated)\n\n"
        f"Saved by the loop driver before its reset.")
    reset_preserving_events(head_before, events_path,
                            untracked_before=untracked_before)
    return ref if saved else None


def saved_work_sentence(head_before: str, ref: str) -> str:
    """The escalation sentence that tells the operator where the work went."""
    return (f"\n\nThe attempt's work was saved before the reset: "
            f"`git diff {head_before[:12]} {ref}` shows it, and "
            f"`git diff {head_before[:12]} {ref} | git apply` puts it back.")


def retain_tree_after_refusal(
    head_before: str, events_path: Path,
    untracked_before: "set[str] | frozenset[str] | None" = None,
) -> str:
    """`git reset --mixed <head_before>` — uncommit the squash, keep the tree.

    Counterpart to `reset_preserving_events` for a bookkeeping-guard refusal
    (FEAT-2026-0103): `--mixed` moves HEAD and the index back to
    *head_before* but never touches the working tree, so unlike the `--hard`
    reset above, events.jsonl and every file the attempt wrote are already
    exactly where they need to end up — nothing to read back and rewrite.

    The reset leaves the files the attempt created untracked again, which a
    later dispatch's `untracked_paths` snapshot would read as operator WIP —
    on a re-arm, `squash_commit` then dropped the unit's own new files and
    every new `produces:` path failed `produces_not_in_diff` (#3538). So the
    paths that appeared since *untracked_before* are marked intent-to-add
    (`git add -N`): still uncommitted, no longer untracked. `None` means no
    snapshot, and marks nothing, as `reset_preserving_events` does.

    Returns the retained diff via `capture_working_tree_diff` so the caller
    can fold it into the note the next attempt sees. It is captured before
    the intent-to-add, so the note is the same either way.
    """
    git("reset", "--mixed", head_before)
    diff = capture_working_tree_diff(head_before)
    if untracked_before is not None:
        created = sorted(untracked_paths() - set(untracked_before))
        if created:
            git("add", "-N", "--", *created)
    return diff


def _resolve_guard_refusal_tree(
    cfg: dict, head_before: str, events_path: Path,
    untracked_before, note: str, failure_class: "str | None" = None,
    verification_ran: bool = True,
) -> "tuple[str, bool]":
    """Shared retain-or-reset decision for the four bookkeeping-guard sites.

    Returns (note, tree_retained) — note is built by
    `compose_guard_repair_note`, which leads with *note* (the guard's
    complaint), then the retained/discarded framing and mechanical remedy,
    then the retained diff last when the tree was kept.
    """
    if resolve_retain_on_guard_refusal(cfg):
        diff = retain_tree_after_refusal(head_before, events_path,
                                         untracked_before=untracked_before)
        return compose_guard_repair_note(
            failure_class, note, diff, True, verification_ran), True
    reset_preserving_events(head_before, events_path,
                            untracked_before=untracked_before)
    return compose_guard_repair_note(
        failure_class, note, None, False, verification_ran), False


def apply_diff(diff_text: str) -> bool:
    """Replay *diff_text* onto the working tree; True when it applied.

    Used to restore the best tree a convergent unit reached after a later
    attempt regressed (#2650). Best-effort by design: a diff that will not
    apply must leave the caller on the clean base it just reset to rather
    than on a half-applied tree, so `--index` is deliberately not used and a
    failure is reported rather than raised.

    Note the diff was captured with a `max_chars` cap, so a very large
    changeset may have been truncated and will fail to apply here — the
    caller falls back to the reset tree and says so.
    """
    if not diff_text.strip():
        return False
    try:
        proc = subprocess.run(
            ["git", "apply", "--whitespace=nowarn", "-"],
            input=diff_text, text=True, capture_output=True, check=False,
        )
    except Exception:  # noqa: BLE001 - restoring is best-effort, never fatal
        return False
    return proc.returncode == 0


def _untracked_file_blocks(max_chars: int) -> str:
    """Render files the attempt CREATED as diff-shaped blocks, capped (#3249).

    `git diff` only reports tracked content, so a file that did not exist at
    `head_before` has nothing to diff against and never reached the attempt
    note. FEAT-2026-0100/T03 spun twice against six failures in a new test
    module that the note did not contain — the operator had to guess.

    `--exclude-standard` honours .gitignore, which keeps `work/` out: folding
    the notes directory into a note would nest each attempt's evidence inside
    the next one's. Binary files are named but not inlined.

    Best-effort like its caller: any git error yields "".
    """
    try:
        raw = subprocess.run(
            ["git", "ls-files", "--others", "--exclude-standard", "-z"],
            capture_output=True, text=True, check=True,
        ).stdout
    except (subprocess.CalledProcessError, OSError):
        return ""
    blocks: list[str] = []
    used = 0
    for path in filter(None, raw.split("\0")):
        if used >= max_chars:
            blocks.append("… (further created files omitted)\n")
            break
        header = f"--- /dev/null\n+++ b/{path}\n"
        try:
            data = Path(path).read_bytes()
        except OSError:
            continue
        if b"\x00" in data:
            body = f"(binary file, {len(data)} bytes - content omitted)\n"
        else:
            text = data.decode("utf-8", errors="replace")
            # `+` prefix so the block reads as the new-file hunk it stands for.
            body = "".join(f"+{line}\n" for line in text.splitlines())
            room = max_chars - used - len(header)
            if len(body) > room:
                body = body[:max(room, 0)] + "\n… (file truncated)\n"
        block = header + body
        blocks.append(block)
        used += len(block)
    return "".join(blocks)


#: The driver appends phase events to a feature's log while an attempt runs
#: (FEAT-LOOP-2026-0252). A captured attempt diff leaves those logs out: the
#: lines are not the agent's work, and replaying their hunk over the preserved
#: log (`apply_diff`) would not apply.
_DRIVER_EVENT_LOGS_EXCLUDE = (
    f":(top,exclude,glob){FEATURES_DIR.as_posix()}/*/events.jsonl")


def capture_working_tree_diff(head_before: str, max_chars: int = 20000) -> str:
    """Return the working tree's departure from `head_before`, capped.

    Folded into a failing attempt's evidence note BEFORE the per-attempt
    `git reset --hard` discards the rejected work, so a blocked WU stays
    diagnosable — a human (or /gate-status) can see the diff that was rolled
    back, not just a truncated failure excerpt (#168).

    Covers tracked changes via `git diff` AND files the attempt created, which
    `git diff` cannot see (#3249). Created files get a reserved share of the
    budget rather than whatever a concatenation leaves over: truncating the
    combined text would let a large tracked diff consume everything and drop
    the new file again, on exactly the large attempts where diagnosis is
    hardest.

    Best-effort: returns "" on any git error or a clean tree. Truncated to
    max_chars so a large refactor's diff cannot bloat the committed note.
    """
    try:
        out = subprocess.run(
            ["git", "diff", head_before, "--", ":(top)",
             _DRIVER_EVENT_LOGS_EXCLUDE],
            capture_output=True, text=True, check=True,
        ).stdout
    except (subprocess.CalledProcessError, OSError):
        return ""
    created = _untracked_file_blocks(max_chars // 2)
    budget = max_chars - len(created)
    if len(out) > budget:
        out = out[:max(budget, 0)] + "\n… (diff truncated)\n"
    return out + created


def persist_attempt_notes(
    work_dir: Path, wu_id: str, attempt_notes: "list[tuple[int, str]]",
) -> "list[Path]":
    """Write buffered per-attempt evidence to work/<wu>/attempt-N.md.

    Extracted so both escalation paths persist evidence the same way: the
    exhausted-attempts `for-else` and the early `spinning_signature_repeat`
    halt. Previously only the former wrote notes, so a signature-repeat block
    left nothing on disk to diagnose (#168). Returns the written paths for
    inclusion in the escalation commit. `work/` is gitignored, so the explicit
    `git add` in commit_bookkeeping is what tracks these.

    A re-planned attempt buffers TWICE under the same attempt number — the
    failure evidence that triggered the re-plan, then the re-plan turn's own
    transcript — and both used to land on the same `attempt-N.md` path, the
    second write clobbering the first (#3341). The two callers that buffer
    this way are correct and stay untouched; this function is the only place
    that knows a collision happened, so it is the only place that can name
    around it. The first write for a given attempt keeps the unchanged
    `attempt-N.md` name; a later collision on the same attempt number is a
    re-plan transcript (the only thing that ever buffers twice) and gets
    `attempt-N-replan.md`, so a WU that never re-plans sees no name change.
    """
    wu_key = wu_id.replace("/", "_")
    paths: list[Path] = []
    seen_attempts: set[int] = set()
    for atmpt, evidence in attempt_notes:
        if atmpt in seen_attempts:
            p = work_dir / wu_key / f"attempt-{atmpt}-replan.md"
        else:
            p = work_dir / wu_key / f"attempt-{atmpt}.md"
            seen_attempts.add(atmpt)
        p.parent.mkdir(parents=True, exist_ok=True)
        # Terminate the last line. A note without one counts 0 under `wc -l`,
        # which is how #1412 came to be reported as a 0-byte file when it
        # actually carried 43 bytes. Empty evidence still writes empty: a
        # newline-only file would signal that evidence exists when none does.
        if evidence and not evidence.endswith("\n"):
            evidence += "\n"
        p.write_text(evidence)
        paths.append(p)
    return paths


#: Most changed paths a guard-refusal retry note lists before counting the rest.
CHANGED_PATHS_NOTE_CAP = 20


def format_changed_paths(wu: "WorkUnit", changed: list,
                         tree_before: "AttemptStart | None" = None) -> str:
    """The retry-note listing of what a refused attempt changed
    (FEAT-LOOP-2026-0251/T03).

    *changed* is the diff the guard judged. The driver's own bookkeeping (the
    unit's file, `events.jsonl`, the progress note) is left out, as
    `assert_implementation_touched_files` leaves it out: the driver writes it
    on every attempt, so listing it would hide that the agent changed nothing.

    Those files are matched by full path, in the unit's feature folder, so
    an agent's own `docs/events.jsonl` or `PROGRESS.md` elsewhere is still
    listed (#3618).

    *tree_before* is the attempt-start snapshot (`snapshot_dirty_tree`): paths
    a kept earlier attempt left, unchanged since, are not this attempt's and
    are left out (#3612).
    """
    feature_dir = Path(wu.file).parent
    bookkeeping = {
        Path(os.path.relpath(f)).as_posix() if Path(f).is_absolute()
        else Path(f).as_posix()
        for f in (wu.file, feature_dir / "events.jsonl",
                  feature_dir / PROGRESS_FILENAME)
    }
    # The unit's kept RESULT blocks (#3684), matched under this feature's own
    # work/ so an agent's file of the same shape elsewhere is still listed.
    work_prefix = (Path(os.path.relpath(feature_dir)) if feature_dir.is_absolute()
                   else feature_dir).as_posix() + "/work"
    paths = [
        t for t in attempt_own_paths(changed, tree_before)
        if Path(t).as_posix() not in bookkeeping
        and not (Path(t).as_posix().startswith(f"{work_prefix}/")
                 and RESULT_NOTE_RE.search(Path(t).as_posix()))
    ]
    if not paths:
        return "(none — this attempt changed no files)"
    lines = [f"- `{p}`" for p in paths[:CHANGED_PATHS_NOTE_CAP]]
    rest = len(paths) - CHANGED_PATHS_NOTE_CAP
    if rest > 0:
        lines.append(f"- … and {rest} more")
    return "\n".join(lines)


def format_deliverable_missing_note(
    wu: "WorkUnit", summary: str, touched: "list | None", attempt: int,
    tree_before: "AttemptStart | None" = None,
) -> str:
    """Compose the attempt note for a deliverable-presence refusal (#1412).

    The presence gate fires BEFORE verification, so there is no verify output
    to write — which is why this branch used to buffer only
    ``assert_declared_deliverables``' one-line summary. That single line is
    the same string the retry prompt already prints, so the artifact set said
    nothing the next attempt did not already know: not which of several
    declared paths landed, not what the attempt actually wrote instead. A
    real run spent $3.88 over three attempts, each reaching the same wall,
    with none of that recorded.

    Renders what IS knowable at the refusal: every declared ``produces:``
    entry marked present or absent as measured on disk, and the paths the
    attempt changed (`format_changed_paths` over the diff the guard judged,
    measured before the reset). An empty list is stated explicitly — "the
    agent wrote nothing" is evidence, and the reported run's third attempt
    was exactly that. *touched* is None when git could not name the diff.

    The issue also asked for ``git status --porcelain``. At this point the
    attempt's work is already squashed, so the working tree is clean and the
    porcelain output would be empty; *touched* is the meaningful equivalent
    and is what this renders instead.
    """
    lines = [
        f"# Deliverable-presence refusal — attempt {attempt}",
        "",
        f"`{wu.wu_id}` was refused by `assert_declared_deliverables`:",
        "",
        f"    {summary}",
        "",
        "## Declared `produces:` vs what is on disk",
        "",
    ]
    if not wu.produces:
        lines.append("(none declared)")
    for raw in wu.produces or []:
        path = str(raw)
        p = Path(path)
        if produces_is_glob(path):
            matches = [
                # recursive=True or `**` collapses to a single `*`, matches one
                # level, yields directories, and the is_file() filter drops them
                # all -- a WU that produced everything is refused (#1744).
                m for m in glob.glob(produces_glob_pattern(path), recursive=True)
                if Path(m).is_file() and Path(m).stat().st_size > 0
            ]
            state = (
                f"PRESENT — {len(matches)} non-empty match(es)" if matches
                else "ABSENT — glob matched no existing non-empty file"
            )
        elif not p.exists():
            state = "ABSENT — no such file"
        elif p.stat().st_size == 0:
            state = "ABSENT — exists but is empty (0 bytes)"
        else:
            state = f"PRESENT — {p.stat().st_size} bytes"
        lines.append(f"- `{path}` — {state}")
    lines += ["", "## Files this attempt touched", ""]
    lines.append(
        "(unknown — git could not name this attempt's diff)"
        if touched is None else format_changed_paths(wu, touched, tree_before))
    lines.append("")
    return "\n".join(lines)


def format_driver_staleness_warning(
    wu_id: str, driver_paths: list,
    pinned_tree: "str | None" = None, next_pin_tree: "str | None" = None,
) -> str:
    """Render the driver-editing staleness warning for `wu_id`, or "" if
    `driver_paths` is empty (FEAT-2026-0075/T02).

    Python caches `specfuse.loop.loop` in `sys.modules` at first import, so a
    work unit that edits the driver changes nothing for anything this same
    process dispatches next — including a close armed to verify it. The
    message names the offending unit and every path it touched, and states
    the required remedy explicitly rather than leaving the reader to infer it.

    `pinned_tree` is `os.environ[PINNED_BUILD_ENV_VAR]` when this process is
    running a pinned build (FEAT-2026-0109/T09): that process's halt is
    retired, so the unpinned wording above — which tells the operator to
    stop and restart — would be false. When set, the message instead names
    the pin's tree, the tree the edit takes effect in (`next_pin_tree`), and
    states plainly that this process keeps dispatching against its own
    pinned snapshot. `pinned_tree=None` reproduces the unpinned text
    byte-for-byte (`UnpinnedRunStillHalts`).
    """
    if not driver_paths:
        return ""
    paths = ", ".join(driver_paths)
    if pinned_tree:
        return (
            f"DRIVER EDIT RECORDED (pinned build {pinned_tree}): {wu_id} "
            f"edited the driver itself ({paths}). This process is executing "
            f"a pinned build materialized at tree {pinned_tree}, not the "
            f"working tree, so this edit does not change what this process "
            f"runs. It takes effect in the next pinned build, at tree "
            f"{next_pin_tree}. This process continues dispatching against "
            f"its own pinned snapshot; no restart is required."
        )
    return (
        f"STALE DRIVER PROCESS: {wu_id} edited the driver itself ({paths}). "
        f"This process cached the pre-edit versions of those modules at "
        f"import time, so every work unit dispatched next in this process — "
        f"including any close — will execute the OLD code, not what {wu_id} "
        f"just wrote. A fresh driver process is required before any close "
        f"can verify this change: stop this driver now and start a new one "
        f"before dispatching the next work unit."
    )


def gate_driver_edits_from_events(feature_dir: Path, gate_number: int) -> list:
    """Driver edits recorded for *gate_number* by earlier driver processes (#1039).

    `driver_edits` is per-process, and a driver-editing unit that is not the
    gate's last halts the run (FEAT-2026-0075/T05) — so the process that
    reaches gate completion is a fresh one whose list is empty, and the
    gate-end summary and event T03 built could fire only when the editing
    unit happened to be last. The halt already writes a durable
    `driver_staleness_detected` event with `halted: true`, `wu_id` and
    `driver_paths` for the gate; read those back so the summary at
    completion names every edit the gate made, whichever process made it.

    Returns `[(wu_id, driver_paths), ...]` in event order, one entry per
    unit. Never raises: a missing or unreadable events file yields `[]`.
    """
    events_path = feature_dir / "events.jsonl"
    if not events_path.exists():
        return []
    edits: list = []
    seen: set = set()
    try:
        for line in events_path.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("event_type") != "driver_staleness_detected":
                continue
            payload = event.get("payload") or {}
            if not payload.get("halted") or payload.get("gate") != gate_number:
                continue
            wu_id = payload.get("wu_id")
            paths = payload.get("driver_paths") or []
            if isinstance(wu_id, str) and wu_id not in seen:
                seen.add(wu_id)
                edits.append((wu_id, list(paths)))
    except OSError:
        return []
    return edits


def merge_gate_driver_edits(process_edits: list, recorded_edits: list) -> list:
    """Union of this process's edits and the ones earlier processes recorded,
    recorded first (they happened first), deduplicated by unit id."""
    merged: list = []
    seen: set = set()
    for wu_id, paths in [*recorded_edits, *process_edits]:
        if wu_id in seen:
            continue
        seen.add(wu_id)
        merged.append((wu_id, list(paths)))
    return merged


def format_driver_staleness_summary(
    edits: list, dispatched_after: list,
    pinned_tree: "str | None" = None, next_pin_tree: "str | None" = None,
) -> str:
    """Render the gate-completion staleness summary (FEAT-2026-0075/T03).

    `edits` is `[(wu_id, driver_paths), ...]` for units that edited the
    driver in this gate, in dispatch order. `dispatched_after` is the IDs of
    units this same process dispatched after the earliest of those edits —
    each executed the pre-edit module, per
    `[FEAT-2026-0057/G1-CLOSE/driver-edits-need-a-restart]` rule (b). This is
    the gate-end counterpart to `format_driver_staleness_warning` (T02) — it
    does not replace the immediate warning, it is what a close reads instead
    of reconstructing the fact from `ps` output and `started_at` timestamps.
    Returns "" when `edits` is empty so a gate with no driver-editing unit
    stays silent.

    `pinned_tree` carries the same meaning as in
    `format_driver_staleness_warning` (FEAT-2026-0109/T09): this gate closed
    in a process running a pinned build, so nothing here was ever untrusted,
    and the summary says so instead of repeating the unpinned "a fresh
    driver process is required" line. `pinned_tree=None` reproduces the
    unpinned text byte-for-byte.
    """
    if not edits:
        return ""
    if pinned_tree:
        lines = ["DRIVER EDITS RECORDED (gate summary, pinned build "
                  f"{pinned_tree}):"]
        for wu_id, paths in edits:
            lines.append(f"  - {wu_id} edited the driver: {', '.join(paths)}")
        affected = ", ".join(dispatched_after) if dispatched_after else "(none)"
        lines.append(
            f"  This process executed the pinned build at tree "
            f"{pinned_tree}, not the working tree, so the edit(s) above "
            f"took effect in the next pinned build (tree {next_pin_tree}), "
            f"not this one. Dispatched after the edit above in this same "
            f"process: {affected} — each executed against this process's "
            f"own pinned snapshot, which is what a pinned run is for. No "
            f"restart was required."
        )
        return "\n".join(lines)
    lines = ["STALE DRIVER PROCESS (gate summary):"]
    for wu_id, paths in edits:
        lines.append(f"  - {wu_id} edited the driver: {', '.join(paths)}")
    if dispatched_after:
        affected = ", ".join(dispatched_after)
        lines.append(
            f"  Dispatched after the edit above in this same process: "
            f"{affected} — each executed the pre-edit module(s), not what "
            f"the edit(s) wrote. A fresh driver process is required before "
            f"any of these can be trusted as a verification of the change."
        )
    return "\n".join(lines)


def format_driver_restart_halt(
    wu_id: str, driver_paths: list, remaining_wu_ids: list, resume_command: str,
) -> str:
    """Render the sanctioned driver-restart halt message, or "" if
    `driver_paths` is empty (FEAT-2026-0075/T05) — the same empty-input
    contract as `format_driver_staleness_warning`.

    Unlike the T02/T03 formatters, which only print, this message accompanies
    a run that actually stopped: it names the offending unit and its edited
    paths, states plainly that this process cannot execute what was just
    written, lists every work unit left `pending` in the gate, and gives the
    exact command the operator runs to resume — omitting it would send the
    reader back to the source to reconstruct it by hand.
    """
    if not driver_paths:
        return ""
    paths = ", ".join(driver_paths)
    remaining = ", ".join(remaining_wu_ids) if remaining_wu_ids else "(none)"
    return (
        f"DRIVER RESTART REQUIRED: {wu_id} edited the driver itself "
        f"({paths}). This process cached the pre-edit versions of those "
        f"modules at import time and cannot execute the edited modules, so "
        f"it has halted rather than dispatch into a process that cannot "
        f"observe its own change. Work unit(s) left pending in this gate: "
        f"{remaining}. Start a fresh driver process and resume with:\n"
        f"  {resume_command}"
    )


class SquashCommitError(RuntimeError):
    """Raised when squash_commit's `git commit` is rejected (non-zero exit).

    The usual cause is a pre-commit hook (e.g. the leak-scan hook) rejecting the
    squash. The message carries git's stderr/stdout — which `capture_output`
    would otherwise swallow — so the caller can record an actionable failure
    note instead of crashing on a bare CalledProcessError. See issue #51.
    """


def squash_commit(
    wu: WorkUnit,
    head_before: str,
    untracked_before: "set[str] | frozenset[str]" = frozenset(),
    extra_paths: "tuple | list" = (),
) -> str | None:
    """Squash the WU's work into one commit; return its sha, or None if nothing.

    `extra_paths` are driver notes under the gitignored `work/` (a passing
    attempt's kept RESULT block, #3684): force-added only once the unit has a
    change of its own to commit, so they never make a commit by themselves.

    `untracked_before` is the set of untracked paths captured immediately before
    this WU was dispatched (see `untracked_paths`). Those are the operator's —
    scratch notes, another harness's config, a local script — and are unstaged
    after `add -A` so they are not absorbed into the WU's commit (#150). Files
    the run itself created are still committed: the distinction is "did this
    dispatch create it", not "is it tracked".

    Callers that omit the snapshot keep the legacy stage-everything behavior.
    """
    if git("rev-parse", "HEAD") != head_before:
        git("reset", "--soft", head_before)  # fold away any commits the agent made
    if not git("status", "--porcelain"):
        return None
    git("add", "-A")
    if untracked_before:
        # Unstage the operator's pre-existing untracked files. Paths the agent
        # deleted during dispatch are skipped — `git reset -- <missing>` is fine,
        # but pathspec-matching nothing errors on some git versions.
        stale = sorted(p for p in untracked_before if Path(p).exists())
        if stale:
            git("reset", "-q", "--", *stale)
        # `add -A` may have had nothing else to stage: a WU whose only tree
        # change was the operator's WIP must not manufacture a commit from it.
        if not git("diff", "--cached", "--name-only"):
            return None
    for extra in extra_paths:
        if Path(extra).exists():
            git("add", "-f", "--", str(extra))
    msg = f"feat: {wu.title}\n\nFeature: {wu.wu_id}"
    # --no-verify: see commit_bookkeeping — the driver's WU squashes are gated
    # by `leak_scan.py --all` + CI, not the human-oriented structural pre-commit
    # hook (issue #156). Without this, an agent-authored fixture token the
    # structural scan flags (but `--all` allowlists) rejects the squash and the
    # driver blocks `spinning_detected` after 3 retries.
    res = subprocess.run(
        ["git", "commit", "--no-verify", "-m", msg],
        capture_output=True, text=True, check=False,
    )
    if res.returncode != 0:
        raise SquashCommitError(
            f"git commit for {wu.wu_id} was rejected (exit {res.returncode}) — "
            f"usually a pre-commit hook rejecting the squash.\n"
            f"--- git stderr ---\n{res.stderr.strip()}\n"
            f"--- git stdout ---\n{res.stdout.strip()}"
        )
    return git("rev-parse", "HEAD")


# --------------------------------------------------------------------------- #
# Dispatch + verification                                                     #
# --------------------------------------------------------------------------- #

PROMPT_PREAMBLE = """\
You are executing a single Specfuse work unit. The binding rules are already in \
your context through .claude/CLAUDE.md; read a further file under .specfuse/rules/ \
only when your unit body names it. Do NOT run any git command — the driver owns all commits \
and bookkeeping. Edit files only. Verification is tiered: before you report, run \
only the per-attempt (narrow) tier yourself — your unit type's gate set in \
.specfuse/verification.yml minus every gate declaring `tier: broad` or `tier: close`, with the \
`tests` gate run through its `narrow_command`. Its test selection is `produces:` \
∪ `runs_tests:` ∪ the gate's `changed_path_map` ∪ `always`: run \
`specfuse run --show-narrow <WU-ID>` and execute what it prints. Do NOT run the full test suite, coverage, or any `tier: broad` or `tier: close` \
gate: the driver re-runs the narrow tier as this attempt's exit oracle, runs \
the full set once per gate and runs the close suite once before a terminal close. Only when the `tests` gate declares no \
`narrow_command`, or the selection falls back to the full command (it prints \
that command with a NOTE), run the full `tests` \
command — exactly once, at the end. End your turn with the RESULT block defined in \
.specfuse/rules/result-contract.md; report honestly.
"""

CAVEMAN_DIRECTIVE = """\
## Output terseness directive
Drop articles (a/an/the), filler words (just/really/basically/actually/simply), \
pleasantries (sure/certainly/of course/happy to), and hedging. \
Avoid prose narration between tool calls. \
Omit any end-of-turn summary. \
Write code blocks and the fenced RESULT block normally — do not abbreviate them. \
Quote error strings exactly as they appear.
"""

_CAVEMAN_EFFORT = frozenset({"low", "medium"})


def truncate_failure_note(note: str, max_lines: int = 200,
                          max_chars: int = 8000) -> str:
    """Return note unchanged when within limits; otherwise head+marker+tail.

    Splits budget 50/50 by line count, clamped by char budget too. Marker is
    plain ASCII with no triple-backtick so RESULT-block parsing is unaffected.
    """
    if len(note) <= max_chars and note.count("\n") < max_lines:
        return note
    lines = note.splitlines()
    n = len(lines)
    line_budget = min(max_lines, n - 1)
    head_count = line_budget // 2
    tail_count = line_budget - head_count
    # The marker counts against the budget too: the widest it can get is
    # with every line and every char elided, so reserve that much up front
    # and the result never exceeds `max_chars` (PR #3257's CI run: 8,028
    # chars against an 8,000 cap, the marker's length past the halves).
    marker_reserve = len(f"\n... [{n} lines / {len(note)} chars elided] ...\n")
    half_char_budget = max(0, max_chars - marker_reserve) // 2
    while head_count > 0 and sum(len(ln) + 1 for ln in lines[:head_count]) > half_char_budget:
        head_count -= 1
    while tail_count > 0 and sum(len(ln) + 1 for ln in lines[n - tail_count:]) > half_char_budget:
        tail_count -= 1
    head_lines = lines[:head_count]
    tail_lines = lines[n - tail_count:] if tail_count > 0 else []
    elided_lines = n - head_count - tail_count
    elided_chars = len(note) - sum(len(ln) + 1 for ln in head_lines) \
                             - sum(len(ln) + 1 for ln in tail_lines)
    marker = f"\n... [{elided_lines} lines / {elided_chars} chars elided] ...\n"
    return "\n".join(head_lines) + marker + "\n".join(tail_lines)


# leak-scan FINDINGS lines quote the offending match via repr, e.g.
#   line 12: email: 'a@b.com'
#   src/x.py:4: denylist: 'acme-widget'
# The category label is plain prose; the quoted token is the secret that
# re-trips a re-scan. We redact only the quoted token, preserving the label.
_LEAK_FINDING_RE = re.compile(
    r"(?P<label>email|user-path|private-host|denylist):\s*"
    r"(?P<q>['\"])(?P<tok>.*?)(?P=q)"
)


def redact_leak_findings(text: str) -> str:
    """Redact the quoted match inside captured leak-scan FINDINGS text (#76).

    When a squash (or bookkeeping) commit is rejected by the leak-scan
    pre-commit hook, git's stderr — which embeds the hook's FINDINGS block and
    QUOTES the offending token — is captured as the attempt-failure note and
    flushed into events.jsonl. The next bookkeeping commit re-scans events.jsonl
    and re-trips on that quoted token, cascading into more failures (the
    systemic form of the per-token allowlist band-aids). Replacing each quoted
    match with ``<redacted:sha8>`` keeps the audit signal (which check failed,
    on which line, and a stable hash to correlate occurrences) while removing
    the live trigger, so the captured note can never self-poison the log.

    No-op when *text* contains no leak-scan FINDINGS marker, so ordinary
    failure notes (verify output, tracebacks) pass through untouched.
    """
    if "leak-scan" not in text:
        return text

    def _sub(m: re.Match) -> str:
        digest = hashlib.sha256(m.group("tok").encode("utf-8")).hexdigest()[:8]
        return f"{m.group('label')}: '<redacted:{digest}>'"

    return _LEAK_FINDING_RE.sub(_sub, text)


# --------------------------------------------------------------------------- #
# Closing-skeleton pre-creation (FEAT-2026-0054/T03)                          #
# --------------------------------------------------------------------------- #


def _precreate_gate_review_stub(feature_dir: Path, gate_n: int) -> None:
    """(plan-next-a shape) Pre-create GATE-(N+1)-REVIEW.md, derivation shared
    with assert_gate_review_exists. No-op when there is no next gate (terminal)
    or the file already exists (idempotent — never clobbers a drafted review).
    """
    _, gates = load_graph(feature_dir)
    next_gate = gate_n + 1
    if not any(g.number == next_gate for g in gates):
        return
    review = feature_dir / gate_review_filename(next_gate)
    if review.exists():
        return
    review.write_text(
        f"# Gate {next_gate} review\n\n"
        "<!-- specfuse:skeleton-stub agent-completable -->\n\n"
        f"Draft gate {next_gate}'s review here before its first work unit "
        "dispatches.\n"
    )


def _precreate_retrospective_stub(wu: WorkUnit, feature_dir: Path, gate_n: int) -> None:
    """(close-intermediate-a / close-f / close-intermediate-d shapes)
    Append stub sections to RETROSPECTIVE.md for every requirement derivable
    from on-disk state at dispatch time. Never writes a `verdict:` value —
    that field stays owned by assert_verdict_well_formed at outcome time.

    Idempotent: each section is gated on its own on-disk absence check, so a
    re-dispatch after a failed attempt (or a re-entrant call within the same
    dispatch) never duplicates a heading. Existing content is only ever
    appended to, never rewritten.
    """
    retro = feature_dir / RETROSPECTIVE_FILENAME
    existing_text = retro.read_text() if retro.exists() else ""
    sections: list[str] = []

    if wu.type == "close-intermediate" and not gate_section_heading_re(gate_n).search(existing_text):
        sections.append(
            f"## Gate {gate_n}\n\n"
            "<!-- specfuse:skeleton-stub agent-completable -->\n"
        )

    # The profile is read here, at use, from the one resolver every reader
    # shares (FEAT-LOOP-2026-0272 decisions 6, 22). Under `light` the stub
    # carries the two sections every close owes and no failure-class summary;
    # under `full` it is unchanged.
    from . import judge  # deferred: judge is not needed on any other path
    from .close_profile import LIGHT, effective_close_profile
    from .closing_requirements import CONSUMER_VISIBLE_HEADING_RE

    if effective_close_profile(feature_dir, gate_n).profile == LIGHT:
        if not judge._MEASUREMENTS_HEADING_RE.search(existing_text):
            sections.append(f"## {judge.MEASUREMENTS_SECTION}\n")
        if not CONSUMER_VISIBLE_HEADING_RE.search(existing_text):
            sections.append(f"## {CONSUMER_VISIBLE_HEADING}\n")
    else:
        failure_summary = summarize_attempt_failure_classes(
            feature_dir, gate_n, exclude_correlation_id=wu.wu_id)
        if (failure_summary != _NO_FAILURES_SENTINEL
                and not FAILURE_CLASS_HEADING_RE.search(existing_text)):
            sections.append(failure_summary)

    if not sections:
        return
    addition = "\n\n".join(sections)
    if retro.exists():
        with retro.open("a") as fh:
            fh.write("\n" + addition + "\n")
    else:
        retro.write_text(addition + "\n")


def precreate_dispatch_skeleton(wu: WorkUnit, feature_dir: Path) -> None:
    """Pre-create the closing-artifact stub shapes a `close`,
    `close-intermediate`, or `plan-next` WU will be checked against, before
    its agent session starts — guards can only pass, not construct format
    from prose. No-op for every other wu.type. Derivation is shared with the
    guards via CLOSING_REQUIREMENTS-backed constants (closing_requirements.py)
    so the skeleton and the guards never drift apart.

    Never writes a placeholder `verdict:` value (owned by
    assert_verdict_well_formed at outcome time) and never touches
    verdict-conditional headings such as '## Cost analysis' (owned by the
    lint once the agent writes its verdict).
    """
    if wu.type not in ("close", "close-intermediate", "plan-next"):
        return
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return
    if wu.type == "plan-next":
        _precreate_gate_review_stub(feature_dir, gate_n)
    else:
        _precreate_retrospective_stub(wu, feature_dir, gate_n)
        _precreate_criteria_state_stub(feature_dir, gate_n, wu.attempts)


def invalidate_carried_entries(
    entries: "list[criteria_state.CriterionStateEntry]", touched_paths: "set[str] | list[str]",
) -> "list[criteria_state.CriterionStateEntry]":
    """Reset a carried-forward entry whose `covers` intersects *touched_paths*
    (FEAT-2026-0117/T02, #3313).

    Runs in `_precreate_criteria_state_stub` right after T01's
    `reset_stale_criteria_entries` (and this function's own `covers`
    backfill). An entry with `carried_from_attempt` set whose `covers` names
    a path in *touched_paths* (from `git_diff_names(proved_at_sha, "HEAD")`)
    resets to `unverified` exactly like a stale reset, plus `invalidated_by`
    naming the touched path — a carry-forward that survived a code change to
    the thing it measured would be worse than no carry-forward at all. A
    `carried_from_attempt` entry with an empty `covers` — nothing left to
    check a diff against, whether because it predates this field or because
    neither its WU's `produces:` nor its oracle command yielded a path — is
    reset the same way, with no `invalidated_by`: an entry with no `covers`
    is never carried.
    """
    touched = set(touched_paths)
    refreshed = []
    for entry in entries:
        if not entry.carried_from_attempt:
            refreshed.append(entry)
            continue
        if not entry.covers:
            refreshed.append(_dataclass_replace(
                entry, oracle=None, kind=None, state="unverified",
                proved_at_sha=None, attempt=None, carried_from_attempt=None,
                invalidated_by=None,
            ))
            continue
        hit = next((p for p in entry.covers if p in touched), None)
        if hit:
            entry = _dataclass_replace(
                entry,
                oracle=None,
                kind=None,
                state="unverified",
                proved_at_sha=None,
                attempt=None,
                carried_from_attempt=None,
                invalidated_by=hit,
            )
        refreshed.append(entry)
    return refreshed


def _precreate_criteria_state_stub(
    feature_dir: Path, gate_n: int, current_attempt: "int | None" = None,
) -> None:
    """Seed/extend `GATE-NN-CRITERIA.md` from the gate's substantive WUs'
    acceptance criteria, ahead of a `close` / `close-intermediate` session.

    Additive: a criterion already recorded in the artifact keeps its entry
    untouched (a close may have already set its `state`); a criterion that
    has appeared since the last seed is appended as `unverified`; a
    criterion no longer produced by any WU is left in place rather than
    deleted — the close, not this stub, gets to say whether that was
    intended. Every appended entry is seeded with only `criterion_id` and
    `criterion`/`state: unverified` — `oracle`, `kind`, `proved_at_sha`, and
    `attempt` are absent until the close's own session fills them in.

    **One exception to "untouched", for a re-armed close (#3279).** Re-arming
    resets the WU's `attempts` to 0, so an entry recording a HIGHER attempt was
    measured in a cycle that no longer exists. Left in place it disagrees with
    the WU, `check_criteria_state_well_formed` refuses the tree
    (`close-l: … attempt '1' != current attempt '0'`), the gate's broad run
    goes red on the corpus lint, and the close never dispatches — every restart
    repeating it until someone deletes the artifact by hand. That recurred
    three times across two closes of FEAT-2026-0109 and cost more of that
    session than any code defect.

    So an entry whose recorded `attempt` exceeds *current_attempt* is reset to
    `unverified` with its per-attempt fields cleared, exactly as if it had never
    been verified — UNLESS it is `kind: narrow` and `state: pass` and
    `verification.yml` `defaults.carry_forward_narrow_greens` (default True)
    allows it, in which case it keeps every field and gains
    `carried_from_attempt` (FEAT-2026-0117/T01, `close-discipline.md` §5): a
    narrow oracle's scope was knowable, so the cycle a re-arm superseded does
    not invalidate what it proved. Entries at or below the current attempt,
    and entries with no recorded attempt, keep the additive behaviour above —
    a close re-running inside one attempt cycle must not lose the state it
    recorded. `criteria_state.reset_stale_criteria_entries` does the actual
    reset/carry; this function only resolves the config flag and decides
    whether the tree needs rewriting.

    Owning this here rather than in `/unblock-wu`'s prose covers every re-arm
    path: the skill, a hand edit, or future tooling. *current_attempt* is
    optional so existing callers and tests that pass none keep today's
    behaviour exactly.
    """
    path = feature_dir / criteria_state.criteria_filename(gate_n)
    existing = criteria_state.parse_criteria_state(path.read_text()) if path.is_file() else []

    # Reset entries left behind by a superseded attempt cycle (#3279). This
    # runs BEFORE the `not fresh` early return below: a re-armed close whose
    # criteria cannot be re-extracted (a WU edited since, an unparseable body)
    # still has stale entries to clear, and returning early would leave the
    # gate in exactly the state that cannot progress.
    wu_criteria = extract_wu_criteria(feature_dir, gate_n)
    wc_by_sub_id = {wc.sub_id: wc for wc in wu_criteria if wc.status == "ok"}

    stale_reset = False
    if current_attempt is not None:
        carry_narrow = criteria_state.resolve_carry_forward_narrow_greens(load_verification())
        refreshed = criteria_state.reset_stale_criteria_entries(
            existing, current_attempt, carry_narrow)
        stale_reset = refreshed != existing
        existing = refreshed

        # Backfill `covers` onto any entry that predates this field, or that
        # T01's reset just carried forward without it (FEAT-2026-0117/T02):
        # `invalidate_carried_entries` below can only compare a diff against
        # paths it actually knows about.
        backfilled = []
        for entry in existing:
            if not entry.covers:
                wc = wc_by_sub_id.get(entry.criterion_id.split("#", 1)[0])
                produces = wc.produces if wc is not None else []
                covers = criteria_state.derive_criterion_covers(
                    types.SimpleNamespace(produces=produces), entry.oracle)
                if covers:
                    entry = _dataclass_replace(entry, covers=covers)
            backfilled.append(entry)
        if backfilled != existing:
            stale_reset = True
        existing = backfilled

        # Invalidate a carried green whose covered paths appear in the gate
        # diff since it was proved (#3313): a carry-forward that survives a
        # code change to the thing it measured is worse than none.
        proved_shas = {
            e.proved_at_sha for e in existing
            if e.carried_from_attempt and e.proved_at_sha
        }
        if proved_shas:
            touched: set[str] = set()
            for sha in proved_shas:
                touched.update(git_diff_names(sha, "HEAD"))
            invalidated = invalidate_carried_entries(existing, touched)
            if invalidated != existing:
                stale_reset = True
            existing = invalidated

    fresh: list[tuple[str, str]] = []
    for wc in wu_criteria:
        if wc.status != "ok":
            continue
        for ordinal, criterion in enumerate(wc.criteria, start=1):
            fresh.append((criteria_state.criterion_id_for(wc.sub_id, ordinal), criterion))

    if not fresh:
        if stale_reset:
            path.write_text(criteria_state.render_criteria_state(existing))
        return

    existing_ids = {e.criterion_id for e in existing}

    appended = [
        criteria_state.CriterionStateEntry(
            criterion_id=cid,
            criterion=criterion,
            oracle=None,
            kind=None,
            state="unverified",
            proved_at_sha=None,
            attempt=None,
            covers=criteria_state.derive_criterion_covers(
                types.SimpleNamespace(
                    produces=wc_by_sub_id[cid.split("#", 1)[0]].produces
                ),
                None,
            ),
        )
        for cid, criterion in fresh
        if cid not in existing_ids
    ]
    if not appended and existing and not stale_reset:
        return

    path.write_text(criteria_state.render_criteria_state(existing + appended))


def format_reverification_worklist(wu: WorkUnit, feature_dir: Path) -> str:
    """Render T07's per-criterion partition into a `close` / `close-intermediate`
    dispatch's session prompt (FEAT-2026-0056/T08).

    Returns `""` for any WU type other than `close`/`close-intermediate`, when
    the gate's `GATE-NN-CRITERIA.md` artifact does not exist, or when it
    parses to zero entries — a close dispatched into a gate with no recorded
    state gets no section, not an empty one.

    Partitioning itself is `criteria_state.build_reverification_worklist`'s
    job (T07); this function only renders that partition. `current_attempt`
    is `wu.attempts`, which the driver's attempt loop sets on `wu` before
    `execute_unit_attempt` runs.
    """
    if wu.type not in ("close", "close-intermediate"):
        return ""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return ""
    path = feature_dir / criteria_state.criteria_filename(gate_n)
    if not path.is_file():
        return ""
    entries = criteria_state.parse_criteria_state(path.read_text())
    if not entries:
        return ""

    worklist = criteria_state.build_reverification_worklist(
        entries, current_attempt=str(wu.attempts)
    )

    lines = [
        f"## Re-verification worklist (gate {gate_n})",
        "",
        f"{len(worklist.carry_forward)} criterion/criteria carried forward from a "
        f"prior attempt; {len(worklist.reverify)} require re-verification this "
        "attempt.",
        "",
    ]

    if worklist.carry_forward:
        lines.append("### Carried forward — do not re-verify")
        lines.append("")
        for entry in worklist.carry_forward:
            lines.append(
                f"- `{entry.criterion_id}` — oracle: `{entry.oracle}` — "
                f"proved on attempt `{entry.attempt}`"
            )
        lines.append("")

    invalidated = [e for e in worklist.reverify if e.invalidated_by]
    if invalidated:
        lines.append("### Re-verify — invalidated by a covered-path change")
        lines.append("")
        for entry in invalidated:
            lines.append(
                f"- `{entry.criterion_id}` — invalidated by change to "
                f"`{entry.invalidated_by}`"
            )
        lines.append("")

    if worklist.oracle_groups:
        lines.append("### Re-verify — grouped by oracle command")
        lines.append("")
        for oracle, criterion_ids in worklist.oracle_groups:
            lines.append(f"- `{oracle}` — covers: {', '.join(criterion_ids)}")
        lines.append("")

    lines.append(
        "This worklist bounds per-criterion re-verification only. The close's "
        "own feature-level question (close-discipline.md §1's fresh, "
        "feature-level re-run) is never carried forward by this worklist and "
        "runs this attempt regardless of the above."
    )

    return "\n".join(lines) + "\n"


def format_close_profile_section(wu: WorkUnit, feature_dir: Path) -> str:
    """Render the effective close profile into a `close` / `close-intermediate`
    dispatch's session prompt (FEAT-LOOP-2026-0272/T03).

    Returns `""` for any other WU type or a WU whose gate cannot be read from
    its id. Under `full` the section is one line naming the profile and why;
    under `light` it also names the artifacts the close owes and the two it
    does not. The profile is read at use from `effective_close_profile`, the
    resolver the skeleton and the guards read.
    """
    if wu.type not in ("close", "close-intermediate"):
        return ""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return ""
    from .close_profile import LIGHT, effective_close_profile
    from .judge import MEASUREMENTS_SECTION

    resolved = effective_close_profile(feature_dir, gate_n)
    if resolved.profile != LIGHT:
        return (
            "## Close profile\n\n"
            f"This close runs under the `{resolved.profile}` profile: "
            f"{resolved.reason}.\n"
        )
    return (
        "## Close profile\n\n"
        f"This close runs under the `{resolved.profile}` profile: "
        f"{resolved.reason}.\n\n"
        f"Required: the `verdict:`, the `## {MEASUREMENTS_SECTION}` section and the "
        f"`## {CONSUMER_VISIBLE_HEADING}` section of {RETROSPECTIVE_FILENAME} "
        "(the skeleton already holds both headings), and every other closing "
        "artifact the unit's gate set names.\n\n"
        f"A narrative retrospective and `{LEARNINGS_PENDING_FILENAME}` are optional. "
        "Write a lesson only when one generalizes beyond this feature.\n"
    )


def _latest_gate_run_event(
    events_path: Path, result_type: str, reuse_type: str, gate_number: int,
    tree: str, gate_set: str,
) -> "str | None":
    """`result_type` or `reuse_type`, whichever the latest event in this
    feature's log for the same gate, tree and gate set is, else None
    (FEAT-LOOP-2026-0266/T04). Tells a run the driver did this session from
    one it skipped because an earlier green record already covered the tree."""
    try:
        lines = events_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            evt = json.loads(line)
        except ValueError:
            continue
        if not isinstance(evt, dict):
            continue
        if evt.get("event_type") not in (result_type, reuse_type):
            continue
        payload = evt.get("payload")
        if (isinstance(payload, dict)
                and payload.get("gate") == gate_number
                and payload.get("tree") == tree
                and payload.get("gate_set") == gate_set):
            return evt["event_type"]
    return None


def _verification_record_lines(
    feature_dir: Path, gate_number: int, cfg: "dict | None",
) -> "list[str]":
    """One line for the broad run and one for the close suite of gate
    *gate_number*, read from the gate file's records against the tree and
    gate set that would run now (FEAT-LOOP-2026-0266/T04)."""
    return [line for line, _name, _record in
            _verification_record_entries(feature_dir, gate_number, cfg)]


def _verification_record_entries(
    feature_dir: Path, gate_number: int, cfg: "dict | None",
) -> "list[tuple[str, str, dict | None]]":
    """`_verification_record_lines`' rows as `(line, name, record)`: *name*
    is the suite as its line names it, and *record* is the gate file's
    record only when it covers this tree and gate set, else None (#3851)."""
    gate_file = Path(feature_dir) / f"GATE-{gate_number:02d}.md"
    events_path = Path(feature_dir) / "events.jsonl"
    code = (cfg or {}).get("code") or []
    tree = _reuse_tree_key()
    rows = (
        ("Broad run", "broad", read_gate_broad_run,
         "broad_run_result", "broad_run_reused"),
        ("Close suite", "close", read_gate_close_suite,
         "close_suite_result", "close_suite_reused"),
    )
    lines = []
    for label, tier, reader, result_type, reuse_type in rows:
        names = [str(g.get("name")) for g in resolve_gate_tiers(code, tier)]
        if tier == "close" and not names:
            lines.append((f"- {label}: none declared.", label, None))
            continue
        gates = ", ".join(f"`{n}`" for n in names) or "no gates"
        name = f"{label} ({gates})"
        # A gate file that does not exist (a judge or prompt built outside a
        # gate, as the judge's own tests do) has no record, not an error.
        record = reader(gate_file) if gate_file.is_file() else None
        if record is None:
            lines.append(
                (f"- {name}: no record at this gate.", name, None))
            continue
        gate_set = _reuse_gate_set_digest(cfg, tier)
        if (tree is None or record["tree"] != tree
                or record.get("gate_set") != gate_set):
            lines.append((
                f"- {name}: does not cover this tree "
                f"(recorded ran_at {record.get('ran_at')}, "
                f"ok: {str(record['ok']).lower()}).", name, None))
            continue
        event = _latest_gate_run_event(
            events_path, result_type, reuse_type, gate_number, tree, gate_set)
        how = {result_type: "fresh", reuse_type: "reused"}.get(
            event, "recorded")
        lines.append((
            f"- {name}: {how}, ran_at {record.get('ran_at')}, "
            f"ok: {str(record['ok']).lower()}.", name, record))
    return lines


def format_verification_record_section(
    wu: WorkUnit, feature_dir: Path, cfg: "dict | None" = None,
) -> str:
    """Render what the driver already ran at this tree into a terminal
    `close`'s session prompt (FEAT-LOOP-2026-0266/T04).

    Returns `""` for any other WU type or a WU whose gate cannot be read from
    its id. *cfg* is the parsed `verification.yml`; absent, it is read from
    the repo.
    """
    if wu.type != "close":
        return ""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return ""
    if cfg is None:
        cfg = load_verification()
    lines = _verification_record_lines(feature_dir, gate_n, cfg)
    return (
        "## Driver verification at this tree\n\n"
        + "\n".join(lines) + "\n\n"
        "Do not re-run a suite whose record above covers this tree. Cite the "
        "record in your `## Measurements` section instead.\n"
    )


#: Unit types `## Recorded cost` leaves out: the ceremony that closes a gate.
_CLOSING_UNIT_TYPES = frozenset({
    "close", "close-intermediate", "plan-next",
    "retrospective", "lessons", "docs",
})

#: What each `usage_partial_reason` leaves untrusted in an attempt's figures.
_PARTIAL_USAGE_UNTRUSTED = {
    "no_envelope": "the spend is unknown (recorded $0)",
    "no_total_cost": "the spend is unknown (recorded $0)",
    "tokens_not_running_total":
        "the token counts are low and the cost stands",
}


def format_recorded_cost_section(wu: WorkUnit, feature_dir: Path) -> str:
    """Render each substantive unit's recorded cost, and every partly-read
    attempt, into a `close` / `close-intermediate` session's prompt
    (FEAT-LOOP-2026-0271/T04).

    Returns `""` for any other WU type, or when the gate cannot be read from
    the id or from PLAN.md's graph.
    """
    if wu.type not in ("close", "close-intermediate"):
        return ""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return ""
    try:
        plan = load_plan_graph(feature_dir)
    except (OSError, ValueError, _miniyaml.MiniYAMLError):
        return ""
    gate = next((g for g in plan.get("gates", []) or []
                 if g.get("gate") == gate_n), None)
    if gate is None:
        return ""
    planned: "dict[str, object]" = {}
    for ref in gate.get("work_units", []) or []:
        try:
            fm, _ = read_frontmatter(feature_dir / ref["file"])
        except (OSError, ValueError, _miniyaml.MiniYAMLError):
            fm = {}
        if fm.get("type") not in _CLOSING_UNIT_TYPES:
            planned[ref["id"]] = fm.get("planned_cost_usd")
    rows = unit_cost_rows(feature_dir / "events.jsonl", list(planned))
    units: "list[str]" = []
    partial: "list[str]" = []
    for wu_id, row in rows.items():
        estimate = planned[wu_id]
        plan_text = (f"${estimate:.2f}"
                     if isinstance(estimate, (int, float)) else "not declared")
        units.append(
            f"- {wu_id}: {row['attempts']} "
            f"attempt{'' if row['attempts'] == 1 else 's'}, "
            f"recorded ${row['cost_usd']:.2f}, planned {plan_text}")
        for item in row["partial"]:
            untrusted = _PARTIAL_USAGE_UNTRUSTED.get(
                item["reason"], "none of its figures can be trusted")
            partial.append(
                f"- {wu_id} attempt {item['attempt']} ({item['timestamp']}): "
                f"`{item['reason']}`, {untrusted}")
    count = (f"{len(partial)} attempt{' is' if len(partial) == 1 else 's are'} "
             "marked `usage_partial`")
    return (
        "## Recorded cost\n\n"
        f"Gate {gate_n}'s substantive units, from `events.jsonl` (every "
        "attempt, recovered ones included):\n\n"
        + "\n".join(units) + "\n\n"
        + (f"{count}:\n\n" + "\n".join(partial) if partial else f"{count}.")
        + "\n\n"
        f"In `## {COST_ANALYSIS_HEADING}`, state how many attempts are partial, "
        "name each, and do not present an unread figure as the spend.\n"
    )


def _kill_session_tree(proc: "subprocess.Popen") -> None:
    """Kill *proc* and everything it spawned. Best-effort."""
    if sys.platform == "win32":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                       capture_output=True, check=False)
        return
    try:
        os.killpg(proc.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        proc.kill()


class _SessionProcesses:
    """The processes of sessions running in their own worktrees, by `cwd`, so
    an interrupted batch can stop them (FEAT-LOOP-2026-0105/T05)."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._running: "dict[str, subprocess.Popen]" = {}
        # A session still starting when its directory was stopped is killed
        # as it registers. Batch worktree paths are never reused.
        self._stopped: "set[str]" = set()

    def run(self, cmd: list, prompt: str,
            cwd: "Path") -> "subprocess.CompletedProcess":
        """`subprocess.run` for a session in *cwd*, stoppable by `stop`.

        The session leads its own process group, as a gate does, so stopping
        it also stops what its tools spawned.
        """
        spawn_kwargs = (
            {"creationflags": getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)}
            if sys.platform == "win32" else {"start_new_session": True})
        key = str(cwd)
        with subprocess.Popen(  # nosec B603
                cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                stderr=subprocess.PIPE, text=True,
                env=child_env_without_pin_marker(), cwd=cwd,
                **spawn_kwargs) as proc:
            with self._lock:
                self._running[key] = proc
                if key in self._stopped:
                    _kill_session_tree(proc)
            try:
                out, err = proc.communicate(prompt)
            except BaseException:
                _kill_session_tree(proc)
                raise
            finally:
                with self._lock:
                    self._running.pop(key, None)
        return subprocess.CompletedProcess(cmd, proc.returncode, out, err)

    def stop(self, cwds: list) -> None:
        with self._lock:
            for key in map(str, cwds):
                self._stopped.add(key)
                if key in self._running:
                    _kill_session_tree(self._running[key])


_session_processes = _SessionProcesses()


def dispatch(wu: WorkUnit, failure_note: str | None,
             cost_tracking: bool = True, *,
             dispatch_skills: bool | None = None,
             cwd: "Path | None" = None) -> tuple[str, dict | None]:
    """Run a fresh agent session for this WU.

    When `cost_tracking` is True (default), requests JSON output from
    `claude -p` so the cost / token-usage block can be extracted. Returns
    (result_text, usage_dict_or_None). Usage is None only when cost tracking
    is off. With it on, a JSON parse failure or unexpected shape yields a usage
    dict holding only `usage_partial` and `usage_partial_reason: no_envelope`
    (no token keys, so the zero-token guard reads it as it reads None); the
    result_text is still returned so the RESULT-block parser and verify() can
    do their normal work.

    `cwd` is the directory the session runs in; None inherits the driver's.
    """
    preamble = (PROMPT_PREAMBLE + "\n\n" + CAVEMAN_DIRECTIVE
                if wu.effort in _CAVEMAN_EFFORT else PROMPT_PREAMBLE)
    prompt = preamble + "\n\n" + wu.body
    if failure_note:
        prompt += ("\n\n## Previous attempt failed verification\n"
                   "A prior fresh attempt failed the gates below. Diagnose and fix; "
                   "do not repeat the same approach.\n\n"
                   + truncate_failure_note(failure_note))
    cmd = [p.replace("{model}", wu.model).replace("{effort}", wu.effort)
           for p in CLAUDE_CMD]
    cmd = resolve_claude_cmd(cmd)
    if dispatch_skills is None:
        # Resolved here rather than threaded through execute_unit_attempt:
        # every test fake of dispatch() takes the three positional arguments
        # and nothing else, and the yaml read is nothing next to a session.
        try:
            dispatch_skills = resolve_dispatch_skills(load_verification())
        except Exception:  # noqa: BLE001 - an unreadable config keeps the default
            dispatch_skills = False
    if not dispatch_skills:
        # #3423: a dispatched unit invokes no skill, so the skills index is
        # fixed context paid on every turn. `defaults.dispatch_skills: true`
        # in verification.yml restores it (resolve_dispatch_skills).
        if claude_supports_flag("--disable-slash-commands"):
            cmd.insert(2, "--disable-slash-commands")
        else:
            _warn_flag_unsupported(
                "--disable-slash-commands",
                "the skills index stays in the session prompt (#3432)")
    if wu.unsandboxed:
        # Per-WU sandbox-escape. Audited via the unsandboxed_dispatch event
        # emitted in run()'s attempt loop; rationale lives in WU frontmatter.
        # Inserted after `-p` so it composes with --model/--effort/--output-format.
        cmd.insert(2, "--dangerously-skip-permissions")
    # Agent-run profile (FEAT-LOOP-2026-0259/T06): empty unless the run's
    # variables are set. An unsandboxed unit keeps its bypass flag, so the
    # profile's --permission-mode pair is dropped to avoid a conflict.
    profile_argv = session_profile.session_argv()
    if profile_argv and wu.unsandboxed:
        i = profile_argv.index("--permission-mode")
        profile_argv = profile_argv[:i] + profile_argv[i + 2:]
    cmd += profile_argv
    if cost_tracking:
        cmd += ["--output-format", "json"]
    # Same reasoning as the gate runner: a dispatched agent runs the project's
    # narrow tier in-session, so it must not inherit the driver's pin marker.
    # See `child_env_without_pin_marker`.
    if cwd is None:
        proc = subprocess.run(
            cmd, input=prompt, capture_output=True, text=True, check=False,
            env=child_env_without_pin_marker())
    else:
        proc = _session_processes.run(cmd, prompt, cwd)
    raw = proc.stdout or ""
    if not cost_tracking:
        return raw, None
    result_text, usage = parse_claude_json_output(raw)
    if usage is None:
        # Marked here, not in the parser: this is the one place that knows
        # cost was asked for (FEAT-LOOP-2026-0271 decision 3).
        usage = {"usage_partial": True, "usage_partial_reason": "no_envelope"}
    return result_text, usage


def parse_claude_json_output(raw: str) -> tuple[str, dict | None]:
    """Parse Claude CLI's `--output-format=json` envelope.

    Tolerant: any shape drift returns (raw, None) so the caller falls back
    to text-mode RESULT-block parsing. Extracts `total_cost_usd`,
    `input_tokens`, `output_tokens`, and cache-token counts when present.
    A usage dict that was not read in full also carries `usage_partial` and
    `usage_partial_reason`: `no_total_cost`, or `tokens_not_running_total`
    when `modelUsage` counts more than twice `usage.output_tokens`.
    """
    try:
        data = json.loads(raw)
    except (json.JSONDecodeError, ValueError):
        return raw, None
    if not isinstance(data, dict):
        return raw, None
    result_text = data.get("result", "")
    if not isinstance(result_text, str):
        result_text = raw
    usage: dict = {}
    cost = data.get("total_cost_usd")
    if isinstance(cost, (int, float)):
        usage["cost_usd"] = float(cost)
    u = data.get("usage")
    if isinstance(u, dict):
        for key in ("input_tokens", "output_tokens",
                    "cache_read_input_tokens", "cache_creation_input_tokens"):
            if isinstance(u.get(key), int):
                usage[key] = u[key]
    labels = session_profile.denial_labels(data.get("permission_denials"))
    if labels:
        usage["permission_denials"] = labels
        session_profile.note_denials(labels)
    if not usage:
        return result_text, None
    reason = None
    if "cost_usd" not in usage:
        reason = "no_total_cost"
    else:
        running = _model_usage_output_tokens(data.get("modelUsage"))
        turn = usage.get("output_tokens")
        # `total_cost_usd` and `modelUsage` are session running totals;
        # `usage` is not always one. The factor of 2 leaves room for the
        # small side calls `modelUsage` also counts.
        if running is not None and turn is not None and running > 2 * turn:
            reason = "tokens_not_running_total"
    if reason:
        usage["usage_partial"] = True
        usage["usage_partial_reason"] = reason
    return result_text, usage


def _model_usage_output_tokens(model_usage: object) -> int | None:
    """Sum `outputTokens` over an envelope's `modelUsage`, or None.

    Expects a dict of model name to a dict with an integer `outputTokens`.
    Any other shape reads as absent.
    """
    if not isinstance(model_usage, dict) or not model_usage:
        return None
    total = 0
    for entry in model_usage.values():
        tokens = entry.get("outputTokens") if isinstance(entry, dict) else None
        if not isinstance(tokens, int):
            return None
        total += tokens
    return total


def verify_files_changed(result: dict, head_before: str) -> list[str]:
    """Return claimed `files_changed` paths that show no diff against head_before.

    The RESULT-block contract lets the agent declare which paths its work
    touched. This guard, run before squash_commit, checks each claimed path
    actually differs from HEAD's pre-attempt SHA. A path that does not exist
    on disk is reported as "unchanged" unless it was tracked at head_before —
    then its absence is a deletion, which is a diff to commit (#3119).

    Returns an empty list when all claimed paths show real diffs, OR when
    `files_changed` is absent / empty (the opt-out: pre-existing WUs and the
    worked example do not always declare it; absence MUST NOT fire the
    guard).

    See FEAT-2026-0008 / RETROSPECTIVE for the failure mode this exists to
    catch — T04 and T08 of FEAT-2026-0007 declared files_changed naming
    source paths their attempts never touched.
    """
    paths = result.get("files_changed") or []
    if not isinstance(paths, list) or not paths:
        return []
    unchanged: list[str] = []
    for raw in paths:
        path = str(raw)
        if not Path(path).exists():
            # Absent on disk is two different facts (#3119): a path that was
            # tracked at head_before and is gone now is a deletion — a real
            # diff to commit, and a unit whose job includes removing a file
            # must be able to declare it honestly. A path tracked at neither
            # point is the hollow-pass shape this guard exists for.
            tracked_before = subprocess.run(
                ["git", "cat-file", "-e", f"{head_before}:{path}"],
                capture_output=True, check=False,
            ).returncode == 0
            if not tracked_before:
                unchanged.append(path)
            continue
        rc = subprocess.run(
            ["git", "diff", "--quiet", head_before, "--", path],
            capture_output=True, check=False,
        ).returncode
        if rc == 0:
            # `git diff` only sees tracked content — a freshly created file
            # is invisible to it even though it's a real change vs
            # head_before. Probe ls-files --others to catch the
            # newly-created-untracked case; without this, agent-created new
            # files (.tf, .sh, .md the WU just added) get flagged as
            # "unchanged" and the WU spins to blocked_human even though the
            # deliverable is present and correct.
            ls = subprocess.run(
                ["git", "ls-files", "--others", "--exclude-standard",
                 "--", path],
                capture_output=True, text=True, check=False,
            ).stdout.strip()
            if not ls:
                unchanged.append(path)
    return unchanged


def auto_repair_files_changed(
    wu: "WorkUnit", parsed: dict, unchanged: "list[str]",
) -> "list[str] | None":
    """Drop `unchanged` paths from `parsed['files_changed']` when none of
    them is a declared deliverable (FEAT-2026-0103/T03).

    A path `verify_files_changed` flags as showing no diff is only a hollow
    claim about work that was never a deliverable in the first place when it
    falls outside `wu.produces` AND at least one OTHER declared path is a
    real change — declaring one changed and one didn't is a clerical slip,
    not a failed attempt. Any `unchanged` path that IS in `wu.produces` is a
    real gap (`produces_not_in_diff`'s business, not this repair's), and an
    attempt whose entire `files_changed` claim is unchanged paths is the
    hollow-pass shape `verify_files_changed` exists to catch (FEAT-2026-0008)
    — neither is repaired: returns None and the caller must fall back to the
    `files_changed_mismatch` guard.

    Returns the list of dropped paths (in `unchanged`'s original spelling)
    on repair, or None when repair is refused. Mutates
    `parsed["files_changed"]` in place on repair.
    """
    produces_norm = {str(p).removeprefix("./") for p in (wu.produces or [])}
    if any(str(p).removeprefix("./") in produces_norm for p in unchanged):
        return None
    unchanged_norm = {str(p).removeprefix("./") for p in unchanged}
    files_changed = parsed.get("files_changed") or []
    repaired = [
        f for f in files_changed
        if str(f).removeprefix("./") not in unchanged_norm
    ]
    if not repaired:
        return None
    parsed["files_changed"] = repaired
    return list(unchanged)


def _annotate_unchanged_paths(paths: "list[str]") -> str:
    """Format files_changed-mismatch paths, distinguishing missing from unchanged.

    Each declared-but-non-diffing path is labeled ``(missing)`` when it does
    not exist on disk or ``(no diff)`` when it exists but is byte-identical to
    head_before. Prior wording listed paths bare, which conflated the two —
    an existing, unchanged file could read as a deletion claim and seed a
    wrong root-cause diagnosis (#182). The labels say exactly what was found.
    """
    lines = []
    for p in paths:
        label = "no diff" if Path(str(p)).exists() else "missing"
        lines.append(f"  - ({label}) {p}")
    return "\n".join(lines)


# Smoke-import runner (FEAT-2026-0008/T03). The conservative pattern matches
# ONLY a `python3 -c "from X import Y"` line. The agent-authored WU body may
# declare an existence check naming new symbols this WU just minted; the
# driver runs each match after a successful verify() + squash and rolls back
# the squash if any smoke import raises. Free-form `python3 -c` lines are
# NOT executed — running arbitrary agent-authored Python in the driver
# process would be a security regression (see WU escalation trigger 2).
SMOKE_IMPORT_RE = re.compile(
    r'''^\s*python3?\s+-c\s+(["'])from\s+\S+\s+import\s+\S+\1\s*$'''
)


def extract_smoke_imports(wu_body: str) -> list[str]:
    """Return WU-body lines matching the conservative import-smoke pattern.

    Each returned element is the full command string ready for
    `subprocess.run(shell=True, ...)`. Order preserved. Lines that look
    similar but do not match — `python -c "import X"`, `python -c
    "print(...)"`, prose — are skipped.
    """
    out: list[str] = []
    for line in wu_body.splitlines():
        if SMOKE_IMPORT_RE.match(line):
            out.append(line.strip())
    return out


LEADING_PYTHON3_RE = re.compile(r'^(\s*)python3\b')


def resolve_windows_interpreter() -> str:
    """Return the interpreter token to substitute for a leading `python3`.

    Windows Python ships `python` and the `py` launcher, never `python3`. A
    bare `python` token is the safest form to hand to Git-Bash `bash -c` —
    unlike a raw `sys.executable` path, it has no backslashes for MSYS to
    mangle (cross-repo contract, see GATE-02-REVIEW.md). No real-Windows-runner
    round-trip has verified this from the sandbox; T08 owns that proof.
    """
    return "python"


def normalize_interpreter(command: str) -> str:
    """Rewrite a leading `python3` token to the Windows interpreter, else no-op.

    POSIX (`sys.platform != "win32"`): returns `command` unchanged — target
    repos and the driver's own smoke imports already assume `python3` exists.
    Windows: rewrites ONLY a `python3` token anchored at the start of the
    command string (optionally after leading whitespace); a `python3`
    appearing later, e.g. inside a quoted argument, is left untouched.
    """
    if sys.platform != "win32":
        return command
    match = LEADING_PYTHON3_RE.match(command)
    if not match:
        return command
    interpreter = resolve_windows_interpreter()
    return match.group(1) + interpreter + command[match.end():]


def run_smoke_imports(commands: list[str], cwd: Path) -> tuple[bool, str]:
    """Run each smoke-import command in `cwd` in declared order.

    Returns `(True, "")` if every command exits 0. On the first non-zero
    exit, returns `(False, summary)` where `summary` names the failing
    command and its stderr — short, suitable for an event payload and a
    retry failure_note. Subsequent commands are not run; one failure is
    enough to fail the attempt.

    Inherits the driver's PATH so the active venv's `python3` resolves
    (the methodology requires the driver to be invoked from within an
    active venv per `[loop-driver-operation]`).
    """
    for cmd in commands:
        cmd = normalize_interpreter(cmd)
        proc = subprocess.run(  # nosec B602
            cmd, shell=True, capture_output=True, text=True, cwd=str(cwd),
            check=False,
            # Runs project commands, so the driver's pin marker must not leak
            # in — see `child_env_without_pin_marker`. Found by the spawn-site
            # enumeration in tests/test_pin_marker_spawn_sites.py, not by
            # anyone noticing.
            env=child_env_without_pin_marker(),
        )
        if proc.returncode != 0:
            summary = (
                f"smoke import failed (exit {proc.returncode}):\n"
                f"  $ {cmd}\n"
                f"stderr:\n{proc.stderr.strip()}"
            )
            return False, summary
    return True, ""


def is_zero_token_attempt(usage: dict | None) -> bool:
    """Did the dispatched session bill zero input tokens?

    Returns True iff `usage` is a dict whose `input_tokens` key is exactly 0.
    A zero-token attempt means the agent never produced output (often due to a
    transient CLI / quota / connectivity failure that the SDK reports as a
    success with empty content); its RESULT block — if present — is
    hallucinated upstream and must not be trusted.

    Returns False for `usage is None` (cost tracking disabled — preserve prior
    behavior for users who opt out), for a dict missing `input_tokens`, and
    for any positive integer. The guard is opt-in via the cost-tracking flag:
    when the operator runs with cost tracking off, `dispatch()` always returns
    `usage=None` and this function always returns False.

    See FEAT-2026-0008 / RETROSPECTIVE for the failure mode this exists to
    catch — a zero-token attempt in FEAT-2026-0007/T08H landed `status: done`
    despite the agent never running.
    """
    if not isinstance(usage, dict):
        return False
    return usage.get("input_tokens") == 0


RESULT_BLOCK_RE = re.compile(r"```result\s*\n(.*?)\n```", re.DOTALL)
# #3442: a near-miss the contract does not name but agents do emit — any fence
# whose first line is `RESULT` (FEAT-2026-0116/T01). Consulted only when no
# proper ```result block exists, so a quoted example never overrides one.
NEAR_MISS_RESULT_BLOCK_RE = re.compile(
    r"```[^\n`]*\n[ \t]*RESULT:?[ \t]*\n(.*?)\n```", re.DOTALL | re.IGNORECASE)


def parse_result_block(stdout: str) -> dict | None:
    """Return the parsed final ```result``` block from stdout, or None.

    The result-contract rule (`.specfuse/rules/result-contract.md`) requires the
    agent to end its turn with a single fenced `result` block. Be forgiving:
    agents may discuss before it, may emit other fenced blocks elsewhere, may
    produce malformed YAML. Any of those returns None and the caller falls back
    to verify() as the exit oracle. Crashing the loop on a garbled agent output
    would defeat the purpose of having a separate oracle in the first place.
    """
    if not stdout:
        return None
    matches = list(RESULT_BLOCK_RE.finditer(stdout))
    if not matches:
        matches = list(NEAR_MISS_RESULT_BLOCK_RE.finditer(stdout))
    if not matches:
        return None
    body = matches[-1].group(1)  # LAST result block — agents may discuss before it
    try:
        parsed = _miniyaml.parse(body)
    except _miniyaml.MiniYAMLError:
        # #3436: the commonest "malformed" RESULT is a well-formed one using a
        # YAML block scalar (`blocked_reason: |`), which the strict subset
        # rejects on purpose for config. Retry with a RESULT-only lenient read
        # before degrading, so an honest multi-line block is not mistaken for
        # a silent `complete`. Only the parser's own documented-subset error
        # takes this path; any other exception still degrades to None below.
        return _lenient_result_parse(body)
    except Exception:  # noqa: BLE001 - intentional: see comment below
        # Broad catch is deliberate AND scoped to this site only. The agent's
        # stdout is the least-trusted input in the system (free-form LLM text
        # supposedly ending in a fenced result block); the forgiving contract
        # here is "anything malformed degrades to verify() decides, never
        # crashes the driver." A MiniYAMLError covers documented-subset
        # violations, but the parser is hand-rolled and could in principle
        # raise IndexError/ValueError/etc. on a sufficiently weird input —
        # those must also degrade, not crash a real driver run.
        # Every OTHER _miniyaml.parse site (read_frontmatter, load_graph,
        # load_verification, and the linter) reads operator-authored config
        # and intentionally keeps the strict MiniYAMLError-only handling so
        # malformed config files fail loudly, per verify()'s fail-closed
        # philosophy. Do not broaden those.
        return None
    return parsed if isinstance(parsed, dict) else None


_LENIENT_KEY_RE = re.compile(r"^([A-Za-z_][A-Za-z0-9_]*):(?:\s+(.*))?$")


def _lenient_result_parse(body: str) -> dict | None:
    """Best-effort read of a RESULT block the strict mini-YAML parser refused (#3436).

    Understands only what agents actually emit at the top level: `key: value`
    scalars (quotes stripped), `key: |` / `key: >` block scalars (literal keeps
    line breaks, folded joins with spaces), and `key:` followed by indented
    `- item` scalar lines. Anything nested deeper is skipped rather than
    guessed. Returns None unless a `status` field was read, so a block that is
    genuinely unreadable still degrades to verify() as before. Used only for
    agent stdout, never for operator-authored config.
    """
    lines = body.splitlines()
    out: dict = {}
    i = 0
    while i < len(lines):
        m = _LENIENT_KEY_RE.match(lines[i])
        if not m:
            i += 1
            continue
        key, rhs = m.group(1), (m.group(2) or "").strip()
        i += 1
        child: list[str] = []
        while i < len(lines) and (not lines[i].strip() or lines[i][:1] in (" ", "\t")):
            child.append(lines[i])
            i += 1
        while child and not child[-1].strip():
            child.pop()
        if rhs[:1] in ("|", ">"):
            indents = [len(c) - len(c.lstrip()) for c in child if c.strip()]
            cut = min(indents) if indents else 0
            text = [c[cut:] if c.strip() else "" for c in child]
            out[key] = ("\n".join(text) if rhs[0] == "|"
                        else " ".join(s.strip() for s in text if s.strip()))
        elif rhs:
            out[key] = rhs.strip("\"'")
        elif child and all(c.lstrip().startswith("- ") for c in child if c.strip()
                           and len(c) - len(c.lstrip()) == min(
                               len(x) - len(x.lstrip()) for x in child if x.strip())):
            base = min(len(x) - len(x.lstrip()) for x in child if x.strip())
            items = [c.strip()[2:].strip().strip("\"'") for c in child
                     if c.strip() and len(c) - len(c.lstrip()) == base]
            if all(":" not in it for it in items):
                out[key] = items
    return out if "status" in out else None


PROGRESS_FILENAME = "PROGRESS.md"

#: A passing attempt's kept RESULT block: `work/<unit>/attempt-N.result.md` (#3684).
RESULT_NOTE_RE = re.compile(r"(^|/)work/[^/]+/attempt-\d+\.result\.md$")


def is_driver_note(path: "str | Path") -> bool:
    """True for the notes the driver itself writes into a unit's squash: the
    progress note and a passing attempt's kept RESULT block (#3684). Guards
    that read a squash or attempt diff as the unit's own work leave both out."""
    posix = Path(path).as_posix()
    return Path(posix).name == PROGRESS_FILENAME or bool(RESULT_NOTE_RE.search(posix))


def result_block_text(stdout: str) -> "str | None":
    """The last fenced RESULT block in *stdout*, fenced, or None (#3684)."""
    if not stdout:
        return None
    matches = list(RESULT_BLOCK_RE.finditer(stdout))
    if not matches:
        return None
    return f"```result\n{matches[-1].group(1)}\n```\n"


def persist_result_block(work_dir: Path, wu: "WorkUnit", attempt: int) -> "Path | None":
    """Write a passing attempt's RESULT block to `work/<unit>/attempt-N.result.md`.

    The driver parsed the block and dropped its text, so a criterion whose
    evidence is "listed in the RESULT" was unverifiable at close, and the
    terminal judge lowered a correct feature (#3684). The caller commits the
    file in the unit's own squash, which puts it in the gate diff the judge
    reads. None when the session printed no RESULT block or the write fails.
    """
    if not wu.result_text:
        return None
    path = Path(work_dir) / wu.wu_id.replace("/", "_") / f"attempt-{attempt}.result.md"
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(wu.result_text)
    except OSError as exc:
        print(f"   RESULT block not kept — {exc}")
        return None
    return path


def append_progress_entry(
    feature_dir: Path, wu_id: str, summary: str, forward_note: str | None = None,
) -> Path:
    """Append one line naming *wu_id* to `feature_dir/PROGRESS.md`; return its path.

    Driver-side write (FEAT-2026-0106/T01, PLAN.md "Decisions taken at
    drafting"): the note cannot be skipped and costs no prompt tokens.
    Callers pass a fallback summary derived from the attempt record when
    `parse_result_block` returned None — see `record_progress_entry` — so a
    dispatched unit always leaves a note even on malformed agent output.

    *forward_note* is FEAT-2026-0106/T02's optional half: the session's own
    account of what the next unit should know, which `summary` (backward-
    looking by contract) does not carry. When absent — every project until it
    adopts the field, and every attempt whose `summary` fell back — this
    writes exactly the one line T01 wrote, byte-for-byte.
    """
    path = feature_dir / PROGRESS_FILENAME
    with path.open("a", encoding="utf-8") as fh:
        fh.write(f"- **{wu_id}**: {summary}\n")
        if forward_note:
            fh.write(f"  - note: {forward_note}\n")
    return path


def record_progress_entry(
    feature_dir: Path, wu: "WorkUnit", attempt: int, outcome: str,
) -> Path:
    """Resolve *wu*'s progress-note text and append it (FEAT-2026-0106/T01).

    Prefers the agent-supplied `summary` field from `wu.result_block` — set
    by `execute_unit_attempt` on every attempt whose RESULT actually parsed,
    `passed` or `failed` alike. Falls back to an attempt-record-derived
    summary (attempt number + outcome) when the block is missing, malformed,
    or carries no non-empty `summary`: `parse_result_block` degrades to None
    by design on garbled output, and that must not delete the note.
    """
    summary = None
    forward_note = None
    if isinstance(wu.result_block, dict):
        rb_summary = wu.result_block.get("summary")
        if isinstance(rb_summary, str) and rb_summary.strip():
            summary = rb_summary.strip()
        rb_forward_note = wu.result_block.get("forward_note")
        if isinstance(rb_forward_note, str) and rb_forward_note.strip():
            forward_note = rb_forward_note.strip()
    if summary is None:
        summary = f"attempt {attempt} outcome={outcome}"
    # Callers must fold the returned path into their own commit_bookkeeping
    # (or, on the `passed` path, write it BEFORE squash_commit so it rides
    # the WU's own squash): an extra standalone commit here would shift
    # `head_tree_hash` past the tree the pinned-build seam already recorded
    # as "next" (test_pin_honesty_and_integrity), and #150 stops a later
    # squash's `git add -A` from absorbing this file retroactively once it
    # is already a pre-existing untracked leftover.
    return append_progress_entry(feature_dir, wu.wu_id, summary, forward_note)


#: Verdict tokens that, in a produced document's heading or on a `Verdict:`
#: line, contradict a `status: complete` RESULT (#3293). Uppercase and
#: whole-word on headings so prose ("was BLOCKED on credentials last time")
#: and ordinary headings ("## Incomplete migrations") never fire.
_BLOCKING_VERDICT_TOKENS = r"(?:BLOCKED|NOT SHIPPABLE|INCOMPLETE|NOT MET)"
_BLOCKING_VERDICT_HEADING_RE = re.compile(
    r"^#{1,6}\s+.*\b" + _BLOCKING_VERDICT_TOKENS + r"\b"
)
_BLOCKING_VERDICT_LINE_RE = re.compile(
    r"^[\s*_]*Verdict[\s*_]*[:.]\s*[\s*_]*" + _BLOCKING_VERDICT_TOKENS + r"\b",
    re.IGNORECASE,
)
#: The same line under the other labels an agent reaches for (#3607:
#: `**Outcome: BLOCKED.**` passed the guard). Any case for the label, but the
#: token must be uppercase, so prose such as "Status: incomplete migrations
#: are listed below" does not fire.
_BLOCKING_OUTCOME_LINE_RE = re.compile(
    r"^[\s*_]*(?i:Outcome|Result|Status|Conclusion)[\s*_]*[:.]\s*[\s*_]*"
    + _BLOCKING_VERDICT_TOKENS + r"\b"
)
#: A Markdown code-fence delimiter: quoted logs are evidence, not the verdict.
_CODE_FENCE_RE = re.compile(r"^(`{3,}|~{3,})")

#: Unit types whose deliverable legitimately carries a `not_met` or blocking
#: verdict while the RESULT reads `complete`: a close writes the feature's
#: verdict into RETROSPECTIVE.md, and that verdict being negative is the
#: honest outcome, not a contradiction.
_VERDICT_GUARD_EXEMPT_TYPES = frozenset({
    "close", "close-intermediate", "plan-next",
    "retrospective", "lessons", "docs",
})


def find_produced_verdict_contradiction(wu: "WorkUnit") -> "tuple[str, str] | None":
    """The first (path, line) among *wu*'s produced Markdown files whose
    heading, `Verdict:` line, or `Outcome:` / `Result:` / `Status:` /
    `Conclusion:` line carries a blocking verdict (#3293, #3607), or None.
    Lines inside a fenced code block are skipped.

    FEAT-2026-0167/T04 (generator) produced `CONSUMER-VERIFICATION.md` with
    the heading `## Verdict: BLOCKED — ...` and reported `status: complete`.
    The driver read only the RESULT, flipped the unit to `done`, and
    dispatched an opus close against a gate the document says is not met.
    For a unit whose deliverable *is* a verdict, the document is the
    stronger signal, so `execute_unit_attempt` asks this before accepting
    `complete`. Paths that are missing or not Markdown are skipped; closing
    unit types are exempt (see `_VERDICT_GUARD_EXEMPT_TYPES`).
    """
    if wu.type in _VERDICT_GUARD_EXEMPT_TYPES:
        return None
    for rel in wu.produces:
        path = Path(rel)
        if path.suffix.lower() != ".md" or not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        fence = None
        for line in text.splitlines():
            stripped = line.strip()
            opener = _CODE_FENCE_RE.match(stripped)
            if fence is not None:
                if opener and opener.group(1)[0] == fence[0] \
                        and len(opener.group(1)) >= len(fence) \
                        and stripped == opener.group(1):
                    fence = None
                continue
            if opener:
                fence = opener.group(1)
                continue
            if (_BLOCKING_VERDICT_HEADING_RE.match(stripped)
                    or _BLOCKING_VERDICT_LINE_RE.match(stripped)
                    or _BLOCKING_OUTCOME_LINE_RE.match(stripped)):
                return rel, stripped
    return None


def format_produced_verdict_contradiction_note(path: str, line: str) -> str:
    """The failed-attempt note for a `complete` RESULT over a blocking
    verdict (#3293), in the gate-report shape so `parse_gate_failure_signature`
    attributes it (`guard_refusal`) and the retry prompt renders it like any
    other failed gate. The first line after the marker carries the keyword
    the signature parser keys on and the offending line itself.
    """
    return (
        "### produced-document-verdict: FAIL\n"
        f"FAILED: blocking verdict {line!r} in {path}\n\n"
        "The RESULT block said `status: complete`, but the document this "
        "unit was dispatched to produce says the work is not done. That is "
        "the contradiction result-contract.md §2 forbids: a plan-level "
        "contradiction is `status: blocked`, never written into a document "
        "and closed `complete`. On this attempt, either resolve what the "
        "document reports as blocking (if it is within this unit's scope) "
        "and rewrite the verdict, or report `status: blocked` with the "
        "document's own reason as `blocked_reason` so a human decides."
    )


def agent_reported_blocked(stdout: str) -> tuple[bool, str | None]:
    """Did the agent explicitly emit `status: blocked` in its RESULT block?

    Returns (True, blocked_reason) only when a well-formed block names
    `status: blocked`. Missing block, malformed block, or any other status
    falls through to (False, None) — the driver then runs verify() as usual.
    """
    parsed = parse_result_block(stdout)
    if not parsed or parsed.get("status") != "blocked":
        return False, None
    reason = parsed.get("blocked_reason")
    if reason is None:
        # #3442: agents also write `reason:`; the contract's key still wins.
        reason = parsed.get("reason")
    return True, (str(reason) if reason is not None else None)


def load_verification() -> dict:
    if not VERIFICATION_PATH.exists():
        return {}
    return _miniyaml.parse(VERIFICATION_PATH.read_text()) or {}


def _rejected_under_changed_path_map(text: str, lineno: int) -> bool:
    """Whether line *lineno* of *text* is, or sits under, a `changed_path_map:`
    key. Reads indentation only: *text* is what the parser rejected.
    """
    lines = text.splitlines()[:lineno]
    indent = None
    for line in reversed(lines):
        content = line.strip()
        if not content or content.startswith("#"):
            continue
        depth = len(line) - len(line.lstrip())
        if indent is None or depth < indent:
            indent = depth
            if content.removeprefix("- ").startswith("changed_path_map:"):
                return True
    return False


def unparsable_verification_error(exc: "_miniyaml.MiniYAMLError") -> str:
    """The CONFIGURATION ERROR for a `verification.yml` the parser rejects."""
    message = (
        f"CONFIGURATION ERROR: .specfuse/verification.yml is malformed — "
        f"{exc}. This is not a work-unit failure — fix verification.yml and "
        f"re-run."
    )
    found = re.match(r"line (\d+):", str(exc))
    if found and _rejected_under_changed_path_map(
            VERIFICATION_PATH.read_text(), int(found.group(1))):
        message += (
            f"\n`changed_path_map` is a list of entries:\n"
            f"{_CHANGED_PATH_MAP_SHAPE}"
        )
    return message


def resolve_claude_cmd(cmd: list[str]) -> list[str]:
    """Resolve a bare `claude` argv[0] to its executable path on Windows.

    `subprocess.run(..., shell=False)` calls `CreateProcess` on Windows, which
    does not consult `PATHEXT` — a bare `"claude"` argv[0] will not resolve to
    the `claude.cmd` shim the Windows install ships. `shutil.which` does honor
    `PATHEXT`, so use it to find the real executable and substitute it as
    argv[0]; the rest of `cmd` (flags, model/effort substitution) is untouched.
    On POSIX, `shell=False` with a bare `claude` already resolves via PATH, so
    `cmd` is returned unchanged.
    """
    if sys.platform != "win32":
        return cmd
    resolved = shutil.which(cmd[0])
    if not resolved:
        raise SystemExit(
            f"claude not found on PATH — install Claude Code or add its "
            f"install directory to PATH (resolve_claude_cmd: "
            f"shutil.which('{cmd[0]}') returned None)."
        )
    return [resolved] + cmd[1:]


def resolve_bash() -> str | None:
    """Resolve a Git-for-Windows `bash.exe` for routing gate commands.

    Prefers deriving it from `git --exec-path` (the git-core dir inside a
    Git-for-Windows install; `bash.exe` lives at the install's `bin/bash.exe`,
    i.e. two levels up from git-core then into `bin`) over a bare
    `shutil.which("bash")`, which on a Windows host can resolve to
    `C:\\Windows\\System32\\bash.exe` — the WSL launcher, which fails with no
    distro installed. Returns None if no Git-Bash can be found.
    """
    try:
        completed = subprocess.run(
            ["git", "--exec-path"], capture_output=True, text=True, check=True,
        )
        exec_path = str(completed.stdout).strip()
        if exec_path:
            candidate = Path(exec_path).parent.parent / "bin" / "bash.exe"
            if candidate.is_file():
                return str(candidate)
    except (OSError, subprocess.CalledProcessError) as exc:
        logging.debug("resolve_bash: git --exec-path lookup failed: %s", exc)

    # Manual PATH scan rather than shutil.which(): shutil.which's win32 branch
    # touches _winapi, which is unavailable when running under a mocked
    # sys.platform on a non-Windows test host.
    for dirname in os.environ.get("PATH", "").split(os.pathsep):
        if not dirname:
            continue
        for name in ("bash.exe", "bash"):
            candidate = Path(dirname) / name
            if candidate.is_file() and "system32" not in str(candidate).lower():
                return str(candidate)

    return None


# Lines a reader needs in a gate's FAIL report: test-runner verdicts, coverage
# totals, and the first line of a traceback. Searched within a stripped line
# (not anchored to its start): Maven prefixes every line with a
# `[INFO]`/`[ERROR]`/`[WARNING]` reactor tag, and surefire's own per-test
# failure marker trails the test name and elapsed time rather than leading
# the line, so an anchored match would miss both (#1413).
_VERDICT_RE = re.compile(
    r"(?:"
    r"\bOK\b"                                # unittest pass
    r"|\bFAILED\b"                           # unittest fail
    r"|\bRan \d+ tests?\b"                   # unittest count
    r"|\bERROR:|\bFAIL:"                     # unittest per-test headers
    r"|\bAssertionError\b"
    r"|\bTraceback \(most recent call last\)"
    r"|\b\d+ (?:passed|failed|error)"        # pytest summary
    r"|\bTOTAL\s+\d"                         # coverage total
    # ruff (#723). Its summary is the verdict for this repo's own `lint` gate,
    # the second entry in the `code` set. Without these two the selector pinned
    # nothing on a lint failure, appended _NO_VERDICT_NOTE, and fell back to the
    # positional tail FEAT-2026-0068 exists to prevent.
    r"|\bFound \d+ errors?\b"                # ruff failure summary
    r"|\bAll checks passed!"                 # ruff clean summary
    # Maven surefire (#1413). The actionable content — the run summary and
    # the per-test failure marker naming the failing class — sits well above
    # the final `[ERROR] Failed to execute goal ...` block, which names no
    # test at all, and Maven prefixes every line with a reactor tag
    # (`[INFO]`/`[ERROR]`/`[WARNING]`) that an anchored match would trip on.
    # Without these two, every surefire failure pins nothing and degrades to
    # that content-free tail.
    r"|\bTests run: \d+, Failures: \d+"      # surefire run summary
    r"|<<< (?:FAILURE|ERROR)!"               # surefire per-test failure marker
    # Maven build-level failures (#3293). A clean-plugin "Failed to delete"
    # or any mojo failure names no test, but it IS the verdict when there is
    # no surefire output — without these the whole run reads NO VERDICT.
    r"|\[ERROR\] Failed to execute goal"     # Maven mojo failure
    r"|\bBUILD (?:FAILURE|SUCCESS)\b"        # Maven reactor verdict
    # tsc / vue-tsc (#2390). Neither prints a summary line under a plain
    # non-TTY invocation in either direction — success is a silent exit 0,
    # failure is one `file(line,col): error TSxxxx: message` line per
    # diagnostic with no trailing count — so without this, every typecheck
    # failure pinned nothing and degraded to `failure_class: other` with no
    # compiler output reaching the retry.
    r"|error TS\d+:"                         # tsc/vue-tsc diagnostic
    r")"
)

#: Lines that mark the output as a Maven/surefire run (#3293). Once one is
#: seen, only Maven-shaped lines are verdicts: an application's own runtime
#: log (`... Found 0 errors, 0 warnings`, matched by the ruff pattern) is
#: emitted thousands of times per build and would otherwise fill the pinned
#: block while the failing test's line is elided.
_MAVEN_MARKER_RE = re.compile(
    r"\bTests run: \d+, Failures: \d+|<<< (?:FAILURE|ERROR)!"
    r"|\[ERROR\] Failed to execute goal|\bBUILD (?:FAILURE|SUCCESS)\b"
)
_MAVEN_VERDICT_RE = re.compile(
    r"\bTests run: \d+, Failures: \d+|<<< (?:FAILURE|ERROR)!"
    r"|\[ERROR\] Failed to execute goal|\bBUILD (?:FAILURE|SUCCESS)\b"
    r"|^\[ERROR\]\s+[A-Z]\w*(?:Test|Tests|IT)\w*\.\w+"
)

_NO_VERDICT_NOTE = (
    "NO VERDICT FOUND: the gate command produced no recognisable "
    "pass/fail summary anywhere in its output — the lines above are the tail "
    "only, and may be unrelated to the failure. Run the command directly."
)

#: Note for a command that exited non-zero with no recognisable summary
#: (#3603). The exit code is the verdict, and the lines above it are the
#: command's own last lines, so they are the failure reason, not noise. Worded
#: without any `_FAILURE_KEYWORD_RE` keyword so the failure signature still
#: keys off the command's own output, exactly as before.
_NONZERO_EXIT_NOTE_PREFIX = "exit code "
_NONZERO_EXIT_NOTE_RE = re.compile(r"^exit code -?\d+: ")


def _nonzero_exit_note(returncode: int) -> str:
    return (
        f"{_NONZERO_EXIT_NOTE_PREFIX}{returncode}: the command exited non-zero "
        "without a recognisable pass/fail summary — the lines above are the last "
        "lines of its own output."
    )


def select_gate_report_lines(
    out: "str | None", window: int = 15, returncode: "int | None" = None,
) -> list[str]:
    """Return the lines to show in a gate's report — verdict first, tail always.

    A positional tail is not enough (FEAT-2026-0068). `unittest` writes its
    summary to unbuffered stderr while this repo's integration suites write
    driver output to block-buffered stdout, which flushes afterwards and pushes
    the verdict out of the window. Two attempts of FEAT-2026-0060/T01 were shown
    the same verdict-less tail, produced identical failure signatures for that
    reason, and escalated `spinning_signature_repeat` having cost $5.31 and
    produced no diagnosis.

    So: keep the last `window` lines, and additionally pin any verdict line
    (see `_VERDICT_RE`) found *before* the tail, with an explicit elision marker
    between the two so nothing is dropped silently. When no verdict is found
    anywhere, say so rather than presenting unrelated trailing output as though
    it were the failure — unless *returncode* is non-zero (#3603): then the exit
    code is the verdict and the tail is the command's own account of it, so
    the note names the exit code instead.
    """
    lines = (out or "").strip().splitlines()
    if not lines:
        return []

    tail = lines[-window:] if window > 0 else []
    head = lines[: len(lines) - len(tail)]

    maven = any(_MAVEN_MARKER_RE.search(ln) for ln in lines)
    if maven:
        # Surefire-exclusive (#3293): pin Maven-shaped lines only, and keep
        # the `[ERROR]   Class.method:line` list — the part a retry can act
        # on — ahead of the run summary when the window is short.
        candidates = [ln for ln in head if _MAVEN_VERDICT_RE.search(ln.strip())]
        per_test = [ln for ln in candidates if _SUREFIRE_FAILING_TEST_RE.match(ln.strip())]
        others = [ln for ln in candidates if not _SUREFIRE_FAILING_TEST_RE.match(ln.strip())]
        pinned = per_test[:window]
        room = window - len(pinned)
        pinned = pinned + (others[-room:] if room > 0 else [])
    else:
        pinned = [ln for ln in head if _VERDICT_RE.search(ln.strip())]
    if pinned:
        # Cap the pinned block so a suite emitting hundreds of `FAIL:` headers
        # cannot itself flood the report it exists to make readable.
        pinned = pinned[-window:]
        elided = len(head) - len(pinned)
        marker = [f"... ({elided} line(s) elided) ..."] if elided > 0 else []
        return pinned + marker + tail

    tail_verdict_re = _MAVEN_VERDICT_RE if maven else _VERDICT_RE
    if any(tail_verdict_re.search(ln.strip()) for ln in tail):
        return tail
    if returncode:
        return tail + [_nonzero_exit_note(returncode)]
    return tail + [_NO_VERDICT_NOTE]


def order_gate_set(gate_set: list, verification_cfg: "dict | None" = None) -> list:
    """Order *gate_set* so a gate declaring `needs: [<gate>]` runs after its
    dependency (FEAT-2026-0102/T01), preserving declared relative order among
    gates with no edge between them (a stable topological sort).

    Raises ValueError, never returns a partial order, when a gate names a
    `needs` target absent from the set or the set contains a `needs` cycle —
    both are configuration errors the caller turns into the same
    "CONFIGURATION ERROR" shape used for an unknown `extra_gates` name.

    The same applies to a gate `inputs:` that is not a non-empty list of
    non-empty strings, to a gate `timeout_seconds:` that is not an integer >= 1, and to a `defaults.max_parallel` in *verification_cfg*
    that is not an integer >= 1 (FEAT-LOOP-2026-0253/T04), and likewise to
    `defaults.max_parallel_sessions` (FEAT-LOOP-2026-0105/T09).
    """
    defaults = (verification_cfg or {}).get("defaults") or {}
    if "max_parallel" in defaults:
        limit = defaults["max_parallel"]
        if type(limit) is not int or limit < 1:
            raise ValueError(
                f"`defaults.max_parallel` must be an integer >= 1, got {limit!r}"
            )
    if "max_parallel_sessions" in defaults:
        limit = defaults["max_parallel_sessions"]
        if type(limit) is not int or limit < 1:
            raise ValueError(
                f"`defaults.max_parallel_sessions` must be an integer >= 1, "
                f"got {limit!r}"
            )
    for gate in gate_set:
        if "tier" in gate and gate["tier"] not in GATE_TIERS:
            raise ValueError(
                f"gate {gate['name']!r} declares `tier: {gate['tier']!r}` but "
                f"it must be one of {', '.join(GATE_TIERS)}"
            )
        if "timeout_seconds" in gate:
            ceiling = gate["timeout_seconds"]
            if type(ceiling) is not int or ceiling < 1:
                raise ValueError(
                    f"gate {gate['name']!r} declares `timeout_seconds: "
                    f"{ceiling!r}` but it must be an integer >= 1"
                )
        if "inputs" not in gate:
            continue
        inputs = gate["inputs"]
        if not (isinstance(inputs, list) and inputs
                and all(isinstance(spec, str) and spec for spec in inputs)):
            raise ValueError(
                f"gate {gate['name']!r} declares `inputs: {inputs!r}` but it "
                f"must be a non-empty list of non-empty strings"
            )
    by_name = {gate["name"]: gate for gate in gate_set}
    for gate in gate_set:
        for dep in gate.get("needs") or []:
            if dep not in by_name:
                raise ValueError(
                    f"gate {gate['name']!r} declares `needs: [{dep}]` but no "
                    f"{dep!r} gate is configured in this set"
                )
    ordered: list = []
    placed: set[str] = set()
    visiting: set[str] = set()

    def visit(name: str) -> None:
        if name in placed:
            return
        if name in visiting:
            raise ValueError(
                f"`needs` cycle detected involving gate {name!r}"
            )
        visiting.add(name)
        for dep in by_name[name].get("needs") or []:
            visit(dep)
        visiting.discard(name)
        placed.add(name)
        ordered.append(by_name[name])

    for gate in gate_set:
        visit(gate["name"])
    return ordered


#: How many persisted gate logs to keep per gate name under
#: `<feature_dir>/work/gate-logs/` (#3293). The directory is gitignored
#: scratch; the cap bounds it across a long feature.
GATE_LOG_KEEP = 30

#: Total bytes of persisted gate logs to keep per feature, across every gate
#: (#3499). The count cap alone let one feature hold ~4 GB: a generator
#: `tests` log runs ~138 MB.
GATE_LOG_BUDGET_BYTES = 500 * 1024 * 1024


def _prune_gate_logs_to_budget(log_dir: Path, keep: Path) -> None:
    """Delete the oldest logs in *log_dir* until the total is within
    `GATE_LOG_BUDGET_BYTES`, never *keep* (the log just written, which the
    report names)."""
    logs = []
    for path in log_dir.glob("*.log"):
        try:
            stat = path.stat()
        except OSError:
            continue
        logs.append((stat.st_mtime, path.name, path, stat.st_size))
    total = sum(size for *_, size in logs)
    for _, _, path, size in sorted(logs):
        if total <= GATE_LOG_BUDGET_BYTES:
            break
        if path == keep:
            continue
        path.unlink(missing_ok=True)
        total -= size


def persist_gate_output(feature_dir: Path, gate_name: str,
                        out: "str | None") -> "Path | None":
    """Write a gate's full stdout+stderr to
    `<feature_dir>/work/gate-logs/<gate>-<UTC stamp>.log` and return the
    path, or None when the directory cannot be written (#3293).

    The report keeps 15 lines and the event excerpt 500 bytes; everything
    else was dropped, so the only way to learn a failing Maven test's name
    was to read `target/surefire-reports` by hand. The log is the source the
    heuristics summarise; the report names its path. Older logs beyond
    `GATE_LOG_KEEP` per gate are pruned, oldest first, and then the oldest
    across all gates until the feature is within `GATE_LOG_BUDGET_BYTES`.
    """
    feature_dir = Path(feature_dir)
    # Only a real feature folder gets a work/ tree: a placeholder such as
    # `/tmp/feat` in a unit test, or the repository root, must not.
    if not feature_dir.is_dir() or feature_dir.resolve() == Path.cwd().resolve():
        return None
    try:
        log_dir = feature_dir / "work" / "gate-logs"
        log_dir.mkdir(parents=True, exist_ok=True)
        stamp = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        safe = re.sub(r"[^A-Za-z0-9_-]", "_", gate_name)
        path = log_dir / f"{safe}-{stamp}.log"
        path.write_text(out or "", encoding="utf-8", errors="replace")
        older = sorted(log_dir.glob(f"{safe}-*.log"))
        for stale in older[:-GATE_LOG_KEEP] if len(older) > GATE_LOG_KEEP else []:
            stale.unlink(missing_ok=True)
        _prune_gate_logs_to_budget(log_dir, keep=path)
        return path
    except OSError:
        return None


# Per-gate results of the most recent fresh baseline probe / broad run
# (FEAT-LOOP-2026-0250/T03). Side channel so `probe_baseline` and
# `run_gate_broad_set` keep their return shapes; consumed (and cleared) by
# `build_phase_gate_events` where the caller owns an event list.
_PHASE_GATE_RESULTS: dict[str, list] = {"baseline": [], "broad": [], "close": []}


def build_phase_gate_events(phase: str, correlation_id: str) -> list[dict]:
    """One `gate_result` event per gate the last fresh *phase* run (`baseline`
    or `broad`) executed, with `attempt: null`. Consumes the recorded results,
    so a later call without a fresh run returns an empty list."""
    results = _PHASE_GATE_RESULTS.get(phase) or []
    _PHASE_GATE_RESULTS[phase] = []
    events = []
    for gr in results:
        events.append(build_event("gate_result", correlation_id, {
            "attempt": None,
            "gate": gr["name"],
            "ok": bool(gr["ok"]),
            "skipped": bool(gr.get("skipped", False)),
            "duration_seconds": gr.get("duration_seconds", 0),
            "phase": phase,
        }))
    return events


def _gate_shell_command(gate: dict, feature_dir: Path) -> str:
    """The string `_run_gate` hands the shell. `show_narrow` prints it too."""
    command = gate["command"].replace("{feature_dir}", str(feature_dir))
    return normalize_interpreter(command)


#: How long a timed-out gate's output thread may take to drain after the
#: process group is killed.
_GATE_PUMP_DRAIN_SECONDS = 5.0
#: A gate silent this long before its timeout reads as hung, not slow
#: (#3815): five minutes, or half the gate's timeout when that is shorter.
_GATE_HANG_SILENCE_SECONDS = 300


def _gate_timeout_line(timeout: int, silent_for: float) -> str:
    """The GATE TIMEOUT line, reading *silent_for* — how long the gate had
    printed nothing before the kill — as a likely hang or a likely slow run
    (#3815)."""
    head = f"GATE TIMEOUT: exceeded {timeout}s and was killed (process group)"
    silent = round(silent_for)
    if silent_for >= min(_GATE_HANG_SILENCE_SECONDS, timeout / 2):
        return (f"{head} — no output for the last {silent}s, likely a hang "
                f"(a test reading stdin, an infinite loop, or a wedged "
                f"subprocess) in what the last lines above show running.")
    return (f"{head} — still producing output {silent}s before the kill, so "
            f"likely slower than its limit rather than hung: raise this "
            f"gate's `timeout_seconds` in .specfuse/verification.yml, or "
            f"find what made it slower.")


def _run_gate(
    gate: dict, feature_dir: Path,
    _capture_returncodes: "dict | None" = None,
) -> dict:
    """Run one gate in its own subprocess and return its result dict (see
    `_run_gate_set`). Safe to call from a worker thread."""
    command = _gate_shell_command(gate, feature_dir)
    # shell=True is intentional: gate commands are authored by the user in
    # verification.yml and routinely use shell features (pipes, &&, glob,
    # redirects — e.g. `dotnet build && dotnet test --no-build`). The input
    # is the project's own config, not untrusted external data.
    #
    # Two hang defenses (a bare subprocess.run(timeout=) is NOT enough — on
    # timeout it SIGKILLs only the shell, leaving a hung grandchild holding the
    # output pipe so communicate() stalls past the timeout):
    #  1. stdin=DEVNULL — a gate that reads stdin (e.g. a test calling input())
    #     gets EOF immediately and fails fast instead of blocking forever.
    #  2. start_new_session + killpg (POSIX) / CREATE_NEW_PROCESS_GROUP +
    #     taskkill (Windows) on timeout — the gate runs in its own process
    #     group; on timeout the WHOLE group (shell + grandchildren) is
    #     killed, so the timer actually returns.
    is_win32 = sys.platform == "win32"
    spawn_kwargs = (
        {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)}
        if is_win32
        else {"start_new_session": True}
    )
    if is_win32:
        # cmd.exe (the shell=True default on Windows) does not understand
        # the POSIX shell syntax (&&, ||, globs, pipes) that real
        # verification.yml gate commands routinely use. Route through
        # Git-Bash instead so gate commands run unmodified across
        # platforms.
        bash = resolve_bash()
        if not bash:
            return {
                "name": gate["name"],
                "ok": False,
                "report": (
                    f"### {gate['name']}: FAIL\n```\n$ {command}\n"
                    f"No Git-Bash found — install Git for Windows "
                    f"(https://git-scm.com/download/win) so gate commands can "
                    f"run through bash.exe.\n```"
                ),
                "duration_seconds": 0,
            }
        popen_argv = [bash, "-c", command]
        popen_kwargs = dict(shell=False)
    else:
        popen_argv = command
        popen_kwargs = dict(shell=True)  # nosec B604
    _progress.gate_started(gate["name"])
    gate_started = time.monotonic()
    proc = subprocess.Popen(  # nosec B602
        popen_argv, stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
        # Gate commands run the project's own suite; the driver's pin
        # marker must not leak into them. See
        # `child_env_without_pin_marker` for the failure this prevents.
        env=gate_child_env(child_env_without_pin_marker()),  # TMPDIR: #3789
        **popen_kwargs, **spawn_kwargs,
    )
    # Output is read on a thread that stamps each line, so a timeout can say
    # how long the gate had been silent: a hang and a run slower than its
    # limit read alike in the tail, and only the silence tells them apart
    # (#3815). The join is bounded by the same deadline as the wait: a
    # grandchild that keeps the pipe open past the shell's exit times out
    # here exactly as it used to inside `communicate`.
    chunks: list[str] = []
    last_output = [gate_started]

    def _pump() -> None:
        for line in proc.stdout:
            chunks.append(line)
            last_output[0] = time.monotonic()

    pump = threading.Thread(target=_pump, daemon=True)
    pump.start()
    timeout = _gate_timeout(gate)
    try:
        proc.wait(timeout=timeout)
        pump.join(max(0.0, gate_started + timeout - time.monotonic()))
        if pump.is_alive():
            raise subprocess.TimeoutExpired(command, timeout)
        out = "".join(chunks)
        ok = proc.returncode == 0
        if _capture_returncodes is not None:
            _capture_returncodes[gate["name"]] = proc.returncode
        tail = select_gate_report_lines(
            out, window=15, returncode=proc.returncode)
        # A green gate whose oracle silently degraded is a hollow pass
        # (issue #134): force FAIL and name the degradation honestly so the
        # log reads as "oracle couldn't measure it," not "code is clean."
        if ok:
            degraded = detect_degraded_oracle(out or "")
            if degraded:
                ok = False
                tail = tail + [f"DEGRADED ORACLE: {degraded}"]
    except subprocess.TimeoutExpired:
        if is_win32:
            subprocess.run(
                ["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                capture_output=True, check=False,
            )
        else:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
        silent_for = time.monotonic() - last_output[0]
        pump.join(_GATE_PUMP_DRAIN_SECONDS)
        proc.wait()
        out = "".join(chunks)
        ok = False
        tail = select_gate_report_lines(out, window=10) + [
            _gate_timeout_line(timeout, silent_for)]
    gate_duration = round(time.monotonic() - gate_started, 3)
    _progress.gate_finished(gate["name"], ok, gate_duration)
    log_path = persist_gate_output(feature_dir, gate["name"], out)
    if log_path is not None:
        tail = tail + [f"full output: {log_path}"]
    return {
        "name": gate["name"],
        "ok": ok,
        "report": (f"### {gate['name']}: {'PASS' if ok else 'FAIL'}\n"
                   f"```\n$ {command}\n" + "\n".join(tail) + "\n```"),
        "duration_seconds": gate_duration,
    }


def gate_cache_key(gate: dict) -> "str | None":
    """The key a PASS of *gate* may be reused under (FEAT-LOOP-2026-0253/T03):
    SHA-256 over its command and the sorted (path, file mode, content digest)
    of every tracked or untracked, non-ignored file on disk that its `inputs:`
    pathspecs match.

    None -- never cached -- for a gate without `inputs:`, and whenever the
    files cannot all be read: git fails, or a match is not a file or symlink
    (a submodule, whose content this listing cannot see).
    """
    inputs = gate.get("inputs")
    if not (isinstance(inputs, list) and inputs
            and all(isinstance(spec, str) and spec for spec in inputs)):
        return None
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others",
             "--exclude-standard", "--", *inputs],
            capture_output=True, check=True,
        ).stdout
        files = []
        for raw in sorted(set(listed.split(b"\0")) - {b""}):
            path = os.fsdecode(raw)
            try:
                mode = os.lstat(path).st_mode
            except FileNotFoundError:
                continue
            if stat.S_ISLNK(mode):
                content = os.fsencode(os.readlink(path))
            elif stat.S_ISREG(mode):
                content = Path(path).read_bytes()
            else:
                return None
            files.append((path, mode, hashlib.sha256(content).hexdigest()))
    except (OSError, subprocess.CalledProcessError):
        return None
    payload = json.dumps([gate["command"], files])
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def _read_gate_cache(path: Path) -> dict:
    """The stored `{gate name: key}` of each PASS; empty when unreadable."""
    try:
        entries = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return entries if isinstance(entries, dict) else {}


def _write_gate_cache(path: Path, entries: dict) -> None:
    """Replace the cache file; a failed write only costs a later rerun."""
    # As in `persist_gate_output`: no work/ tree under a placeholder folder.
    if not path.parent.parent.is_dir():
        return
    try:
        path.parent.mkdir(exist_ok=True)
        staged = path.with_name(path.name + ".tmp")
        staged.write_text(json.dumps(entries, indent=2), encoding="utf-8")
        os.replace(staged, path)
    except OSError:
        pass


def _cached_gate_result(name: str) -> dict:
    """The result of a gate not run because its stored PASS still applies."""
    return {
        "name": name,
        "ok": True,
        "report": f"### {name}: PASS (cached)",
        "duration_seconds": 0,
        "cached": True,
    }


def _run_gate_set(
    gate_set: list, feature_dir: Path,
    _capture_returncodes: "dict | None" = None,
    max_parallel: int = 1,
    cache_path: "Path | None" = None,
) -> list[dict]:
    """Run every gate in *gate_set* and return one result dict per gate.

    Each dict is {"name": str, "ok": bool, "report": str} where "report" is
    the same PASS/FAIL fenced block `verify()` has always produced. Factored
    out of `verify()` (FEAT-2026-0051/T01) so `probe_baseline()`
    can run the `code` set independent of any work unit without duplicating the
    subprocess hang defenses (stdin=DEVNULL, process-group kill on timeout) —
    those stay exactly as they were, just in one place both callers share.

    A gate may declare `needs: [<gate>]` (FEAT-2026-0102/T01): the set runs in
    dependency order (`order_gate_set`, called by both `verify()` and
    `probe_baseline()` before this function so the CONFIGURATION ERROR path is
    shared) and a gate whose dependency failed is skipped — `ok=False`, never
    run, reported as `SKIP` rather than `FAIL` so `parse_gate_failure_signature`
    still attributes the attempt to the dependency that actually failed.

    At most `max_parallel` gates run at once (FEAT-LOOP-2026-0253/T01). A gate
    is ready once every gate it `needs` has ended; among ready gates the one
    earliest in *gate_set* starts first. At 1 each gate runs on the calling
    thread, in *gate_set* order. Results are in *gate_set* order whatever the
    finishing order. Each gate keeps its own timeout and process group, so one
    timing out does not stop the others. Only a `needs` edge to a gate earlier in *gate_set* is
    waited on, which in an `order_gate_set` order is every edge in the set.

    `_capture_returncodes` (FEAT-2026-0101/T05) is an optional out-parameter:
    when given a dict, each gate that actually spawns a subprocess records its
    raw `returncode` under its gate name. It does not change the return
    contract above — existing callers that omit it see byte-identical
    behaviour — it exists so `verify()`'s oracle path can distinguish "the
    oracle command could not even be found" (exit 127) from "the oracle ran
    and failed" without every caller having to carry that detail.

    `cache_path` (FEAT-LOOP-2026-0253/T03) is the gate result cache. Only the
    per-attempt run in `verify()` may pass it: every other run is one a
    verdict is read from, so it runs each gate. With it, a ready gate whose
    `gate_cache_key` matches its stored PASS is not run, and each PASS of a
    gate with a key is stored. It is read and written on the calling thread.
    """
    results: list = [None] * len(gate_set)
    failed_names: set[str] = set()
    earlier: set[str] = set()
    waits_on: list[set[str]] = []
    for gate in gate_set:
        waits_on.append(earlier.intersection(gate.get("needs") or []))
        earlier.add(gate["name"])
    pending = list(range(len(gate_set)))
    ended: set[str] = set()
    cache = {} if cache_path is None else _read_gate_cache(cache_path)
    keys: dict[int, str] = {}

    def finish(index: int, result: dict) -> None:
        results[index] = result
        if result["ok"] and index in keys and not result.get("cached"):
            cache[result["name"]] = keys[index]
            _write_gate_cache(cache_path, cache)
        ended.add(result["name"])
        if not result["ok"]:
            failed_names.add(result["name"])

    def take_ready() -> "int | None":
        """Remove and return the next gate to run, recording a `SKIP` for each
        ready gate passed over because its dependency failed and the stored
        result for each one served from the cache."""
        position = 0
        while position < len(pending):
            index = pending[position]
            if not waits_on[index] <= ended:
                position += 1
                continue
            pending.pop(position)
            gate = gate_set[index]
            failed_dep = next(
                (dep for dep in gate.get("needs") or [] if dep in failed_names),
                None)
            if failed_dep is not None:
                finish(index, _skipped_gate_result(gate["name"], failed_dep))
                continue
            key = None if cache_path is None else gate_cache_key(gate)
            if key is not None:
                keys[index] = key
                if cache.get(gate["name"]) == key:
                    finish(index, _cached_gate_result(gate["name"]))
                    # It may have readied a gate earlier in the list.
                    position = 0
                    continue
            return index
        return None

    if max_parallel <= 1:
        while (index := take_ready()) is not None:
            finish(index, _run_gate(
                gate_set[index], feature_dir, _capture_returncodes))
        return results

    with concurrent.futures.ThreadPoolExecutor(max_workers=max_parallel) as pool:
        running: dict = {}
        while True:
            # Submit only into a free slot: a queued gate would start in an
            # order the next completion could no longer change.
            while len(running) < max_parallel:
                index = take_ready()
                if index is None:
                    break
                running[pool.submit(
                    _run_gate, gate_set[index], feature_dir,
                    _capture_returncodes)] = index
            if not running:
                return results
            done, _ = concurrent.futures.wait(
                running, return_when=concurrent.futures.FIRST_COMPLETED)
            for future in done:
                finish(running.pop(future), future.result())


def _skipped_gate_result(name: str, failed_dep: str) -> dict:
    """The result of a gate not run because *failed_dep* did not pass."""
    return {
        "name": name,
        "ok": False,
        "report": f"### {name}: SKIP — dependency '{failed_dep}' failed",
        "skipped": True,
        "duration_seconds": 0,
    }


#: Every tier a gate's `tier:` key may name (FEAT-LOOP-2026-0266/T01). `narrow`
#: is the implicit default `resolve_gate_tiers` reads from an absent key.
GATE_TIERS = ("narrow", "broad", "close")


def resolve_gate_tiers(gate_set: list, tier: str) -> list:
    """Filter *gate_set* to the entries that run in *tier* (FEAT-2026-0109/T04).

    *tier* is `"narrow"` (per attempt), `"broad"` (once per gate) or `"close"`
    (once per tree, before a terminal close; FEAT-LOOP-2026-0266). An entry
    declaring no `tier` key runs in BOTH the narrow and broad tiers — the
    absent-key default that keeps a `verification.yml` with no tier
    declarations anywhere byte-identical to today (`GATE-02.md`). Opting a
    gate OUT of the narrow (per-attempt) run is an explicit `tier: broad`
    declaration; nothing is ever silently demoted out of the per-attempt run
    by omission. A `tier: close` gate runs only in the `"close"` tier: neither
    the narrow nor the broad tier ever returns it.
    """
    if tier == "close":
        return [gate for gate in gate_set if gate.get("tier") == "close"]
    if tier == "broad":
        return [gate for gate in gate_set if gate.get("tier") != "close"]
    return [gate for gate in gate_set
            if gate.get("tier", "narrow") not in ("broad", "close")]


def run_gate_broad_set(feature_dir: Path, cfg: "dict | None" = None) -> tuple[bool, list[dict]]:
    """Run the full `code` gate set once, independent of any single attempt
    (FEAT-2026-0109/T06's once-per-gate broad tier).

    Uses `resolve_gate_tiers(gate_set, "broad")` — the unfiltered set T04 left
    this branch defined for — so every gate configured for `code` runs here,
    including the `tier: broad` gates the per-attempt `verify()` never runs
    and the plain gates that already ran (narrowed) on every attempt. This is
    the safety net for both: a `tier: broad` gate gets its only run here, and
    an untiered gate gets one full-set run to catch anything T05's changed-file
    narrowing let through.

    Returns `(ok, failing)` in `probe_baseline`'s shape — a
    CONFIGURATION ERROR (unknown `needs:` target, no `code` gates at all) is
    reported as a single synthetic failing entry rather than raised, so the
    caller's halt path is the same for "a gate failed" and "verification.yml
    is broken" — both are equally not-a-work-unit's-fault.
    """
    if cfg is None:
        cfg = load_verification()
    _PHASE_GATE_RESULTS["broad"] = []
    gate_set = cfg.get("code") or []
    if not gate_set:
        return False, [{
            "gate": "configuration",
            "failure_class": "configuration_error",
            "failure_signature": (
                "CONFIGURATION ERROR: no 'code' gates configured in "
                ".specfuse/verification.yml. This is not a work-unit failure "
                "— fix verification.yml and re-run."
            ),
        }]
    try:
        gate_set = order_gate_set(gate_set, cfg)
    except ValueError as exc:
        return False, [{
            "gate": "configuration",
            "failure_class": "configuration_error",
            "failure_signature": (
                f"CONFIGURATION ERROR: {exc} in .specfuse/verification.yml. "
                f"This is not a work-unit failure — fix verification.yml and "
                f"re-run."
            ),
        }]
    gate_set = resolve_gate_tiers(gate_set, "broad")
    gate_results = _run_gate_set(
        gate_set, feature_dir, **_max_parallel_kwargs(cfg))
    _PHASE_GATE_RESULTS["broad"] = list(gate_results)
    failing = []
    for g in gate_results:
        if g["ok"]:
            continue
        failure_class, failure_signature = parse_gate_failure_signature(g["report"])
        entry = {
            "gate": g["name"], "failure_class": failure_class,
            "failure_signature": failure_signature,
        }
        # FEAT-LOOP-2026-0267/T03: the gate's report is dropped here, so this
        # is the only seat that can tell a refused gate from a red one. The
        # evidence rides on the entry (in memory only: `write_gate_broad_run`
        # persists named keys, and a red record is never reused).
        _cnr = detect_could_not_run(g["report"], cfg)
        if _cnr is not None:
            entry["could_not_run"] = _cnr
        failing.append(entry)
    return not failing, failing


def read_gate_broad_run(gate_file: Path) -> "dict | None":
    """Return the gate's persisted once-per-gate broad-run record, or None if
    absent, malformed, or the frontmatter fails to parse (FEAT-2026-0109/T06).

    Mirrors `read_gate_baseline`'s degrade-to-None shape: a record missing
    `tree` or `ok`, or holding the wrong type for either, is treated as "never
    run" so the caller re-runs rather than trusting a half-written block.
    """
    try:
        fm, _ = read_frontmatter(gate_file)
    except _miniyaml.MiniYAMLError:
        return None
    block = fm.get("broad_run")
    if not isinstance(block, dict):
        return None
    tree = block.get("tree")
    if not isinstance(tree, str) or not tree:
        return None
    ok = block.get("ok")
    if not isinstance(ok, bool):
        return None
    failing = block.get("failing")
    if failing is None:
        failing = []
    if not isinstance(failing, list):
        return None
    gate_set = block.get("gate_set")
    return {
        "tree": tree, "ran_at": block.get("ran_at"), "ok": ok,
        "failing": failing,
        "gate_set": gate_set if isinstance(gate_set, str) and gate_set else None,
        "duration_seconds": block.get("duration_seconds"),
    }


def write_gate_broad_run(
    gate_file: Path, tree: str, ran_at: str, ok: bool, failing: list[dict],
    gate_set: str = "", duration_seconds: float = 0,
) -> None:
    """Persist a once-per-gate broad-run result into the gate file's
    `broad_run:` frontmatter block (FEAT-2026-0109/T06), via
    `write_frontmatter_block` — the same no-reflow writer `write_gate_baseline`
    uses, so a gate file's `feature_oracle` and `baseline:` lines survive this
    write byte-identical.
    """
    lines = [
        "broad_run:", f"  tree: {tree}", f"  ran_at: {ran_at}",
        f"  ok: {'true' if ok else 'false'}",
        f"  gate_set: {_yaml_double_quote(gate_set)}",
    ]
    if not failing:
        lines.append("  failing: []")
    else:
        lines.append("  failing:")
        for entry in failing:
            lines.append(f"    - gate: {entry['gate']}")
            lines.append(f"      failure_class: {entry['failure_class']}")
            lines.append(
                f"      failure_signature: "
                f"{_yaml_double_quote(str(entry['failure_signature']))}"
            )
    lines.append(f"  duration_seconds: {duration_seconds}")
    write_frontmatter_block(gate_file, "broad_run", lines)


def gate_broad_run_check(
    gate_file: Path, feature_dir: Path, cfg: dict,
) -> tuple[bool, list[dict], bool]:
    """Run the once-per-gate broad set unless it already ran at this tree
    (FEAT-2026-0109/T06).

    Tree-keyed the same way `gate_baseline_check` is: a bookkeeping commit (a
    driver restart's "halted for driver restart" commit, an auto-close's
    RETROSPECTIVE update) changes `HEAD` but never the tracked-source tree
    `_current_tree_hash` reads, so resuming into the same gate after a restart
    finds the prior record and skips re-running. A tree with no prior record,
    or one that has moved, always re-runs and persists the fresh result.

    Returns `(ok, failing, ran)` — `ran` is False on a skip (nothing new to
    commit) and True when this call actually executed the gate set.
    """
    tree = _reuse_tree_key()
    gate_set = _reuse_gate_set_digest(cfg, "broad")
    existing = read_gate_broad_run(gate_file)
    # Reuse only a GREEN record — T10's rule, which applies to any cached
    # verdict and not just the baseline's. `_current_tree_hash` excludes
    # `.specfuse/` (correct: bookkeeping commits write there on every gate
    # entry), but the `code` set READS `.specfuse/` — the corpus lint walks
    # feature folders, as do the roadmap-link, arm-sweep and event-type gates.
    # So a red verdict recorded against `.specfuse/` content cannot be
    # invalidated by the `.specfuse/`-side change that fixes it, and the gate
    # replays a failure that no longer exists. That livelocked this gate twice:
    # once through the baseline record (fixed by T10) and once through this
    # one, which T10 did not cover.
    # FEAT-LOOP-2026-0266/T02: the key is `_reuse_tree_key()` (also dropping the
    # changelog path) and the record must carry the digest of the gate set that
    # would run now; a record without `gate_set` is never reused.
    if (existing is not None and tree is not None
            and existing["tree"] == tree and existing["ok"]
            and existing.get("gate_set") == gate_set):
        return existing["ok"], existing["failing"], False
    t0 = time.monotonic()
    ok, failing = run_gate_broad_set(feature_dir, cfg)
    duration = round(time.monotonic() - t0, 3)
    ran_at = dt.datetime.now(dt.timezone.utc).isoformat()
    write_gate_broad_run(
        gate_file, tree or "", ran_at, ok, failing, gate_set, duration)
    return ok, failing, True


def run_gate_close_set(feature_dir: Path, cfg: "dict | None" = None) -> tuple[bool, list[dict]]:
    """Run the `tier: close` gates of the `code` set once (FEAT-LOOP-2026-0266/T01).

    The set is filtered to the close tier BEFORE `order_gate_set`, so a close
    gate whose `needs:` names a gate outside the close set is the existing
    "no 'x' gate is configured in this set" configuration error (decision 10).
    Returns `(ok, failing)` in `run_gate_broad_set`'s shape; a configuration
    error is one synthetic failing entry.
    """
    if cfg is None:
        cfg = load_verification()
    _PHASE_GATE_RESULTS["close"] = []
    gate_set = resolve_gate_tiers(cfg.get("code") or [], "close")
    try:
        gate_set = order_gate_set(gate_set, cfg)
    except ValueError as exc:
        return False, [{
            "gate": "configuration",
            "failure_class": "configuration_error",
            "failure_signature": (
                f"CONFIGURATION ERROR: {exc} in .specfuse/verification.yml. "
                f"This is not a work-unit failure — fix verification.yml and "
                f"re-run."
            ),
        }]
    gate_results = _run_gate_set(
        gate_set, feature_dir, **_max_parallel_kwargs(cfg))
    _PHASE_GATE_RESULTS["close"] = list(gate_results)
    failing = []
    for g in gate_results:
        if g["ok"]:
            continue
        failure_class, failure_signature = parse_gate_failure_signature(g["report"])
        entry = {
            "gate": g["name"], "failure_class": failure_class,
            "failure_signature": failure_signature,
        }
        _cnr = detect_could_not_run(g["report"], cfg)
        if _cnr is not None:
            entry["could_not_run"] = _cnr
        failing.append(entry)
    return not failing, failing


def read_gate_close_suite(gate_file: Path) -> "dict | None":
    """Return the gate's persisted `close_suite:` record, or None if absent,
    malformed, or the frontmatter fails to parse (FEAT-LOOP-2026-0266/T01).
    Same degrade-to-None shape as `read_gate_broad_run`."""
    try:
        fm, _ = read_frontmatter(gate_file)
    except _miniyaml.MiniYAMLError:
        return None
    block = fm.get("close_suite")
    if not isinstance(block, dict):
        return None
    tree = block.get("tree")
    if not isinstance(tree, str) or not tree:
        return None
    ok = block.get("ok")
    if not isinstance(ok, bool):
        return None
    failing = block.get("failing")
    if failing is None:
        failing = []
    if not isinstance(failing, list):
        return None
    gate_set = block.get("gate_set")
    return {
        "tree": tree, "ran_at": block.get("ran_at"), "ok": ok,
        "failing": failing, "duration_seconds": block.get("duration_seconds"),
        "gate_set": gate_set if isinstance(gate_set, str) and gate_set else None,
    }


def write_gate_close_suite(
    gate_file: Path, tree: str, ran_at: str, ok: bool, failing: list[dict],
    duration_seconds: float = 0, gate_set: str = "",
) -> None:
    """Persist a close-suite result into the gate file's `close_suite:` block
    via `write_frontmatter_block`, so other frontmatter lines survive
    byte-identical (FEAT-LOOP-2026-0266/T01)."""
    lines = [
        "close_suite:", f"  tree: {tree}", f"  ran_at: {ran_at}",
        f"  ok: {'true' if ok else 'false'}",
        f"  gate_set: {_yaml_double_quote(gate_set)}",
    ]
    if not failing:
        lines.append("  failing: []")
    else:
        lines.append("  failing:")
        for entry in failing:
            lines.append(f"    - gate: {entry['gate']}")
            lines.append(f"      failure_class: {entry['failure_class']}")
            lines.append(
                f"      failure_signature: "
                f"{_yaml_double_quote(str(entry['failure_signature']))}"
            )
    lines.append(f"  duration_seconds: {duration_seconds}")
    write_frontmatter_block(gate_file, "close_suite", lines)


def gate_close_suite_check(
    gate_file: Path, feature_dir: Path, cfg: dict,
) -> tuple[bool, list[dict], bool]:
    """Run the `tier: close` set unless a GREEN record already covers this
    tree (FEAT-LOOP-2026-0266/T01), as `gate_broad_run_check` does for the
    broad set. Returns `(ok, failing, ran)`."""
    tree = _reuse_tree_key()
    gate_set = _reuse_gate_set_digest(cfg, "close")
    existing = read_gate_close_suite(gate_file)
    # Green-only reuse, for the reason `gate_broad_run_check` documents; the
    # record's `gate_set` must match too (FEAT-LOOP-2026-0266/T02).
    if (existing is not None and tree is not None
            and existing["tree"] == tree and existing["ok"]
            and existing.get("gate_set") == gate_set):
        return existing["ok"], existing["failing"], False
    t0 = time.monotonic()
    ok, failing = run_gate_close_set(feature_dir, cfg)
    duration = round(time.monotonic() - t0, 3)
    ran_at = dt.datetime.now(dt.timezone.utc).isoformat()
    write_gate_close_suite(
        gate_file, tree or "", ran_at, ok, failing, duration, gate_set)
    return ok, failing, True


def _test_module_name(path: str) -> str:
    """Convert a `tests/...` file path to its dotted unittest module name."""
    module = path[:-3] if path.endswith(".py") else path
    return module.replace("/", ".").replace("\\", ".")


#: `select_narrow_test_modules`' and `resolve_narrow_command`'s absent-key
#: defaults (FEAT-2026-0110/T01) — chosen to reproduce, byte-for-byte, the
#: pre-`narrow_selection` behaviour `GATE-01.md`'s table documents: Python
#: tests under `tests/`, dotted module names, substituted verbatim, joined
#: with a single space.
DEFAULT_NARROW_SELECTION_CONFIG = {
    "test_roots": ["tests/"],
    "format": "python_module",
    "item_template": "{module}",
    "separator": " ",
}

#: The only `format` values `render_selected_tests` knows how to render
#: (FEAT-2026-0110/T02). An unknown value is a CONFIGURATION ERROR, never a
#: silent fallback to the gate's full `command` — see
#: `resolve_narrow_selection_config`'s docstring.
NARROW_SELECTION_FORMATS = {"python_module", "class_name", "path"}


def resolve_narrow_selection_config(gate: "dict | None") -> dict:
    """Read a `code` gate's optional `narrow_selection` block
    (FEAT-2026-0110/T01), defaulting every key absent from it — and the
    whole block when *gate* declares none at all — to
    `DEFAULT_NARROW_SELECTION_CONFIG`, the same shape `resolve_gate_tiers`
    uses for its own optional per-gate key. A `verification.yml` with no
    `narrow_selection` anywhere resolves to exactly this default on every
    gate, which is what keeps this repo's own gate set byte-identical to
    before this key existed.

    A `format` outside `NARROW_SELECTION_FORMATS` raises ValueError
    naming the gate (FEAT-2026-0110/T02) rather than falling back to the
    gate's full command: an empty selection already takes that fallback
    path by design, and a typo'd `format` silently taking the same path
    would leave a project with no way to tell why narrowing never took
    effect. `verify()`, the only caller in the resolution chain that has
    `.specfuse/verification.yml` in scope, turns this into the
    "CONFIGURATION ERROR" shape shared with `order_gate_set`.

    `changed_path_map` and `always` (FEAT-LOOP-2026-0254/T03) have no default:
    the result carries each only when the gate declares it. A wrong type
    raises ValueError the same way.
    """
    cfg = (gate or {}).get("narrow_selection") or {}
    fmt = cfg.get("format", DEFAULT_NARROW_SELECTION_CONFIG["format"])
    if fmt not in NARROW_SELECTION_FORMATS:
        gate_name = (gate or {}).get("name", "<unknown>")
        raise ValueError(
            f"gate {gate_name!r} declares `narrow_selection.format: {fmt!r}` "
            f"which is not one of {sorted(NARROW_SELECTION_FORMATS)}"
        )
    declared_sources = _read_declared_sources(cfg, (gate or {}).get("name", "<unknown>"))
    return {
        **declared_sources,
        "test_roots": cfg.get("test_roots", DEFAULT_NARROW_SELECTION_CONFIG["test_roots"]),
        "format": fmt,
        "item_template": cfg.get("item_template", DEFAULT_NARROW_SELECTION_CONFIG["item_template"]),
        "separator": cfg.get("separator", DEFAULT_NARROW_SELECTION_CONFIG["separator"]),
    }


def _is_pathspec_list(value: object) -> bool:
    return isinstance(value, list) and all(
        isinstance(item, str) and item for item in value)


#: The list shape `changed_path_map` takes, as error messages show it.
_CHANGED_PATH_MAP_SHAPE = (
    'changed_path_map:\n'
    '  - paths: ["docs/**", "*.md"]\n'
    '    tests: []'
)


def _read_changed_path_map(entries: object, gate_name: str) -> "list[dict]":
    """*entries* checked as a list of `{paths, tests}` mappings (#3652). A list,
    because `_miniyaml` accepts only plain names as mapping keys, so a map keyed
    by pathspec cannot be written in a real `verification.yml`.
    """
    where = f"gate {gate_name!r} declares `narrow_selection.changed_path_map`"
    # ValueError even for a wrong type: callers turn it into CONFIGURATION ERROR.
    if isinstance(entries, dict):
        first = next(iter(entries), None)
        raise ValueError(  # noqa: TRY004
            f"{where} as a mapping; it must be a list. Rewrite it from entry 0 "
            f"(key {first!r}) in this shape:\n{_CHANGED_PATH_MAP_SHAPE}"
        )
    if not isinstance(entries, list):
        raise ValueError(  # noqa: TRY004
            f"{where}: {entries!r} which is not a list of this shape:\n"
            f"{_CHANGED_PATH_MAP_SHAPE}"
        )
    for index, entry in enumerate(entries):
        if not (isinstance(entry, dict) and set(entry) == {"paths", "tests"}):
            problem = "is not a mapping with exactly the keys `paths` and `tests`"
        elif not (_is_pathspec_list(entry["paths"]) and entry["paths"]):
            problem = "has a `paths` that is not a non-empty list of non-empty strings"
        elif not _is_pathspec_list(entry["tests"]):
            problem = "has a `tests` that is not a list of non-empty strings"
        else:
            continue
        raise ValueError(f"{where} entry {index}: {entry!r} which {problem}")
    return entries


def _read_declared_sources(cfg: dict, gate_name: str) -> dict:
    """The type-checked `changed_path_map` and `always` keys *cfg* declares."""
    declared: dict = {}
    if "changed_path_map" in cfg:
        declared["changed_path_map"] = _read_changed_path_map(
            cfg["changed_path_map"], gate_name)
    if "always" in cfg:
        if not _is_pathspec_list(cfg["always"]):
            raise ValueError(
                f"gate {gate_name!r} declares `narrow_selection.always: "
                f"{cfg['always']!r}` which is not a list of non-empty strings"
            )
        declared["always"] = cfg["always"]
    return declared


# Extensions a test runner can load as a test source (#3855). `format: path`
# and `format: class_name` pass only these, or an extensionless path such as a
# directory; data a unit produces under a test root (golden images, JSON
# fixtures, snapshots) still counts for the deliverable check, never the runner.
TEST_SOURCE_SUFFIXES = frozenset({
    ".bats", ".c", ".cc", ".cjs", ".clj", ".cpp", ".cs", ".cts", ".cxx",
    ".dart", ".erl", ".ex", ".exs", ".feature", ".fs", ".go", ".groovy",
    ".java", ".jl", ".js", ".jsx", ".kt", ".kts", ".lua", ".m", ".mjs",
    ".mm", ".mts", ".php", ".py", ".r", ".rb", ".robot", ".rs", ".scala",
    ".sh", ".swift", ".ts", ".tsx", ".vb", ".zig",
})


def _is_test_source_path(path: str) -> bool:
    """True when *path* names a test source or has no extension (#3855)."""
    if path.endswith(("/", "\\")):
        return True
    suffix = Path(path).suffix.lower()
    return not suffix or suffix in TEST_SOURCE_SUFFIXES


def render_selected_tests(paths: "list[str]", config: dict) -> "list[str]":
    """Render *paths* (already filtered to *config*'s `test_roots`) through
    *config*'s `format` and `item_template` (FEAT-2026-0110/T01).

    `format: python_module` (the default) is `_test_module_name`'s dotted
    conversion — the only shape today's Python-only selection ever produced.
    `format: class_name` takes the bare file stem instead (`FooTest.java` ->
    `FooTest`), which is what a JVM test runner's `-Dtest=` flag wants.
    `format: path` takes *p* verbatim, unchanged. Either way, the result is
    substituted into `item_template` (default `"{module}"`, i.e. verbatim)
    before returning. *config*'s `format` is assumed already validated by
    `resolve_narrow_selection_config` — this function never sees an unknown
    one.

    `python_module` skips any path that is not an importable `.py` file — a
    fixture glob or data file under `tests/` is something a unit legitimately
    produces, and turning it into a dotted name hands unittest a module it
    cannot import, failing every attempt identically (#3539). `path` and
    `class_name` skip a file whose extension is not a test source extension
    (`TEST_SOURCE_SUFFIXES`): a golden PNG or a JSON fixture handed to a test
    runner crashes its loader the same way on every attempt (#3855). A path
    with no extension, such as a directory, is kept.
    """
    fmt = config["format"]
    items = []
    for p in paths:
        if fmt in ("class_name", "path") and not _is_test_source_path(p):
            continue
        if fmt == "class_name":
            module = Path(p).stem
        elif fmt == "path":
            module = p
        else:
            if not p.endswith(".py") or any(c in p for c in "*?["):
                continue
            module = _test_module_name(p)
        items.append(config["item_template"].format(module=module))
    return items


def select_narrow_test_modules(
    wu: WorkUnit, config: "dict | None" = None,
) -> "list[str] | None":
    """This unit's own declared test paths (FEAT-2026-0109/T04) — the entries
    of its `produces:` list that live under *config*'s `test_roots` (default
    `["tests/"]`), rendered per *config*'s `format` (FEAT-2026-0110/T01).
    Returns None, never `[]`, when the selection is empty, so the caller's
    fail-safe fallback (`GATE-02.md`: "fail safe, never open") always has an
    unambiguous trigger.

    This is the `produces:` half of the narrow selection only.
    `resolve_narrow_selection` unions it with the other sources and decides
    when the gate runs its full command.
    """
    config = config or DEFAULT_NARROW_SELECTION_CONFIG
    modules = render_selected_tests(
        _paths_under_test_roots(wu.produces, config), config)
    return modules or None


def _paths_under_test_roots(paths: "list[str]", config: dict) -> "list[str]":
    """The entries of *paths* that live under *config*'s `test_roots`."""
    roots = config["test_roots"]
    return [
        p for p in paths
        if any(p.startswith(root) or p.startswith(root.replace("/", "\\"))
               for root in roots)
    ]


def missing_runs_tests_error(gates: "list[dict]", wu: WorkUnit) -> "str | None":
    """The CONFIGURATION ERROR for the first `runs_tests:` path under a
    narrowing gate's `test_roots` that does not exist on disk
    (FEAT-LOOP-2026-0254/T02), or None.

    Only gates declaring `narrow_command` select tests, so only theirs are
    checked. Raises ValueError as `resolve_narrow_selection_config` does.
    """
    for gate in gates:
        if not gate.get("narrow_command"):
            continue
        config = resolve_narrow_selection_config(gate)
        for path in _paths_under_test_roots(wu.runs_tests, config):
            if not Path(path).exists():
                return (
                    f"CONFIGURATION ERROR: {wu.file} declares `runs_tests: "
                    f"{path}`, selected by gate {gate['name']!r}, but that "
                    f"path does not exist. This is not a work-unit failure — "
                    f"fix {wu.file.name} and re-run."
                )
    return None


# --------------------------------------------------------------------------- #
# FEAT-2026-0109/T05 — "tests touching changed files": a measured map, not a
# guessed one. `GATE-02-REVIEW.md` § "Tests touching changed files" records
# why line-granularity coverage contexts were chosen over an import-graph or
# path-convention rule: this repo's `specfuse/loop/loop.py` is one ~9k-line
# module that most test modules import, so anything coarser than "which
# lines did a test actually execute" cannot narrow it.
# --------------------------------------------------------------------------- #

#: Where the changed-file test map is persisted (FEAT-2026-0109/T05). Not
#: committed — it is derived from a coverage run, like `.coverage` itself
#: (already gitignored) — and never written by an attempt, only by the
#: once-per-gate broad run (T06), so `reset_preserving_events`'s untracked
#: sweep (which only deletes paths that appeared SINCE the WU's pre-dispatch
#: snapshot) never touches a copy that predates the WU it is consulted from.
CHANGED_FILE_TEST_MAP_PATH = Path(".specfuse-changed-file-test-map.json")

#: The `coverage run --source=` root the map is built from (matches
#: `.specfuse/verification.yml`'s `tests` gate). Changed paths outside this
#: prefix (test files, docs, config) are a different question T04's declared-
#: test selection already answers — feeding them to the map would report a
#: false "unmapped path" on every attempt that merely adds a test file.
CHANGED_FILE_TEST_MAP_SOURCE_PREFIX = "specfuse/"

#: The directory `coverage run ... -m unittest discover -s tests` (the
#: `tests` gate's broad command) passes to `-s`. `discover -s tests` with no
#: `-t` makes `tests` its own top-level dir, so dynamic-context test ids come
#: back as bare module names (`test_foo.Class.method`), not dotted from the
#: repo root — but the narrow tier invokes `python3 -m unittest
#: {selected_test_modules}` FROM the repo root, which needs the `tests.`
#: prefix `_test_module_name` already puts on declared paths. This constant
#: is what `_coverage_context_module` reattaches.
CHANGED_FILE_TEST_MAP_TEST_ROOT = "tests"


def _coverage_context_module(
    context: str, test_root: str = CHANGED_FILE_TEST_MAP_TEST_ROOT,
) -> "str | None":
    """Convert a `dynamic_context = "test_function"` context (a unittest test
    id) to its dotted MODULE name, reattaching *test_root* — the same
    granularity `_test_module_name` already selects at, and the same dotted
    form it produces (FEAT-2026-0109/T05).

    Returns None for a context that is not a test id: the empty string
    coverage.py records for lines executed outside any test (e.g. at import
    time), or any name with too few dotted segments to carry a `Class.method`
    suffix.
    """
    if not context:
        return None
    parts = context.split(".")
    if len(parts) < 3:
        return None
    module = ".".join(parts[:-2])
    if test_root and not module.startswith(f"{test_root}."):
        module = f"{test_root}.{module}"
    return module


def build_changed_file_test_map(
    coverage_data_path: str = ".coverage",
    test_root: str = CHANGED_FILE_TEST_MAP_TEST_ROOT,
) -> dict:
    """Build the changed-file -> test-module map from a coverage run recorded
    with `dynamic_context = "test_function"` (FEAT-2026-0109/T05).

    Reads the coverage.py SQLite data at *coverage_data_path* through the
    `coverage` package's own reader — the same data the `coverage` gate
    already reports over, so this asks nothing new of the broad run beyond
    turning on dynamic contexts. For every measured file, records which test
    modules' contexts executed which lines.

    Stamped with `git rev-parse HEAD` and T02's `_current_tree_hash()` at
    build time, read from the process's own working directory (the repo
    root the broad run executes in, not *coverage_data_path*'s location) —
    `is_map_stale` uses `sha` to test ancestry against the tree consulting
    the map later.

    `coverage` is a dev-only dependency (`pyproject.toml`'s `dev` extra), so
    the import is deferred to this call rather than module load time — a
    production install with no dev extras must still be able to import this
    module.
    """
    import coverage

    data = coverage.CoverageData(basename=coverage_data_path)
    data.read()
    base_dir = Path(coverage_data_path).resolve().parent
    files: dict = {}
    for file_path in data.measured_files():
        try:
            rel = str(Path(file_path).resolve().relative_to(base_dir))
        except ValueError:
            rel = file_path
        rel = rel.replace("\\", "/")
        contexts_by_line = data.contexts_by_lineno(file_path)
        line_modules: dict = {}
        for lineno, contexts in contexts_by_line.items():
            modules = sorted({
                module for c in contexts
                if (module := _coverage_context_module(c, test_root)) is not None
            })
            if modules:
                line_modules[str(lineno)] = modules
        if line_modules:
            files[rel] = line_modules
    sha_result = subprocess.run(
        ["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=False,
    )
    return {
        "sha": sha_result.stdout.strip() or None,
        "tree": _current_tree_hash(),
        "files": files,
    }


def write_changed_file_test_map(path: "Path | None" = None,
                                 coverage_data_path: str = ".coverage") -> None:
    """Build and persist the changed-file test map to *path* (default
    `CHANGED_FILE_TEST_MAP_PATH`) (FEAT-2026-0109/T05). Called once per gate,
    after the broad run's `coverage run` has produced fresh contexts —
    never by an attempt (see `CHANGED_FILE_TEST_MAP_PATH`'s docstring).
    """
    target = path or CHANGED_FILE_TEST_MAP_PATH
    target.write_text(json.dumps(build_changed_file_test_map(coverage_data_path)))


def read_changed_file_test_map(path: "Path | None" = None) -> "dict | None":
    """Read the persisted changed-file test map, or None if absent,
    unparseable, or malformed (FEAT-2026-0109/T05) — mirrors
    `read_gate_baseline`'s "never raise, treat as never-built" shape. A
    corrupt or missing map must fail toward the selector's fallback, not
    crash the driver mid-attempt.
    """
    target = path or CHANGED_FILE_TEST_MAP_PATH
    if not target.is_file():
        return None
    try:
        data = json.loads(target.read_text())
    except (json.JSONDecodeError, OSError, UnicodeDecodeError):
        return None
    if not isinstance(data, dict) or not isinstance(data.get("files"), dict):
        return None
    return data


def is_map_stale(map_data: dict) -> bool:
    """True if *map_data* was not built at an ancestor of the current tree
    (FEAT-2026-0109/T05) — its recorded `sha` fails `git merge-base
    --is-ancestor <sha> HEAD`, so its line -> test associations describe a
    tree the current one did not grow from and cannot be trusted. A missing,
    non-string `sha`, or one git cannot resolve at all, is treated as stale —
    fail toward refusing an unverifiable record, never toward trusting one.
    """
    sha = map_data.get("sha")
    if not isinstance(sha, str) or not sha:
        return True
    result = subprocess.run(
        ["git", "merge-base", "--is-ancestor", sha, "HEAD"],
        capture_output=True, check=False,
    )
    return result.returncode != 0


def select_tests_for_changed_files(
    changed_lines_by_path: "dict[str, list[int] | None]",
    map_path: "Path | None" = None,
) -> "list[str] | None":
    """The changed-file half of "tests touching changed files"
    (FEAT-2026-0109/T05) — the test modules whose contexts executed the
    changed lines of *changed_lines_by_path* (path -> changed line numbers,
    or `None` to mean "treat every mapped line of this path as changed",
    e.g. when precise line numbers were not available), read from the map a
    real coverage run with `dynamic_context` produced.

    Returns None — "unresolvable" — for every fail-safe trigger
    `GATE-02.md` names: no map on disk, a stale map (`is_map_stale`), or any
    changed path absent from the map (a brand-new source file is exactly
    this case, and the map — built before the file existed — cannot cover
    it). The caller's fallback then runs the gate's full command; this
    function never returns an answer narrower than that.

    An empty *changed_lines_by_path* resolves to `[]`, distinct from None
    ("could not resolve") — a WU that changed nothing under the coverage
    source root has nothing for this half to add, which is not a failure.
    """
    if not changed_lines_by_path:
        return []
    map_data = read_changed_file_test_map(map_path)
    if map_data is None or is_map_stale(map_data):
        return None
    files = map_data["files"]
    modules: set = set()
    for path, changed_lines in changed_lines_by_path.items():
        entry = files.get(path.replace("\\", "/"))
        if entry is None:
            return None
        lines = changed_lines if changed_lines is not None else [
            int(n) for n in entry
        ]
        touched = {m for lineno in lines for m in entry.get(str(lineno), [])}
        if not touched:
            # every changed line is unmapped for this path — same fail-safe
            # trigger as the path being absent entirely.
            return None
        modules.update(touched)
    return sorted(modules)


def _list_pathspec(spec: str) -> "set[str] | None":
    """The tracked or untracked, non-ignored paths git pathspec *spec* matches
    -- the listing `gate_cache_key` applies to `inputs:`, so `verification.yml`
    has one glob dialect. None when git cannot answer.
    """
    try:
        listed = subprocess.run(
            ["git", "ls-files", "-z", "--cached", "--others",
             "--exclude-standard", "--", spec],
            capture_output=True, check=True,
        ).stdout
    except Exception:  # noqa: BLE001 - the caller fails safe on None
        return None
    return {os.fsdecode(raw) for raw in listed.split(b"\0") if raw}


def _is_selectable_test(path: str, config: dict) -> bool:
    """Whether *path* can be handed to the runner: a file on disk, under
    *config*'s `test_roots`, that its `format` renders.
    """
    return bool(
        _paths_under_test_roots([path], config)
        and os.path.isfile(path)
        and render_selected_tests([path], config))


def _expand_declared_tests(gate_name: str, config: dict) -> "dict[str, list[str]]":
    """Each test pathspec in *config*'s `changed_path_map` `tests` and `always`,
    expanded to the test files it matches (FEAT-LOOP-2026-0254/T03).

    Every entry is expanded, whether or not this attempt uses it: one matching
    no test file raises ValueError, so a typo cannot sit unnoticed until the
    attempt that needed it.
    """
    entries = [
        (f"changed_path_map[{index}].tests", spec)
        for index, entry in enumerate(config.get("changed_path_map", []))
        for spec in entry["tests"]
    ]
    entries += [("always", spec) for spec in config.get("always", [])]
    expanded: "dict[str, list[str]]" = {}
    for where, spec in entries:
        matches = sorted(
            path for path in _list_pathspec(spec) or ()
            if _is_selectable_test(path, config))
        if not matches:
            raise ValueError(
                f"gate {gate_name!r} declares `narrow_selection.{where}` entry "
                f"{spec!r} which matches no test file under test_roots "
                f"{config['test_roots']}"
            )
        expanded[spec] = matches
    return expanded


def _select_tests_for_changed_paths(
    changed_paths: "list[str]", config: dict,
    expanded: "dict[str, list[str]]",
) -> "tuple[list[str] | None, list[str]]":
    """The test files *changed_paths* call for: a changed test selects itself,
    and every `changed_path_map` entry with a `paths` pathspec a path matches
    contributes its `tests`. None -- run the full command -- when some path is
    neither a selectable test nor matched by any entry (`tests: []` counts as a
    match), or when git cannot match a pathspec. The second value is those unmatched paths, sorted
    (empty when git was what failed).
    """
    selected: "set[str]" = set()
    known: "set[str]" = set()
    for path in changed_paths:
        # Under `test_roots` selects itself. A deleted file or a non-test the
        # `format` cannot render does not, and needs an entry like any other path.
        if _is_selectable_test(path, config):
            selected.add(path)
            known.add(path)
    for entry in config["changed_path_map"]:
        matched: "set[str]" = set()
        for pathspec in entry["paths"]:
            listed = _list_pathspec(pathspec)
            if listed is None:
                return None, []
            matched |= listed.intersection(changed_paths)
        if not matched:
            continue
        known |= matched
        for spec in entry["tests"]:
            selected.update(expanded[spec])
    unmapped = sorted(set(changed_paths) - known)
    if unmapped:
        return None, unmapped
    return sorted(selected), []


def attempt_changed_paths(feature_dir: Path) -> "list[str] | None":
    """This attempt's changed paths (FEAT-LOOP-2026-0254/T03): tracked changes
    against HEAD plus untracked, non-ignored files, minus everything under
    *feature_dir*, which the loop itself writes on every attempt.

    None when git cannot answer. That is not "nothing changed": a gate with a
    `changed_path_map` must then run its full command.
    """
    paths: "set[str]" = set()
    try:
        # `--no-renames`: a rename must report the path it removed too.
        for argv in (
            ["git", "diff", "--name-only", "--no-renames", "-z", "HEAD"],
            ["git", "ls-files", "--others", "--exclude-standard", "-z"],
        ):
            listed = subprocess.run(argv, capture_output=True, check=True,
                                    env=child_env_without_pin_marker()).stdout
            paths.update(
                os.fsdecode(raw) for raw in listed.split(b"\0") if raw)
        feature_prefix = Path(os.path.relpath(
            Path(feature_dir).resolve(), Path.cwd().resolve())).as_posix() + "/"
    except Exception:  # noqa: BLE001 - see docstring
        return None
    return sorted(p for p in paths if not p.startswith(feature_prefix))


#: Whether the changed-file half of the per-attempt selection participates
#: (FEAT-2026-0109/T05). **Default OFF, on measured evidence.** Gate 2's close
#: measured the half forcing a full-command fallback on 2 of 3 tiered attempts,
#: because the source->test map it needs was never built: every unit in that
#: gate edited `specfuse/loop/loop.py`, which resolves to no test module, so
#: `select_tests_for_changed_files` returned None and took the whole selection
#: with it. Realised effect on that gate was **+38.4s (+5.7%) — the tier cost
#: more than it saved**. With this half off, the declared-tests rule alone
#: measured **-43.4%** on the same attempts, and the mechanism itself is sound:
#: the narrow tier ran 5.3-10.2s against 169.4s, matching the 6s prediction.
#:
#: T05's code and tests are deliberately kept, not deleted — the capability is
#: correct and stays exercised (its tests set this flag). What is missing is
#: the map, which is its own design problem and is tracked as gate 2's review
#: question Q4. Flip this to True in the same change that lands the map.
CHANGED_FILE_SELECTION_ENABLED = False


@dataclass
class NarrowSelection:
    """One gate's per-attempt selection with its parts
    (FEAT-LOOP-2026-0254/T04), resolved once so the command, the fallback note
    and the `gate_result` event all read the same result.

    The four source lists hold the rendered items each source contributed,
    which may overlap. `modules` is their union (plus the coverage half's, when
    enabled), or None when the gate must run its full command. `unmapped` is
    the changed paths that forced that, sorted.
    """
    modules: "list[str] | None" = None
    produces: "list[str]" = field(default_factory=list)
    runs_tests: "list[str]" = field(default_factory=list)
    changed_path_map: "list[str]" = field(default_factory=list)
    always: "list[str]" = field(default_factory=list)
    unmapped: "list[str]" = field(default_factory=list)

    @property
    def narrowed(self) -> bool:
        return bool(self.modules)

    def as_payload(self) -> dict:
        """The `selection` object of a `gate_result` event."""
        return {
            "narrowed": self.narrowed,
            "produces": list(self.produces),
            "runs_tests": list(self.runs_tests),
            "changed_path_map": list(self.changed_path_map),
            "always": list(self.always),
            "unmapped": list(self.unmapped),
        }


def resolve_narrow_selection(
    wu: WorkUnit,
    changed_lines_by_path: "dict[str, list[int] | None] | None" = None,
    map_path: "Path | None" = None,
    gate: "dict | None" = None,
    changed_paths: "list[str] | None" = None,
) -> NarrowSelection:
    """The full per-attempt test selection (FEAT-2026-0109/T05): the union of
    the unit's own declared test paths (T04's `select_narrow_test_modules`,
    joined by its `runs_tests:` paths, FEAT-LOOP-2026-0254/T01)
    and whatever `select_tests_for_changed_files` resolves for
    *changed_lines_by_path*. "The map may add, never subtract"
    (`GATE-02.md`) — but an unresolvable changed-file half is not silently
    dropped either: it forces the same fallback an empty selection does,
    because a changed source file this feature cannot vouch for is exactly
    the case the fail-safe design exists to catch, not one to run narrower
    for.

    A gate's `changed_path_map` (FEAT-LOOP-2026-0254/T03) adds the tests
    *changed_paths* call for, whatever `CHANGED_FILE_SELECTION_ENABLED` says;
    a path it does not know, or *changed_paths* of None, forces the fallback.
    `always` joins a selection that narrows and never makes an empty one
    narrow.

    `modules` is None exactly when the caller must fall back to the gate's full
    command: nothing resolved at all, or the changed-file half was
    unresolvable while there was something for it to resolve.
    """
    config = resolve_narrow_selection_config(gate)
    parts = NarrowSelection(
        produces=select_narrow_test_modules(wu, config) or [],
        runs_tests=render_selected_tests(
            _paths_under_test_roots(wu.runs_tests, config), config),
    )
    declared = parts.produces
    if wu.runs_tests:
        # Same filter and rendering as `produces:`. Only this branch sorts
        # and dedupes: without `runs_tests:` the selection stays as it was.
        declared = sorted(set(declared) | set(parts.runs_tests))
    expanded = _expand_declared_tests((gate or {}).get("name", "<unknown>"), config)
    if "changed_path_map" in config:
        if changed_paths is None:
            return parts
        mapped, parts.unmapped = _select_tests_for_changed_paths(
            changed_paths, config, expanded)
        if mapped is None:
            return parts
        parts.changed_path_map = render_selected_tests(mapped, config)
        declared = sorted(set(declared) | set(parts.changed_path_map))
    # Coverage half off: not a silent narrowing, since an empty selection
    # still returns None and the caller runs the gate's full command.
    if CHANGED_FILE_SELECTION_ENABLED and changed_lines_by_path:
        changed = select_tests_for_changed_files(changed_lines_by_path, map_path)
        if changed is None:
            return parts
        declared = sorted(set(declared) | set(changed))
    if declared and config.get("always"):
        parts.always = render_selected_tests(
            [p for spec in config["always"] for p in expanded[spec]], config)
        declared = sorted(set(declared) | set(parts.always))
    parts.modules = declared or None
    return parts


def _diff_hunk_new_lines(diff_output: str) -> list[int]:
    """Line numbers a unified diff's hunks add or modify in the NEW file
    version (FEAT-2026-0109/T05), parsed from `@@ -a,b +c,d @@` headers. A
    pure-deletion hunk (new-side count 0) contributes nothing — there is no
    new line left to attribute a broken test to.
    """
    lines: list[int] = []
    for line in diff_output.splitlines():
        if not line.startswith("@@"):
            continue
        m = re.search(r"\+(\d+)(?:,(\d+))?", line)
        if not m:
            continue
        start = int(m.group(1))
        count = int(m.group(2)) if m.group(2) is not None else 1
        if count == 0:
            continue
        lines.extend(range(start, start + count))
    return lines


def attempt_changed_source_lines(
    source_prefix: str = CHANGED_FILE_TEST_MAP_SOURCE_PREFIX,
) -> "dict[str, list[int] | None]":
    """This attempt's changed lines under *source_prefix*
    (FEAT-2026-0109/T05) — the input `select_tests_for_changed_files` needs,
    computed from the working tree's diff against HEAD.

    HEAD is the pre-attempt commit for the whole of `verify()`'s call: the
    dispatched agent only edits files, never commits
    (`result-contract.md` Rule 1), so this is exactly the diff the attempt
    just produced. A path new to the working tree (untracked) maps to
    `None` — there is no HEAD version to diff against — which
    `select_tests_for_changed_files` resolves by treating every mapped line
    as changed, or (the common case for a genuinely new file) by finding no
    entry for the path at all and reporting unresolvable.

    Best-effort: any git failure (not a repo, git absent, or — in several
    existing unit tests — `subprocess.Popen` itself patched out for the
    duration of a `verify()` call that stubs the gate command) degrades to
    `{}`, the same as "nothing changed", rather than raising. This function
    only ever narrows what a WU's own tests already declare; it must never
    be the thing that crashes verification.
    """
    try:
        tracked = [
            line for line in subprocess.run(
                ["git", "diff", "--name-only", "HEAD"],
                capture_output=True, text=True, check=False,
            ).stdout.splitlines() if line
        ]
        untracked = [
            line for line in subprocess.run(
                ["git", "ls-files", "--others", "--exclude-standard"],
                capture_output=True, text=True, check=False,
            ).stdout.splitlines() if line
        ]
        untracked_set = set(untracked)
        result: "dict[str, list[int] | None]" = {}
        for path in sorted(set(tracked) | untracked_set):
            if not path.startswith(source_prefix):
                continue
            if path in untracked_set:
                result[path] = None
                continue
            diff = subprocess.run(
                ["git", "diff", "-U0", "HEAD", "--", path],
                capture_output=True, text=True, check=False,
            )
            result[path] = _diff_hunk_new_lines(diff.stdout)
        return result
    except Exception:  # noqa: BLE001 - best-effort; see docstring
        return {}


def resolve_narrow_command(
    gate: dict, wu: WorkUnit,
    changed_lines_by_path: "dict[str, list[int] | None] | None" = None,
    changed_paths: "list[str] | None" = None,
    selection: "NarrowSelection | None" = None,
) -> str:
    """The command to run for *gate* in the per-attempt (narrow) tier
    (FEAT-2026-0109/T04, changed-file half added by T05).

    Most gates declare one `command` and it runs unchanged in both tiers. A
    gate may additionally declare `narrow_command` — a template carrying the
    `{selected_test_modules}` placeholder — to run a cheaper, unit-scoped
    command per attempt while `command` still runs whole in the once-per-gate
    broad run (`GATE-02.md`: "one gate entry with two commands, not two
    entries"). *changed_lines_by_path* is the changed-file half
    (`resolve_narrow_selection`) — omitted or empty, this is byte-
    identical to T04's declared-tests-only behaviour. An empty or
    unresolvable final selection falls back to the gate's full `command` —
    fail safe, never open. *selection*, when the caller already resolved it,
    is used instead of resolving again.
    """
    narrow_command = gate.get("narrow_command")
    if not narrow_command:
        return gate["command"]
    if selection is None:
        selection = resolve_narrow_selection(
            wu, changed_lines_by_path, gate=gate, changed_paths=changed_paths)
    modules = selection.modules
    if not modules:
        return gate["command"]
    config = resolve_narrow_selection_config(gate)
    return narrow_command.replace("{selected_test_modules}", config["separator"].join(modules))


#: How many unmapped paths `narrow_fallback_note` names before counting the rest.
UNMAPPED_PATHS_NAMED = 10


def narrow_fallback_note(
    gate: dict, wu: WorkUnit,
    changed_lines_by_path: "dict[str, list[int] | None] | None" = None,
    changed_paths: "list[str] | None" = None,
    selection: "NarrowSelection | None" = None,
) -> "str | None":
    """Why *gate*'s declared `narrow_command` did not fire this attempt
    (#3292), or None when it did — or when the gate declares none.

    The fallback to the full `command` is correct by design ("fail safe,
    never open"), but silent it is indistinguishable from narrowing that
    works: a Maven project whose `produces:` names `src/test/java/...`
    while `narrow_selection.test_roots` sits at its `tests/` default pays
    the full suite on every attempt and reads its `narrow_command:` line
    as an optimisation. `verify` prints this note to stderr and appends it
    to the report it returns, so the no-op shows in the live log and in
    the attempt note. Worded to stay clear of `_FAILURE_KEYWORD_RE`: it is
    a configuration hint, not a gate failure.
    """
    if not gate.get("narrow_command"):
        return None
    if selection is None:
        selection = resolve_narrow_selection(
            wu, changed_lines_by_path, gate=gate, changed_paths=changed_paths)
    if selection.narrowed:
        return None
    if selection.unmapped:
        named = ", ".join(selection.unmapped[:UNMAPPED_PATHS_NAMED])
        rest = len(selection.unmapped) - UNMAPPED_PATHS_NAMED
        if rest > 0:
            named += f" and {rest} more"
        return (
            f"narrow_command declared on gate {gate['name']!r} did not fire this "
            f"attempt: no narrow_selection.changed_path_map entry's `paths` "
            f"match the changed path(s) {named}; ran the full command instead. "
            f"Add an entry covering each on that gate in "
            f".specfuse/verification.yml (`tests: []` means it adds no tests)."
        )
    config = resolve_narrow_selection_config(gate)
    offered = ", ".join(wu.produces) if wu.produces else "(no produces: at all)"
    return (
        f"narrow_command declared on gate {gate['name']!r} did not fire this "
        f"attempt: the selection resolved to nothing under "
        f"narrow_selection.test_roots {config['test_roots']} "
        f"(produces: offered {offered}); ran the full command instead. "
        f"Set `narrow_selection.test_roots` (and `format`) on that gate in "
        f".specfuse/verification.yml if this repo's tests live elsewhere."
    )


def _attempt_gate_set(wu: WorkUnit, cfg: dict) -> "tuple[list[dict], str | None]":
    """*wu*'s ordered gate set before tiering, or its CONFIGURATION ERROR."""
    set_name = GATES_FOR_TYPE.get(wu.type, "code")
    gate_set = cfg.get(set_name) or []
    if not gate_set:
        return [], (
            f"CONFIGURATION ERROR: no '{set_name}' gates configured in "
            f".specfuse/verification.yml for work-unit type '{wu.type}'. "
            f"This is not a work-unit failure — fix verification.yml and re-run."
        )
    # Union any author-declared extra_gates sets onto the type-selected set,
    # deduping by gate name so a set shared between the type default and an extra
    # entry is not run twice (issue #62). An extra_gates name absent from
    # verification.yml is a CONFIGURATION ERROR — same class as an empty type set,
    # never a silent pass.
    gate_set = list(gate_set)
    seen_names = {g["name"] for g in gate_set}
    for extra_name in wu.extra_gates:
        if extra_name == set_name:
            continue  # already the type-selected set
        extra_set = cfg.get(extra_name)
        if not extra_set:
            return [], (
                f"CONFIGURATION ERROR: work unit declares `extra_gates: "
                f"[{extra_name}]` but no '{extra_name}' gates are configured in "
                f".specfuse/verification.yml. This is not a work-unit failure — "
                f"fix verification.yml (or the WU's extra_gates) and re-run."
            )
        for gate in extra_set:
            if gate["name"] in seen_names:
                continue
            seen_names.add(gate["name"])
            gate_set.append(gate)
    try:
        gate_set = order_gate_set(gate_set, cfg)
    except ValueError as exc:
        return [], (
            f"CONFIGURATION ERROR: {exc} in .specfuse/verification.yml. "
            f"This is not a work-unit failure — fix verification.yml and re-run."
        )
    return gate_set, None


def _resolve_attempt_narrow_gates(
    wu: WorkUnit, feature_dir: Path, gate_set: "list[dict]",
) -> "tuple[list[dict], dict[str, NarrowSelection], list[str], str | None]":
    """Resolve narrow-tier *gate_set* against the working tree: (gates with the
    command to run, selection by name of each gate declaring `narrow_command`,
    fallback notes, CONFIGURATION ERROR or None). `verify` and
    `show_narrow` both call this, so a preview is the driver's own answer.
    """
    # `changed_lines_by_path` (FEAT-2026-0109/T05) is this attempt's own
    # diff against HEAD, scoped to the coverage source root — resolved once
    # here rather than per gate, since every narrow_command gate shares it,
    # and only when some gate actually declares narrow_command: shelling
    # git for a gate set that has nothing to do with the result is both
    # wasted work and, in tests that assert zero subprocess calls before a
    # config-error return (`test_bash_routing.py`'s
    # TestNoBashFoundFailsLoud), an observable side effect this feature owes
    # no one.
    narrows = any(g.get("narrow_command") for g in gate_set)
    changed_lines_by_path = attempt_changed_source_lines() if narrows else {}
    # Listed before any gate runs, so a gate's own output is never "changed".
    changed_paths = attempt_changed_paths(feature_dir) if narrows else []
    resolved: "list[dict]" = []
    selections: "dict[str, NarrowSelection]" = {}
    notes: "list[str]" = []
    try:
        runs_tests_error = missing_runs_tests_error(gate_set, wu)
        if runs_tests_error:
            return [], {}, [], runs_tests_error
        for gate in gate_set:
            selection = None
            if gate.get("narrow_command"):
                selection = selections[gate["name"]] = resolve_narrow_selection(
                    wu, changed_lines_by_path, gate=gate,
                    changed_paths=changed_paths)
                note = narrow_fallback_note(gate, wu, selection=selection)
                if note:
                    notes.append(note)
            resolved.append({**gate, "command": resolve_narrow_command(
                gate, wu, selection=selection)})
    except ValueError as exc:
        return [], {}, [], (
            f"CONFIGURATION ERROR: {exc} in .specfuse/verification.yml. "
            f"This is not a work-unit failure — fix verification.yml and re-run."
        )
    return resolved, selections, notes, None


def show_narrow(wu_id: str, feature_arg: "str | None" = None) -> int:
    """`specfuse run --show-narrow <WU-ID>` (FEAT-LOOP-2026-0254/T04): print
    `<gate>: <command>` for each narrow-tier gate of the unit declaring
    `narrow_command`, resolved against the current working tree.

    Takes no run lock and writes nothing. `git diff` refreshes the index as a
    side effect, so git is pointed at a throwaway copy of it.
    """
    if feature_arg is None and "/" in wu_id:
        feature_dir = _resolve_feature_dir(_feature_arg_for_wu_id(wu_id))
    else:
        feature_dir = find_feature(feature_arg)
    _fm, gates = load_graph(feature_dir)
    ref = next(
        (ref for gate in gates for ref in gate.refs
         if wu_id in (ref["id"], ref["id"].rsplit("/", 1)[-1])), None)
    if ref is None:
        print(f"ERROR: no work unit {wu_id!r} in {feature_dir.name}'s PLAN.md "
              f"graph", file=sys.stderr)
        return 1
    wu = load_wu(feature_dir, ref)
    try:
        cfg = load_verification()
    except _miniyaml.MiniYAMLError as exc:
        print(unparsable_verification_error(exc), file=sys.stderr)
        return 1
    gate_set, config_error = _attempt_gate_set(wu, cfg)
    if not config_error:
        with _scratch_git_index():
            resolved, selections, notes, config_error = (
                _resolve_attempt_narrow_gates(
                    wu, feature_dir, resolve_gate_tiers(gate_set, "narrow")))
    if config_error:
        print(config_error, file=sys.stderr)
        return 1
    for gate in resolved:
        if gate["name"] in selections:
            print(f"{gate['name']}: {_gate_shell_command(gate, feature_dir)}")
    for note in notes:
        print(f"NOTE: {note}", file=sys.stderr)
    return 0


@contextlib.contextmanager
def _scratch_git_index():
    """Point `GIT_INDEX_FILE` at a temporary copy of the index for the block,
    so git commands inside it cannot rewrite the real one.
    """
    previous = os.environ.get("GIT_INDEX_FILE")
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp) / "index"
        found = subprocess.run(
            ["git", "rev-parse", "--git-path", "index"],
            capture_output=True, text=True, check=False,
        ).stdout.strip()
        if found and Path(found).exists():
            # copy2 keeps the mtime git's racy-index check relies on.
            shutil.copy2(found, scratch)
        os.environ["GIT_INDEX_FILE"] = str(scratch)
        try:
            yield
        finally:
            if previous is None:
                del os.environ["GIT_INDEX_FILE"]
            else:
                os.environ["GIT_INDEX_FILE"] = previous


def verify(wu: WorkUnit, feature_dir: Path,
           cfg: dict | None = None,
           gate_file: "Path | None" = None) -> tuple[bool, str]:
    """Driver runs the gates itself — the exit oracle. Agent self-report is advisory.

    Empty or missing gate set for the WU's type is a CONFIGURATION failure (not a
    pass): a misconfigured verification.yml must not silently let work through.
    The failure message names the configuration cause so a human reading the log
    knows to fix verification.yml, not the work unit. `cfg` is injectable for
    testing; in production it is read from VERIFICATION_PATH.

    `gate_file` (FEAT-2026-0101/T01) is the WU's `GATE-NN.md` — when it declares
    a `feature_oracle`, that command is appended to this call's gate list via the
    same `_run_gate_set`, so a unit that breaks the gate's end-to-end behaviour
    fails on the attempt that broke it. `gate_file` is None in most existing
    call sites (tests, stubs); the oracle union is skipped, so behaviour is
    byte-identical to before this key existed. A declared oracle that is empty,
    whitespace-only, or not a string is a CONFIGURATION ERROR — same shape as an
    unknown `extra_gates` name — refused before any gate runs.

    Every existing call site of `verify()` is a per-attempt verification (the
    once-per-gate broad run is T06's own code path, not this function), so
    this narrows unconditionally to the `"narrow"` tier (FEAT-2026-0109/T04):
    a gate declaring `tier: broad` does not run here, and the `tests` gate (or
    any gate declaring `narrow_command`) runs its unit-scoped command instead
    of its full one. The selection is the union of `produces:` and
    `runs_tests:` paths under `test_roots`, changed paths under `test_roots`,
    the gate's `changed_path_map` and `always`; the gate runs its full command
    when that union is empty or a changed path is unmapped (see
    `resolve_narrow_selection`).
    The `feature_oracle` append below is untiered — it runs on every attempt
    regardless, by FEAT-2026-0101's contract.

    This is the only run that may reuse a gate's earlier PASS
    (FEAT-LOOP-2026-0253/T03, see `gate_cache_key`) -- never for the
    `feature_oracle`, nor for a gate another gate `needs`.
    """
    if cfg is None:
        try:
            cfg = load_verification()
        except _miniyaml.MiniYAMLError as exc:
            return False, unparsable_verification_error(exc)
    gate_set, config_error = _attempt_gate_set(wu, cfg)
    if config_error:
        return False, config_error
    # Per-attempt tier (FEAT-2026-0109/T04). Narrowing happens after
    # order_gate_set (so a `needs:` edge still resolves against the full,
    # unfiltered set) and before the feature_oracle append (so the oracle
    # stays untiered). Dropping a `needs` target here is safe: the target is
    # only ever a `tier: broad` gate a `tier: broad` dependent also lost.
    narrow_gate_set = resolve_gate_tiers(gate_set, "narrow")
    # A dependent may use what its dependency built, which a cached result did
    # not build. Read from the unfiltered set, so a broad-tier dependent counts.
    never_cached = {"feature_oracle"}.union(
        *(gate.get("needs") or [] for gate in gate_set))
    gate_set, selections, fallback_notes, config_error = (
        _resolve_attempt_narrow_gates(wu, feature_dir, narrow_gate_set))
    if config_error:
        return False, config_error
    if gate_file is not None:
        oracle_command = read_gate_feature_oracle(Path(gate_file))
        if oracle_command is not None:
            if not oracle_command.strip():
                return False, (
                    f"CONFIGURATION ERROR: {gate_file} declares `feature_oracle` "
                    f"but its value is empty (or not a string). This is not a "
                    f"work-unit failure — fix {Path(gate_file).name} and re-run."
                )
            gate_set = gate_set + [
                {"name": "feature_oracle", "command": oracle_command}
            ]
    oracle_declared = gate_file is not None and oracle_command
    returncodes: "dict | None" = {} if oracle_declared else None
    # Dropping `inputs` leaves a gate with no cache key.
    gate_set = [
        {k: v for k, v in gate.items() if k != "inputs"}
        if gate["name"] in never_cached else gate
        for gate in gate_set
    ]
    cache_kwargs = (
        {"cache_path": Path(feature_dir) / "work" / "gate-cache.json"}
        if any("inputs" in gate for gate in gate_set) else {}
    )
    gate_results = _run_gate_set(
        gate_set, feature_dir, _capture_returncodes=returncodes,
        **cache_kwargs, **_max_parallel_kwargs(cfg))
    if oracle_declared:
        # An oracle the shell could not even run (exit 127 — "command not
        # found") is a verification.yml misconfiguration, not a defect in the
        # work just done (FEAT-2026-0101/T05). Detect by exit status, never by
        # matching the words "command not found" in the output — a legitimate
        # test that prints that phrase while failing for a real reason must
        # still be reported as an ordinary gate failure.
        for i, g in enumerate(gate_results):
            if (g["name"] == "feature_oracle" and not g["ok"]
                    and returncodes.get("feature_oracle") == 127):
                gate_results[i] = {
                    "name": "feature_oracle",
                    "ok": False,
                    "report": (
                        f"CONFIGURATION ERROR: {gate_file} declares "
                        f"`feature_oracle: {oracle_command!r}` but that command "
                        f"could not be run (exit 127 — command not found). This "
                        f"is not a work-unit failure — fix "
                        f"{Path(gate_file).name} and re-run."
                    ),
                    "duration_seconds": g.get("duration_seconds", 0),
                }
                break
    wu.last_gate_results = [
        {**g, "selection": selections[g["name"]].as_payload()}
        if g["name"] in selections else g
        for g in gate_results
    ]
    if oracle_declared:
        # Carrier for the judge (FEAT-LOOP-2026-0261/T01): the oracle's command
        # and exit code ride on its own `last_gate_results` entry.
        for g in wu.last_gate_results:
            if g["name"] == "feature_oracle" and "feature_oracle" in returncodes:
                g["command"] = oracle_command
                g["exit_code"] = returncodes["feature_oracle"]
                g["tree_key"] = _working_tree_key()
    ok_all = all(g["ok"] for g in gate_results)
    for note in fallback_notes:
        print(f"  {note}", file=sys.stderr)
    report = "\n\n".join(g["report"] for g in gate_results)
    if fallback_notes:
        report += "\n\n" + "\n".join(f"NOTE: {note}" for note in fallback_notes)
    return ok_all, report


def probe_baseline(feature_dir: Path, cfg: dict | None = None) -> list[dict]:
    """Run the `code` gate set once, independent of any work unit, and return
    the failing subset (FEAT-2026-0051/T01).

    Returns a list of {"gate": <name>, "failure_class": <class>,
    "failure_signature": <sig>} — one entry per failing gate, empty when every
    gate in the `code` set passes. Only the `code` set is probed: `doc` and
    `plannext` are driver-internal and have no externally-fed-oracle exposure.
    """
    if cfg is None:
        cfg = load_verification()
    _PHASE_GATE_RESULTS["baseline"] = []
    gate_set = cfg.get("code") or []
    try:
        gate_set = order_gate_set(gate_set, cfg)
    except ValueError as exc:
        return [{
            "gate": "configuration",
            "failure_class": "configuration_error",
            "failure_signature": (
                f"CONFIGURATION ERROR: {exc} in .specfuse/verification.yml. "
                f"This is not a work-unit failure — fix verification.yml and "
                f"re-run."
            ),
        }]
    # A `tier: close` gate never runs at the baseline (FEAT-LOOP-2026-0266,
    # decision 9): an hour-long suite there defeats running it once per tree.
    gate_set = resolve_gate_tiers(gate_set, "broad")
    gate_results = _run_gate_set(
        gate_set, feature_dir, **_max_parallel_kwargs(cfg))
    _PHASE_GATE_RESULTS["baseline"] = list(gate_results)
    failing = []
    for g in gate_results:
        if g["ok"]:
            continue
        failure_class, failure_signature = parse_gate_failure_signature(g["report"])
        failing.append({
            "gate": g["name"],
            "failure_class": failure_class,
            "failure_signature": failure_signature,
        })
    return failing


def baseline_evidence_diffstat(feat_fm: dict) -> "str | None":
    """`git diff <base>...HEAD --stat` against the feature's configured
    integration branch (FEAT-2026-0051/T03) — the base-vs-head proof that the
    feature did not cause a preexisting_gate_failure halt.

    Resolves the base through `resolve_base` (FEAT-2026-0031's existing
    frontmatter-`base` / repo-default mechanism), never a hardcoded branch
    name. Returns None — never raises — when the base cannot be resolved
    (e.g. detached HEAD with no remote default) or the `git diff` itself
    fails (unreachable ref, shallow clone): the caller degrades to a
    "base-tree comparison unavailable" line rather than let evidence
    collection block the halt.
    """
    base = resolve_base(feat_fm)
    if not base:
        return None
    out = subprocess.run(
        ["git", "diff", f"{base}...HEAD", "--stat"],
        capture_output=True, text=True, check=False,
    )
    if out.returncode != 0:
        return None
    stat = out.stdout.strip()
    return f"git diff {base}...HEAD --stat:\n{stat}" if stat else (
        f"git diff {base}...HEAD --stat: (no differences from '{base}')"
    )


def format_preexisting_gate_failure(
    gate_number: int, failing_gates: list[dict], feat_fm: dict,
    done_unit_ids: "list[str] | None" = None,
    attributed_to: "str | None" = None,
) -> str:
    """Render the `preexisting_gate_failure` halt as a message a non-expert
    operator can act on without reading driver source (FEAT-2026-0051/T03).

    Names the failing gate(s) and their exact failure signatures, states
    plainly that no work unit caused the failure and that zero work units
    were dispatched, attaches the `baseline_evidence_diffstat` proof (or an
    explicit unavailable line when that proof cannot be produced), and lists
    the only two v1 options — fix the debt on the integration branch, or
    defer the feature. There is no "proceed anyway" option in v1: the waiver
    is future work tracked as FEAT-2026-0052, never offered here as if it
    already existed.

    `attributed_to` names the work unit whose failed attempt triggered the
    probe (#3330 defect 2). This message was written for a gate-entry probe,
    where "zero work units were dispatched" was true; FEAT-2026-0109/T01 then
    removed that probe, leaving attribution as the only path that renders it --
    and on that path a unit *was* dispatched and its failure is what caused the
    re-run. Left unsaid, every fresh-gate claim here is false exactly when the
    message is shown.

    The proof is softened on every path (#3371). A `git diff --stat` compares
    TRACKED files, so it cannot see a check's gitignored inputs; `git reset
    --hard` restores tracked files and leaves ignored ones behind, which is how
    a failed attempt's own build output ends up failing the probe that is
    supposed to exonerate it. Stating "the failure predates this feature" from
    that diff reads as conclusive and cost one reported incident a bisect
    across three commits.
    """
    # A RESUMED gate -- one where work units already ran and committed -- has a
    # baseline that INCLUDES this feature's own landed work, so the fresh-gate
    # claims below are false for it (#360). Observed on FEAT-2026-0042 gate 1:
    # four units done, the fifth halted, and the failing signature named a test
    # that a previous unit of the same gate had added two commits earlier.
    done_unit_ids = list(done_unit_ids or [])
    resumed = bool(done_unit_ids)
    attributed = bool(attributed_to) and not resumed

    if attributed:
        lines = [
            f"Gate {gate_number} is blocked: the automated checks it depends "
            f"on failed on a probe the driver ran AFTER {attributed_to}'s "
            f"attempt failed and its changes were reset.",
            "",
            "Failing check(s) found by that probe:",
        ]
    elif resumed:
        lines = [
            f"Gate {gate_number} is blocked: the automated checks it depends on "
            f"are failing, and this gate has ALREADY LANDED WORK.",
            "",
            "Failing check(s) found at gate entry:",
        ]
    else:
        lines = [
            f"Gate {gate_number} is blocked: the automated checks it depends on "
            f"were already failing before this feature touched any file.",
            "",
            "Failing check(s) found at gate entry:",
        ]
    for g in failing_gates:
        lines.append(
            f"  - {g['gate']}: {g['failure_class']} "
            f"(signature: {g['failure_signature']})"
        )
    lines.append("")
    if attributed:
        lines.append(
            f"{attributed_to} WAS dispatched and its attempt failed. The "
            f"driver then reset the tree and re-ran the checks to ask whether "
            f"the failure predated that attempt; the result above is what "
            f"that probe found."
        )
    elif resumed:
        lines.append(
            f"{len(done_unit_ids)} work unit(s) in this gate are already `done` "
            f"and committed, so the baseline these checks measured includes this "
            f"feature's own work. The failure may well have been introduced by "
            f"one of them -- do NOT assume it predates the feature:"
        )
        for wu_id in done_unit_ids:
            lines.append(f"  - {wu_id}")
    else:
        lines.append(
            "No work unit caused this failure: the checks were run once, before "
            "any work unit was dispatched, and this is what they found. Zero "
            "work units were dispatched for this gate."
        )
    lines.append("")
    diffstat = baseline_evidence_diffstat(feat_fm)
    if diffstat is not None:
        if resumed:
            # NOT offered as proof of anything: on a resumed gate this diff is
            # the feature's own changeset, which would refute the fresh-gate
            # claim rather than support it.
            lines.append(
                "What this feature has landed since the integration branch "
                "(context, not proof -- the failing check may be in here):"
            )
        else:
            lines.append(
                "The failing check(s)' TRACKED input files are unchanged vs "
                "the integration branch (the diff below is the feature's own "
                "plan/scaffold files, not code the failing check(s) read):"
            )
        lines.append(diffstat)
    elif attributed:
        lines.append(
            "Base-tree comparison unavailable (no integration branch could "
            "be resolved, or the comparison itself failed)."
        )
    else:
        lines.append(
            "Base-tree comparison unavailable (no integration branch could "
            "be resolved, or the comparison itself failed) — the failing "
            "check(s) above were still measured before any work unit ran, "
            "so the conclusion stands even without this proof."
        )
    if not resumed:
        # The limit of the proof above, stated wherever it is offered (#3371).
        # A tracked diff is consistent with BOTH "pre-existing" and "left
        # behind by this run", so naming what it cannot see is the difference
        # between a reader checking `out/` first and bisecting the branch.
        lines.append("")
        lines.append(
            "What that comparison does NOT cover: untracked and gitignored "
            "paths. `git reset --hard` restores tracked files and leaves "
            "ignored ones in place, so a check that reads a build or output "
            "directory (`out/`, `target/`, generated-code trees, caches) can "
            "fail on state this feature's own failed attempt produced. The "
            "diff above cannot distinguish that from pre-existing breakage."
        )
    lines.append("")
    lines.append("What to do next:")
    if attributed:
        lines.append(
            "  1. Check for leftover untracked/ignored state from the reset "
            "attempt FIRST — it is the cheapest to rule out and the most "
            "likely cause. `git status --ignored --short` and `git clean -ndX` "
            "list what survived; if a listed path feeds a failing check, that "
            "is your answer."
        )
        lines.append(
            "  2. Only if the tree is clean of those is this pre-existing "
            "debt — confirm by running the failing check(s) on the "
            "integration branch in a fresh checkout before assuming it."
        )
        lines.append(
            f"  3. If it was leftover state, remove it and re-run; "
            f"{attributed_to} is back at its previous attempt count and will "
            f"be retried."
        )
    elif resumed:
        lines.append(
            "  1. Find which of this gate's landed work units introduced the "
            "failing check, and fix it ON THIS BRANCH. `git log -S<signature> "
            "<base>..HEAD` answers that directly."
        )
        lines.append(
            "  2. Only if the check also fails on the integration branch is "
            "this pre-existing debt — verify before assuming it."
        )
    else:
        lines.append(
            "  1. Fix the failing check(s) on the integration branch — typically "
            "with /fix-bug — so this feature's branch inherits the fix on rebase."
        )
        lines.append("  2. Or defer this feature until the integration branch is green.")
    lines.append("")
    lines.append(
        "There is no way to proceed past this halt in this version. A "
        "waiver that lets a feature continue against a red baseline is "
        "future work tracked as FEAT-2026-0052; it does not exist yet."
    )
    return "\n".join(lines)


def format_broad_run_failure(
    gate_number: int, failing_gates: list[dict], tree: str,
) -> str:
    """Render the once-per-gate broad-run halt (FEAT-2026-0109/T06) — a
    distinct reason from `format_preexisting_gate_failure`'s, though the same
    shape: an operator reading it must be able to tell "the narrow per-attempt
    tier let something through" apart from "a gate was already broken at gate
    entry."

    Names the failing gate command(s) and the tree they were measured on, and
    states plainly that no work unit is at fault: every unit in this gate
    already passed its own per-attempt verification before this once-per-gate
    run found the failure.
    """
    lines = [
        f"Gate {gate_number} is blocked: the full `code` gate set failed on "
        f"the once-per-gate broad run this gate's closing sequence requires "
        f"before it may dispatch (FEAT-2026-0109/T06).",
        "",
        f"Tree measured: {tree}",
        "",
        "Failing check(s):",
    ]
    for g in failing_gates:
        lines.append(
            f"  - {g['gate']}: {g['failure_class']} "
            f"(signature: {g['failure_signature']})"
        )
    lines.append("")
    lines.append(
        "No work unit's attempt count was charged for this: every unit in "
        "this gate already passed its own per-attempt verification. The "
        "per-attempt narrow tier (FEAT-2026-0109/T04, T05) scopes checks to "
        "changed files as a speed optimization — this full-set run is the "
        "safety net that catches what that narrowing missed."
    )
    lines.append("")
    lines.append("What to do next:")
    lines.append(
        "  1. Reproduce the failing check(s) above locally and fix them on "
        "this branch."
    )
    lines.append(
        "  2. Re-run the driver — the closing sequence dispatches once the "
        "broad run is clean at the current tree."
    )
    return "\n".join(lines)


def format_close_suite_failure(
    gate_number: int, failing_gates: list[dict], tree: str,
) -> str:
    """Render the halt for a red `tier: close` suite (FEAT-LOOP-2026-0266/T03)
    in `.specfuse/rules/operator-escalation.md`'s six parts, under
    `escalation._PART_HEADINGS` (imported as `ESCALATION_PART_HEADINGS`, as
    `format_human_unit_brief` does) so this brief and the escalation-issue body
    cannot disagree about what the parts are called.

    The suite runs once the broad run is green and before the terminal close
    is auto-closed or dispatched, so no work unit is at fault and none was
    charged.
    """
    failing = "\n".join(
        f"  - {g['gate']}: {g['failure_class']} "
        f"(signature: {g['failure_signature']})"
        for g in failing_gates) or "  (none named)"
    names = ", ".join(g["gate"] for g in failing_gates) or "(none named)"
    lines = [
        f"## {ESCALATION_PART_HEADINGS[0]}",
        f"Gate {gate_number}'s work units are done and its once-per-gate "
        f"broad run was clean. The `tier: close` suite then ran at tree "
        f"{tree} and failed. The close has not been dispatched or "
        f"auto-closed, and no work unit was charged for this.",
        "",
        f"## {ESCALATION_PART_HEADINGS[1]}",
        f"Gate {gate_number} is blocked: the `tier: close` gate(s) {names} "
        f"failed. That suite runs once per tree, immediately before a "
        f"terminal close, for the checks too slow to run on every attempt.",
        "",
        "Failing check(s):",
        failing,
        "",
        f"## {ESCALATION_PART_HEADINGS[2]}",
        "Whether the failure is a real defect in this feature's work, which "
        "needs a fix on this branch, or an environment problem that a re-run "
        "will clear. The close cannot record a verdict over a red suite.",
        "",
        f"## {ESCALATION_PART_HEADINGS[3]}",
        "A red `tier: close` gate stops the gate before the close, as a red "
        "broad run does. Nothing in the driver can tell a real defect from a "
        "flake, so it leaves that call to a person.",
        "",
        f"## {ESCALATION_PART_HEADINGS[4]}",
        "1. **Fix it on this branch, then re-run** — reproduce the failing "
        "check(s), fix them and re-run the driver. Pros: the close then "
        "records a suite that passed. Cons: it costs a fix before the gate "
        "can finish.",
        "2. **Re-run unchanged** — if the failure was the environment, "
        "re-run the driver; a red record is never reused, so the suite runs "
        "again. Pros: no edit. Cons: wasted if the failure is real.",
        "3. **Remove or retier the gate** — edit `.specfuse/verification.yml`. "
        "Pros: unblocks the close. Cons: the feature then closes without "
        "that check.",
        "",
        f"## {ESCALATION_PART_HEADINGS[5]}",
        "Option 1 when the failing signature points at this feature's code; "
        "option 2 only when it names the environment. Option 3 removes the "
        "check that found the problem.",
    ]
    return "\n".join(lines)


def read_gate_baseline(gate_file: Path) -> dict | None:
    """Return the gate's persisted probe record, or None if absent or malformed
    (FEAT-2026-0051/T02).

    A `baseline:` block missing `sha`, holding the wrong shape (not a mapping,
    `failing` not a list), or sitting inside frontmatter that fails to parse at
    all, is treated as if the gate had never been probed — the caller re-probes
    rather than crashing on a half-written block. An empty `failing:` list is
    NOT malformed: it is the real, meaningful "probed, and it was green" record
    and is returned as `{"failing": []}`, distinguishable from this function's
    `None` (never probed / unreadable).
    """
    try:
        fm, _ = read_frontmatter(gate_file)
    except _miniyaml.MiniYAMLError:
        return None
    baseline = fm.get("baseline")
    if not isinstance(baseline, dict):
        return None
    sha = baseline.get("sha")
    if not isinstance(sha, str) or not sha:
        return None
    failing = baseline.get("failing")
    if failing is None:
        failing = []
    if not isinstance(failing, list):
        return None
    entry_sha = baseline.get("entry_sha")
    if not isinstance(entry_sha, str) or not entry_sha:
        entry_sha = None
    tree = baseline.get("tree")
    if not isinstance(tree, str) or not tree:
        tree = None
    source = baseline.get("source")
    if not isinstance(source, str) or not source:
        source = None
    return {
        "sha": sha, "probed_at": baseline.get("probed_at"), "failing": failing,
        "entry_sha": entry_sha, "tree": tree, "source": source,
    }


def _tree_key_for(rev: str, drop: "tuple[str, ...]") -> "str | None":
    """Key for *rev*'s root tree: its top-level object IDs, minus the entries
    named in *drop*, sorted and joined (FEAT-LOOP-2026-0266/T02). None when
    *rev* does not resolve or nothing is left to key."""
    result = subprocess.run(
        ["git", "ls-tree", rev], capture_output=True, text=True, check=False)
    if result.returncode != 0:
        return None
    object_ids = []
    for line in result.stdout.splitlines():
        meta, _, name = line.partition("\t")
        if name in drop:
            continue
        parts = meta.split()
        if len(parts) == 3:
            object_ids.append(parts[2])
    if not object_ids:
        return None
    return ":".join(sorted(object_ids))


def _working_tree_key() -> "str | None":
    """Key for HEAD's tree plus uncommitted tracked changes, excluding
    `.specfuse/` (FEAT-LOOP-2026-0261/T02).

    `git stash create` writes a commit object for a dirty tree without
    touching any ref or the stash list; empty output means a clean tree, so
    HEAD is keyed. The key is built from the resulting tree's top-level
    entries minus `.specfuse`, as `_current_tree_hash` does.
    """
    rev = "HEAD"
    stash = subprocess.run(
        ["git", "stash", "create"], capture_output=True, text=True, check=False)
    if stash.returncode != 0:
        return None
    if stash.stdout.strip():
        rev = stash.stdout.strip()
    return _tree_key_for(rev, (".specfuse",))


def _current_tree_hash() -> "str | None":
    """Return a key for HEAD's tree, excluding `.specfuse/` (FEAT-2026-0109/T02).

    `git rev-parse HEAD^{tree}` is the underlying primitive — preferred over
    `git write-tree`, which requires a clean index and would couple the
    record to staging state rather than to committed content — but the raw
    root tree object also covers `.specfuse/`, the driver's own bookkeeping
    directory (gate frontmatter, `events.jsonl`). A bookkeeping commit
    ("baseline probed clean", "halted for driver restart") writes there on
    every gate entry, so keying on the raw root tree would still invalidate
    the record on exactly the commits this unit exists to survive. Built
    instead from `git ls-tree HEAD`'s top-level object IDs (still git's own
    hashes, not file content read by hand) with the `.specfuse` entry
    dropped, so only the tracked code and test content this record's probe
    actually covers can invalidate it. Returns None when HEAD is not
    resolvable (e.g. no commits yet) so callers degrade to the sha-only
    comparison rather than raising.
    """
    return _tree_key_for("HEAD", (".specfuse",))


def _reuse_tree_key() -> "str | None":
    """Key a broad-run or close-suite record is reused against
    (FEAT-LOOP-2026-0266/T02): `_current_tree_hash`'s key with the changelog
    path the project's mode writes dropped as well, so the close's own
    changelog entry does not invalidate the run it follows. The baseline
    record and the changed-file map keep `_current_tree_hash`."""
    from specfuse.loop import changelog_fragments
    drop = (".specfuse", *changelog_fragments.written_paths(REPO_ROOT))
    return _tree_key_for("HEAD", drop)


def _reuse_gate_set_digest(cfg: "dict | None", tier: str) -> str:
    """`_gate_set_digest` of the gates the *tier* run would execute now, in
    run order. A set `order_gate_set` rejects is digested in declared order:
    the run reports the configuration error, and nothing green matches it."""
    gates = (cfg or {}).get("code") or []
    if tier == "broad":
        try:
            gates = order_gate_set(gates, cfg)
        except ValueError:
            pass
        gates = resolve_gate_tiers(gates, "broad")
    else:
        gates = resolve_gate_tiers(gates, tier)
        try:
            gates = order_gate_set(gates, cfg)
        except ValueError:
            pass
    return _gate_set_digest(gates)


def _gate_set_digest(gate_set: list[dict]) -> str:
    """SHA-256 over the run-order `(name, command)` pairs of *gate_set*
    (FEAT-LOOP-2026-0266/T02): a record is reused only while the gates that
    produced it are the gates that would run now."""
    pairs = [[str(g.get("name")), str(g.get("command"))] for g in gate_set]
    return hashlib.sha256(
        json.dumps(pairs, separators=(",", ":")).encode("utf-8")).hexdigest()


def read_gate_feature_oracle(gate_file: Path) -> "str | None":
    """Return the gate's declared `feature_oracle` command, or None if the key
    is absent or the gate file's frontmatter fails to parse (FEAT-2026-0101/T01).

    None means "no declaration" — inert, `verify()` runs unchanged. A declared
    value that is empty, whitespace-only, or not a string is returned as `""`
    (never None) so the caller can tell "declared but unusable" from "not
    declared at all" and raise a CONFIGURATION ERROR rather than silently
    skip or silently pass. Mirrors `read_gate_baseline`'s shape.
    """
    try:
        fm, _ = read_frontmatter(gate_file)
    except _miniyaml.MiniYAMLError:
        return None
    if "feature_oracle" not in fm:
        return None
    value = fm.get("feature_oracle")
    if not isinstance(value, str):
        return ""
    return value


def write_gate_baseline(
    gate_file: Path, sha: str, probed_at: str, failing: list[dict],
    feature_dir: "Path | None" = None, source: "str | None" = None,
) -> None:
    """Persist a probe result into the gate file's `baseline:` frontmatter
    block (FEAT-2026-0051/T02), via `write_frontmatter_block` — the same
    no-reflow writer `write_frontmatter_field` uses for scalar gate keys, so
    every other line in the gate file (including `cost_budget_usd`) is left
    byte-identical.

    An empty `failing` is written as `failing: []` (inline empty flow list),
    never an omitted key — `read_gate_baseline` depends on this to tell "probed
    green" from "never probed."

    `entry_sha` records the sha of the gate's first probe (FEAT-2026-0100/T02H)
    — the judge's diff range needs the gate-entry commit, not the sha of
    whichever probe happens to run last across a halt-and-resume. Read here
    rather than threaded through every caller: a gate with no prior baseline
    at all is its own first probe, so `entry_sha` is set to `sha`; a gate that
    already carries a baseline but no `entry_sha` predates the field, so this
    "first sighting" is really a mid-gate re-probe — `entry_sha` is seeded
    from the merge-base of HEAD with the feature's integration branch instead
    (FEAT-2026-0100/T02H2), via `_feature_integration_merge_base`, so the
    judge's diff range doesn't shift to whatever commit happened to trigger
    the re-probe. Every later probe carries the prior `entry_sha` forward
    untouched. When *feature_dir* is omitted, or the merge-base can't be
    computed, `entry_sha` is left unset for this write so
    `resolve_gate_start_sha`'s own fallback chain (`baseline.sha`) applies.

    `tree` (FEAT-2026-0109/T02) is `HEAD^{tree}` at write time, alongside the
    existing `sha` — a bookkeeping commit that changes no tracked file
    content moves `sha` but not `tree`, so `gate_baseline_check` can keep
    reusing the record across it. `sha` stays in the record regardless: it is
    what a human reads to locate the commit. Omitted when not resolvable.

    `source` (FEAT-2026-0109/T03) records how this probe was reached — e.g.
    `entry_probe` for the gate-entry path, or `attributed:<wu_id>` for
    `attribute_failure_to_baseline`'s retroactive path — so a later reader of
    `failing: [...]` can tell which. A plain scalar, not a nested block, so
    it survives `write_frontmatter_block`'s no-reflow write untouched by the
    rest of the record's shape. Omitted when the caller passes None, which
    keeps a legacy write (or a caller that hasn't been taught its source
    yet) parseable as "unknown" rather than fabricating one.
    """
    existing = read_gate_baseline(gate_file)
    entry_sha: "str | None"
    if existing is None:
        entry_sha = sha
    elif existing.get("entry_sha"):
        entry_sha = existing["entry_sha"]
    elif feature_dir is not None:
        _, entry_sha = _feature_integration_merge_base(feature_dir)
    else:
        entry_sha = None
    tree = _current_tree_hash()
    lines = [
        "baseline:", f"  sha: {sha}", f"  probed_at: {probed_at}",
    ]
    if tree:
        lines.append(f"  tree: {tree}")
    if entry_sha:
        lines.append(f"  entry_sha: {entry_sha}")
    if source:
        lines.append(f"  source: {source}")
    if not failing:
        lines.append("  failing: []")
    else:
        lines.append("  failing:")
        for entry in failing:
            lines.append(f"    - gate: {entry['gate']}")
            lines.append(f"      failure_class: {entry['failure_class']}")
            # Free text from a gate's output (#2948): a coverage failure's
            # signature is a log line like `[07:45:37] bug-1 failed ...`, and
            # a bare leading `[` reads back as an unclosed flow list, which
            # makes load_graph unable to open the gate file at all.
            lines.append(
                f"      failure_signature: "
                f"{_yaml_double_quote(str(entry['failure_signature']))}"
            )
    write_frontmatter_block(gate_file, "baseline", lines)


def _yaml_double_quote(text: str) -> str:
    """Render *text* as the double-quoted scalar `_miniyaml` accepts.

    `_miniyaml` supports exactly two escapes inside `"..."` — `\\\\` and
    `\\"` — so those are the only two applied; a newline cannot be
    represented and is collapsed to a space, since a frontmatter scalar is
    one line by construction.
    """
    body = text.replace("\\", "\\\\").replace('"', '\\"')
    body = body.replace("\r", " ").replace("\n", " ")
    return f'"{body}"'


def gate_baseline_check(
    gate_file: Path, feature_dir: Path, cfg: dict, head_sha: str,
    probed_at: str | None = None, source: str = "entry_probe",
) -> tuple[list[dict], bool]:
    """Resolve this gate entry's failing-gate set, re-probing only when the
    tree has moved (FEAT-2026-0051/T02's re-probe policy).

    Skips `probe_baseline` when the gate's recorded `baseline.tree` already
    equals the current `HEAD^{tree}` (FEAT-2026-0109/T02) — a bookkeeping
    commit changes `head_sha` but not the tree, so the record stays valid
    across it. A record written before this field existed carries no `tree`
    and falls back to the old `baseline.sha == head_sha` comparison, honoured
    on its original terms rather than discarded. Any other case (no record,
    or a moved key) re-probes and persists the new result via
    `write_gate_baseline`. Returns `(failing_gates, freshly_probed)` — the
    caller uses the second element to decide whether a bookkeeping commit is
    needed for this entry (a skip writes nothing, so nothing to commit).

    `source` (FEAT-2026-0109/T03) is threaded straight into
    `write_gate_baseline` when a probe actually runs — it names how this
    call was reached (the gate-entry path's own default, or
    `attribute_failure_to_baseline`'s `attributed:<wu_id>`) so the persisted
    record carries that provenance. Unused on a skip, since a skip writes
    nothing.
    """
    baseline = read_gate_baseline(gate_file)
    if baseline is not None and not baseline["failing"]:
        if baseline["tree"] is not None:
            if baseline["tree"] == _current_tree_hash():
                return baseline["failing"], False
        elif baseline["sha"] == head_sha:
            return baseline["failing"], False
    if probed_at is None:
        probed_at = dt.datetime.now(dt.timezone.utc).isoformat()
    _PHASE_GATE_RESULTS["baseline"] = []
    failing = probe_baseline(feature_dir, cfg)
    write_gate_baseline(
        gate_file, head_sha, probed_at, failing, feature_dir, source=source)
    return failing, True


def attribute_failure_to_baseline(
    gate_file: Path, feature_dir: Path, cfg: dict, head_sha: str, wu_id: str,
    probed_at: str | None = None,
) -> tuple[list[dict], bool]:
    """Retroactive counterpart to the old gate-entry probe (FEAT-2026-0109/T01):
    called from the attempt-failure path, after the failed attempt's `git
    reset --hard` has restored the tree the unit was dispatched against, to
    decide whether the failure the unit just hit pre-existed the unit's own
    work.

    Delegates to `gate_baseline_check`, which already carries the tree-sha
    dedup this needs — a second failing unit at the same *head_sha* (the
    common case: nothing landed between the two failures) finds the record
    `gate_baseline_check` wrote for the first and does not re-probe, which is
    what bounds attribution to at most once per tree state per gate: a unit
    failing against a tree a landed change has since moved past legitimately
    re-probes (FEAT-2026-0109/T07). `wu_id` names the unit
    whose failure triggered this probe; when a probe actually runs, it is
    carried into the persisted record's `source` field as
    `attributed:<wu_id>` (FEAT-2026-0109/T03), so a later reader of
    `failing: [...]` can tell this record came from attribution after a
    specific unit failed, not from the gate-entry path.
    """
    return gate_baseline_check(
        gate_file, feature_dir, cfg, head_sha, probed_at,
        source=f"attributed:{wu_id}")


def baseline_probe_enabled(no_baseline_probe: bool, cfg: dict | None = None) -> bool:
    """Resolve whether the pre-flight baseline probe runs at gate entry
    (FEAT-2026-0051/T02), in this one place. Precedence: the `--no-baseline-probe`
    CLI flag beats the `baseline_probe` verification.yml key beats the default
    (enabled) — the CLI flag wins even if verification.yml also enables it.
    """
    if no_baseline_probe:
        return False
    if cfg is None:
        cfg = load_verification()
    return cfg.get("baseline_probe", True) is not False


def _accepts_gate_file(fn) -> bool:
    """True if calling *fn* with a `gate_file=` keyword would not raise
    TypeError (FEAT-2026-0101/T01) — structural, not identity-based, since a
    verify_fn resolved from the module-level `verify` name may be a test's
    monkeypatch rather than the real function.
    """
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return any(
        p.name == "gate_file" or p.kind is inspect.Parameter.VAR_KEYWORD
        for p in params.values()
    )


def _accepts_cwd(fn) -> bool:
    """True if calling *fn* with a `cwd=` keyword would not raise TypeError
    (FEAT-LOOP-2026-0105/T01). Structural, like `_accepts_gate_file`: a
    `dispatch` stub without the keyword keeps the serial path.
    """
    try:
        params = inspect.signature(fn).parameters
    except (TypeError, ValueError):
        return False
    return any(
        p.name == "cwd" or p.kind is inspect.Parameter.VAR_KEYWORD
        for p in params.values()
    )


def _git_in(root: Path, *args: str) -> str:
    """Run git against the working tree at *root*; return its raw stdout."""
    return subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True,
        check=True, env=child_env_without_pin_marker()).stdout


def _git_bytes(root: Path, *args: str, index: "Path | None" = None,
               stdin: "bytes | None" = None) -> bytes:
    """Run git against the working tree at *root*, on the scratch *index* when
    given; return its raw stdout bytes.

    Line-ending conversion is off, so a file's bytes pass from a session's
    worktree to the main tree unchanged whatever `core.autocrlf` says. The
    squash commit still converts them, as it does on the serial path.
    """
    env = child_env_without_pin_marker()
    if index is not None:
        env["GIT_INDEX_FILE"] = str(index)
    return subprocess.run(
        ["git", "-C", str(root), "--literal-pathspecs",
         "-c", "core.autocrlf=false", "-c", "core.safecrlf=false", *args],
        input=stdin, capture_output=True, check=True, env=env).stdout


def _nul_paths(raw: bytes) -> "list[str]":
    return [os.fsdecode(p) for p in raw.split(b"\0") if p]


def snapshot_session_tree(worktree: Path) -> str:
    """The tree object of everything in *worktree*, untracked non-ignored files
    included, staged in a scratch index as `save_attempt_work` does."""
    with tempfile.TemporaryDirectory() as tmp:
        index = Path(tmp) / "index"
        _git_bytes(worktree, "read-tree", "HEAD", index=index)
        _git_bytes(worktree, "add", "-A", index=index)
        return _git_bytes(
            worktree, "write-tree", index=index).decode().strip()


def _tree_changes_between(root: Path, old: str,
                          new: str) -> "list[tuple[str, str]]":
    """(status, path) for every path differing between two trees; a rename is
    a deletion plus an addition."""
    fields = _nul_paths(_git_bytes(
        root, "diff-tree", "-r", "--no-renames", "--name-status", "-z",
        old, new))
    return list(zip(fields[::2], fields[1::2], strict=True))


def _blocks_checkout(main: Path, changes: "list[tuple[str, str]]") -> bool:
    """True when writing the added paths would remove a file the merge never
    saw: an ignored file where a directory must go, or inside a directory that
    must become a file."""
    removed = {path for status, path in changes if status == "D"}
    for status, rel in changes:
        if status == "D":
            continue
        for parent in list(Path(rel).parents)[:-1]:
            target = main / parent
            if ((target.is_symlink() or target.is_file())
                    and parent.as_posix() not in removed):
                return True
        target = main / rel
        if target.is_dir() and not target.is_symlink():
            for found in target.rglob("*"):
                if ((found.is_symlink() or not found.is_dir())
                        and found.relative_to(main).as_posix() not in removed):
                    return True
    return False


def apply_session_diff(worktree: Path, base: str, main: Path) -> bool:
    """Apply what a session changed in *worktree*, measured against the tree
    *base*, to the main tree at *main*, whose `HEAD` may have moved since
    (FEAT-LOOP-2026-0105/T03). False when it will not apply.

    The binary diff is merged three ways into a scratch index holding the main
    tree's current content of the touched paths. The main tree is written only
    after the whole merge succeeded, so a failure leaves it exactly as it was.
    The real index is never touched.
    """
    session = snapshot_session_tree(worktree)
    changes = _tree_changes_between(worktree, base, session)
    if not changes:
        return True
    patch = _git_bytes(
        worktree, "diff-tree", "-r", "-p", "--no-renames", "--binary",
        "--full-index", base, session)
    try:
        with tempfile.TemporaryDirectory() as tmp:
            index = Path(tmp) / "index"
            _git_bytes(main, "read-tree", "HEAD", index=index)
            tracked = set(_nul_paths(_git_bytes(
                main, "ls-files", "-z", index=index)))
            present = [
                rel for _, rel in changes
                if rel in tracked or (main / rel).is_symlink()
                or (main / rel).is_file()]
            if present:
                _git_bytes(
                    main, "update-index", "--add", "--remove", "-z",
                    "--stdin", index=index,
                    stdin=b"".join(os.fsencode(p) + b"\0" for p in present))
            before = _git_bytes(
                main, "write-tree", index=index).decode().strip()
            _git_bytes(
                main, "apply", "--3way", "--cached", "--whitespace=nowarn",
                "-", index=index, stdin=patch)
            merged = _git_bytes(
                main, "write-tree", index=index).decode().strip()
            result = _tree_changes_between(main, before, merged)
            if _blocks_checkout(main, result):
                return False
            # Removals first, so a file replaced by a directory, or the
            # reverse, frees its name.
            for status, rel in result:
                if status != "D":
                    continue
                (main / rel).unlink(missing_ok=True)
                for parent in list(Path(rel).parents)[:-1]:
                    try:
                        (main / parent).rmdir()
                    except OSError:
                        break
            written = [rel for status, rel in result if status != "D"]
            if written:
                _git_bytes(
                    main, "checkout-index", "-f", "-z", "--stdin",
                    index=index,
                    stdin=b"".join(os.fsencode(p) + b"\0" for p in written))
    except subprocess.CalledProcessError:
        return False
    return True


#: Under the git common dir: outside every working tree, so the untracked and
#: ignored snapshots of the main tree never list a session's files.
_SESSIONS_DIRNAME = "specfuse-sessions"
#: Held in a run's directory while its driver lives. The common dir is shared
#: by every linked worktree, so one tree's driver lock does not cover it.
_SESSION_OWNER_LOCK = ".owner.lock"


def _session_worktree_root(main: Path) -> Path:
    common = _git_in(main, "rev-parse", "--git-common-dir").strip()
    return (main / common).resolve() / _SESSIONS_DIRNAME


def _remove_session_worktree(main: Path, path: Path) -> str:
    """`git worktree remove --force`; return git's error, "" on success."""
    done = subprocess.run(
        ["git", "-C", str(main), "worktree", "remove", "--force", str(path)],
        capture_output=True, text=True, check=False,
        env=child_env_without_pin_marker())
    if done.returncode == 0:
        return ""
    return done.stderr.strip() or "git worktree remove failed"


def _prune_worktrees(main: Path) -> None:
    subprocess.run(
        ["git", "-C", str(main), "worktree", "prune"],
        capture_output=True, text=True, check=False,
        env=child_env_without_pin_marker())


def _discard_session_run_dir(run_dir: Path, lock) -> None:
    """Release *lock*, then drop the run's directory and the sessions
    directory, each only if nothing else is left in it."""
    lock.close()
    with contextlib.suppress(OSError):
        (run_dir / _SESSION_OWNER_LOCK).unlink()
    for directory in (run_dir, run_dir.parent):
        with contextlib.suppress(OSError):
            directory.rmdir()


def sweep_session_worktrees(main: "Path | None" = None) -> "list[Path]":
    """Remove the session worktrees a dead run left behind, printing one line
    per removal; return the paths removed (FEAT-LOOP-2026-0105/T06).

    Only a worktree this repository registers at
    `specfuse-sessions/<run-id>/<unit>` is touched. A run whose owner lock is
    held belongs to a live driver in a linked worktree and is left alone.
    """
    try:
        main = main or Path(_git_in(
            Path.cwd(), "rev-parse", "--show-toplevel").strip())
        sessions = _session_worktree_root(main)
        listing = _git_in(main, "worktree", "list", "--porcelain")
    except (OSError, subprocess.CalledProcessError):
        return []
    runs: "dict[Path, list[Path]]" = {}
    for line in listing.splitlines():
        if line.startswith("worktree "):
            path = Path(line.removeprefix("worktree ")).resolve()
            if path.parent.parent == sessions:
                runs.setdefault(path.parent, []).append(path)
    removed: "list[Path]" = []
    for run_dir, paths in sorted(runs.items()):
        try:
            lock = _filelock.acquire_tree_lock(run_dir, _SESSION_OWNER_LOCK)
        except BlockingIOError:
            continue
        for path in paths:
            error = _remove_session_worktree(main, path)
            if error:
                print(f"could not remove stale session worktree {path}: "
                      f"{error}", file=sys.stderr)
            else:
                print(f"removed stale session worktree {path}")
                removed.append(path)
        _discard_session_run_dir(run_dir, lock)
    if runs:
        _prune_worktrees(main)
    return removed


class BatchSessionError(RuntimeError):
    """A batched session raised instead of returning a result."""


class _SessionBatch:
    """Attempt-1 sessions of several work units, run at once
    (FEAT-LOOP-2026-0105/T01).

    Each member gets a detached worktree of the same `HEAD`, where
    `prepare_unit_dispatch` runs for it; a member whose `prep` halts is dropped
    for the serial walk to reach. The remaining sessions start together, at
    most *limit* at a time, unless fewer than two remain. Only the sessions are
    concurrent: `take` hands one member's stored result to the serial walk,
    after applying that worktree's changes to the main tree.
    """

    def __init__(self, members: "list[WorkUnit]", limit: int,
                 cost_tracking: bool, feature_dir: Path, cfg: dict) -> None:
        self._cost_tracking = cost_tracking
        self._main = Path(git("rev-parse", "--show-toplevel"))
        self._base = git("rev-parse", "HEAD")
        self._root = (_session_worktree_root(self._main)
                      / f"{os.getpid()}-{uuid.uuid4().hex[:8]}")
        self._owner_lock = None
        self._worktrees: dict[str, Path] = {}
        # The units whose sessions started; empty when no batch formed.
        self.members: "list[str]" = []
        # Each worktree's tree as its session found it: the batch base plus
        # what the pre-dispatch steps wrote, which the serial walk's own
        # preparation writes into the main tree.
        self._start_trees: dict[str, str] = {}
        self._futures: "dict[str, concurrent.futures.Future]" = {}
        # Every started session, claimed or not.
        self._started: "list[concurrent.futures.Future]" = []
        # For `parallel_batch_finished`: the launch, each session's own
        # duration, and which members the serial walk has finished judging.
        self._launched_at: "dt.datetime | None" = None
        self._launched_clock = 0.0
        self._session_seconds: "dict[str, float]" = {}
        self._walking: "str | None" = None
        self._judged: "set[str]" = set()
        self._reported = False
        # Each member's last attempt outcome, once every member is judged.
        self.outcomes: "dict[str, str | None]" = {}
        self._pool = concurrent.futures.ThreadPoolExecutor(max_workers=limit)
        session = dispatch
        try:
            self._owner_lock = _filelock.acquire_tree_lock(
                self._root, _SESSION_OWNER_LOCK)
            for wu in members:
                path = self._root / re.sub(r"[^A-Za-z0-9._-]+", "-", wu.wu_id)
                # Recorded first, so `close` also removes a half-made one.
                self._worktrees[wu.wu_id] = path
                _git_in(self._main, "worktree", "add", "--detach",
                        str(path), self._base)
            # Every member is prepared before any session starts: preparing
            # changes the process's working directory.
            prepared: "list[WorkUnit]" = []
            for wu in members:
                # A copy: preparing appends to the body, and the walk mutates
                # the unit while sessions run.
                member = _dataclass_replace(wu, attempts=1)
                if self._prepare(member, feature_dir, cfg):
                    self._start_trees[wu.wu_id] = snapshot_session_tree(
                        self._worktrees[wu.wu_id])
                    prepared.append(member)
                else:
                    self._remove_worktree(self._worktrees.pop(wu.wu_id))
            if len(prepared) < 2:
                self.close()
                return
            self.members = [member.wu_id for member in prepared]
            self._launched_at = dt.datetime.now(dt.timezone.utc)
            self._launched_clock = time.monotonic()
            for member in prepared:
                self._futures[member.wu_id] = self._pool.submit(
                    self._run_session, session, member, cost_tracking,
                    self._worktrees[member.wu_id])
                self._started.append(self._futures[member.wu_id])
        except BaseException:
            self.abort()
            raise

    def _run_session(self, session, member: "WorkUnit",
                     cost_tracking: bool, worktree: Path):
        """One member's session, timed and shown in the progress status.

        Timed here because the walk's `agent_seconds` for a member is only
        how long it waited for the stored result.
        """
        _progress.batch_session_started(member.wu_id)
        started = time.monotonic()
        try:
            return session(member, None, cost_tracking, cwd=worktree)
        finally:
            self._session_seconds[member.wu_id] = time.monotonic() - started
            _progress.batch_session_finished(member.wu_id)

    def walk(self, wu_id: "str | None", events_path: Path,
             feature_id: str) -> None:
        """The serial walk moves to *wu_id* (None: it left its units), so the
        unit it was on is judged. Once every member is, write
        `parallel_batch_finished`, once."""
        if self._walking in self.members:
            self._judged.add(self._walking)
        self._walking = wu_id
        if (self._reported or not self.members
                or len(self._judged) < len(self.members)):
            return
        self._reported = True
        wall_seconds = time.monotonic() - self._launched_clock
        outcomes: "dict[str, str | None]" = dict.fromkeys(self.members)
        self.outcomes = outcomes
        for event in _progress._events_since(events_path, self._launched_at):
            unit = event.get("correlation_id")
            if (unit in outcomes
                    and event.get("event_type") == "attempt_outcome"):
                outcomes[unit] = event["payload"]["outcome"]
        flush_events(events_path, [build_event(
            "parallel_batch_finished", feature_id, {
                "members": self.members,
                "outcomes": outcomes,
                "wall_seconds": round(wall_seconds, 3),
                "sum_session_seconds": round(
                    sum(self._session_seconds.values()), 3),
            })])

    def _prepare(self, wu: "WorkUnit", feature_dir: Path,
                 cfg: dict) -> bool:
        """Run the pre-dispatch steps for *wu* inside its worktree; False when
        its `prep` halted."""
        previous = os.getcwd()
        if feature_dir.is_absolute():
            feature_dir = (self._worktrees[wu.wu_id]
                           / feature_dir.resolve().relative_to(self._main))
        os.chdir(self._worktrees[wu.wu_id])
        try:
            return not prepare_unit_dispatch(wu, feature_dir, cfg)["halted"]
        finally:
            os.chdir(previous)

    def _remove_worktree(self, path: Path) -> None:
        error = _remove_session_worktree(self._main, path)
        if error and path.exists():
            # This batch made it, so deleting what git would not is safe.
            print(f"removing session worktree {path} by hand: {error}",
                  file=sys.stderr)
            shutil.rmtree(path, ignore_errors=True)

    def take(self, wu_id: str, on_conflict):
        """A `dispatch_fn` serving *wu_id*'s batched session, once; None when
        the unit has no unclaimed session.

        When the session's diff will not apply, its work is discarded,
        *on_conflict* receives its usage, and the unit is dispatched serially
        in the main tree as the same attempt.
        """
        future = self._futures.pop(wu_id, None)
        if future is None:
            return None

        def _stored_session(wu, failure_note):
            try:
                result = future.result()
            except Exception as exc:
                raise BatchSessionError(
                    f"the batched session of {wu_id} raised "
                    f"{type(exc).__name__}: {exc}") from exc
            if apply_session_diff(self._worktrees[wu_id],
                                  self._start_trees[wu_id], self._main):
                return result
            usage = result[1] if isinstance(result, tuple) else None
            on_conflict(dict(usage or {}))
            return dispatch(wu, failure_note, self._cost_tracking)

        return _stored_session

    def wait(self) -> None:
        """Block until no batched session is running. A session dispatched
        outside the batch calls this first, so it runs alone."""
        concurrent.futures.wait(self._started)

    def outstanding(self, besides: "str | None" = None) -> bool:
        """True while a member other than *besides* is still to be judged."""
        return any(m not in self._judged and m != besides
                   for m in self.members)

    def abort(self) -> None:
        """The walk is being left with members unjudged: stop the running
        sessions, keep each unjudged member's work under its attempt ref, then
        close (FEAT-LOOP-2026-0105/T05)."""
        try:
            # Cancel first, so stopping one session cannot start a queued one.
            self._pool.shutdown(wait=False, cancel_futures=True)
            _session_processes.stop(list(self._worktrees.values()))
            self._pool.shutdown(wait=True)
            for wu_id in self.members:
                if wu_id not in self._judged:
                    self._save_member_work(wu_id)
        finally:
            self.close()

    def _save_member_work(self, wu_id: str) -> None:
        """Save what *wu_id*'s session changed in its worktree, which only ever
        holds attempt 1. Best-effort: it must not replace the exception that
        is ending the run."""
        worktree = self._worktrees.get(wu_id)
        if worktree is None:
            return
        ref = attempt_work_ref(wu_id, 1)
        try:
            paths = [rel for _, rel in _tree_changes_between(
                worktree, self._start_trees[wu_id],
                snapshot_session_tree(worktree))]
            if not paths:
                return
            previous = os.getcwd()
            os.chdir(worktree)
            try:
                saved = save_attempt_work(
                    self._base, ref, paths,
                    f"{wu_id} attempt 1 (interrupted)\n\n"
                    f"Saved by the loop driver before removing the session "
                    f"worktree.")
            finally:
                os.chdir(previous)
        except (OSError, subprocess.CalledProcessError) as exc:
            saved = False
            print(f"could not save {wu_id}'s session work: {exc}",
                  file=sys.stderr)
        if saved:
            print(f"saved {wu_id}'s session work: git diff "
                  f"{self._base[:12]} {ref}")
        else:
            print(f"{wu_id}'s session work was NOT saved to {ref}",
                  file=sys.stderr)

    def close(self) -> None:
        """Wait for running sessions, then remove every worktree."""
        try:
            self._pool.shutdown(wait=True, cancel_futures=True)
        finally:
            for path in self._worktrees.values():
                self._remove_worktree(path)
            self._worktrees.clear()
            _prune_worktrees(self._main)
            if self._owner_lock is not None:
                _discard_session_run_dir(self._root, self._owner_lock)
                self._owner_lock = None


def record_apply_conflict(wu: "WorkUnit", attempt: int, cum_usage: dict,
                          wu_events: list, usage: dict) -> None:
    """Account for a batched session whose diff would not apply: its cost is
    spent and recorded, but it consumes no attempt."""
    cum_usage["cost_usd"] += float(usage.get("cost_usd", 0.0))
    cum_usage["input_tokens"] += int(usage.get("input_tokens", 0))
    cum_usage["output_tokens"] += int(usage.get("output_tokens", 0))
    wu_events.append(emit_attempt_outcome(
        wu, attempt, "parallel_apply_conflict", usage))
    print("   PARALLEL APPLY CONFLICT — the batched session's diff does not "
          "apply to HEAD; dispatching serially")


def select_parallel_batch(
    pending: "list[WorkUnit]", remaining_usd: "float | None",
    serial_only: "frozenset[str] | set[str]" = frozenset(),
) -> "tuple[list[WorkUnit], list[dict]]":
    """Split the ready frontier *pending*, in plan order, into the units that
    may share a batch and those left for the serial walk
    (FEAT-LOOP-2026-0105/T04).

    A unit joins when it passes, in order: its type is `implementation` or
    `qa_*`; no earlier member claims one of its `produces:` paths; none of
    them is on the driver's importable surface; and *remaining_usd*, the
    gate's unspent budget (None when it declares none), covers the members'
    summed `planned_cost_usd` plus its own, which it must then declare. A unit
    in *serial_only* -- one a batch refused for an undeclared driver edit
    (#3673) -- never joins.

    Returns `(members, excluded)`; each `excluded` entry is
    `{"wu_id", "reason"}` and names the first rule the unit failed. Only a
    member claims paths or budget. Fewer than two members is not a batch,
    which is the caller's to enforce.
    """
    members: "list[WorkUnit]" = []
    excluded: "list[dict]" = []
    claimed: "set[str]" = set()
    planned = 0.0
    for wu in pending:
        cost = None
        if remaining_usd is not None:
            cost = read_frontmatter(wu.file)[0].get("planned_cost_usd")
        if wu.type != "implementation" and not wu.type.startswith("qa_"):
            reason = "type"
        elif wu.wu_id in serial_only:
            reason = UNDECLARED_DRIVER_EDIT
        elif claimed.intersection(wu.produces):
            reason = "shared_produces"
        elif any(is_driver_module_path(p) for p in wu.produces):
            reason = "driver_surface"
        elif remaining_usd is not None and (
                isinstance(cost, bool) or not isinstance(cost, (int, float))
                or planned + cost > remaining_usd):
            reason = "budget"
        else:
            members.append(wu)
            claimed.update(wu.produces)
            planned += cost or 0.0
            continue
        excluded.append({"wu_id": wu.wu_id, "reason": reason})
    return members, excluded


#: The attempt outcome, and the batch-exclusion reason, of a batched member
#: whose session edited a driver module it did not declare (#3673).
UNDECLARED_DRIVER_EDIT = "undeclared_driver_edit"


def _refused_for_undeclared_driver_edit(events_path: Path) -> "set[str]":
    """Units a batch refused for an undeclared driver edit, read from the
    feature's events: they run serially from then on, so a retry is an ordinary
    attempt rather than the same refusal again (#3673)."""
    refused: "set[str]" = set()
    try:
        lines = events_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return refused
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if (event.get("event_type") == "attempt_outcome"
                and (event.get("payload") or {}).get("outcome")
                == UNDECLARED_DRIVER_EDIT):
            refused.add(str(event.get("correlation_id")))
    return refused


def _form_session_batch(
    pending: "list[WorkUnit]", cfg: dict, cost_tracking: bool,
    feature_dir: Path, feat_fm: dict, gate_dict: dict,
) -> "tuple[_SessionBatch | None, list[dict]]":
    """Start a batch over the ready frontier, or None to walk it serially.

    The second value lists the units `select_parallel_batch` left out.
    """
    limit = resolve_max_parallel_sessions(cfg)
    if limit < 2 or not _accepts_cwd(dispatch):
        return None, []
    remaining = gate_budget_usd(feature_dir / gate_dict["file"])
    if remaining is not None:
        remaining -= gate_spent_usd(feat_fm, gate_dict, feature_dir)
    members, excluded = select_parallel_batch(
        pending, remaining, _refused_for_undeclared_driver_edit(
            feature_dir / "events.jsonl"))
    if len(members) < 2:
        return None, excluded
    return _SessionBatch(
        members, limit, cost_tracking, feature_dir, cfg), excluded


def format_batch_summary(outcomes: "dict[str, str | None]") -> str:
    """What a halt prints about the batch members it judged first."""
    return "\n".join(
        ["Parallel batch outcomes:",
         *(f"  {wu_id}: {outcome or 'no attempt outcome'}"
           for wu_id, outcome in outcomes.items())])


def build_attempt_gate_events(wu: "WorkUnit", attempt: int) -> list[dict]:
    """One `gate_result` event per gate `verify()` ran for this attempt
    (FEAT-LOOP-2026-0250/T01), read from `wu.last_gate_results`. Empty when
    verify was stubbed or never reached."""
    events = []
    for gr in (getattr(wu, "last_gate_results", None) or []):
        payload = {
            "attempt": attempt,
            "gate": gr["name"],
            "ok": bool(gr["ok"]),
            "skipped": bool(gr.get("skipped", False)),
            "duration_seconds": gr.get("duration_seconds", 0),
            "phase": "attempt",
        }
        if gr.get("cached"):
            payload["cached"] = True
        if gr.get("selection"):
            payload["selection"] = gr["selection"]
        events.append(build_event("gate_result", wu.wu_id, payload))
    return events


def refresh_unit_text(wu: WorkUnit) -> None:
    """Re-read *wu*'s text from its file just before a dispatch (#3838).

    `run()` loads every unit once, when the run starts. A unit edited and
    committed while the run was still on an earlier unit (a PM re-planning
    it after a human answered differently) was then dispatched with its old
    body, and nothing said so. The text fields come from disk again here:
    the body, the title, `produces:` and `runs_tests:`. Status, attempts and
    every other field the driver tracks stay as they are. Re-reading the
    body also drops the sections a previous attempt appended to it.
    """
    if not wu.file.is_file():
        return
    ref = {"id": wu.wu_id, "file": wu.file.name, "depends_on": wu.depends_on}
    fresh = load_wu(wu.file.parent, ref)
    if not wu.body.startswith(fresh.body):
        print(f"   unit text changed on disk since the run started — "
              f"dispatching {wu.file.name} as it is now")
    wu.body = fresh.body
    wu.title = fresh.title
    wu.produces = fresh.produces
    wu.runs_tests = fresh.runs_tests


def prepare_unit_dispatch(wu: WorkUnit, feature_dir: Path, cfg: dict) -> dict:
    """Do everything that precedes a unit's session, in the working directory.

    Re-reads the unit's text from disk (`refresh_unit_text`, #3838), runs
    the declared `prep`/`oracles`, appends the oracle capture to
    `wu.body`, pre-creates the dispatch skeleton and appends the
    re-verification worklist. Returns `run_pre_dispatch`'s outcome dict; when
    it is halted, nothing after `prep` ran. The serial path and the batch
    launcher both call this, so their sessions get the same prompt and files.
    """
    # Deferred: both modules import this one.
    from specfuse.loop.prerun import run_pre_dispatch
    from specfuse.loop.prerun_capture import format_oracle_capture

    refresh_unit_text(wu)
    prerun_outcome = run_pre_dispatch(wu, feature_dir, cfg)
    if prerun_outcome["halted"]:
        return prerun_outcome
    oracle_section = format_oracle_capture(prerun_outcome["oracle_results"])
    if oracle_section:
        wu.body = wu.body + "\n\n" + oracle_section
    precreate_dispatch_skeleton(wu, feature_dir)
    worklist_section = format_reverification_worklist(wu, feature_dir)
    if worklist_section:
        wu.body = wu.body + "\n\n" + worklist_section
    profile_section = format_close_profile_section(wu, feature_dir)
    if profile_section:
        wu.body = wu.body + "\n\n" + profile_section
    record_section = format_verification_record_section(wu, feature_dir, cfg)
    if record_section:
        wu.body = wu.body + "\n\n" + record_section
    cost_section = format_recorded_cost_section(wu, feature_dir)
    if cost_section:
        wu.body = wu.body + "\n\n" + cost_section
    return prerun_outcome


def execute_unit_attempt(
    wu: WorkUnit,
    feature_dir: Path,
    failure_note: str | None,
    *,
    dispatch_fn=None,
    verify_fn=None,
    cost_tracking: bool = True,
    head_before: str | None = None,
    prerun_cfg: dict | None = None,
    gate_file: "Path | None" = None,
    untracked_before: "set[str] | frozenset[str]" = frozenset(),
) -> tuple[str, object, dict | None]:
    """Pre-dispatch + dispatch + parse + (if not blocked) verify cycle.

    Factored out of run() so the parse-and-decision logic is unit-testable
    without spawning a real agent — pass stub callables for dispatch_fn and
    verify_fn from a test.

    Returns (outcome, payload, usage) where outcome is one of:
      "prep_halted"              — wu's declared `prep`/`oracles` halted
                                  before dispatch (FEAT-2026-0057/T04);
                                  payload is run_pre_dispatch's outcome dict;
                                  usage is None, no session was spawned
      "zero_token"              — usage reports input_tokens=0 (agent never
                                  ran); payload is None
      "blocked"                 — agent explicitly emitted status: blocked
      "produces_not_in_diff"    — a declared `produces:` path is untouched
                                  and unjustified; verify() was NOT called;
                                  payload is {"remaining", "touched"}
                                  (FEAT-LOOP-2026-0251/T01)
      "passed"                  — verify() passed AND the files_changed
                                  guard found nothing to flag, or found only
                                  paths outside `produces:` that
                                  auto_repair_files_changed dropped (see
                                  wu.auto_repaired_files_changed)
      "failed"                  — verify() failed
      "files_changed_mismatch"  — verify() passed but the RESULT's
                                  files_changed list names paths that show
                                  no diff against head_before; payload is
                                  the list of unchanged paths

    `usage` is the per-attempt cost/token dict from the agent dispatch when
    `cost_tracking` is True and the agent returned a parseable usage block;
    None otherwise (or when the dispatch_fn stub returns a plain string).

    Backward-compatible dispatch_fn contract: stubs may return either a
    plain `str` (treated as text-only, usage=None) or `(str, dict|None)`.

    `head_before` is the pre-attempt HEAD SHA the files_changed guard and the
    early produces check diff against; `untracked_before` is the snapshot
    `squash_commit` takes. None disables both — preserved for unit tests that
    exercise this function in isolation without a git working tree.

    `prerun_cfg` is a `verification.yml`-shaped dict injectable for testing;
    None reads it from VERIFICATION_PATH via `load_verification()`, mirroring
    `verify()`'s own `cfg` parameter.

    `gate_file` (FEAT-2026-0101/T01) is forwarded to `verify_fn` as a keyword
    ONLY when `verify_fn`'s signature actually accepts it (`_accepts_gate_file`)
    — checked structurally, not by identity, because tests monkeypatch the
    module-level `verify` name itself (leaving `verify_fn` at its default
    None, then resolving to the patched callable), not just the `verify_fn=`
    parameter. Every existing stub is `def f(wu, fd)` / `def f(wu, fd,
    cfg=None)` with no `gate_file` parameter and no `**kwargs`, so it is left
    untouched.

    """
    cfg = prerun_cfg if prerun_cfg is not None else load_verification()
    prerun_outcome = prepare_unit_dispatch(wu, feature_dir, cfg)
    if prerun_outcome["halted"]:
        return "prep_halted", prerun_outcome, None

    if verify_fn is None:
        verify_fn = verify
    _progress.agent_session_started()
    _agent_t0 = time.monotonic()
    _unit_file = wu.file if wu.file.exists() else None
    try:
        if dispatch_fn is None:
            result = dispatch(wu, failure_note, cost_tracking)
        else:
            result = dispatch_fn(wu, failure_note)
    finally:
        _progress.agent_session_finished()
    agent_seconds = time.monotonic() - _agent_t0
    if head_before is not None:
        require_tree_intact(_unit_file)
    if isinstance(result, tuple):
        stdout, usage = result
    else:
        stdout, usage = result, None
    # FEAT-LOOP-2026-0250/T02: split the attempt's time into agent session and
    # verification. Always a fresh dict so a stub's own usage is never mutated;
    # a plain-string stub (usage None) still gets the timing keys.
    usage = dict(usage) if usage else {}
    usage["agent_seconds"] = agent_seconds
    usage["verify_seconds"] = 0
    # Zero-token guard runs BEFORE RESULT-block parsing: the agent did not
    # produce output, so any block in stdout is hallucinated upstream and
    # must not be trusted (FEAT-2026-0008/T01). Opt-in via cost tracking —
    # when disabled, usage is None and is_zero_token_attempt returns False.
    if is_zero_token_attempt(usage):
        return "zero_token", None, usage
    is_blocked, reason = agent_reported_blocked(stdout or "")
    if is_blocked:
        # FEAT-2026-0115/T01: stash the full parsed block (not just the
        # `blocked_reason` string agent_reported_blocked extracts) so the
        # dispatch loop's blocked branch can read `blocked_next:` when
        # deciding whether to insert a fix unit instead of escalating.
        wu.result_block = parse_result_block(stdout or "")
        return "blocked", reason, usage
    # Fail fast (FEAT-LOOP-2026-0251/T01): a refusal that judges only the
    # attempt's diff must not first pay for a verification run.
    if head_before is not None and resolve_fail_fast_deliverables(cfg):
        early_block = parse_result_block(stdout or "")
        refusal = early_produces_refusal(
            wu, head_before, untracked_before, early_block, cfg)
        if refusal is not None:
            wu.result_block = early_block
            return refusal["outcome"], refusal, usage
    _verify_t0 = time.monotonic()
    try:
        if _accepts_gate_file(verify_fn):
            passed, evidence = verify_fn(wu, feature_dir, gate_file=gate_file)
        else:
            passed, evidence = verify_fn(wu, feature_dir)
    finally:
        usage["verify_seconds"] = time.monotonic() - _verify_t0
    if not passed:
        return "failed", evidence, usage
    # files_changed guard (FEAT-2026-0008/T02): the agent's RESULT claim
    # gets diffed against head_before BEFORE squash_commit. A non-empty
    # mismatch flags the attempt as a verification failure even though
    # verify() reported PASS — gates can't see "the diff is empty" when
    # the gate commands operate on files unrelated to the WU's scope.
    # A `complete` RESULT over a produced document whose heading says the
    # work is BLOCKED is a contradiction (#3293): treat it as a failed
    # attempt whose note names the line, before the RESULT's other claims
    # are even looked at.
    contradiction = find_produced_verdict_contradiction(wu)
    if contradiction is not None:
        return "failed", format_produced_verdict_contradiction_note(*contradiction), usage
    parsed = parse_result_block(stdout or "")
    wu.result_text = result_block_text(stdout or "")
    # Kept on the unit for the post-squash guards in run() (#3268): the
    # produces-vs-diff check needs the squash diff, which does not exist yet
    # here, and the RESULT text does not survive past this function.
    wu.result_block = parsed
    if head_before is not None and parsed:
        unchanged = verify_files_changed(parsed, head_before)
        if unchanged:
            dropped = auto_repair_files_changed(wu, parsed, unchanged)
            if dropped is None:
                return "files_changed_mismatch", unchanged, usage
            wu.auto_repaired_files_changed = dropped
    return "passed", evidence, usage


# --------------------------------------------------------------------------- #
# Roadmap row parser (header-name based) — issue #15                          #
# --------------------------------------------------------------------------- #


def _parse_roadmap_row(roadmap_text: str, feature_id: str) -> dict | None:
    """Find feature_id's row in roadmap.md and return columns mapped by header name.

    Looks up the first markdown table header row containing a 'Status' cell,
    parses column names by name (not by positional index), then finds the
    feature_id data row after the header. Tolerates any column count and any
    ordering, including project-specific columns like 'Priority' or 'Budget'.

    Returns a dict on success:
        'columns':    {col_name: stripped_value, ...}
        'cell_spans': {col_name: (start, end), ...} absolute offsets into
                      roadmap_text spanning the BETWEEN-PIPES content (suitable
                      for whole-cell rewrites).
        'row_span':   (start, end) absolute offsets of the full row line.

    Returns None if no table header containing 'Status' is found, or if no
    feature_id row exists after that header.
    """
    # Locate the table header — a line `| col1 | col2 | ... |` whose cells
    # include the literal 'Status'. The header row appears immediately above
    # the markdown separator line; we use 'Status' in its cells as the marker.
    header_re = re.compile(r"^\|([^\n]*)\|\s*$", re.MULTILINE)
    header_m = None
    col_names: list[str] = []
    for m in header_re.finditer(roadmap_text):
        cells = [c.strip() for c in m.group(1).split("|")]
        if "Status" in cells:
            header_m = m
            col_names = cells
            break
    if header_m is None:
        return None

    # Locate the feature_id data row AFTER the header.
    row_re = re.compile(
        r"^\|\s*" + re.escape(feature_id) + r"\s*\|[^\n]*$",
        re.MULTILINE,
    )
    row_m = row_re.search(roadmap_text, pos=header_m.end())
    if not row_m:
        return None

    row_text = row_m.group(0)
    row_start_abs = row_m.start()

    # Pipe positions inside the row identify cell boundaries.
    pipes = [i for i, ch in enumerate(row_text) if ch == "|"]
    if len(pipes) < len(col_names) + 1:
        # Malformed row — fewer cells than the header declares.
        return None

    columns: dict[str, str] = {}
    cell_spans: dict[str, tuple[int, int]] = {}
    for col_idx, col_name in enumerate(col_names):
        cell_start_rel = pipes[col_idx] + 1
        cell_end_rel = pipes[col_idx + 1]
        raw = row_text[cell_start_rel:cell_end_rel]
        columns[col_name] = raw.strip()
        cell_spans[col_name] = (
            row_start_abs + cell_start_rel,
            row_start_abs + cell_end_rel,
        )

    return {
        "columns": columns,
        "cell_spans": cell_spans,
        "row_span": (row_start_abs, row_m.end()),
    }


# --------------------------------------------------------------------------- #
# Auto-archive helper                                                         #
# --------------------------------------------------------------------------- #


_BARE_FEAT_REF_RE = re.compile(r'\]\(#(' + _ids.FEATURE_ID_PATTERN.lower() + r')\)')
#: A section's status marker stands alone at the start of its own line. Kept
#: deliberately in step with `lint_roadmap._SECTION_STATUS_RE`, which is what
#: judges the result -- an archiver matching something the linter does not can
#: only ever rewrite the wrong text. Unanchored, this matched a `**Status:**`
#: quoted mid-sentence, and `count=1` then spent the one substitution on it:
#: FEAT-2026-0079's prose became `its **Status: done.** marker` while its real
#: marker kept saying `planned` against a `done` row (#2345). `[^*\n]` rather
#: than `[^*]` so a marker can never swallow the blank line after it either.
_STATUS_MARKER_RE = re.compile(r'^\*\*Status:[^*\n]*\*\*', re.MULTILINE)


def _reconcile_moved_section(
    section_text: str,
    *,
    feat_id_lower: str,
    row_status: str,
    roadmap_text: str,
) -> str:
    """Fix a detail section's own links and status marker for life in the archive.

    The archiver used to move a section VERBATIM, which broke two things at once
    (#1169 and #1038 — one cause, one pass):

    - **Outbound links.** A bare `](#feat-…)` resolves only while both ends sit in
      the same file. Once the section is in `roadmap-archive.md`, a reference to a
      feature still inline in `roadmap.md` dangles. Rewritten to `roadmap.md#…`.
      Deliberately NOT rewritten: a reference to the feature's own anchor (it
      travels to the archive with the section) or to an already-archived feature
      (both ends land in the archive). Those still resolve bare, and qualifying
      them would be wrong.
    - **Status marker.** The row is authoritative — that is `lint_roadmap`'s own
      rule — so a section archived against a `done` row must not keep saying
      `active`. Any prose after the marker is preserved, which is the contract
      `lint_roadmap`'s error message already states. Observed three times before
      this fix: FEAT-2026-0056, FEAT-2026-0075, FEAT-2026-0045.
    """
    def _requalify(m):
        target = m.group(1)
        if target == feat_id_lower:
            return m.group(0)  # own anchor travels with the section
        if f'<a id="{target}"></a>' in roadmap_text or re.search(
            r'^## ' + re.escape(target.upper()) + r'\b', roadmap_text, re.MULTILINE | re.IGNORECASE
        ):
            return f'](roadmap.md#{target})'
        return m.group(0)  # already archived — bare anchor still resolves

    section_text = _BARE_FEAT_REF_RE.sub(_requalify, section_text)

    if row_status:
        section_text = _STATUS_MARKER_RE.sub(
            f'**Status: {row_status}.**', section_text, count=1
        )
    return section_text


def _post_merge_checklist_for_archive(feature_id: str, repo_root: Path) -> str | None:
    """PLAN.md's `## Post-merge checklist` body for *feature_id*, or None (#3424)."""
    features = repo_root / ".specfuse" / "features"
    for plan in sorted(features.glob(f"{feature_id}-*/PLAN.md")):
        try:
            _, body = read_frontmatter(plan)
        except Exception:  # noqa: BLE001 - archive must never fail on a bad PLAN
            return None
        section = find_post_merge_checklist_section(body)
        return section.strip("\n") + "\n" if section else None
    return None


def auto_archive_feature(feature_id: str, repo_root: Path) -> str:
    """Re-implement roadmap-archive single-feature algorithm (Steps 1–6) in-driver.

    Returns "archived", "already archived", or "refused: <reason>".
    No git operations; touches only roadmap.md and roadmap-archive.md under repo_root.
    """
    roadmap_path = repo_root / ".specfuse" / "roadmap.md"
    archive_path = repo_root / ".specfuse" / "roadmap-archive.md"

    feat_id_lower = feature_id.lower()
    anchor = f'<a id="{feat_id_lower}"></a>'
    back_link = f'[→ archive](roadmap-archive.md#{feat_id_lower})'
    marker = "<!-- Archived sections appended below -->"

    # Step 1 — read and validate table row (header-name based; issue #15)
    if not roadmap_path.exists():
        return f"refused: {roadmap_path} not found"
    roadmap_text = roadmap_path.read_text()

    parsed = _parse_roadmap_row(roadmap_text, feature_id)
    if parsed is None:
        return f"refused: {feature_id} not found in roadmap"

    status = parsed["columns"].get("Status", "")
    detail = parsed["columns"].get("Detail", "")

    if "roadmap-archive.md#" in detail:
        return "already archived"
    if status not in ("done", "abandoned"):
        return f"refused: status={status}"

    # Step 2 — extract inline section.
    # The section runs from its `## FEAT-ID` heading up to the next section, and
    # must stop at an `<a id="...">` line as well as at a `## ` heading. Anchors
    # PRECEDE their headings, so the next feature's anchor sits immediately after
    # this section's last content line; without the anchor alternative in the
    # lookahead it is consumed into the match and carried into the archive,
    # leaving the neighbour's `[→ detail](#feat-…)` link dangling in roadmap.md
    # and duplicating its ID across both files. Observed live: archiving
    # FEAT-2026-0061 removed FEAT-2026-0062's anchor. Step 5 below strips this
    # feature's OWN preceding anchor separately — the two are symmetric.
    section_re = re.compile(
        r'^(## ' + re.escape(feature_id) + r'[^\n]*(?:\n(?!## |<a id=")[^\n]*)*\n?)',
        re.MULTILINE,
    )
    section_m = section_re.search(roadmap_text)
    had_inline_section = section_m is not None
    if had_inline_section:
        section_text = section_m.group(1).rstrip('\n') + '\n'
    else:
        # Row-only feature: a roadmap table row exists (status done/abandoned,
        # Detail still '—' — the back-link case already returned at Step 1) but
        # there is no inline `## FEAT-ID` detail section to move. /draft-feature
        # emits a table row without a detail section, so an auto-closed feature
        # drafted that way reaches here. Returning "already archived" without
        # writing the anchor leaves assert_terminal_flips_fired unsatisfiable
        # and halts the driver on archive_anchor_missing (FEAT-2026-0022
        # surfaced this live). Synthesize a minimal stub section so the anchor
        # and back-link still materialize.
        title = parsed["columns"].get("Title", "").strip()
        heading = f"## {feature_id}" + (f" — {title}" if title else "")
        section_text = (
            f"{heading}\n\n"
            "_No inline detail section was recorded for this feature; "
            "stub written at archive time._\n"
        )

    # Step 3 — append anchor + section to archive after marker.
    # Auto-create the archive file if a project never shipped it (the
    # roadmap-archive skill requires it to pre-exist; the unattended driver
    # must not crash on its absence — see FileNotFoundError on read_text).
    if not archive_path.exists():
        project = ""
        fm = re.match(r'^---\n(.*?)\n---', roadmap_text, re.DOTALL)
        if fm:
            pm = re.search(r'^project:\s*(.+)$', fm.group(1), re.MULTILINE)
            if pm:
                project = pm.group(1).strip()
        header = (
            (f"---\nproject: {project}\n---\n\n" if project else "")
            + "# Archived feature details\n\n"
            "This file holds the detail sections for features whose status has "
            "reached `done` or `abandoned`.\n\n"
            f"{marker}\n"
        )
        archive_path.write_text(header)
    archive_text = archive_path.read_text()
    if marker not in archive_text:
        return "refused: archive marker absent"

    # Reconcile the section for its new home BEFORE it is written (#1169, #1038).
    # `roadmap_text` here still holds every other feature's inline section, which
    # is exactly what decides whether an outbound reference needs qualifying.
    section_text = _reconcile_moved_section(
        section_text,
        feat_id_lower=feat_id_lower,
        row_status=status,
        roadmap_text=roadmap_text,
    )

    # Third inbound direction (#1425). #1169 rewrote inbound refs living in
    # `roadmap.md`; sections ALREADY in this archive hold the *qualified*
    # `](roadmap.md#feat-this-one)` form, correct while the target was inline and
    # dangling the moment it moves here. Both ends now live in this file, so the
    # bare form is right — the same rule `_reconcile_moved_section` already
    # applies outbound for an already-archived target. Scoped to THIS feature's
    # anchor: every other qualified ref still points at a live inline section and
    # is none of this archive's business.
    archive_text = archive_text.replace(
        f"](roadmap.md#{feat_id_lower})", f"](#{feat_id_lower})"
    )

    # #3424: the feature's post-merge checklist travels with the archived
    # detail section instead of becoming an issue nobody actions. Read from
    # the feature folder's PLAN.md when one exists; a row-only feature has none.
    checklist = _post_merge_checklist_for_archive(feature_id, repo_root)
    if checklist and "**Post-merge checklist.**" not in section_text:
        section_text = section_text.rstrip("\n") + "\n\n**Post-merge checklist.**\n\n" + checklist

    marker_end = archive_text.index(marker) + len(marker)
    new_archive = archive_text[:marker_end] + f"\n{anchor}\n{section_text}" + archive_text[marker_end:]
    archive_path.write_text(new_archive)

    # Step 4 — update Detail cell with back-link (skip if column absent; issue #15)
    if "Detail" in parsed["cell_spans"]:
        detail_start, detail_end = parsed["cell_spans"]["Detail"]
        roadmap_text = (
            roadmap_text[:detail_start] + f" {back_link} " + roadmap_text[detail_end:]
        )

    # Step 5 — remove inline section (re-search since row update shifted
    # offsets). Only when one actually existed to move; a synthesized stub
    # was never in roadmap.md, so there is nothing to strip.
    if had_inline_section:
        section_m2 = section_re.search(roadmap_text)
        if section_m2:
            roadmap_text = roadmap_text[:section_m2.start()] + roadmap_text[section_m2.end():]
    # A feature that was ever `blocked` via /block-feature carries an explicit
    # `<a id="feat-…"></a>` line above its heading (so intra-page `#feat-…`
    # links resolve). The section regex above does not span it, so removing the
    # section would strand the anchor pointing at a section that has moved to the
    # archive. Strip the now-orphaned anchor line; Step 3 already re-emitted the
    # canonical anchor in roadmap-archive.md, so the link target travels with it.
    roadmap_text = roadmap_text.replace(f"{anchor}\n", "")

    # Inbound half of #1169: every OTHER section's bare `](#feat-this-one)` link
    # pointed at an anchor that has just left this file. Those references live in
    # unrelated features' prose — most often a `**Blocked by.**` block — so a
    # clean close would otherwise redden the gate on rows this feature never
    # wrote, and the breakage would land on whoever ran the gate next rather than
    # on the run that caused it. Scoped to THIS feature's anchor: other bare
    # refs are none of this archive's business.
    roadmap_text = roadmap_text.replace(
        f"](#{feat_id_lower})", f"](roadmap-archive.md#{feat_id_lower})"
    )

    roadmap_text = re.sub(r'\n{3,}', '\n\n', roadmap_text)
    roadmap_path.write_text(roadmap_text)

    return "archived"


def _legacy_4wu_terminal_close_complete(
    wu: "WorkUnit",
    units: "list[WorkUnit]",
    gate,
    gates: list,
) -> bool:
    """Detect legacy 4-WU close sequence completion on a terminal gate (issue #16).

    Pre-FEAT-2026-0015 feature scaffolds use the four-WU closing sequence
    (`retrospective` → `lessons` → `docs` → `plan-next`). FEAT-2026-0015 wired
    `fire_terminal_flips` to fire only on `close`-type WUs, leaving the legacy
    sequence with no terminating-equivalent trigger. This helper recognizes
    completion of the 4-WU sequence as terminating-equivalent so the driver
    can fire `fire_terminal_flips` on the gate.

    Returns True iff:
      - `wu.type == "plan-next"` (the last WU in the sequence)
      - `gate is gates[-1]` (terminal gate)
      - The gate's `units` include all four legacy types
        (`retrospective`, `lessons`, `docs`, `plan-next`) AND each is `done`.
    """
    if wu.type != "plan-next":
        return False
    if gate is not gates[-1]:
        return False
    required = {"retrospective", "lessons", "docs", "plan-next"}
    have_done = {u.type for u in units if u.type in required and u.status == DONE}
    return required.issubset(have_done)


def revert_terminal_surfaces(
    wu: WorkUnit, feature_dir: Path, repo_root: Path,
) -> list[Path]:
    """Revert agent-written terminal surfaces after a non-`met` close (#195).

    Since FEAT-2026-0085 the only verdict that reaches here is `not_met`: it
    must leave every terminal surface un-flipped, but the agent's own close
    ceremony may already have written PLAN.md `done` and the roadmap row `done`
    before the driver read the verdict. Reverting only PLAN.md — the pre-#195
    behavior — leaves the two surfaces disagreeing about whether the feature is
    complete. Revert the same surface set fire_terminal_flips owns:
    PLAN.md status and the roadmap Status cell (the gate file is not flipped
    until the post-loop awaiting_review write, so there is nothing to revert
    there). Returns the modified Paths for one bookkeeping commit.
    """
    modified: list[Path] = []
    feature_id = wu.wu_id.rsplit("/", 1)[0]

    plan_path = feature_dir / "PLAN.md"
    if plan_path.exists():
        plan_fm, _ = read_frontmatter(plan_path)
        if plan_fm.get("status") == "done":
            write_frontmatter_field(plan_path, "status", "active")
            modified.append(plan_path)

    roadmap_path = repo_root / ".specfuse" / "roadmap.md"
    if roadmap_path.exists():
        roadmap_text = roadmap_path.read_text()
        parsed = _parse_roadmap_row(roadmap_text, feature_id)
        if parsed is not None and parsed["columns"].get("Status", "") == "done":
            status_start, status_end = parsed["cell_spans"]["Status"]
            status_cell = roadmap_text[status_start:status_end]
            roadmap_path.write_text(
                roadmap_text[:status_start]
                + status_cell.replace("done", "active", 1)
                + roadmap_text[status_end:]
            )
            modified.append(roadmap_path)

    return modified


def _initiative_without_roadmap_row(feature_dir: Path) -> "str | None":
    """The initiative a feature belongs to, when it has no roadmap row by design.

    A feature adopted from an orchestrator initiative (`initiative:` in its
    PLAN.md frontmatter) is tracked by the orchestrator; `adopt_feature` writes
    no row for it in the component's roadmap.md. The terminal flips and the
    post-pass invariant skip the roadmap row and archive for it rather than
    failing a passed close on a row that was never meant to exist (#3694).
    None for any other feature, or when PLAN.md cannot be read.
    """
    plan_path = feature_dir / "PLAN.md"
    if not plan_path.is_file():
        return None
    try:
        plan_fm, _ = read_frontmatter(plan_path)
    except Exception:  # noqa: BLE001 - an unreadable PLAN keeps the strict path
        return None
    initiative = plan_fm.get("initiative")
    return str(initiative).strip() if initiative and str(initiative).strip() else None


def fire_terminal_flips(wu: WorkUnit, feature_dir: Path, repo_root: Path) -> list[Path]:
    """Flip terminal gate → passed, roadmap row → done, call auto_archive_feature.

    Called for close-type WUs after squash when verdict_permits_terminal_flips is True.
    Non-fatal: skips via logging, only raises on internal exceptions.
    Returns the Paths actually modified (for the bookkeeping commit add list).
    """
    modified: set[Path] = set()
    feature_id = wu.wu_id.rsplit("/", 1)[0]

    # Evaluate the verdict BEFORE writing any surface (#195). The pre-#195
    # shape flipped gate + roadmap unconditionally and only gated the PLAN
    # flip on the verdict, so a hedged close left a split state (roadmap
    # `done`, PLAN `active`). A verdict that is present but not `met` now
    # touches nothing. verdict absent (None) keeps the legacy 4-WU behavior:
    # those plan-next WUs carry no verdict field and still need the gate and
    # roadmap flips (their PLAN flip stays with the plan-next agent).
    disk_verdict = None
    if wu.file.is_file():
        wu_fm, _ = read_frontmatter(wu.file)
        disk_verdict = wu_fm.get("verdict") or None
    if disk_verdict is not None and not verdict_permits_terminal_flips(disk_verdict):
        logging.info(
            "fire_terminal_flips: verdict %r does not permit terminal flips"
            " — no surface written for %s",
            disk_verdict,
            wu.wu_id,
        )
        return []

    _, gates = load_graph(feature_dir)
    if not gates:
        logging.warning("fire_terminal_flips: no gates in PLAN.md for %s", wu.wu_id)
    else:
        terminal_gate = gates[-1]
        gate_path = terminal_gate.file
        if not gate_path.exists():
            logging.warning(
                "fire_terminal_flips: terminal gate file absent: %s — skipping gate flip",
                gate_path,
            )
        else:
            current_gate_status = terminal_gate.status
            if current_gate_status == "passed":
                logging.info(
                    "fire_terminal_flips: %s already passed — skipping gate flip",
                    gate_path.name,
                )
            elif current_gate_status == "awaiting_review":
                write_frontmatter_field(gate_path, "status", "passed")
                modified.add(gate_path)
            else:
                logging.warning(
                    "fire_terminal_flips: %s status is %r (not awaiting_review or passed)"
                    " — skipping gate flip",
                    gate_path.name,
                    current_gate_status,
                )

    roadmap_path = repo_root / ".specfuse" / "roadmap.md"
    initiative = _initiative_without_roadmap_row(feature_dir)
    if initiative:
        print(
            f"roadmap: {feature_id} belongs to initiative {initiative} — no "
            f"component roadmap row by design; row flip and auto-archive skipped."
        )
    elif not roadmap_path.exists():
        logging.warning(
            "fire_terminal_flips: roadmap.md absent at %s — skipping row flip",
            roadmap_path,
        )
    else:
        # Header-name based parsing — tolerates projects with extra columns
        # (e.g. Priority). See issue #15.
        roadmap_text = roadmap_path.read_text()
        parsed = _parse_roadmap_row(roadmap_text, feature_id)
        if parsed is None:
            logging.warning(
                "fire_terminal_flips: %s not found in roadmap.md — skipping row flip",
                feature_id,
            )
        else:
            current_row_status = parsed["columns"].get("Status", "")
            status_start, status_end = parsed["cell_spans"]["Status"]
            if current_row_status == "done":
                logging.info(
                    "fire_terminal_flips: roadmap row for %s already done — skipping",
                    feature_id,
                )
            else:
                status_cell = roadmap_text[status_start:status_end]
                new_roadmap = (
                    roadmap_text[:status_start]
                    + status_cell.replace(current_row_status, "done", 1)
                    + roadmap_text[status_end:]
                )
                roadmap_path.write_text(new_roadmap)
                modified.add(roadmap_path)

    # PLAN.md status -> done (FEAT-2026-0023/T01, closes #49). Consolidate the
    # terminal PLAN flip into this one driver-side owner so BOTH the dispatched-
    # close path (loop.run's close branch) and the auto-close path
    # (_fire_and_verify_terminal_flips) get it for free — previously only the
    # dispatched path's *agent* flipped PLAN.md, so the agent-less auto-close
    # path left it `active`. Idempotent: a no-op when already `done`. Gated on
    # verdict_permits_terminal_flips so a hedged/non-met close does NOT flip PLAN
    # to done. Verdict is re-read from disk (not wu.verdict) to mirror
    # assert_terminal_flips_fired: the auto-close path writes verdict=met to the
    # WU file via mark_close_wu_auto_closed but leaves the in-memory wu.verdict
    # None, so disk is the authoritative source for both paths.
    # disk_verdict was read at the top of this function. The legacy 4-WU
    # close sequence reaches here with a plan-next WU that carries no verdict
    # field (and whose file may be a synthetic stub in tests); a missing file
    # simply skips the PLAN flip, leaving legacy behavior unchanged (those
    # features flip PLAN via the plan-next agent, as before).
    if not verdict_permits_terminal_flips(disk_verdict):
        logging.info(
            "fire_terminal_flips: verdict %r does not permit terminal flips"
            " — skipping PLAN.md flip for %s",
            disk_verdict,
            wu.wu_id,
        )
    else:
        plan_path = feature_dir / "PLAN.md"
        if not plan_path.exists():
            logging.warning(
                "fire_terminal_flips: PLAN.md absent at %s — skipping PLAN flip",
                plan_path,
            )
        else:
            plan_fm, _ = read_frontmatter(plan_path)
            current_plan_status = plan_fm.get("status", "")
            if current_plan_status == "done":
                logging.info(
                    "fire_terminal_flips: PLAN.md for %s already done — skipping",
                    feature_id,
                )
            else:
                write_frontmatter_field(plan_path, "status", "done")
                modified.add(plan_path)

    archive_result = (
        "initiative" if initiative else auto_archive_feature(feature_id, repo_root)
    )
    if archive_result == "initiative":
        pass  # said so above
    elif archive_result == "archived":
        modified.add(roadmap_path)
        modified.add(repo_root / ".specfuse" / "roadmap-archive.md")
    elif archive_result == "already archived":
        logging.info(
            "fire_terminal_flips: %s already archived — skipping auto-archive",
            feature_id,
        )
    else:
        logging.warning(
            "fire_terminal_flips: auto_archive_feature: %s — run /roadmap-archive manually",
            archive_result,
        )

    return list(modified)


def recheck_terminal_verdict(feature_dir: Path, repo_root: Path) -> dict:
    """Re-read a completed terminal close WU's verdict from disk and fire
    `fire_terminal_flips` if it now permits them (FEAT-2026-0070/T02).

    `fire_terminal_flips` only runs at close-WU outcome time, inside the
    dispatch loop. Once that close WU is `status: done` the driver never
    re-dispatches it, so a verdict legitimately upgraded post-close (`not_met`
    -> `met` once the tracked follow-ups were discharged, or a close written
    before FEAT-2026-0085 restated under the migration note) is never re-read
    and the flips never fire. This is a caller, not a second writer: it
    locates the terminal gate's close WU, reads its on-disk verdict, and if
    permitted, calls `fire_terminal_flips` unchanged.

    Returns a dict:
      fired:    bool  -- whether fire_terminal_flips was invoked
      reason:   str   -- human-readable explanation (refusal or outcome)
      modified: list[Path] -- paths fire_terminal_flips reports as modified
    """
    _fm, gates = load_graph(feature_dir)
    if not gates:
        return {"fired": False, "reason": "no gates in PLAN.md", "modified": []}

    terminal_gate = gates[-1]
    close_ref = None
    for ref in terminal_gate.refs:
        wu_path = feature_dir / ref["file"]
        if not wu_path.exists():
            continue
        wu_fm, _ = read_frontmatter(wu_path)
        if wu_fm.get("type") == "close":
            close_ref = ref
            break

    if close_ref is None:
        return {
            "fired": False,
            "reason": f"no terminal close WU (type: close) found in gate {terminal_gate.number}",
            "modified": [],
        }

    close_wu = load_wu(feature_dir, close_ref)
    if close_wu.status != DONE:
        return {
            "fired": False,
            "reason": f"{close_wu.wu_id} status is {close_wu.status!r} (not done)",
            "modified": [],
        }

    # load_wu already reads `verdict` from disk for type: close (loop.py:535);
    # fire_terminal_flips re-reads it from wu.file itself regardless, so this
    # is never taken from an in-memory value the auto-close path leaves None.
    disk_verdict = close_wu.verdict
    if disk_verdict in LEGACY_VERDICT_VALUES:
        # Readable, not re-checkable. The value predates the binary verdict, so
        # there is nothing here to upgrade mechanically — reporting it as merely
        # "does not permit terminal flips" would send an operator looking for a
        # follow-up list that this close never had.
        return {
            "fired": False,
            "reason": (
                f"verdict {disk_verdict!r} on {close_wu.wu_id} is a legacy value "
                f"retired by FEAT-2026-0085; restate it as one of "
                f"{sorted(VERDICT_VALUES)} per {VERDICT_MIGRATION_NOTE}, then "
                f"re-run --recheck-verdict"
            ),
            "modified": [],
        }
    if not verdict_permits_terminal_flips(disk_verdict):
        return {
            "fired": False,
            "reason": f"verdict {disk_verdict!r} does not permit terminal flips for {close_wu.wu_id}",
            "modified": [],
        }

    modified = fire_terminal_flips(close_wu, feature_dir, repo_root)
    return {
        "fired": True,
        "reason": f"verdict {disk_verdict!r} permits terminal flips for {close_wu.wu_id}",
        "modified": modified,
    }


# --------------------------------------------------------------------------- #
# Terminal auto-close helpers (FEAT-2026-0018/T04)                           #
# --------------------------------------------------------------------------- #


def _already_auto_closed(wu_file: Path) -> bool:
    """Return True iff the WU's on-disk frontmatter already shows it has been
    auto-closed (status=done AND auto_close truthy).

    Idempotency guard for both maybe_auto_close_intermediate and
    maybe_auto_close_terminal — prevents the duplicate `auto_close_decision`
    event and duplicate bookkeeping commit observed in issue #23 when the
    dispatch loop re-enters with a stale in-memory wu.status.
    """
    if not wu_file.is_file():
        return False
    fm, _ = read_frontmatter(wu_file)
    if fm.get("status") != DONE:
        return False
    auto = fm.get("auto_close")
    return auto in (True, "true", "True")


def _gate_impl_deliverables_present(
    feature_dir: Path, gate: "GateNode",
) -> tuple[bool, str]:
    """Return (True, "") iff every implementation WU in *gate* has its declared
    ``produces:`` deliverables present and non-empty on disk (#190).

    Auto-close keys on WU cost/plan-conformance and trusts each WU's ``done``
    status; ``assert_declared_deliverables`` — the dispatch-time presence gate —
    never runs on an auto-closed gate, so a WU that reported ``done`` with its
    ``produces:`` paths absent still counts as a clean gate. Running the same
    check here stops the predicate auto-closing over a ``done`` that did not
    deliver. Non-implementation WUs and WUs with no ``produces:`` are skipped
    (the latter is assert_declared_deliverables's own opt-out). A missing or
    malformed WU file is left to the predicate / dispatch path that already
    handles it, not crashed on here.
    """
    for ref in gate.refs:
        try:
            wu = load_wu(feature_dir, ref)
        except (FileNotFoundError, KeyError, _miniyaml.MiniYAMLError):
            continue
        if wu.type != "implementation":
            continue
        ok, summary = assert_declared_deliverables(wu)
        if not ok:
            return False, f"{ref.get('id', wu.wu_id)}: {summary}"
    return True, ""


def _close_wu_disables_auto_close(close_wu: "WorkUnit | None") -> bool:
    """True iff the close WU's frontmatter sets ``auto_close_disabled`` truthy.

    Per-WU counterpart to PLAN.md's feature-level ``auto_close_disabled``
    (#189). The auto-close predicate keys on the implementation WUs' cost and
    plan-conformance; it has no signal for what the CLOSE WU itself is
    contracted to verify. A substantive close — one whose acceptance criteria
    assert on the source tree, reconcile prior gates, or observe runtime
    behaviour — must be dispatched and run, not optimized away. The plan author
    marks such a close with ``auto_close_disabled: true`` in its frontmatter;
    the predicate then always defers to dispatch for that gate.

    Distinct from the ``auto_close`` key, which is the auto-close OUTPUT marker
    (set to ``true`` by mark_close_wu_auto_closed after a gate auto-closes).
    """
    if close_wu is None or not close_wu.file.is_file():
        return False
    fm, _ = read_frontmatter(close_wu.file)
    return fm.get("auto_close_disabled") in (True, "true", "True")


_DEBT_AC_ITEM_RE = re.compile(r"(?m)^\s*\d+\.\s+(.*)$")


@dataclass(frozen=True)
class WUCriteria:
    """One gate ref's acceptance-criteria extraction result.

    `status` is `"ok"` (substantive WU, frontmatter+body read cleanly —
    `criteria` may still be empty if the body has no parseable AC list),
    `"missing"` (WU file absent), `"unparseable"` (frontmatter read failed),
    or `"skipped"` (non-substantive `wu.type`, per `NON_SUBSTANTIVE_TYPES`).
    `sub_id` and `wu_type` are set only for `"ok"`.
    """

    wu_id: str
    ref_file: str
    sub_id: str | None
    criteria: list[str]
    status: str
    wu_type: str | None = None
    #: The WU's own `produces:` frontmatter list — empty for `"missing"`/
    #: `"unparseable"`/`"skipped"` status. Feeds `derive_criterion_covers`
    #: (FEAT-2026-0117/T02); not used by `build_autoclose_pass_summary`.
    produces: list[str] = field(default_factory=list)


def extract_wu_criteria(feature_dir: Path, gate_number: int) -> list[WUCriteria]:
    """Walk a gate's WU refs and extract each substantive WU's ordered
    acceptance-criterion strings, from disk, in ref order.

    Shared by `build_autoclose_pass_summary` and
    `_precreate_criteria_state_stub` — one parser for "what are this gate's
    acceptance criteria" so the two surfaces cannot silently disagree.
    """
    try:
        _fm, gates = load_graph(feature_dir)
    except (FileNotFoundError, OSError, _miniyaml.MiniYAMLError, SystemExit):
        gates = []
    gate = next((g for g in gates if g.number == gate_number), None)
    refs = gate.refs if gate is not None else []

    results: list[WUCriteria] = []
    for ref in refs:
        wu_file = feature_dir / ref["file"]
        wu_id = ref.get("id", ref["file"])

        if not wu_file.is_file():
            results.append(WUCriteria(wu_id, ref["file"], None, [], "missing"))
            continue

        try:
            fm, body = read_frontmatter(wu_file)
        except (_miniyaml.MiniYAMLError, OSError):
            results.append(WUCriteria(wu_id, ref["file"], None, [], "unparseable"))
            continue

        wu_type = fm.get("type", "implementation")
        if wu_type in NON_SUBSTANTIVE_TYPES:
            results.append(WUCriteria(wu_id, ref["file"], None, [], "skipped"))
            continue

        sub_id = wu_id.split("/")[-1] if "/" in wu_id else wu_id
        ac_text = _wu_sections.slice_acceptance_criteria(body)
        criteria = [m.group(1).strip() for m in _DEBT_AC_ITEM_RE.finditer(ac_text)]
        produces = [str(p) for p in (fm.get("produces") or [])]
        results.append(
            WUCriteria(wu_id, ref["file"], sub_id, criteria, "ok", wu_type, produces)
        )
    return results


def build_autoclose_pass_summary(feature_dir: Path, gate_number: int) -> str:
    """Return one line per substantive unit naming the gate set its final
    attempt passed — what `evaluate_auto_close` actually proved, not a list
    of every acceptance criterion it did not individually re-check.

    Reads the gate's WU list from `PLAN.md`'s graph and each WU's frontmatter
    **from disk** — the auto-close path never has a `WorkUnit` loaded for the
    WUs it summarizes, same constraint as `recheck_terminal_verdict`. No
    agent dispatch, no subprocess, no model call: this only reads files the
    driver has already located.
    """
    lines: list[str] = []
    for wc in extract_wu_criteria(feature_dir, gate_number):
        if wc.status != "ok":
            continue
        gate_set = GATES_FOR_TYPE.get(wc.wu_type, wc.wu_type)
        lines.append(
            f"- **{wc.wu_id}** (`{wc.ref_file}`): final attempt passed the "
            f"`{gate_set}` gate set"
        )
    return "\n".join(lines)


def stamp_gate_auto_close_note(
    feature_dir: Path,
    gate_number: int,
    decision: AutoCloseDecision,
) -> None:
    """Record in `GATE-NN.md` that this gate auto-closed without a ceremony (#294).

    A reviewer at the arm-gate checkpoint opens the GATE file to answer "did this
    gate actually pass, and on what evidence?" Before this, that file read
    `status: passed` and said nothing else: `passed` looked identical whether a
    close agent verified the definition of done or the predicate skipped it. The
    honest signal existed — the RETROSPECTIVE section and `auto_close: true` on
    the close WU — but every piece of it lived in a different file.

    Mirrors what `write_stub_retrospective_terminal` already computes into the
    file a reviewer actually opens, and names where the per-criterion deferred
    list lives rather than only asserting that it is missing.

    The issue proposed stamping the template's `## Verdict` placeholder. That
    section was removed from `GATE.template.md` after the issue was filed, which
    did not fix the gap so much as delete the hint that something was missing —
    so the note gets its own heading instead.

    Idempotent on the heading, matching the retrospective stub writers' guard: a
    re-arm or re-entry must not stack duplicates. A missing GATE file is a no-op;
    a legibility improvement must never crash the close path.
    """
    gate_file = feature_dir / f"GATE-{gate_number:02d}.md"
    if not gate_file.is_file():
        return
    text = gate_file.read_text()
    if "## Auto-close note" in text:
        return
    metrics = decision.metrics
    budget = metrics.get("gate_budget")
    budget_str = f"${budget:.2f}" if budget is not None else "<unset>"
    total_cost = metrics.get("gate_total_cost", 0.0)
    note = (
        f"\n## Auto-close note\n\n"
        f"**PASSED — auto-closed** (`evaluate_auto_close`, "
        f"predicate={decision.predicate_version}). The close ceremony "
        f"**did not run**.\n\n"
        f"- gate_total_cost: ${total_cost:.2f} of {budget_str}\n"
        f"- reasons: {decision.reasons} (auto=True)\n"
    )
    with gate_file.open("a") as fh:
        fh.write(note if text.endswith("\n") else "\n" + note)


def write_stub_retrospective_terminal(
    feature_dir: Path,
    gate_number: int,
    decision: AutoCloseDecision,
) -> None:
    """Write (or append) the auto-close stub section to RETROSPECTIVE.md.

    Satisfies both assert_retrospective_exists (non-empty file) and
    assert_retrospective_gate_section (^#{1,3} Gate N heading).

    Idempotent: skips if a '## Gate N ... auto-closed' heading already exists
    (FEAT-2026-0070/T06 AC12 — matches `append_stub_retrospective_intermediate`'s
    existing skip condition; without it a re-entry duplicates the entire
    criterion enumeration rather than ~10 lines of prose).
    """
    retro = feature_dir / "RETROSPECTIVE.md"
    if retro.exists() and re.search(
        rf"^##\s+Gate\s+{gate_number}\b.*auto-closed",
        retro.read_text(),
        re.MULTILINE,
    ):
        return
    metrics = decision.metrics
    budget = metrics.get("gate_budget")
    budget_str = f"${budget:.2f}" if budget is not None else "<unset>"
    total_cost = metrics.get("gate_total_cost", 0.0)
    section = (
        f"## Gate {gate_number} — auto-closed (predicate=v1)\n\n"
        f"On-plan close; full retrospective ceremony skipped per\n"
        f"`evaluate_auto_close`. An auto-close fires only when every\n"
        f"substantive unit's final attempt passed the driver's gates — that is\n"
        f"what was verified:\n\n"
        f"{build_autoclose_pass_summary(feature_dir, gate_number)}\n\n"
        f"- feature_id: {decision.feature_id}\n"
        f"- predicate_version: {decision.predicate_version}\n"
        f"- gate_total_cost: ${total_cost:.2f}\n"
        f"- gate_budget: {budget_str}\n"
        f"- reasons: [] (auto=True)\n"
    )
    if retro.exists():
        with retro.open("a") as fh:
            fh.write("\n" + section)
    else:
        retro.write_text(section)


def mark_close_wu_auto_closed(
    wu: "WorkUnit | None",
    decision: AutoCloseDecision,
) -> None:
    """Flip close-WU frontmatter fields for the auto-close path.

    Sets status=done, verdict=met (so assert_terminal_flips_fired fires),
    auto_close=true, auto_close_reasons=[] for downstream discoverability.
    No-op when wu is None (legacy gate without a close WU).
    """
    if wu is None:
        return
    write_frontmatter_field(wu.file, "status", "done")
    write_frontmatter_field(wu.file, "verdict", "met")
    write_frontmatter_field(wu.file, "auto_close", "true")
    write_frontmatter_field(wu.file, "auto_close_reasons", "[]")


def resolve_auto_close_override(
    args: "argparse.Namespace",
    feature_dir: Path,
) -> tuple[bool, str]:
    """Return (override_active, reason) for --force-full-close or PLAN.md field."""
    if getattr(args, "force_full_close", None):
        return (True, "force_full_close_cli_flag")
    plan_path = feature_dir / "PLAN.md"
    if plan_path.is_file():
        fm, _ = read_frontmatter(plan_path)
        if fm.get("auto_close_disabled") in (True, "true", "True"):
            return (True, "auto_close_disabled_per_plan")
    return (False, "")


def _unreleased_has_entry_for(repo_root: Path, feature_id: str) -> bool:
    """Whether `CHANGELOG.md`'s Unreleased section or a valid fragment traces to *feature_id* (#3448).

    A missing or unparseable changelog counts as no entry: the caller then
    dispatches the full close, which is where that gap is reported.
    """
    return changelog_has_entry_for_feature(repo_root, feature_id)


def maybe_auto_close_terminal(
    feature_dir: Path,
    feature_id: str,
    gate: "GateNode",
    gates: "list[GateNode]",
    events_path: Path,
    close_wu_for_terminal: "WorkUnit | None",
    repo_root: Path = REPO_ROOT,
) -> tuple[bool, AutoCloseDecision]:
    """Evaluate the auto-close predicate for the terminal gate.

    Returns (True, decision) when predicate fires and the auto path was taken.
    Returns (False, decision) when predicate refuses; caller falls through to
    the existing close-WU dispatch path unchanged.

    Idempotent: a second call after the WU has already been auto-closed on
    disk short-circuits without re-emitting events (see
    `maybe_auto_close_intermediate` and issue #23 for the rationale).
    """
    if close_wu_for_terminal is not None and _already_auto_closed(close_wu_for_terminal.file):
        return False, AutoCloseDecision(
            auto=False,
            reasons=["already_auto_closed"],
            metrics={},
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version="v1",
        )
    if _close_wu_disables_auto_close(close_wu_for_terminal):
        # Substantive close marked must-run (#189): dispatch it, don't skip.
        return False, AutoCloseDecision(
            auto=False,
            reasons=["auto_close_disabled_per_wu"],
            metrics={},
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version="v1",
        )
    decision = evaluate_auto_close(feature_dir, gate.number)
    if not decision.auto:
        return False, decision
    present, reason = _gate_impl_deliverables_present(feature_dir, gate)
    if not present:
        # A gate WU reported done without its declared deliverable on disk;
        # do not auto-close over the discrepancy — dispatch the close, which is
        # where it surfaces (#190).
        return False, AutoCloseDecision(
            auto=False,
            reasons=[f"declared_deliverable_missing: {reason}"],
            metrics=decision.metrics,
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version=decision.predicate_version,
        )
    if not _unreleased_has_entry_for(repo_root, feature_id):
        # #3448: the auto path never dispatches the close, so close-k
        # (`assert_changelog_entry_for_contract_changes`) never runs and a
        # feature could ship with no CHANGELOG entry whatever it changed.
        # Dispatch the close instead: close-k runs there, and a feature with
        # no consumer-visible change can still write the explicit `n/a`.
        return False, AutoCloseDecision(
            auto=False,
            reasons=[
                f"no_changelog_entry: {CHANGELOG_PATH} Unreleased has no "
                f"entry tracing to {feature_id}"
            ],
            metrics=decision.metrics,
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version=decision.predicate_version,
        )
    write_stub_retrospective_terminal(feature_dir, gate.number, decision)
    # #294: mirror the skip into the file a reviewer opens at the gate
    # boundary, not only into RETROSPECTIVE.md.
    stamp_gate_auto_close_note(feature_dir, gate.number, decision)
    mark_close_wu_auto_closed(close_wu_for_terminal, decision)
    metrics = decision.metrics
    flush_events(events_path, [build_event(
        "auto_close_decision", feature_id, {
            "gate": gate.number,
            "auto": True,
            "reasons": decision.reasons,
            "predicate_version": decision.predicate_version,
            "metrics": {
                "gate_total_cost": metrics.get("gate_total_cost", 0.0),
                "gate_budget": metrics.get("gate_budget"),
                "blocked_human_events": metrics.get("blocked_human_events", []),
                "replan_events": metrics.get("replan_events", []),
            },
        },
    )])
    return True, decision


# --------------------------------------------------------------------------- #
# Intermediate auto-close helpers (FEAT-2026-0018/T05)                        #
# --------------------------------------------------------------------------- #


def append_stub_retrospective_intermediate(
    feature_dir: Path,
    gate_number: int,
    decision: AutoCloseDecision,
) -> None:
    """APPEND a Gate N auto-close stub to RETROSPECTIVE.md; create file if absent.

    Idempotent: skips if a '## Gate N ... auto-closed' heading already exists
    (re-arm guard, AC5). Satisfies assert_retrospective_gate_section.
    """
    retro = feature_dir / "RETROSPECTIVE.md"
    if retro.exists() and re.search(
        rf"^##\s+Gate\s+{gate_number}\b.*auto-closed",
        retro.read_text(),
        re.MULTILINE,
    ):
        return
    metrics = decision.metrics
    budget = metrics.get("gate_budget")
    budget_str = f"${budget:.2f}" if budget is not None else "<unset>"
    total_cost = metrics.get("gate_total_cost", 0.0)
    section = (
        f"## Gate {gate_number} — auto-closed (predicate=v1)\n\n"
        f"On-plan intermediate close; full close-intermediate ceremony\n"
        f"skipped per `evaluate_auto_close`. `plan-next` WU dispatched\n"
        f"to draft gate {gate_number + 1}. An auto-close fires only when every\n"
        f"substantive unit's final attempt passed the driver's gates — that is\n"
        f"what was verified:\n\n"
        f"{build_autoclose_pass_summary(feature_dir, gate_number)}\n\n"
        f"- feature_id: {decision.feature_id}\n"
        f"- predicate_version: {decision.predicate_version}\n"
        f"- gate_total_cost: ${total_cost:.2f}\n"
        f"- gate_budget: {budget_str}\n"
        f"- reasons: [] (auto=True)\n"
    )
    if retro.exists():
        with retro.open("a") as fh:
            fh.write("\n" + section)
    else:
        retro.write_text(section)


def maybe_auto_close_intermediate(
    feature_dir: Path,
    feature_id: str,
    gate: "GateNode",
    gates: "list[GateNode]",
    events_path: Path,
    repo_root: Path,
    close_intermediate_wu: "WorkUnit | None",
    plan_next_wu: "WorkUnit | None",
) -> tuple[bool, AutoCloseDecision]:
    """Evaluate auto-close predicate for an intermediate (non-terminal) gate.

    Returns (True, decision) when predicate fires and the auto path was taken.
    Returns (False, decision) when predicate refuses; caller falls through to
    the existing close-intermediate dispatch unchanged.
    Caller is responsible for dispatching plan_next_wu afterward (AC4).
    Does NOT set verdict: met — close-intermediate has no terminal verdict.

    Idempotent: a second call after the WU has already been auto-closed on
    disk (status=done AND auto_close=true) short-circuits with
    (False, decision_with_auto=False) and emits NO `auto_close_decision`
    event. Prevents the double-fire observed in #23 where the dispatch
    loop re-entered with a stale in-memory wu.status and called this
    helper again, appending a duplicate event + producing a duplicate
    bookkeeping commit.
    """
    if close_intermediate_wu is not None and _already_auto_closed(close_intermediate_wu.file):
        return False, AutoCloseDecision(
            auto=False,
            reasons=["already_auto_closed"],
            metrics={},
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version="v1",
        )
    if _close_wu_disables_auto_close(close_intermediate_wu):
        # Substantive close-intermediate marked must-run (#189): dispatch it.
        return False, AutoCloseDecision(
            auto=False,
            reasons=["auto_close_disabled_per_wu"],
            metrics={},
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version="v1",
        )
    decision = evaluate_auto_close(feature_dir, gate.number)
    if not decision.auto:
        return False, decision
    present, reason = _gate_impl_deliverables_present(feature_dir, gate)
    if not present:
        # See maybe_auto_close_terminal: don't auto-close over a done WU whose
        # declared deliverable is absent — dispatch the close instead (#190).
        return False, AutoCloseDecision(
            auto=False,
            reasons=[f"declared_deliverable_missing: {reason}"],
            metrics=decision.metrics,
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version=decision.predicate_version,
        )
    append_stub_retrospective_intermediate(feature_dir, gate.number, decision)
    stamp_gate_auto_close_note(feature_dir, gate.number, decision)  # #294
    if close_intermediate_wu is not None:
        write_frontmatter_field(close_intermediate_wu.file, "status", "done")
        write_frontmatter_field(close_intermediate_wu.file, "auto_close", "true")
        write_frontmatter_field(close_intermediate_wu.file, "auto_close_reasons", "[]")
    flush_events(events_path, [build_event(
        "auto_close_decision", feature_id, {
            "gate": gate.number,
            "gate_type": "intermediate",
            "auto": True,
            "reasons": decision.reasons,
            "plan_next_dispatched": True,
            "predicate_version": decision.predicate_version,
        },
    )])
    return True, decision


def _next_gate_already_drafted(
    feature_dir: Path, gate: "GateNode", gates: "list[GateNode]",
) -> bool:
    """True iff the gate after *gate* lists at least one unit that is not a close.

    A next gate whose only unit is its close has nothing drafted: `plan-next`
    is what drafts it, so it must run. An absent next gate (terminal) is not
    drafted either, and an unloadable unit file counts as not drafted — the
    fail-closed reading that keeps `plan-next` dispatched.
    """
    next_gate = next((g for g in gates if g.number == gate.number + 1), None)
    if next_gate is None:
        return False
    for ref in next_gate.refs:
        try:
            unit = load_wu(feature_dir, ref)
        except (FileNotFoundError, KeyError, _miniyaml.MiniYAMLError):
            continue
        if unit.type != "close":
            return True
    return False


def maybe_auto_close_plan_next(
    feature_dir: Path,
    feature_id: str,
    gate: "GateNode",
    gates: "list[GateNode]",
    events_path: Path,
    repo_root: Path,
    plan_next_wu: "WorkUnit | None",
    override_active: bool = False,
) -> tuple[bool, AutoCloseDecision]:
    """Auto-close an adopted feature's `plan-next` that has nothing to plan.

    FEAT-LOOP-2026-0272/T05, clause 6. Fires only when every condition holds:
    the feature is adopted (`initiative:`), `effective_close_profile` for the
    gate is `light` (so a declared `full`, or a gate held to `full` by a
    `replan` or other off-plan signal, dispatches), the next gate already
    lists a unit that is not a close, the auto-close predicate passes and the
    gate's declared deliverables are on disk. Every other `plan-next` returns
    (False, decision) and the caller dispatches it as before.

    On the auto path it writes `GATE-(N+1)-REVIEW.md` (the
    `_precreate_gate_review_stub` text plus the predicate line; never over a
    review that already exists), marks the unit `done` with `auto_close: true`
    and emits one `auto_close_decision` with `gate_type: plan-next`.

    Idempotent like `maybe_auto_close_intermediate`: a second call after the
    unit is auto-closed on disk emits nothing. An active override
    (`--force-full-close`, PLAN `auto_close_disabled`) also emits nothing here
    — the intermediate close already recorded the override for this gate.
    """
    def _refused(reasons: "list[str]") -> "tuple[bool, AutoCloseDecision]":
        return False, AutoCloseDecision(
            auto=False, reasons=reasons, metrics={}, gate_id=gate.number,
            feature_id=feature_id, predicate_version="v1",
        )

    if plan_next_wu is None:
        return _refused(["no_plan_next_unit"])
    if override_active:
        return _refused(["auto_close_override_active"])
    if _already_auto_closed(plan_next_wu.file):
        return _refused(["already_auto_closed"])
    if _close_wu_disables_auto_close(plan_next_wu):
        return _refused(["auto_close_disabled_per_wu"])
    if _initiative_without_roadmap_row(feature_dir) is None:
        return _refused(["not_adopted"])
    from .close_profile import LIGHT, effective_close_profile
    if effective_close_profile(feature_dir, gate.number).profile != LIGHT:
        return _refused(["close_profile_not_light"])
    if not _next_gate_already_drafted(feature_dir, gate, gates):
        return _refused(["next_gate_not_drafted"])
    decision = evaluate_auto_close(feature_dir, gate.number)
    if not decision.auto:
        return False, decision
    present, reason = _gate_impl_deliverables_present(feature_dir, gate)
    if not present:
        return False, AutoCloseDecision(
            auto=False,
            reasons=[f"declared_deliverable_missing: {reason}"],
            metrics=decision.metrics,
            gate_id=gate.number,
            feature_id=feature_id,
            predicate_version=decision.predicate_version,
        )
    next_gate = gate.number + 1
    review = feature_dir / gate_review_filename(next_gate)
    if not review.exists():
        review.write_text(
            f"# Gate {next_gate} review\n\n"
            "<!-- specfuse:skeleton-stub agent-completable -->\n\n"
            f"Draft gate {next_gate}'s review here before its first work unit "
            "dispatches.\n\n"
            f"Auto-closed by the driver (predicate={decision.predicate_version}): "
            f"gate {gate.number} stayed on plan and gate {next_gate} was already "
            "drafted.\n"
        )
    write_frontmatter_field(plan_next_wu.file, "status", "done")
    write_frontmatter_field(plan_next_wu.file, "auto_close", "true")
    write_frontmatter_field(plan_next_wu.file, "auto_close_reasons", "[]")
    flush_events(events_path, [build_event(
        "auto_close_decision", feature_id, {
            "gate": gate.number,
            "gate_type": "plan-next",
            "auto": True,
            "reasons": decision.reasons,
            "predicate_version": decision.predicate_version,
        },
    )])
    return True, decision


def _latest_judged_payload(events_path: Path, wu_id: str) -> "dict | None":
    """Payload of the last `judged` event for *wu_id*, or None."""
    latest = None
    try:
        lines = events_path.read_text().splitlines()
    except OSError:
        return None
    for line in lines:
        try:
            event = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        if (isinstance(event, dict) and event.get("event_type") == "judged"
                and event.get("correlation_id") == wu_id):
            latest = event.get("payload") or {}
    return latest


def stranded_terminal_close(
    gate: "GateNode", feature_dir: Path, events_path: Path,
) -> "WorkUnit | None":
    """The terminal close whose flips an earlier run never fired (#3890).

    The flips fire only for a close the current run dispatched, so a run that
    died between the judged close and `_fire_and_verify_terminal_flips` (a
    failed bookkeeping commit) left a met, judged close stranded: PLAN and the
    roadmap row `active`, nothing archived, and every later run reporting the
    inconsistency instead of repairing it.

    Returns the close only when the earlier run would have fired the flips:
    PLAN.md is not `done`, the close is `done` with a verdict that permits
    them, and the close's last `judged` event exists and is not `unjudged`
    (a met no judge reviewed is withheld on purpose, #3620). A disabled
    judge still records a `judged` event, so it is not refused here.
    """
    plan_fm, _ = read_frontmatter(feature_dir / "PLAN.md")
    if plan_fm.get("status") == "done":
        return None
    for ref in gate.refs:
        path = feature_dir / ref["file"]
        if not path.is_file():
            continue
        fm, _ = read_frontmatter(path)
        if fm.get("type") != "close":
            continue
        if fm.get("status") != DONE:
            return None
        if not verdict_permits_terminal_flips(fm.get("verdict") or None):
            return None
        judged = _latest_judged_payload(events_path, fm.get("id", ""))
        if judged is None or judged.get("unjudged"):
            return None
        close = load_wu(feature_dir, ref)
        close.verdict = fm.get("verdict") or None
        return close
    return None


def _fire_and_verify_terminal_flips(
    close_wu: "WorkUnit",
    feature_dir: Path,
    events_path: Path,
    feature_id: str,
    gate_number: int,
    done_wu_ids: list,
) -> int:
    """Fire terminal state flips and run the post-pass invariant guard.

    Returns 0 on success, 1 when the guard fires. Called from both the
    auto-close path and the normal close-WU path; factored here to avoid
    duplicating the fire+verify block across both branches (FEAT-2026-0018/T04).

    `gate_number`/`done_wu_ids` (FEAT-2026-0104/T10): threaded through so the
    `post_pass_invariant_failed` escalation below -- a per-unit halt keyed on
    `close_wu.wu_id` -- can carry the six-part brief like every other one.
    `close_wu` already passed its own verification (that is why it reached
    terminal-flip time at all), so this is the one per-unit reason where
    `attempt_outcomes=["passed"]` is the honest record, not an exhaustion.
    """
    flip_paths = fire_terminal_flips(close_wu, feature_dir, REPO_ROOT)
    if flip_paths:
        commit_bookkeeping(
            flip_paths,
            f"chore(loop): {close_wu.wu_id} terminal flips"
            f"\n\nFeature: {feature_id}",
        )
    head_post = git("rev-parse", "HEAD")
    ok, reason = verify_post_pass_invariants(close_wu, feature_dir, REPO_ROOT, head_post)
    if not ok:
        message = escalate_unit(
            close_wu, gate_number, done_wu_ids, [],
            "post_pass_invariant_failed", resume_command_for(feature_id),
            resolve_max_attempts(close_wu, load_verification()), ["passed"],
        )
        flush_events(events_path, [build_event(
            "human_escalation", close_wu.wu_id, {
                "reason": "post_pass_invariant_failed",
                "assertion": reason.split(":", 1)[0].strip(),
                "summary": reason,
                "message": message,
            })])
        commit_bookkeeping(
            [events_path],
            f"chore(loop): {close_wu.wu_id} "
            f"post_pass_invariant_failed\n\nFeature: {feature_id}",
        )
        print(f"\n   POST-PASS INVARIANT FAILED — {reason}")
        print(
            "Close WU passed with verdict=met but a terminal flip did "
            "not materialize. This is the FEAT-2026-0015/T06 "
            "wiring-race regression surface. Inspect events.jsonl "
            "and the fire_terminal_flips wiring."
        )
        return 1
    return 0


# --------------------------------------------------------------------------- #
# Closing-ceremony deliverable guards (FEAT-2026-0015/T07)                   #
# --------------------------------------------------------------------------- #


def _gate_number_from_wu_id(wu_id: str) -> int | None:
    """Parse gate number from a closing WU ID like FEAT-2026-0015/G1-PLAN."""
    segment = wu_id.rsplit("/", 1)[-1]
    m = re.match(r"G(\d+)-", segment)
    return int(m.group(1)) if m else None


def assert_retrospective_exists(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-a) RETROSPECTIVE.md exists and is non-empty in the feature dir."""
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if not retro.exists() or not retro.read_text().strip():
        return (
            False,
            f"assert_retrospective_exists: {RETROSPECTIVE_FILENAME} absent or empty in feature dir",
        )
    return True, ""


def _squash_added_lines(rel_path: str, head_before: str) -> bool:
    """True if *rel_path* gained ≥1 added line between *head_before* and HEAD."""
    proc = subprocess.run(
        ["git", "diff", head_before, "HEAD", "--", rel_path],
        capture_output=True, text=True, check=False,
    )
    return any(
        ln.startswith("+") and not ln.startswith("+++")
        for ln in proc.stdout.splitlines()
    )


def _feature_autonomy_default(feature_dir: Path) -> str | None:
    """`autonomy_default` from PLAN.md, or None when there is no PLAN.md.

    Deliberately not `load_graph`, which exits the process when PLAN.md
    carries no graph block — the closing guards must stay callable against a
    bare feature dir.
    """
    plan = feature_dir / "PLAN.md"
    if not plan.exists():
        return None
    fm, _ = read_frontmatter(plan)
    return fm.get("autonomy_default")


def assert_learnings_appended_or_noop(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-b) A generalizable lesson was recorded, or RETRO says 'nothing generalizes'.

    "Recorded" means ≥1 added line in `LEARNINGS_PATH` — except under
    `autonomy_default: auto`, where `assert_learnings_staged_under_auto`
    (close-i) forbids exactly that and routes the lesson to the feature-local
    `LEARNINGS_PENDING_FILENAME` instead. Accepting the staging file as the
    same evidence is what keeps the two guards from contradicting: before
    this, an `auto` close could satisfy close-b only by asserting that
    nothing generalized while a populated staging file sat beside it (#1419).
    """
    if _squash_added_lines(LEARNINGS_PATH, head_before):
        return True, ""
    staged_rel: str | None = None
    if learnings_staging_is_required(_feature_autonomy_default(feature_dir)):
        staged_rel = os.path.relpath(
            feature_dir / LEARNINGS_PENDING_FILENAME, repo_root,
        )
        if _squash_added_lines(staged_rel, head_before):
            return True, ""
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if retro.exists() and NOTHING_GENERALIZES_PHRASE in retro.read_text().lower():
        return True, ""
    accepted = LEARNINGS_PATH if staged_rel is None else f"{LEARNINGS_PATH} or {staged_rel}"
    return (
        False,
        f"assert_learnings_appended_or_noop: no {accepted} additions in squash "
        f"and no '{NOTHING_GENERALIZES_PHRASE}' note in {RETROSPECTIVE_FILENAME}",
    )


def assert_doc_or_roadmap_diff(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-c) A documentation deliverable appears in the squash diff.

    Accepts: docs/*, .specfuse/roadmap.md, .specfuse/LEARNINGS.md, or any
    file named RETROSPECTIVE.md (under a feature dir). The roadmap.md case
    survives only for close-intermediate WUs that legitimately edit it;
    terminal close WUs do NOT touch roadmap.md (FEAT-2026-0015/T06
    consolidated that driver-side) — they deliver RETROSPECTIVE.md and
    LEARNINGS.md instead.
    """
    proc = subprocess.run(
        ["git", "diff", "--name-only", head_before, "HEAD"],
        capture_output=True, text=True, check=False,
    )
    for path in proc.stdout.splitlines():
        if path == ROADMAP_PATH or path.startswith(DOCS_PREFIX):
            return True, ""
        if path == LEARNINGS_PATH:
            return True, ""
        if path.endswith("/" + RETROSPECTIVE_FILENAME) or path == RETROSPECTIVE_FILENAME:
            return True, ""
    # For close-intermediate: skip when the WU spec declares no doc surface.
    if wu.type == "close-intermediate":
        if DOCS_PREFIX not in wu.body and "roadmap.md" not in wu.body:
            return True, ""
    return (
        False,
        f"assert_doc_or_roadmap_diff: no {DOCS_PREFIX}, {ROADMAP_PATH}, "
        f"{LEARNINGS_PATH}, or {RETROSPECTIVE_FILENAME} file in squash diff",
    )


def assert_verdict_well_formed(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-d) verdict frontmatter field is present and in VERDICT_VALUES.

    Re-reads frontmatter from disk: the agent writes `verdict:` DURING
    dispatch, but `wu.verdict` was populated by `load_wu` BEFORE dispatch.
    Without the re-read, the agent's verdict write is invisible and the
    assertion spins to MAX_ATTEMPTS, rolling back all artifacts on each
    attempt (issue #12). Mirrors the re-read at the terminal-flip path
    (FEAT-2026-0015/G2-CLOSE). Updates wu.verdict in-memory so downstream
    checks see the post-squash value.

    This is the surface that makes the verdict binary. It runs at outcome time
    on the close just dispatched and never on a `done` close, so the standing
    hedged closes in the corpus are untouched — but a close written from now on
    cannot record `met_locally` or `partially_met`. A retired value gets its
    own message: an operator who lands here is mid-migration, and "not in
    VERDICT_VALUES" would tell them what is wrong and nothing about what to do.
    """
    fm, _ = read_frontmatter(wu.file)
    verdict = fm.get("verdict")
    if verdict in LEGACY_VERDICT_VALUES:
        return (
            False,
            f"assert_verdict_well_formed: verdict {verdict!r} was retired by "
            f"FEAT-2026-0085; a close records one of {sorted(VERDICT_VALUES)}. "
            f"A criterion this close cannot verify is a `not_met` with a "
            f"tracked follow-up in {FOLLOW_UPS_FILENAME}, not a hedge. To "
            f"restate a close written before the narrowing, see "
            f"{VERDICT_MIGRATION_NOTE}",
        )
    if verdict is None or verdict not in VERDICT_VALUES:
        return (
            False,
            f"assert_verdict_well_formed: verdict {verdict!r} absent or not in "
            f"VERDICT_VALUES ({sorted(VERDICT_VALUES)}) in the frontmatter of "
            f"{wu.file.name} (the close work unit, not "
            f"{RETROSPECTIVE_FILENAME})",
        )
    wu.verdict = verdict
    return True, ""


#: Reason-string prefixes `evaluate_auto_close` emits for a cost overrun —
#: literal, not exported constants, so mirrored here rather than re-derived
#: from `gate_eval.py`'s formatted messages.
_OFF_PLAN_COST_REASON_PREFIXES = (
    "per_wu_cost_overrun:",
    "per_wu_hard_overrun:",
    "gate_budget_exceeded:",
    "plan_next_overrun:",
)


#: Reason prefixes `_evaluate_predicate_core` (via `evaluate_off_plan_signal`)
#: emits when it never reached real WU evidence — PLAN.md has no such gate,
#: or a WU the graph names is missing on disk. Neither says anything about
#: whether the gate went off-plan; `reflection_required` fails closed on them
#: rather than guessing "on plan" from no evidence at all.
_OFF_PLAN_UNEVALUATED_REASON_PREFIXES = ("gate_not_found:", "wu_file_missing:")


def reflection_required(feature_dir: Path, gate_id: int) -> bool:
    """True when gate *gate_id* deserves a close's reflective prose (FEAT-2026-0106/T03).

    Reads `gate_eval.evaluate_off_plan_signal`'s verdict-independent off-plan
    signal — a blocked/escalated WU, a `replan` event, or a cost overrun —
    rather than the close's own `verdict:` claim: the close writes
    RETROSPECTIVE.md before that verdict is even settled (the judge runs
    after), and on-plan gates overwhelmingly end `met` anyway, so gating
    reflection on `met` would demand it on almost every close regardless of
    whether the gate stayed on plan. `evaluate_off_plan_signal` rather than
    `evaluate_auto_close` itself, because a *load-bearing* close always sets
    `auto_close_disabled: true` (`close-discipline.md`) — an administrative
    choice to always dispatch, unrelated to whether the gate stayed on plan —
    and `evaluate_auto_close` would short-circuit on that flag before it read
    any WU evidence at all.

    Fails closed: when the predicate cannot be evaluated at all (no PLAN.md,
    the gate absent from its graph, or a referenced WU file missing), this
    returns True rather than guessing "on plan" — the same posture the
    guards held before this function existed.
    """
    try:
        decision = evaluate_off_plan_signal(Path(feature_dir), gate_id)
    except OSError:
        return True
    if any(
        reason.startswith(_OFF_PLAN_UNEVALUATED_REASON_PREFIXES)
        for reason in decision.reasons
    ):
        return True
    metrics = decision.metrics
    blocked = [
        wu_id for wu_id in metrics.get("blocked_human_events") or []
        if wu_id not in _contract_halt_only_ids(Path(feature_dir))
    ]
    if blocked or metrics.get("replan_events"):
        return True
    if _gate_has_eventful_history(Path(feature_dir), gate_id):
        return True
    return any(
        reason.startswith(_OFF_PLAN_COST_REASON_PREFIXES)
        for reason in decision.reasons
    )


def _contract_halt_only_ids(feature_dir: Path) -> "set[str]":
    """Units whose only escalation is the close-p halt for an unplanned
    contract change (FEAT-LOOP-2026-0272/T04).

    That halt is a request for an acknowledgement, not a sign the gate went
    off plan; counted as one it would make the resumed close resolve to
    `full`, drop close-p, and never see the acknowledgement it waited for.
    Unreadable log: nothing is excluded (fails closed, like the callers).
    """
    only: "dict[str, bool]" = {}
    try:
        lines = (Path(feature_dir) / "events.jsonl").read_text(
            encoding="utf-8", errors="replace").splitlines()
    except OSError:
        return set()
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if event.get("event_type") not in ("human_escalation", "blocked_human"):
            continue
        wu_id = event.get("correlation_id", "unknown")
        is_halt = (event.get("event_type") == "human_escalation"
                   and (event.get("payload") or {}).get("reason")
                   == HALT_REASON_UNPLANNED_CONTRACT_CHANGE)
        only[wu_id] = only.get(wu_id, True) and is_halt
    return {wu_id for wu_id, halt_only in only.items() if halt_only}


def _gate_has_eventful_history(feature_dir: Path, gate_id: int) -> bool:
    """True when this gate's own event log says it did not go as planned (#3318).

    `evaluate_off_plan_signal` reads per-WU evidence: a work unit that blocked,
    a `replan` event, a unit that overran its estimate. Two things that plainly
    mean "this gate did not go as planned" are not per-WU and so were invisible
    to it:

    * a `human_escalation` whose `correlation_id` is the **feature** rather than
      a work unit — a gate-entry halt such as `preexisting_gate_failure` carries
      its gate in the payload and belongs to no unit, so
      `blocked_human_events` never counted it; and
    * a `judged` event for this gate recording `judge_verdict: not_met` — the
      gate went round again, which is the thing worth reflecting on even when a
      later attempt closes `met`.

    FEAT-2026-0111's gate 1 had both, plus an operator-inserted hygiene unit and
    a re-scoped definition of done, and `reflection_required` returned False with
    `reasons=[]`.

    Read here rather than in `evaluate_off_plan_signal` deliberately:
    `evaluate_auto_close` shares that predicate, and whether a gate may
    auto-close is a different question from whether its close should reflect.
    Widening the shared core would change auto-close eligibility for every
    project as a side effect of a reflection fix.

    Fails closed on an unreadable log, matching the caller's own posture: a
    malformed line is skipped, but an `OSError` returns True rather than
    guessing "nothing happened".
    """
    path = Path(feature_dir) / "events.jsonl"
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    except FileNotFoundError:
        return False
    except OSError:
        return True
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except ValueError:
            continue
        payload = event.get("payload") or {}
        if payload.get("gate") != gate_id:
            continue
        kind = event.get("event_type")
        if kind == "human_escalation":
            if payload.get("reason") == HALT_REASON_UNPLANNED_CONTRACT_CHANGE:
                continue
            return True
        if kind == "judged" and payload.get("judge_verdict") == "not_met":
            return True
    return False


def assert_cost_analysis_section_when_met(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-e) When verdict=='met' AND the gate went off-plan, RETROSPECTIVE.md
    must have the registry's COST_ANALYSIS_HEADING header (see
    closing_requirements.py, requirement close-e).

    Re-reads frontmatter (same reasoning as `assert_verdict_well_formed`):
    the agent writes `verdict:` during dispatch and `wu.verdict` from
    `load_wu` is stale.

    `reflection_required` narrows this beyond the plain verdict check
    (FEAT-2026-0106/T03): on-plan gates end `met` too, and demanding this
    section on every `met` close regardless of whether the gate stayed on
    plan is the busywork this narrowing removes — see that function's
    docstring.
    """
    fm, _ = read_frontmatter(wu.file)
    verdict = fm.get("verdict")
    if verdict != "met":
        return True, ""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is not None and not reflection_required(feature_dir, gate_n):
        return True, ""
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if retro.exists():
        if COST_ANALYSIS_HEADING_RE.search(retro.read_text()):
            return True, ""
    return (
        False,
        f"assert_cost_analysis_section_when_met: verdict=met and gate went "
        f"off-plan but '## {COST_ANALYSIS_HEADING}' section absent from "
        f"{RETROSPECTIVE_FILENAME}",
    )


def assert_followups_recorded(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-m) When verdict=='not_met', FOLLOW-UPS.md exists with >=1 entry.

    Re-reads frontmatter (same reasoning as `assert_verdict_well_formed`):
    the agent writes `verdict:` during dispatch and `wu.verdict` from
    `load_wu` is stale. A hedge used to let a close skip stating what it
    could not verify; FOLLOW-UPS.md is where that now goes instead — one
    `### `-headed entry per failed criterion.
    """
    fm, _ = read_frontmatter(wu.file)
    verdict = fm.get("verdict")
    if verdict != "not_met":
        return True, ""
    path = feature_dir / FOLLOW_UPS_FILENAME
    if not path.exists():
        return (
            False,
            f"assert_followups_recorded: verdict=not_met but "
            f"{FOLLOW_UPS_FILENAME} absent from feature dir",
        )
    if not parse_followup_entries(path.read_text()):
        return (
            False,
            f"assert_followups_recorded: verdict=not_met but "
            f"{FOLLOW_UPS_FILENAME} has no '### ' entry",
        )
    return True, ""


#: What the driver writes back into an entry once its issue exists, and what it
#: reads to skip an entry already tracked — by itself on an earlier close attempt,
#: or by a person who filed by hand (the `[#1721](url)` form is the hand-written
#: one FEAT-2026-0155 used). The driver must never file twice for one entry.
FOLLOW_UP_TRACKED_RE = re.compile(
    r"^\s*\**Tracked as:?\s*\[?#(\d+)", re.MULTILINE | re.IGNORECASE,
)
FOLLOW_UP_TRACKED_TEMPLATE = "**Tracked as #{number}.**"
#: Body marker carrying the entry's correlation id, the same shape
#: `emit_escalation` uses. The title no longer carries the id — a title is for
#: a person — so idempotency keys off this marker in the body instead.
FOLLOW_UP_MARKER_TEMPLATE = "<!-- specfuse:followup id={correlation_id} -->"
def followup_heading(entry: str) -> str:
    """Heading text of one entry, as a person would read it.

    First non-empty line with the `#` marks, a leading list enumerator
    (`1.`, `2)`, `-`) and surrounding whitespace removed, inner whitespace
    collapsed. This is what the issue title carries; ``### 1. `T04#1` — …``
    used to reach GitHub verbatim as the title (#1716–#1730).
    """
    for line in entry.splitlines():
        if line.strip():
            text = line.strip().lstrip("#").strip()
            text = re.sub(r"^(?:\d+[.)]|[-*])\s+", "", text)
            return " ".join(text.split())
    return ""


def followup_correlation_id(feature_id: str, entry: str) -> str:
    """Correlation id for one FOLLOW-UPS.md entry: `<feature>-followup-<hash>`.

    The hash is the first 10 hex digits of sha256 over the entry's heading
    line, whitespace-collapsed and case-folded (#3253). A positional id
    (`-followup-1`) matched a later attempt's different finding to the first
    attempt's issue, so the judge's findings were "found" and never filed.
    Heading-only, not body, so an entry whose evidence text changes between
    attempts still deduplicates against the issue already open for it.
    """
    key = followup_heading(entry).casefold()
    digest = hashlib.sha256(key.encode("utf-8")).hexdigest()[:10]
    return f"{feature_id}-followup-{digest}"


def followup_tracked_issue(entry: str) -> str | None:
    """Issue number an entry already names via `Tracked as #N`, else None.

    Read from the first non-blank line under the heading only — where
    `record_tracked_issue` writes it and where a person writes it by hand.
    An entry whose *evidence* quotes another issue's "Tracked as #N" line is
    not tracked; matching anywhere in the body would skip it and append a
    foreign number to the filed list.
    """
    lines = entry.splitlines()
    if lines and lines[0].lstrip().startswith("#"):
        lines = lines[1:]
    for line in lines:
        if line.strip():
            m = FOLLOW_UP_TRACKED_RE.match(line)
            return m.group(1) if m else None
    return None


def followup_issue_title(feature_id: str, heading: str, label: str) -> str:
    """`[FEAT-2026-0155 follow-up] <heading>` — a person's title, not a hash.

    The kind (`follow-up` / `post-merge`) is read off the label so the two
    filing paths cannot drift; `issue_title` applies the length ceiling.
    """
    kind = "post-merge" if label == POST_MERGE_LABEL else "follow-up"
    return issue_title(f"{feature_id} {kind}", heading or kind)


def record_tracked_issue(
    path: Path, entry: str, number: str, *, heading_line: str | None = None,
) -> bool:
    """Write `**Tracked as #N.**` under *entry*'s heading line in *path*.

    The write-back `close-discipline.md` §2 promises ("files one tracked
    issue per entry and writes the issue number back") and the driver never
    did, which is why a second close attempt — or a person — could not tell
    a filed entry from an unfiled one. Inserts one line; rewrites nothing
    else. A FOLLOW-UPS.md entry carries its own heading as its first line;
    PLAN.md's post-merge section does not, so its caller names the
    *heading_line* to insert under. Returns False when the entry is not
    found verbatim or is already tracked, so a caller can count what it
    recorded.
    """
    if followup_tracked_issue(entry):
        return False
    text = path.read_text()
    body = entry.rstrip("\n")
    if heading_line is None:
        heading_line, _, body = body.partition("\n")
    body = body.lstrip("\n")
    if heading_line not in text or body not in text:
        return False
    tracked = FOLLOW_UP_TRACKED_TEMPLATE.format(number=number)
    at = text.index(heading_line) + len(heading_line)
    rest = text[at:]
    if body.strip():
        # one blank line, the tracked line, one blank line, then the body as it was
        rest = "\n\n" + tracked + "\n\n" + rest[rest.index(body):]
    else:
        rest = "\n\n" + tracked + rest
    path.write_text(text[:at] + rest)
    return True


def file_followup_issues(
    feature_dir: Path, repo_root: Path, runner=None, *, commit: bool | None = None,
    post_merge_issue: bool | None = None,
) -> dict:
    """File one tracked GitHub issue per FOLLOW-UPS.md entry, after a close's squash.

    Runs for both verdicts: on `not_met`, one `FOLLOW_UP_LABEL` issue per
    `### `-headed entry in FOLLOW-UPS.md; on `met`, one `POST_MERGE_LABEL`
    issue for PLAN.md's optional `## Post-merge checklist` section, if
    present. Idempotent per entry, three ways, checked in this order:

    1. An entry that already says `Tracked as #N` is skipped outright — the
       driver wrote that line on an earlier attempt, or a person filed by
       hand. This is the check that needs no network and survives a retitle.
    2. `emit_issue_with_body` finds an open issue whose body carries the
       entry's correlation marker (or whose title names the id — the pre-fix
       shape, which still matches only when the heading carried no list
       enumerator: stripping it changed the hash) and returns it instead of
       creating one.
    3. Otherwise `gh issue create`, titled from the entry's heading text
       (`[FEAT-2026-0155 follow-up] <heading>`), body = marker + entry.

    Every entry that ends up with a number gets `Tracked as #N` written back
    under its heading, and when *commit* is on (the default outside tests,
    i.e. when no *runner* is injected) the artifact and the event are
    committed as bookkeeping — an uncommitted write-back reverts on the next
    reset, which is how FEAT-2026-0155's four entries were filed twice.

    `gh` absent or every call failing leaves FOLLOW-UPS.md itself as the
    record (this never deletes or rewrites an entry) and still emits one
    `followups_recorded` event naming how many entries filed vs. did not.
    Best-effort throughout: a filing failure is counted in `unfiled`, never
    raised.
    """
    if commit is None:
        commit = runner is None
    plan_path = feature_dir / "PLAN.md"
    plan_fm, plan_body = read_frontmatter(plan_path)
    feature_id = plan_fm.get("feature_id") or feature_dir.name.split("-", 2)[0]

    # (correlation_id, entry_text, label, file the entry lives in)
    entries: list[tuple[str, str, str, Path]] = []
    followups_path = feature_dir / FOLLOW_UPS_FILENAME
    if followups_path.exists():
        for entry in parse_followup_entries(followups_path.read_text()):
            if is_followup_grouping(entry):
                continue  # a section over nested entries, not a finding (#3622)
            # #3253: keyed by the entry's heading, not its position, so a
            # later close attempt's new finding files a new issue and a
            # repeated finding still finds the one already filed.
            entries.append((
                followup_correlation_id(feature_id, entry), entry, FOLLOW_UP_LABEL,
                followups_path,
            ))

    if post_merge_issue is None:
        post_merge_issue = resolve_post_merge_issue(load_verification())
    if post_merge_issue and (
        plan_fm.get("verdict") == "met" or plan_fm.get("status") == "done"
    ):
        # #3424: off by default — the checklist lands under the archived
        # detail section instead (auto_archive_feature).
        section = find_post_merge_checklist_section(plan_body)
        if section:
            entries.append((
                f"{feature_id}-post-merge-checklist", section, POST_MERGE_LABEL, plan_path,
            ))

    filed = 0
    unfiled = 0
    filed_issues: list[str] = []
    recorded_paths: set[Path] = set()
    to_file: list[tuple[str, str, str, Path]] = []
    for item in entries:
        tracked = followup_tracked_issue(item[1])
        if tracked:
            filed_issues.append(tracked)
        else:
            to_file.append(item)
    skipped_tracked = len(entries) - len(to_file)
    # #3244: the labels are registered in `labels.LABEL_REGISTRY` but a
    # repository provisioned before they were added does not have them, and
    # `gh issue create --label` 422s on a missing label. Ensure each distinct
    # label this call will use, once, idempotently (`--force` updates rather
    # than fails when it exists). A failure here is recorded, never raised —
    # the create below then fails on its own and counts as `unfiled`.
    labels_unensured = _ensure_labels_exist(
        sorted({label for _, _, label, _ in to_file}), runner=runner)
    for correlation_id, entry, label, source in to_file:
        heading = (
            POST_MERGE_CHECKLIST_HEADING if label == POST_MERGE_LABEL
            else followup_heading(entry)
        )
        title = followup_issue_title(feature_id, heading, label)
        marker = FOLLOW_UP_MARKER_TEMPLATE.format(correlation_id=correlation_id)
        number = emit_issue_with_body(
            correlation_id,
            title=title,
            body=f"{marker}\n{entry}",
            labels=[label],
            runner=runner,
        )
        if number:
            filed += 1
            filed_issues.append(number)
            if number != CREATED_NUMBER_UNKNOWN:
                heading_line = None
                if label == POST_MERGE_LABEL:
                    m = POST_MERGE_CHECKLIST_HEADING_RE.search(source.read_text())
                    heading_line = m.group(0) if m else None
                if record_tracked_issue(source, entry, number, heading_line=heading_line):
                    recorded_paths.add(source)
        else:
            unfiled += 1

    events_path = feature_dir / "events.jsonl"
    written_back = [str(p.relative_to(feature_dir)) for p in sorted(recorded_paths)]
    payload = {
        "filed": filed,
        "unfiled": unfiled,
        "already_tracked": skipped_tracked,
        "issue_numbers": filed_issues,
        "written_back": written_back,
    }
    flush_events(events_path, [build_event("followups_recorded", feature_id, payload)])
    writeback_committed = False
    if commit and recorded_paths:
        try:
            commit_bookkeeping(
                [*sorted(recorded_paths), events_path],
                f"chore(loop): {feature_id} — record the follow-up issues the driver filed",
            )
            writeback_committed = True
        except Exception as exc:  # noqa: BLE001 - bookkeeping must not fail the close
            # Loud, not debug-level: an uncommitted tracked line reverts on the
            # next `git reset --hard`, and the entry files again — the exact
            # duplicate this write-back exists to prevent.
            print(
                f"   WARNING: follow-up write-back not committed ({exc}); the "
                f"`Tracked as` lines in {', '.join(written_back)} will revert on "
                f"the next reset — commit them by hand.",
            )
    return {**payload, "labels_unensured": labels_unensured,
            "writeback_committed": writeback_committed}


def _ensure_labels_exist(names: list, *, runner=None) -> list:
    """Create (or refresh) each label in *names* from `labels.LABEL_REGISTRY`
    through *runner* (#3244). Returns the names whose create call failed.

    Uses `gh label create <name> --color --description --force`: idempotent,
    and it never raises — this runs on the close path, where a label problem
    must not take down a close that otherwise passed.
    """
    from .escalation import _default_runner as _gh_runner
    from .labels import LABEL_REGISTRY  # local: labels imports loop's siblings, not loop
    run = runner if runner is not None else _gh_runner
    specs = {spec.name: spec for spec in LABEL_REGISTRY}
    failed: list = []
    for name in names:
        spec = specs.get(name)
        argv = ["gh", "label", "create", name, "--force"]
        if spec is not None:
            argv += ["--color", spec.colour, "--description", spec.description]
        try:
            result = run(argv, check=False)
        except Exception:  # noqa: BLE001 - never blocks the close path
            failed.append(name)
            continue
        if getattr(result, "returncode", 1) != 0:
            failed.append(name)
    return failed


_NO_FAILURES_SENTINEL = NO_FAILURES_SENTINEL


def summarize_attempt_failure_classes(
    feature_dir: Path,
    gate_n: int | None = None,
    exclude_correlation_id: str | None = None,
) -> str:
    """Render the FAILURE_CLASS_HEADING_MARKDOWN table from events.jsonl.

    Reads attempt_outcome events whose outcome != 'passed'.  When gate_n is
    provided, restricts to events whose correlation_id belongs to that gate
    (resolved via _gate_number_from_wu_id).  When exclude_correlation_id is
    provided, drops events with that exact correlation_id — used to keep a
    close WU's OWN non-passing attempts out of the breakdown it authors, so the
    close's stumble does not arm the guard against itself (issue #145).  Returns
    _NO_FAILURES_SENTINEL when no non-passing attempts match the filter.

    Pure function — reads events.jsonl; no writes, no side effects.
    Malformed JSONL lines are skipped (legacy-event tolerance, AC5).
    """
    events_path = feature_dir / "events.jsonl"
    if not events_path.exists():
        return _NO_FAILURES_SENTINEL

    non_passing: list[dict] = []
    for raw in events_path.read_text(encoding="utf-8").splitlines():
        raw = raw.strip()
        if not raw:
            continue
        try:
            evt = json.loads(raw)
        except json.JSONDecodeError:
            continue
        if evt.get("event_type") != "attempt_outcome":
            continue
        payload = evt.get("payload") or {}
        if payload.get("outcome") == "passed":
            continue
        cid = evt.get("correlation_id", "")
        if exclude_correlation_id is not None and cid == exclude_correlation_id:
            continue
        if gate_n is not None:
            if _gate_number_from_wu_id(cid) != gate_n:
                continue
        non_passing.append(payload)

    if not non_passing:
        return _NO_FAILURES_SENTINEL

    # Group by failure_class; collect signatures for dominant-sig resolution.
    class_counts: dict[str, int] = {}
    class_signatures: dict[str, list[str]] = {}
    for p in non_passing:
        fc = str(p.get("failure_class") or "null")
        sig = str(p.get("failure_signature") or "")
        class_counts[fc] = class_counts.get(fc, 0) + 1
        class_signatures.setdefault(fc, []).append(sig)

    def _dominant(sigs: list[str]) -> str:
        freq: dict[str, int] = {}
        for s in sigs:
            freq[s] = freq.get(s, 0) + 1
        return max(freq, key=lambda k: (freq[k], -sigs.index(k)))

    # Sort: count descending, class ascending for ties.
    rows = sorted(
        class_counts.items(),
        key=lambda item: (-item[1], item[0]),
    )

    lines = [
        FAILURE_CLASS_HEADING_MARKDOWN,
        "",
        "| failure_class | non-passed attempts | dominant signature |",
        "|---------------|---------------------|--------------------|",
    ]
    total = 0
    for fc, count in rows:
        dom = _dominant(class_signatures[fc])
        lines.append(f"| {fc} | {count} | {dom} |")
        total += count
    lines.append(f"| **total** | **{total}** | — |")
    lines.append("")
    return "\n".join(lines)


def assert_failure_class_breakdown_when_failures_present(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-f / close-intermediate-d) RETROSPECTIVE.md has the FAILURE_CLASS_HEADING_MARKDOWN
    heading when non-passing attempt_outcome events exist for the gate AND the
    gate went off-plan.

    Returns (True, "") when:
    - RETROSPECTIVE.md is absent (assert_retrospective_exists fires first for 'close';
      assert_retrospective_gate_section fires first for 'close-intermediate').
    - `reflection_required` says the gate stayed on plan (FEAT-2026-0106/T03)
      — see that function's docstring for what "off-plan" means here.
    - No non-passing attempts exist in events.jsonl for the gate.
    - The heading is present.

    Returns (False, reason) when non-passing attempts exist but the heading is absent.
    """
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if not retro.exists():
        return True, ""

    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is not None and not reflection_required(feature_dir, gate_n):
        return True, ""
    # Exclude the close WU's OWN non-passing attempts: the breakdown documents
    # SUBSTANTIVE-WU failures, not the close's own stumble. Without this, a
    # failed first close attempt retroactively requires a new subsection in the
    # RETROSPECTIVE the close itself authors — and the between-attempt
    # `reset --hard` wipes the partial each retry → spin → blocked_human on
    # otherwise-done features (issue #145).
    summary = summarize_attempt_failure_classes(
        feature_dir, gate_n, exclude_correlation_id=wu.wu_id)

    if summary == _NO_FAILURES_SENTINEL:
        return True, ""

    if FAILURE_CLASS_HEADING_RE.search(retro.read_text()):
        return True, ""

    # Count non-passing attempts (excluding the close's own) for the message.
    events_path = feature_dir / "events.jsonl"
    count = 0
    if events_path.exists():
        for raw in events_path.read_text(encoding="utf-8").splitlines():
            raw = raw.strip()
            if not raw:
                continue
            try:
                evt = json.loads(raw)
            except json.JSONDecodeError:
                continue
            if evt.get("event_type") != "attempt_outcome":
                continue
            payload = evt.get("payload") or {}
            if payload.get("outcome") == "passed":
                continue
            cid = evt.get("correlation_id", "")
            if cid == wu.wu_id:
                continue
            if gate_n is not None:
                if _gate_number_from_wu_id(cid) != gate_n:
                    continue
            count += 1

    gate_label = f"gate {gate_n}" if gate_n is not None else "all gates"
    # Actionable, self-contained retry note (flows into the next attempt's prompt
    # via failure_note, issue #145 fix #2): name the moved bar AND embed the exact
    # table to paste, so the agent doesn't rediscover the requirement.
    return (
        False,
        f"assert_failure_class_breakdown_when_failures_present: {count} "
        f"substantive-WU attempt(s) in {gate_label} did not pass, so "
        f"{RETROSPECTIVE_FILENAME} MUST include a '{FAILURE_CLASS_HEADING_MARKDOWN}' "
        f"subsection — it is absent. Add exactly this subsection to "
        f"{RETROSPECTIVE_FILENAME}:\n\n"
        f"{summary}",
    )


def assert_retrospective_gate_section(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-intermediate-a) RETROSPECTIVE.md contains a '## Gate N' or '### Gate N' section."""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return (
            False,
            "assert_retrospective_gate_section: cannot parse gate number from wu_id",
        )
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if not retro.exists():
        return (
            False,
            f"assert_retrospective_gate_section: {RETROSPECTIVE_FILENAME} absent in feature dir",
        )
    if gate_section_heading_re(gate_n).search(retro.read_text()):
        return True, ""
    return (
        False,
        f"assert_retrospective_gate_section: {RETROSPECTIVE_FILENAME} has no "
        f"'## Gate {gate_n}' or '### Gate {gate_n}' section",
    )


def assert_gate_review_exists(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(plan-next-a) GATE-(N+1)-REVIEW.md exists + non-empty, or no next gate (terminal)."""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return (
            False,
            "assert_gate_review_exists: cannot parse gate number from wu_id",
        )
    # If no next gate is defined in PLAN.md the feature is terminal: no review expected.
    _, gates = load_graph(feature_dir)
    if not any(g.number == gate_n + 1 for g in gates):
        return True, ""
    next_gate = gate_n + 1
    review_name = gate_review_filename(next_gate)
    review = feature_dir / review_name
    if not review.exists() or not review.read_text().strip():
        return (
            False,
            f"assert_gate_review_exists: {review_name} absent or empty",
        )
    return True, ""


def assert_next_gate_drafted_or_terminal(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(plan-next-b) Next gate has ≥1 drafted WU in PLAN.md, or PLAN.md/roadmap is terminal."""
    plan_path = feature_dir / "PLAN.md"
    plan_fm, _ = read_frontmatter(plan_path)
    if plan_fm.get("status") == "done":
        return True, ""
    feature_id = wu.wu_id.rsplit("/", 1)[0]
    roadmap_path = repo_root / ".specfuse" / "roadmap.md"
    if roadmap_path.exists():
        row_re = re.compile(
            r"^\|\s*" + re.escape(feature_id) + r"\s*\|([^|]*)\|([^|]*)\|",
            re.MULTILINE,
        )
        rm = row_re.search(roadmap_path.read_text())
        if rm and rm.group(2).strip() == "done":
            return True, ""
    gate_n = _gate_number_from_wu_id(wu.wu_id)
    if gate_n is None:
        return (
            False,
            "assert_next_gate_drafted_or_terminal: cannot parse gate number from wu_id",
        )
    _, gates = load_graph(feature_dir)
    next_gates = [g for g in gates if g.number == gate_n + 1]
    # No gate N+1 in PLAN.md → terminal (plan-next set PLAN.md done or feature is single-gate).
    if not next_gates:
        return True, ""
    if next_gates[0].refs:
        return True, ""
    return (
        False,
        f"assert_next_gate_drafted_or_terminal: gate {gate_n + 1} has no drafted "
        f"work_units in PLAN.md and neither PLAN.md nor roadmap marks done",
    )


def assert_changelog_entry_for_contract_changes(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-k) A real §3 enumeration must land an Unreleased entry.

    `close-discipline.md` §3 already requires the close to enumerate every
    consumer-visible contract change, or write the explicit `n/a` line. This
    guard does not re-derive that enumeration — it only checks that when the
    enumeration is real (not `n/a`), the same material also reached
    `CHANGELOG.md`'s Unreleased section, carrying this feature's FEAT-ID.

    Absent-heading is out of scope (see `find_consumer_visible_section`):
    enforcing that §3 exists at all is a larger, separate surface. An `n/a`
    section requires no entry — a changelog padded with "no user-facing
    change" lines is noise. No backfill: this only ever evaluates the close
    currently under dispatch, never a historical feature's RETROSPECTIVE.md.
    """
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if not retro.exists():
        return True, ""  # assert_retrospective_exists already fires for this
    section = find_consumer_visible_section(retro.read_text())
    if section is None:
        return True, ""
    if consumer_visible_section_is_na(section):
        return True, ""
    feature_id = wu.wu_id.rsplit("/", 1)[0]
    if changelog_has_entry_for_feature(repo_root, feature_id):
        return True, ""
    if not changelog_exists(repo_root):
        return (
            False,
            f"assert_changelog_entry_for_contract_changes: '{CONSUMER_VISIBLE_HEADING}' "
            f"names a real change but {CHANGELOG_PATH} does not exist. Create it at "
            f"the repo root with a '## [Unreleased]' heading, then append this "
            f"feature's enumeration under one of: "
            f"{', '.join(sorted(ENTRY_CLASSES))}; or, in a project with "
            f"`changelog.mode: fragments`, write a fragment with "
            f"`python3 -m specfuse.loop.changelog_fragments add`. Projects scaffolded "
            f"before {CHANGELOG_PATH} was seeded will not have one; `specfuse upgrade` "
            f"creates it without touching an existing file (#575)",
        )
    return (
        False,
        f"assert_changelog_entry_for_contract_changes: '{CONSUMER_VISIBLE_HEADING}' "
        f"names a real change but neither {CHANGELOG_PATH}'s Unreleased section nor "
        f"a valid changelog.d/ fragment has an entry tracing to {feature_id}",
    )


def assert_contract_changes_planned(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """(close-p) Under `light`, every §3 change is tagged planned or unplanned.

    Fails an absent section, an untagged bullet, and a `planned:` quote that
    PLAN.md, GATE-NN.md and the feature's non-closing unit files do not
    contain. An `unplanned` bullet passes here: it halts the close in front of
    the judge instead (`halt_for_unplanned_contract_change`). The registry
    entry carries `profiles={"light"}`, so `assert_closing_deliverables` does
    not call this under `full`.
    """
    retro = feature_dir / RETROSPECTIVE_FILENAME
    if not retro.exists():
        return True, ""  # assert_retrospective_exists already fires for this
    malformed, _ = contract_change_problems(
        retro.read_text(), plan_text_corpus(feature_dir))
    if not malformed:
        return True, ""
    return False, (
        "assert_contract_changes_planned: " + "; ".join(malformed))


# --------------------------------------------------------------------------- #
# The judge (FEAT-2026-0100/T02)                                              #
# --------------------------------------------------------------------------- #
#
# A terminal close's `verdict:` is written by the same kind of session that did
# the work, reading its own retrospective while it decides. The judge is a
# second, shorter session that sees evidence only — the gate's definition of
# done, the per-criterion state, the gate's diff, the close's measurements —
# and answers the same binary question. It runs after the closing-deliverable
# guards (so it never judges a close that is structurally incomplete) and
# before the verdict is re-read for the terminal flips (so a lowered verdict
# reaches every downstream reader through the field they already read).
#
# It can only LOWER. `not_met` over `met` rewrites the field and files
# FOLLOW-UPS.md from the judge's own findings; `met` over `not_met` changes
# nothing and is recorded as a disagreement. Everything else — a timeout, an
# unparseable answer, an undeterminable diff range, a defect in this code —
# fails open: the close's verdict stands and the event says why. A judge that
# could veto a finished gate by crashing would be a worse failure mode than
# the self-grading it replaces.

#: The judge is a fresh reader of a bounded bundle, not an implementer: a
#: mid-tier model at medium effort is the shape that gets a second opinion
#: without paying close-session prices for it.
JUDGE_MODEL = "sonnet"
JUDGE_EFFORT = "medium"

#: Wall clock for one judge session. Generous enough to re-run a gate's
#: oracles, short enough that a hung session cannot strand a finished close.
JUDGE_TIMEOUT_SECONDS = 30 * 60

#: PLAN.md frontmatter escape hatch. One reader (this module), no behaviour
#: beyond skipping the dispatch — see GATE-01's arming discipline on why it is
#: deliberately not a flag.
JUDGE_DISABLED_KEY = "judge_disabled"

#: What FOLLOW-UPS.md carries when a judge lowers a verdict but records no
#: `### ` finding. `not_met` obliges the artifact to hold at least one entry
#: (close-m); inventing a criterion the judge never named would be worse than
#: saying plainly that it named none.
JUDGE_NO_FINDINGS_ENTRY = (
    "### the judge lowered this verdict without recording a finding\n\n"
    "The judge session answered `not_met` but wrote no `### ` finding, so "
    "there is nothing here in its words. Read the `judged` event's raw output "
    "before re-arming this gate."
)


def build_judge_cmd() -> list[str]:
    """The argv for a judge dispatch — `dispatch`'s builder, judge's settings.

    Deliberately the same `CLAUDE_CMD` template, the same `{model}`/`{effort}`
    substitution and the same `resolve_claude_cmd` Windows resolution the work
    dispatch uses, so the judge cannot drift into a differently-invoked CLI.
    Only the model, the effort, and the absence of a WU are different.
    """
    cmd = [p.replace("{model}", JUDGE_MODEL).replace("{effort}", JUDGE_EFFORT)
           for p in CLAUDE_CMD]
    return (resolve_claude_cmd(cmd) + session_profile.session_argv()
            + ["--output-format", "json"])


def run_judge_session(
    prompt: str, *, timeout: float = JUDGE_TIMEOUT_SECONDS,
) -> tuple[str, dict | None]:
    """Run one judge session and return (result_text, usage_or_None).

    The seam the tests inject at: `judge_close` looks this name up on the
    module at call time, so patching it swaps the whole subprocess for a
    fixture without touching the close path's logic. `subprocess.TimeoutExpired`
    is left to propagate — `judge_close` owns what a timeout means.
    """
    # The judge reads evidence by running the project's own commands, so it
    # must not inherit the driver's pin marker either. Missing this strip made
    # a judge dispatched from a pinned driver see three pin-conditional tests
    # take their pinned branch and lowered a correct `met` to `not_met` on
    # evidence that was an artifact of its environment. See
    # `child_env_without_pin_marker`.
    #
    # The session runs in its own process group (#3851). A judge reproduces
    # measurements by running the project's commands; `subprocess.run`'s
    # timeout killed `claude` alone, and a full suite the judge had started
    # kept the project's test pool and CPU busy after the session was gone.
    # On timeout the whole group is killed before `TimeoutExpired` reaches
    # `judge_close`, which still owns what a timeout means.
    spawn = ({"creationflags": getattr(
                subprocess, "CREATE_NEW_PROCESS_GROUP", 0x00000200)}
             if sys.platform == "win32" else {"start_new_session": True})
    proc = subprocess.Popen(  # nosec B603 - argv from build_judge_cmd
        build_judge_cmd(), stdin=subprocess.PIPE, stdout=subprocess.PIPE,
        stderr=subprocess.PIPE, text=True, env=child_env_without_pin_marker(),
        **spawn,
    )
    try:
        stdout, _ = proc.communicate(input=prompt, timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_session_tree(proc)
        proc.communicate()
        raise
    return parse_claude_json_output(stdout or "")


def _feature_integration_merge_base(
    feature_dir: Path,
) -> "tuple[str | None, str | None]":
    """`(base, merge_base_sha)` of HEAD with *feature_dir*'s integration
    branch, or `(base, None)` / `(None, None)` when either step fails.

    Shared by `resolve_gate_start_sha` (fallback when no `entry_sha`) and
    `write_gate_baseline` (seeding `entry_sha` for a legacy baseline block
    written before that field existed) so the `git merge-base` call and its
    PLAN.md-reading preamble exist in exactly one place.
    """
    plan_path = Path(feature_dir) / "PLAN.md"
    feat_fm: dict = {}
    if plan_path.is_file():
        try:
            feat_fm, _ = read_frontmatter(plan_path)
        except Exception as exc:  # noqa: BLE001 - PLAN.md is not the judge's job
            logging.debug("_feature_integration_merge_base: PLAN.md unreadable: %s", exc)
    base = resolve_base(feat_fm)
    if not base:
        return None, None
    shas = []
    for ref in _integration_refs(base):
        proc = subprocess.run(
            ["git", "merge-base", ref, "HEAD"],
            capture_output=True, text=True, check=False,
        )
        sha = (proc.stdout or "").strip()
        if proc.returncode == 0 and sha:
            shas.append(sha)
    if not shas:
        return base, None
    # Every candidate is an ancestor of HEAD, so they lie on one line of
    # history; the newest is the one every other candidate is an ancestor of.
    newest = shas[0]
    for sha in shas[1:]:
        if subprocess.run(
            ["git", "merge-base", "--is-ancestor", newest, sha],
            capture_output=True, text=True, check=False,
        ).returncode == 0:
            newest = sha
    return base, newest


def _integration_refs(base: str) -> "list[str]":
    """*base* and, when it is a local branch with a remote-tracking ref, that
    ref too (#3780).

    `git fetch` moves `origin/<base>` but never the local `<base>`: a feature
    run in a worktree cut from `origin/main` can leave the local `main` days
    behind, and a merge-base taken from it counts everything merged since as
    the gate's own edits. The caller takes whichever merge-base is newer, so a
    local branch ahead of its remote still wins.
    """
    refs = [base]
    for remote in (f"{base}@{{upstream}}", f"origin/{base}"):
        proc = subprocess.run(
            ["git", "rev-parse", "--verify", "--quiet", "--symbolic-full-name", remote],
            capture_output=True, text=True, check=False,
        )
        full = (proc.stdout or "").strip()
        if proc.returncode == 0 and full.startswith("refs/remotes/"):
            refs.append(full)
            break
    return refs


def resolve_gate_start_sha(
    gate_file: Path, feature_dir: Path,
) -> tuple[str | None, str]:
    """Return (sha, description) for the commit a gate's work started from.

    First choice is the gate file's own `baseline.entry_sha` — the sha
    recorded at the gate's first probe, which survives a driver-restart halt
    that re-probes and rewrites `baseline.sha` (FEAT-2026-0100/T02H). Next is
    the merge-base of HEAD with the feature's integration branch. Last resort
    is `baseline.sha` itself, for a legacy baseline block written before
    `entry_sha` existed and whose merge-base does not resolve.

    Returns `(None, reason)` when nothing resolves. Never guesses a range: a
    judge reading the diff of an arbitrary commit is reading someone else's
    work.
    """
    gate_file = Path(gate_file)
    baseline = None
    if gate_file.is_file():
        try:
            baseline = read_gate_baseline(gate_file)
        except Exception as exc:  # noqa: BLE001 - unreadable gate frontmatter
            baseline = None
            logging.debug("resolve_gate_start_sha: %s unreadable: %s",
                          gate_file, exc)
        if baseline and baseline.get("entry_sha"):
            return str(baseline["entry_sha"]), f"{gate_file.name} baseline.entry_sha"

    base, sha = _feature_integration_merge_base(feature_dir)
    if sha:
        return sha, f"merge-base of HEAD with {base}"

    if baseline and baseline.get("sha"):
        return str(baseline["sha"]), f"{gate_file.name} baseline.sha"

    return None, (
        f"could not determine the gate's start sha: {gate_file.name} carries "
        f"no `baseline.sha` and no merge-base with the integration branch "
        f"resolved"
    )


def capture_gate_diff(
    start_sha: str, max_chars: int = JUDGE_MAX_EVIDENCE_CHARS,
) -> str:
    """`git diff <start_sha>..HEAD`, `--stat` in full and the body capped.

    The stat is the one part of a diff that is always worth its bytes — it
    says what the gate touched even when the body has to be elided — so it is
    never truncated and the body's budget is what remains. The body is capped
    with `truncate_failure_note`, the same head+marker+tail treatment (and the
    same 8,000-character limit) every other captured-output surface uses, so
    the bundle builder's own cap finds nothing left to cut.
    """
    rng = f"{start_sha}..HEAD"
    stat = subprocess.run(["git", "diff", "--stat", rng],
                          capture_output=True, text=True, check=False)
    body = subprocess.run(["git", "diff", rng],
                          capture_output=True, text=True, check=False)
    stat_text = (stat.stdout or "").strip()
    body_text = body.stdout or ""
    if len(stat_text) > max_chars:
        # A stat wider than the whole cap (thousands of files) is the one
        # case it cannot stay whole; it takes the cap and the body goes.
        return truncate_failure_note(stat_text, max_lines=10**9,
                                     max_chars=max_chars)[:max_chars]
    budget = max(0, max_chars - len(stat_text) - 2)
    body_capped = truncate_failure_note(body_text, max_chars=budget) if budget else ""
    if len(body_capped) > budget:
        # Budget too small for even the elision marker (#3639): no body.
        body_capped = ""
    parts = [p for p in (stat_text, body_capped) if p]
    return "\n\n".join(parts)


def _is_relative_to(path: Path, other: Path) -> bool:
    """`Path.is_relative_to`, tolerant of paths that do not resolve."""
    try:
        path.relative_to(other)
    except ValueError:
        return False
    return True


def write_judge_followups(
    feature_dir: Path, gate_number: int, findings: list,
) -> Path:
    """Write the judge's findings into FOLLOW-UPS.md, one `### ` entry each.

    The judge's words, verbatim — this reformats nothing, because a finding
    rewritten by the driver is no longer the judge's. Appends when the close
    already filed entries of its own rather than overwriting them: a lowered
    verdict adds reasons the gate is not done, it does not retract the ones
    already recorded.
    """
    path = Path(feature_dir) / FOLLOW_UPS_FILENAME
    blocks = [f.text.strip() for f in findings if f.text.strip()]
    if not blocks:
        blocks = [JUDGE_NO_FINDINGS_ENTRY]
    existing = path.read_text() if path.exists() else ""
    if existing.strip():
        text = existing.rstrip("\n") + "\n\n" + "\n\n".join(blocks) + "\n"
    else:
        text = (
            f"# Follow-ups\n\n"
            f"Filed by the judge for gate {gate_number}. Each entry is the "
            f"judge's own words.\n\n"
            + "\n\n".join(blocks) + "\n"
        )
    path.write_text(text)
    return path


def _judge_disabled(plan_fm: dict) -> bool:
    """True when PLAN.md frontmatter opts this feature out of the judge."""
    value = plan_fm.get(JUDGE_DISABLED_KEY)
    if isinstance(value, bool):
        return value
    return isinstance(value, str) and value.strip().lower() == "true"


def _gate_identity(wu: "WorkUnit", feature_dir: Path, gate) -> tuple[int, Path]:
    """(gate_number, gate_file) for a close, from the GateNode or its WU id.

    The GateNode is what the driver passes; the id fallback (`.../G1-CLOSE`)
    keeps `judge_close` callable against a bare feature dir, which is how the
    module-level tests and any future re-judge entry point reach it.
    """
    if gate is not None:
        return gate.number, Path(gate.file)
    m = re.search(r"/G(\d+)-", wu.wu_id or "")
    number = int(m.group(1)) if m else 1
    return number, Path(feature_dir) / f"GATE-{number:02d}.md"


def _driver_oracle_record(wu, gate_file: Path):
    """`(record, reason)` for the close attempt's `feature_oracle` run
    (FEAT-LOOP-2026-0261/T02): the record when `decide_driver_oracle` trusts
    it, else `(None, first_failing_condition)`."""
    try:
        fm, _ = read_frontmatter(gate_file)
    except (OSError, _miniyaml.MiniYAMLError):
        fm = {}
    oracle_env = fm.get("oracle_env")
    run = None
    for g in (getattr(wu, "last_gate_results", None) or []):
        if g.get("name") == "feature_oracle" and "exit_code" in g:
            run = g
    run_ok = None if run is None else bool(run.get("ok") and run.get("exit_code") == 0)
    run_key = None if run is None else run.get("tree_key")
    judge_key = _working_tree_key()
    trusted, reason = decide_driver_oracle(oracle_env, run_ok, run_key, judge_key)
    if not trusted:
        return None, reason
    return DriverOracleRecord(
        command=run.get("command") or "",
        exit_code=0,
        oracle_env=oracle_env,
        tree_key=run_key,
    ), None


def _judge_verification_evidence(
    feature_dir: Path, gate_number: int, cfg: "dict | None",
    budget_seconds: float = JUDGE_TIMEOUT_SECONDS,
) -> "tuple[str, tuple[LongSuiteRecord, ...]]":
    """The judge's `verification_runs` text and the long suites it takes
    instead of re-running (#3851).

    A record qualifies only when it covers this tree and gate set, is green
    (`ok: true`), and its numeric `duration_seconds` is above half the
    judge's *budget_seconds*: re-running a suite that long would eat the
    session the judge needs for everything else. A qualifying line says how
    long the run took; every other line is exactly
    `_verification_record_lines`'. The close's own `## Measurements`
    durations are never read here.
    """
    lines: list[str] = []
    long_runs: list[LongSuiteRecord] = []
    for line, name, record in _verification_record_entries(
            feature_dir, gate_number, cfg):
        secs = None if record is None else record.get("duration_seconds")
        if (record is not None and record.get("ok") is True
                and isinstance(secs, (int, float)) and not isinstance(secs, bool)
                and secs > budget_seconds / 2):
            line = f"{line[:-1]}, took {secs:.0f}s."
            long_runs.append(LongSuiteRecord(name, float(secs), budget_seconds))
        lines.append(line)
    return "\n".join(lines), tuple(long_runs)


def judge_close(
    wu: "WorkUnit",
    feature_dir: Path,
    repo_root: Path,
    *,
    gate=None,
    runner=None,
    cfg: "dict | None" = None,
) -> dict:
    """Dispatch the judge for a terminal close and honour only a lowered verdict.

    Returns the `judged` event's payload — always, for every outcome, including
    the ones where no judge ran. The caller wraps it in `build_event`; nothing
    here writes to the event log, so a judge that never fired is still one
    auditable record saying why.

    Side effects, and only these: on `not_met` over `met`, the close WU's
    `verdict:` field is rewritten, FOLLOW-UPS.md gains the judge's findings,
    and both are committed as bookkeeping (post-squash writes do not survive a
    later reset otherwise). Every other path touches no file.

    `repo_root` is accepted for signature parity with the closing guards this
    runs beside; everything the judge reads is inside *feature_dir* or in git.
    """
    feature_dir = Path(feature_dir)
    gate_number, gate_file = _gate_identity(wu, feature_dir, gate)

    plan_path = feature_dir / "PLAN.md"
    plan_fm: dict = {}
    if plan_path.is_file():
        plan_fm, _ = read_frontmatter(plan_path)

    # The verdict as the close left it on disk — not `wu.verdict`, which
    # `load_wu` populated before dispatch (the same staleness every closing
    # assertion re-reads around).
    close_fm, _ = read_frontmatter(wu.file)
    close_verdict = close_fm.get("verdict") or None

    payload: dict = {
        "gate": gate_number,
        "close_verdict": close_verdict,
        "close_model": getattr(wu, "model", None),
        "judge_verdict": None,
        "verdict": close_verdict,
        "lowered": False,
        "disagreed": False,
        "findings": 0,
        "reason": None,
    }

    if _judge_disabled(plan_fm):
        payload["reason"] = (
            f"{JUDGE_DISABLED_KEY}: true in PLAN.md frontmatter — no judge ran"
        )
        print(f"   JUDGE SKIPPED — {payload['reason']}")
        return payload

    start_sha, sha_source = resolve_gate_start_sha(gate_file, feature_dir)
    if not start_sha:
        payload["reason"] = sha_source
        print(f"   JUDGE SKIPPED — {sha_source}")
        return payload
    payload["diff_base"] = start_sha
    payload["diff_base_source"] = sha_source

    driver_oracle, _oracle_reason = _driver_oracle_record(wu, gate_file)
    payload["driver_oracle"] = {
        "trusted": driver_oracle is not None,
        "reason": _oracle_reason,
    }
    payload["settled_by_driver_record"] = []
    verification_runs, long_suite_runs = _judge_verification_evidence(
        feature_dir, gate_number,
        cfg if cfg is not None else load_verification())
    bundle = build_judge_bundle(
        feature_dir, gate_number, diff_text=capture_gate_diff(start_sha),
        driver_oracle=driver_oracle,
        verification_runs=verification_runs,
        long_suite_runs=long_suite_runs,
    )
    prompt = render_judge_prompt(bundle)

    print(f"   JUDGE — dispatching {JUDGE_MODEL}/{JUDGE_EFFORT} on gate "
          f"{gate_number} (diff from {sha_source})")
    run = runner or run_judge_session
    try:
        with set_run_activity("judge"):
            raw, usage = run(prompt, timeout=JUDGE_TIMEOUT_SECONDS)
    except subprocess.TimeoutExpired:
        payload["reason"] = (
            f"the judge session timed out after {JUDGE_TIMEOUT_SECONDS}s"
        )
        payload["unjudged"] = True
        print(f"   JUDGE TIMEOUT — {payload['reason']}; the close's verdict "
              f"({close_verdict}) is kept, unjudged")
        return payload
    except OSError as exc:
        payload["reason"] = f"the judge session could not be run: {exc}"
        payload["unjudged"] = True
        print(f"   JUDGE UNAVAILABLE — {payload['reason']}; the close's "
              f"verdict ({close_verdict}) is kept, unjudged")
        return payload
    if usage:
        payload["usage"] = usage

    result = parse_judge_result(raw)
    payload["judge_verdict"] = result.verdict
    if result.verdict is None:
        payload["reason"] = result.reason or "the judge returned no verdict"
        payload["unjudged"] = True
        print(f"   JUDGE UNREADABLE — {payload['reason']}; the close's "
              f"verdict ({close_verdict}) is kept, unjudged")
        return payload

    payload["findings"] = len(result.findings)
    payload["settled_by_driver_record"] = list(getattr(result, "settled_by_driver_record", None) or [])
    payload["disagreed"] = result.verdict != close_verdict

    if result.verdict == "not_met" and close_verdict != "not_met":
        write_frontmatter_field(wu.file, "verdict", "not_met")
        followups = write_judge_followups(
            feature_dir, gate_number, result.findings)
        payload["lowered"] = True
        payload["verdict"] = "not_met"
        # Say WHERE the findings went (#3406). They are written verbatim to
        # FOLLOW-UPS.md above and committed below, but the event said only
        # `findings: N` with `reason: null` — so a reader of events.jsonl had
        # nothing pointing out of it. One operator searched events.jsonl,
        # `work/` and for a repository-level judge artifact, concluded the text
        # did not exist, and priced a third close at ~$12 to re-derive a
        # finding that was sitting in a committed file.
        #
        # The criteria go in; the finding TEXT deliberately does not. It is
        # already recorded verbatim in one place, and copying it into a second
        # invites the two to disagree — `write_judge_followups` exists so the
        # judge's words are not reformatted by the driver.
        payload["findings_path"] = str(
            Path(followups).relative_to(Path(feature_dir).parent.parent)
            if _is_relative_to(Path(followups), Path(feature_dir).parent.parent)
            else Path(followups)
        )
        payload["finding_criteria"] = [
            f.criterion for f in result.findings if getattr(f, "criterion", None)
        ]
        _named = ", ".join(payload["finding_criteria"]) or "no named criterion"
        payload["reason"] = (
            f"judge lowered the verdict on {payload['findings']} finding(s) "
            f"({_named}); the judge's own words are in "
            f"{payload['findings_path']}"
        )
        commit_bookkeeping(
            [wu.file, followups],
            f"chore(loop): {wu.wu_id} judge lowered verdict to not_met"
            f"\n\nFeature: {wu.wu_id}",
        )
        print(f"   JUDGE LOWERED — close said {close_verdict}, judge says "
              f"not_met ({payload['findings']} finding(s)) — "
              f"{FOLLOW_UPS_FILENAME} filed, no terminal flips")
        return payload

    if payload["disagreed"]:
        # `met` over `not_met`. Recorded, never acted on: a judge that could
        # raise a verdict would let a second opinion overrule the session that
        # actually ran the oracles and found them red.
        print(f"   JUDGE DISAGREED — judge says met, close said "
              f"{close_verdict}; a judge may lower a verdict, never raise "
              f"one, so {close_verdict} stands")
        return payload

    print(f"   JUDGE AGREED — {result.verdict}")
    return payload


CLOSING_ASSERTIONS_BY_TYPE: dict[str, list] = {
    "close": [
        assert_retrospective_exists,
        assert_learnings_appended_or_noop,
        assert_doc_or_roadmap_diff,
        assert_verdict_well_formed,
        assert_cost_analysis_section_when_met,
        assert_failure_class_breakdown_when_failures_present,
        assert_changelog_entry_for_contract_changes,
        assert_followups_recorded,
        assert_contract_changes_planned,
    ],
    "close-intermediate": [
        assert_retrospective_gate_section,
        assert_learnings_appended_or_noop,
        assert_doc_or_roadmap_diff,
        assert_failure_class_breakdown_when_failures_present,
    ],
    "plan-next": [
        assert_gate_review_exists,
        assert_next_gate_drafted_or_terminal,
    ],
}


def assert_closing_deliverables(
    wu: WorkUnit,
    feature_dir: Path,
    repo_root: Path,
    head_before: str,
) -> tuple[bool, str]:
    """Fire the type-keyed closing deliverable guard (FEAT-2026-0015/T07).

    Returns (True, "") if the WU type has no assertions (implementation type —
    other guards handle it) or all assertions pass.  On the first failure returns
    (False, reason) where reason names the failing assertion function.

    No "diff is empty" bypass: a close-type WU whose squash contains only the
    driver's own WU-file bookkeeping is a hollow pass and MUST fail one of the
    typed assertions (assert_retrospective_exists fires first for ``close``).
    The earlier bypass introduced for test-fixture convenience also silently
    passed real hollow-pass close ceremonies (FEAT-2026-0017/G1-CLOSE attempt-3
    surface).
    """
    assertions = CLOSING_ASSERTIONS_BY_TYPE.get(wu.type, [])
    if not assertions:
        return True, ""
    # Aggregate, don't short-circuit (#72). Each assertion fails independently;
    # returning only the first one forced the agent to discover the requirement
    # set one rejection at a time. With MAX_ATTEMPTS=3 a close missing >=2
    # sections spins to a block (and can oscillate — fix A, drop B, regress A).
    # Run every assertion each attempt and return the complete unmet list so a
    # single attempt can satisfy them all and a re-fix re-checks everything.
    #
    # A guard whose registry entry excludes the effective close profile is
    # skipped (FEAT-LOOP-2026-0272 decision 17). Matched on `enforced_by`, the
    # same key `lint --closing` dispatches on, so lint and guards cannot
    # disagree. The profile is read here, at use, never stored (decision 22).
    from .close_profile import effective_close_profile
    from .closing_requirements import requirement_profiles

    profile = effective_close_profile(
        feature_dir, _gate_number_from_wu_id(wu.wu_id),
    ).profile
    failures = []
    for fn in assertions:
        if profile not in requirement_profiles(wu.type, fn.__name__):
            continue
        ok, reason = fn(wu, feature_dir, repo_root, head_before)
        if not ok:
            failures.append(reason)
    if not failures:
        return True, ""
    if len(failures) == 1:
        return False, failures[0]
    bullets = "\n".join(f"  - {r}" for r in failures)
    return False, (
        f"{len(failures)} closing deliverables unmet (fix all in one attempt):"
        f"\n{bullets}"
    )


def assert_implementation_touched_files(
    wu: WorkUnit,
    touched: list[str],
) -> tuple[bool, str]:
    """Empty-files escalation for implementation WUs (FEAT-2026-0022/T03).

    A hard, ``produces:``-independent gate on the ``files_touched`` signal
    every WU already produces. Returns ``(True, "")`` when ``wu.type`` is not
    ``implementation`` (close/plan-next/etc. produce reflective artifacts
    gated by ``assert_closing_deliverables``), or when ``touched`` — after
    removing the WU's own file, any ``events.jsonl`` entry, and the driver's
    own ``PROGRESS.md`` note — still names a file. Otherwise returns
    ``(False, summary)``: an ``implementation`` WU that
    produced no deliverable file diff cannot be ``done``.

    This closes the zero-deliverable hollow pass from the other side of
    ``verify_files_changed`` (which opts out when the agent claims nothing):
    regardless of what the agent claimed, the squash diff must name a real
    deliverable. ``touched`` MUST be derived from the post-squash ``sha`` so the
    WU's own status flip is present — the filter strips it; without that strip
    the guard never fires and is a silent no-op (escalation trigger 2).
    """
    if wu.type != "implementation":
        return True, ""
    wu_name = wu.file.name
    deliverables = [
        t for t in touched
        if Path(t).name not in (wu_name, "events.jsonl") and not is_driver_note(t)
    ]
    if deliverables:
        return True, ""
    return (
        False,
        f"implementation WU {wu.wu_id} produced no deliverable files: the "
        f"squash diff names only its own WU file and/or events.jsonl",
    )


#: The metacharacters that make a `produces:` entry a glob rather than a
#: literal path. `[` is deliberately NOT here: every file-based routing
#: convention (Next.js App Router, Remix, SvelteKit) spells a dynamic segment
#: as a literal `[id]` directory, so a bracket with no accompanying wildcard
#: is far more likely to be that than an intentional character class (#1181).
GLOB_METACHARACTERS = "*?"


def produces_is_glob(path: str) -> bool:
    """True when *path* should be matched as a glob rather than a literal.

    One rule, so `assert_declared_deliverables`' presence check and
    `resolve_produces_refusal`'s cross-check classify an entry identically —
    the unified literal/glob contract (FEAT-2026-0055/T03) claims they do,
    and for a bracketed path they did not: `glob.glob` read `[id]` as a
    character class and returned nothing however the file was spelled on
    disk, while the diff check's literal-equality branch matched it fine. A
    WU declaring such a path was refused every attempt with a byte-identical
    error and spun to `spinning_detected` (#1181).

    A wildcard anywhere in the entry still means the whole entry is a
    pattern, so `src/[abc]*.ts` keeps its character-class meaning — an author
    who wants a class writes one alongside a wildcard. The residual case is
    an entry mixing a *literal* bracket segment with a wildcard elsewhere
    (`src/app/[id]/*.ts`); that is still read as a class and is not fixed
    here.
    """
    return any(ch in path for ch in GLOB_METACHARACTERS)


def produces_glob_pattern(path: str) -> str:
    """Escape `[...]` segments that carry no wildcard of their own (#1589).

    #1181 made a bare bracketed path literal, but an entry mixing a literal
    bracket segment with a wildcard ELSEWHERE is still a pattern, so `[id]`
    recovers its character-class meaning and matches nothing:
    `glob.glob('src/app/[id]/*.ts')` is `[]` even with both files present, and
    `fnmatch` fails the same way — so unlike #1181, BOTH halves of the unified
    contract missed it.

    Escaping is per SEGMENT, not whole-pattern: a class written in the same
    segment as a wildcard (`src/[abc]*.ts`) is left alone, which preserves the
    escape hatch #1181 deliberately kept for an author who wants a real class.
    Segments with no bracket, and paths with no bracket at all, come back
    unchanged.
    """
    return "/".join(
        glob.escape(seg)
        if "[" in seg and not any(ch in seg for ch in GLOB_METACHARACTERS)
        else seg
        for seg in path.split("/")
    )


def produces_shape_error(path: str) -> "str | None":
    """Return why *path* is an invalid ``produces:`` entry, or None if it is fine.

    Shape only -- never presence. A path that does not exist yet is perfectly
    valid at draft time; whether it was actually produced is the dispatch
    gate's question, asked after the session.

    Split out of ``assert_declared_deliverables`` so the one fact that needs no
    session output can be checked by every surface that has the frontmatter:
    ``lint_plan`` at draft/arm/conformance time, and the driver before it
    spends a token (#593). A real feature paid $6.42 across three byte-identical
    refusals for a ``Path.is_dir()`` call, with ``specfuse lint`` reporting
    ``OK - structurally valid`` the whole time.

    The three surfaces must read identically, so all render this one string.
    """
    if path.endswith("/") or Path(path).is_dir():
        return (
            f"declared deliverable is a directory: {path} — directories "
            "are not valid produces: entries under the unified "
            "literal/glob contract (a directory always passed presence "
            "while failing the produces diff match); declare "
            "the specific file(s) or a glob instead"
        )
    return None


def assert_produces_shape(wu: WorkUnit) -> tuple[bool, str]:
    """Pre-dispatch half of ``assert_declared_deliverables`` (#593).

    Every input is static: the WU's own frontmatter and the filesystem. None
    of it depends on what a session did, so refusing here converts a $2.46
    attempt into a $0.00 refusal -- the lever ``planning-discipline.md`` §5
    already names, where ``assert_verdict_well_formed`` fired 10 times for
    nothing because it is checked before the agent spends anything.

    The agent cannot edit its own frontmatter, so a WU that fails this cannot
    be fixed by retrying it; escalating immediately is the only honest move.
    """
    for raw in wu.produces or []:
        err = produces_shape_error(str(raw))
        if err:
            return False, err
    return True, ""


def assert_declared_deliverables(wu: WorkUnit) -> tuple[bool, str]:
    """Deliverable-presence gate (FEAT-2026-0022/T02), unified with
    ``unmatched_produces``' literal/glob contract (FEAT-2026-0055/T03).

    Returns ``(True, "")`` when ``wu.produces`` is empty — the opt-out: an
    undeclared ``produces:`` means no gate, exactly as ``verify_files_changed``'s
    absence opt-out (loop.py:994). Otherwise every declared entry must satisfy
    one of two forms:

    - **Literal path** (no glob metacharacter — see ``produces_is_glob``,
      which reads ``*`` and ``?`` but deliberately not ``[``): must exist and
      be non-empty (``test -s`` semantics). Unchanged from the original
      presence gate.
    - **Glob** (contains a glob metacharacter): at least one existing,
      non-empty file must match, via ``glob.glob`` (same pattern syntax
      ``unmatched_produces`` matches against the squash diff with
      ``fnmatch.fnmatch``, so a pattern that satisfies one satisfies the other).

    A path that is, or resolves to, a directory is refused outright with an
    ``ERROR``-worthy message naming the unified contract: directories were
    never valid produces: entries (a directory always passed this presence
    gate while failing ``unmatched_produces``' diff match — the
    literal-vs-glob split this WU exists to close); the refusal now says why
    instead of silently passing one gate and failing the other.

    On the first offending entry returns ``(False, summary)`` naming it.
    """
    if not wu.produces:
        return True, ""
    for raw in wu.produces:
        path = str(raw)
        p = Path(path)
        # Shape refusal is shared with the pre-dispatch guard and lint_plan so
        # all three surfaces render one message (#593).
        shape_err = produces_shape_error(path)
        if shape_err:
            return False, shape_err
        if produces_is_glob(path):
            matches = [
                # recursive=True or `**` collapses to a single `*`, matches one
                # level, yields directories, and the is_file() filter drops them
                # all -- a WU that produced everything is refused (#1744).
                m for m in glob.glob(produces_glob_pattern(path), recursive=True)
                if Path(m).is_file() and Path(m).stat().st_size > 0
            ]
            if not matches:
                return False, (
                    f"declared deliverable glob matched no existing "
                    f"non-empty file: {path}"
                )
            continue
        if not p.exists():
            return False, f"declared deliverable absent: {path}"
        if p.stat().st_size == 0:
            return False, f"declared deliverable empty: {path}"
    return True, ""




def unmatched_produces(wu: WorkUnit, touched: list[str]) -> list[str]:
    """The ``produces:`` entries no path in *touched* satisfies, in the
    author's original spelling. Empty ``produces:`` is the opt-out."""
    if not wu.produces:
        return []
    touched_norm = [t.removeprefix("./") for t in touched]
    unmatched = []
    for raw in wu.produces:
        entry = str(raw)
        probe = entry.removeprefix("./")
        # Escaped so a literal `[id]` segment beside a wildcard matches here
        # too -- this half failed for the same reason the presence gate did
        # (#1589). Literal equality is still tried first.
        pattern = produces_glob_pattern(probe)
        if not any(t == probe or fnmatch.fnmatch(t, pattern) for t in touched_norm):
            unmatched.append(entry)
    return unmatched


def produces_justifications(result_block: "dict | None") -> dict[str, str]:
    """The RESULT's ``produces_unchanged:`` entries as ``{path: justification}``.

    ``result-contract.md`` closing obligation 1: an unchanged ``produces:``
    path is acceptable when the RESULT justifies it "with the command and
    output showing the deliverable already holds". This reads that claim
    (#3268). Defensive throughout — the block is agent output: a non-list
    field, a bare string, a missing path, or a blank justification is dropped,
    never raised. Paths are keyed with a leading ``./`` stripped, the same
    normalisation ``unmatched_produces`` applies.
    """
    if not isinstance(result_block, dict):
        return {}
    entries = result_block.get("produces_unchanged")
    if not isinstance(entries, list):
        return {}
    out: dict[str, str] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        path = item.get("path")
        why = item.get("justification")
        if not isinstance(path, str) or not path.strip():
            continue
        if not isinstance(why, str) or not why.strip():
            continue
        out[path.strip().removeprefix("./")] = why.strip()
    return out


def resolve_produces_refusal(
    wu: WorkUnit, touched: list[str], result_block: "dict | None",
) -> tuple[list[str], list[dict]]:
    """Split the unmatched ``produces:`` entries into the ones the RESULT
    justified and the ones still refused (#3268).

    Returns ``(remaining, accepted)``: *remaining* are unmatched entries with
    no usable justification — the refusal names exactly these; *accepted* are
    ``{"path", "justification"}`` records for the entries the agent justified,
    recorded on the passed attempt_outcome as ``produces_justified`` so the
    claim is auditable. A justification for a path the diff already covers is
    ignored: it is not a claim about anything. A hollow attempt — nothing
    declared touched, nothing justified — is refused exactly as before.
    """
    justified = produces_justifications(result_block)
    remaining: list[str] = []
    accepted: list[dict] = []
    for entry in unmatched_produces(wu, touched):
        key = entry.removeprefix("./")
        if key in justified:
            accepted.append({"path": entry, "justification": justified[key]})
        else:
            remaining.append(entry)
    return remaining, accepted


def produces_amendments(result_block: "dict | None") -> dict[str, str]:
    """The RESULT's ``produces_amended:`` entries as ``{path: reason}``.

    Sibling of `produces_justifications`: same shape (`path`, but the second
    field is `reason` not `justification`), same defensive parsing — a
    non-list field, a bare string, a missing path, or a blank reason is
    dropped, never raised. Paths are keyed with a leading ``./`` stripped,
    the same normalisation `unmatched_produces` and `produces_justifications`
    apply.
    """
    if not isinstance(result_block, dict):
        return {}
    entries = result_block.get("produces_amended")
    if not isinstance(entries, list):
        return {}
    out: dict[str, str] = {}
    for item in entries:
        if not isinstance(item, dict):
            continue
        path = item.get("path")
        why = item.get("reason")
        if not isinstance(path, str) or not path.strip():
            continue
        if not isinstance(why, str) or not why.strip():
            continue
        out[path.strip().removeprefix("./")] = why.strip()
    return out


def resolve_produces_amendable(verification_cfg: dict) -> bool:
    """Whether a verified attempt may drop a `produces:` path (FEAT-2026-0114/T01).

    Reads `defaults.produces_amendable` from verification.yml — the same
    `defaults` block `resolve_max_attempts` reads. Defaults to True.
    """
    project = (verification_cfg or {}).get("defaults") or {}
    return bool(project.get("produces_amendable", True))


def decide_produces_in_diff(
    wu: WorkUnit, touched: list[str], result_block: "dict | None", cfg: dict,
) -> "tuple[list[str], list[dict], list[dict]]":
    """The produces-in-diff decision, shared by the early (pre-verify) and
    late (post-squash) call sites (FEAT-LOOP-2026-0251/T01).

    Returns ``(remaining, justified, amended)``. A non-empty *remaining* is a
    refusal naming exactly those entries. *amended* is the
    ``produces_amended:`` drop the caller may apply with
    `apply_produces_amendment`. Pure: nothing is written here, because an
    amendment applied before verification passed would outlive the reset of a
    failed attempt in `wu.produces`.
    """
    remaining, justified = resolve_produces_refusal(wu, touched, result_block)
    if not remaining:
        return remaining, justified, []
    # Produces-amendment escape hatch (FEAT-2026-0114/T01): a still-unmatched
    # entry the RESULT drops under `produces_amended:` with a non-blank reason
    # is accepted ONLY when every remaining unmatched entry is covered — a
    # partial amendment still refuses so the still-unjustified path's name
    # reaches the retry note unchanged.
    amendments = produces_amendments(result_block)
    dropped = [
        {"path": entry, "reason": amendments[entry.removeprefix("./")]}
        for entry in remaining if entry.removeprefix("./") in amendments
    ]
    if not dropped or len(dropped) != len(remaining):
        return remaining, justified, []
    drop_keys = {d["path"].removeprefix("./") for d in dropped}
    kept = [p for p in wu.produces
            if str(p).removeprefix("./") not in drop_keys]
    would_be_empty = wu.type == "implementation" and not kept
    if would_be_empty or not resolve_produces_amendable(cfg):
        return remaining, justified, []
    return [], justified, dropped


def format_produces_refusal(remaining: list[str]) -> "tuple[str, str, str]":
    """``(summary, note, failure_signature)`` of a `produces_not_in_diff`
    refusal naming *remaining*."""
    summary = ("declared produces path(s) not in this WU's squash diff: "
               + ", ".join(remaining))
    note = (
        summary
        + "\n\nTwo escape hatches: `produces_unchanged:` "
          "— the deliverable already holds at HEAD; "
          "`produces_amended:` — the plan named a path "
          "this solution did not need."
        + "\n\nEach listed path is a deliverable this WU "
          "declared in `produces:` but did not change. "
          "Either make the declared change this attempt, "
          "or — if the deliverable already holds at HEAD — "
          "say so in the RESULT block under "
          "`produces_unchanged:` with the command and "
          "output that show it (result-contract.md, "
          "closing obligation 1). Do not declare done "
          "while a deliverable is untouched and "
          "unjustified."
        + "\n\n"
        + PRODUCES_REPAIR_EXAMPLE.format(path=remaining[0])
    )
    signature = ", ".join(sorted(
        Path(p).name for p in remaining
    ))[:100] or "produces_unchanged"
    return summary, note, signature


def pending_squash_names(
    head_before: str,
    untracked_before: "set[str] | frozenset[str]" = frozenset(),
) -> "list[str] | None":
    """The paths `squash_commit` would put in this attempt's diff, computed
    without committing and without touching the real index.

    Mirrors `squash_commit` (`add -A`, then unstage the operator's
    pre-existing untracked files) on a throwaway copy of the index, and
    filters as `git_diff_names` does. None when git cannot answer.
    """
    def run_git(*args: str) -> str:
        return subprocess.run(
            ["git", *args], capture_output=True, text=True, check=True,
            env=env,
        ).stdout.strip()

    env = dict(os.environ)
    try:
        index = Path(run_git("rev-parse", "--git-path", "index")).resolve()
        with tempfile.TemporaryDirectory() as tmp:
            scratch = Path(tmp) / "index"
            if index.exists():
                # copy2 keeps the mtime git's racy-index check relies on.
                shutil.copy2(index, scratch)
            env["GIT_INDEX_FILE"] = str(scratch)
            run_git("add", "-A")
            stale = sorted(p for p in untracked_before if Path(p).exists())
            if stale:
                run_git("reset", "-q", head_before, "--", *stale)
            names = run_git("diff", "--cached", "--name-only",
                            head_before).splitlines()
    except (subprocess.CalledProcessError, OSError) as exc:
        print(f"   early produces check skipped — {exc}")
        return None
    return [f for f in names if f and not is_driver_note(f)]


def early_produces_refusal(
    wu: WorkUnit, head_before: str,
    untracked_before: "set[str] | frozenset[str]",
    result_block: "dict | None", cfg: dict,
) -> "dict | None":
    """The deliverable refusal decidable before verification; None when
    verification should run.

    Checks in the post-squash guards' order, so the same one wins:
    ``{"outcome": "deliverable_missing", "summary", "touched"}``,
    ``{"outcome": "no_deliverable_files", "summary", "touched"}``, or
    ``{"outcome": "produces_not_in_diff", "remaining", "touched"}``;
    ``touched`` is the pending diff (None if git cannot name it).
    The last two stay silent when git cannot name the pending diff.
    """
    present, summary = assert_declared_deliverables(wu)
    touched = pending_squash_names(head_before, untracked_before)
    if not present:
        return {"outcome": "deliverable_missing", "summary": summary,
                "touched": touched}
    if touched is None:
        return None
    touched_ok, summary = assert_implementation_touched_files(wu, touched)
    if not touched_ok:
        return {"outcome": "no_deliverable_files", "summary": summary,
                "touched": touched}
    if not wu.produces:
        return None
    remaining = decide_produces_in_diff(wu, touched, result_block, cfg)[0]
    if not remaining:
        return None
    return {"outcome": "produces_not_in_diff", "remaining": remaining,
            "touched": touched}


_NOT_VERIFIED_NOTE = (
    "\n\nRefused before the verification gates: verification did not run.")


def refuse_deliverable_missing(
    wu: WorkUnit, attempt: int, usage: dict, summary: str,
    touched: list[str], *, cfg: dict, head_before: str, events_path: Path,
    untracked_before, verification_ran: bool, changed: "list[str] | None",
    tree_before: "AttemptStart | None" = None,
) -> "tuple[str, dict]":
    """Settle the tree and build the record of a `deliverable_missing`
    refusal for either call site. Returns ``(note, event)``.

    *changed* is the diff the note lists; *touched* is the event's
    `files_touched`."""
    # Composed BEFORE the reset. The reset rolls the attempt back, so
    # afterwards every declared path reads ABSENT and the note would lose the
    # one distinction it exists to record — which of the declared
    # deliverables the attempt did land (#1412).
    note = format_deliverable_missing_note(wu, summary, changed, attempt,
                                           tree_before=tree_before)
    if not verification_ran:
        note += _NOT_VERIFIED_NOTE
    note, retained = _resolve_guard_refusal_tree(
        cfg, head_before, events_path, untracked_before, note,
        failure_class="guard_refusal", verification_ran=verification_ran,
    )
    event = emit_attempt_outcome(
        wu, attempt, "deliverable_missing", usage,
        failure_class="guard_refusal",
        failure_signature="assert_declared_deliverables",
        failure_excerpt=extract_failure_excerpt(summary),
        files_touched=touched,
        extras={"summary": summary,
                "missing": summary.split(": ", 1)[-1],
                "tree_retained": retained},
    )
    return note, event


def refuse_no_deliverable_files(
    wu: WorkUnit, attempt: int, usage: dict, summary: str,
    touched: list[str], *, cfg: dict, head_before: str, events_path: Path,
    untracked_before, verification_ran: bool, changed: "list[str] | None",
    tree_before: "AttemptStart | None" = None,
) -> "tuple[str, dict]":
    """Settle the tree and build the record of a `no_deliverable_files`
    refusal for either call site. Returns ``(note, event)``."""
    note = summary
    if changed is not None:
        note += ("\n\nPaths this attempt changed:\n"
                 + format_changed_paths(wu, changed, tree_before))
    if not verification_ran:
        note += _NOT_VERIFIED_NOTE
    note, retained = _resolve_guard_refusal_tree(
        cfg, head_before, events_path, untracked_before, note,
        failure_class="guard_refusal", verification_ran=verification_ran,
    )
    event = emit_attempt_outcome(
        wu, attempt, "no_deliverable_files", usage,
        failure_class="guard_refusal",
        failure_signature="assert_implementation_touched_files",
        failure_excerpt=extract_failure_excerpt(summary),
        files_touched=touched,
        extras={"summary": summary, "tree_retained": retained},
    )
    return note, event


def refuse_produces_not_in_diff(
    wu: WorkUnit, attempt: int, usage: dict, remaining: list[str],
    touched: list[str], *, cfg: dict, head_before: str, events_path: Path,
    untracked_before, verification_ran: bool,
    tree_before: "AttemptStart | None" = None,
) -> "tuple[str, str, dict]":
    """Settle the tree and build the record of a `produces_not_in_diff`
    refusal for either call site. Returns ``(summary, note, event)``."""
    summary, note, signature = format_produces_refusal(remaining)
    if not verification_ran:
        note += _NOT_VERIFIED_NOTE
    excerpt = extract_failure_excerpt(note)
    note += ("\n\nPaths this attempt changed:\n"
             + format_changed_paths(wu, touched, tree_before))
    note, retained = _resolve_guard_refusal_tree(
        cfg, head_before, events_path, untracked_before, note,
        failure_class="produces_not_in_diff",
        verification_ran=verification_ran,
    )
    event = emit_attempt_outcome(
        wu, attempt, "produces_not_in_diff", usage,
        failure_class="produces_not_in_diff",
        failure_signature=signature,
        failure_excerpt=excerpt,
        files_touched=touched,
        extras={"summary": summary, "tree_retained": retained},
    )
    return summary, note, event


def apply_produces_amendment(wu: WorkUnit, dropped: list[dict]) -> None:
    """Rewrite *wu*'s `produces:` on disk, dropping *dropped* paths, and
    record why under `produces_dropped:` (FEAT-2026-0114/T01).

    Each entry of *dropped* is `{"path", "reason"}` in the WU's own spelling
    (as `unmatched_produces` returns it). `wu.produces` is synced in memory so
    the rest of this attempt's pass sees the shrunk list too.
    """
    drop_keys = {d["path"].removeprefix("./") for d in dropped}
    kept = [p for p in wu.produces if str(p).removeprefix("./") not in drop_keys]
    lines = (["produces:"] + [f"  - {p}" for p in kept]) if kept else ["produces: []"]
    write_frontmatter_block(wu.file, "produces", lines)
    dropped_lines = ["produces_dropped:"]
    for d in dropped:
        dropped_lines.append(f"  - path: {d['path']}")
        dropped_lines.append(f"    reason: {_yaml_double_quote(d['reason'])}")
    write_frontmatter_block(wu.file, "produces_dropped", dropped_lines)
    wu.produces = kept
    for d in dropped:
        print(f"   produces: {d['path']} dropped — {d['reason'][:120]}")


# --------------------------------------------------------------------------- #
# Post-pass driver-state invariants (FEAT-2026-0017/T01)                      #
# --------------------------------------------------------------------------- #


def assert_terminal_flips_fired(
    wu: WorkUnit,
    feature_dir: Path,
    repo_root: Path,
    head_before: str,
) -> tuple[bool, str]:
    """Post-pass invariant: when a close WU writes verdict=met, the terminal
    state-flips must have materialized.

    Checks (in order):
      - WU frontmatter verdict (re-read from disk); skip if not "met"
      - Terminal gate file's `status: passed`
      - Roadmap row Status column == `done`
      - Roadmap-archive anchor `<a id="<feat_lc>"></a>` present

    head_before is accepted to mirror the assertion-function signature shape;
    this check is pure file-state and does not need it.
    """
    fm, _ = read_frontmatter(wu.file)
    verdict = fm.get("verdict") or None
    if verdict != "met":
        return True, ""

    feature_id = wu.wu_id.rsplit("/", 1)[0]

    _, gates = load_graph(feature_dir)
    if not gates:
        return False, "terminal_gate_not_passed: PLAN.md has no gates"
    terminal_gate = gates[-1]
    gate_path = terminal_gate.file
    if not gate_path.exists():
        return (
            False,
            f"terminal_gate_not_passed: {gate_path.name} absent",
        )
    gate_fm, _ = read_frontmatter(gate_path)
    gate_status = gate_fm.get("status", "")
    if gate_status != "passed":
        return (
            False,
            f"terminal_gate_not_passed: {gate_path.name} status={gate_status!r}",
        )

    if _initiative_without_roadmap_row(feature_dir):
        # No roadmap row or archive anchor by design (#3694); the gate is the
        # whole invariant for an initiative feature.
        return True, ""

    roadmap_path = repo_root / ".specfuse" / "roadmap.md"
    if not roadmap_path.exists():
        return (
            False,
            f"roadmap_row_not_done: roadmap.md absent at {roadmap_path}",
        )
    parsed = _parse_roadmap_row(roadmap_path.read_text(), feature_id)
    if not parsed:
        return (
            False,
            f"roadmap_row_not_done: row for {feature_id} not found in "
            f"{roadmap_path}. /draft-feature writes this row but leaves it "
            f"uncommitted; if it was dropped before dispatch, restore it and "
            f"re-commit. `specfuse run --prepare` folds the row into the "
            f"scaffold commit — dispatch through it so the row survives the "
            f"per-attempt reset.",
        )
    row_status = parsed["columns"].get("Status", "").strip()
    if row_status != "done":
        return False, f"roadmap_row_not_done: status={row_status!r}"

    archive_path = repo_root / ".specfuse" / "roadmap-archive.md"
    feat_id_lower = feature_id.lower()
    anchor = f'<a id="{feat_id_lower}"></a>'
    if not archive_path.exists():
        return (
            False,
            f"archive_anchor_missing: {feat_id_lower} (roadmap-archive.md absent)",
        )
    if anchor not in archive_path.read_text():
        return False, f"archive_anchor_missing: {feat_id_lower}"
    return True, ""


def assert_learnings_staged_under_auto(
    wu: WorkUnit, feature_dir: Path, repo_root: Path, head_before: str,
) -> tuple[bool, str]:
    """Under `autonomy_default: auto`, a closing WU must not land lessons in
    `.specfuse/LEARNINGS.md` directly (FEAT-2026-0053/T09).

    `.specfuse/LEARNINGS.md` is loaded into planning context for every future
    feature; under `auto` no human reads the gate before that generalisation
    compounds. So a closing WU's promoted lessons stage to
    `LEARNINGS_PENDING_FILENAME` in the feature dir instead, and a human
    promotes them at PR review. Under `review` and `supervised` this
    invariant is inert — a human already read the gate, so `LEARNINGS.md`
    lands straight, as it always has.

    Returns (True, "") when `autonomy_default != "auto"`, or when the diff
    between `head_before` and `HEAD` does not touch `LEARNINGS_PATH`.
    """
    feat_fm, _ = load_graph(feature_dir)
    if not learnings_staging_is_required(feat_fm.get("autonomy_default")):
        return True, ""
    proc = subprocess.run(
        ["git", "diff", "--name-only", head_before, "HEAD"],
        capture_output=True, text=True, check=False,
    )
    if LEARNINGS_PATH in proc.stdout.splitlines():
        return (
            False,
            f"learnings_not_staged: {wu.wu_id} ({wu.type}) modified "
            f"{LEARNINGS_PATH} under autonomy_default=auto — stage lessons "
            f"in {LEARNINGS_PENDING_FILENAME} in the feature directory "
            f"instead; a human promotes it at PR review",
        )
    return True, ""


POST_PASS_INVARIANTS_BY_TYPE: dict[str, list] = {
    "close": [
        assert_terminal_flips_fired,
        assert_learnings_staged_under_auto,
    ],
    "close-intermediate": [assert_learnings_staged_under_auto],
}


def verify_post_pass_invariants(
    wu: WorkUnit,
    feature_dir: Path,
    repo_root: Path,
    head_before: str,
) -> tuple[bool, str]:
    """Dispatch the type-keyed post-pass invariant guard (FEAT-2026-0017/T01).

    Returns (True, "") when the WU type has no invariants or all pass. On the
    first failure returns (False, reason).

    Distinct from `assert_closing_deliverables`: that guard fires immediately
    after squash and checks the WU's own ceremony deliverables (retrospective,
    learnings, etc.). This guard fires after the gate-boundary
    `fire_terminal_flips` invocation and checks that driver-side state
    transitions actually materialized — independent of the agent's RESULT.

    Defends against the FEAT-2026-0015/T06 wiring-race surface: a close WU
    passed cleanly with `verdict: met` but `fire_terminal_flips` was never
    invoked because the in-memory `wu.verdict` snapshot (loaded BEFORE
    dispatch by `load_wu`) shadowed the agent's just-written frontmatter
    value. The re-read fix landed in PR #11 (commit 7f403bf); this guard is
    the canary against re-introducing that or any equivalent close-path race.
    """
    invariants = POST_PASS_INVARIANTS_BY_TYPE.get(wu.type, [])
    if not invariants:
        return True, ""
    for fn in invariants:
        ok, reason = fn(wu, feature_dir, repo_root, head_before)
        if not ok:
            return False, reason
    return True, ""


# --------------------------------------------------------------------------- #
# The loop                                                                    #
# --------------------------------------------------------------------------- #


def ready(units: list[WorkUnit], done_ids: set[str]) -> list[WorkUnit]:
    # P5's frontier; one copy in stop_rules (FEAT-LOOP-2026-0262/T05).
    return stop_rules.ready_units(units, done_ids)


# --------------------------------------------------------------------------- #
# Unit waits (FEAT-LOOP-2026-0263)                                            #
# --------------------------------------------------------------------------- #

# Return code of a run that stops only because every unit that could still
# run is `waiting` (a time or a check): nothing is wrong and nobody is needed.
# Distinct from 1 (a person), 2 (unarmed drafts) and 3 (driver restart).
EXIT_WAITING = 4


def _now() -> "dt.datetime":
    """The wait clock. Tests patch this; nothing else reads the time for a
    unit's wait."""
    return dt.datetime.now(dt.timezone.utc)


def wait_not_before(wu: "WorkUnit") -> "dt.datetime | None":
    """The unit's `waits.not_before` as an aware datetime; None when it has no
    wait on a time, or the value does not parse (lint reports that)."""
    raw = (wu.waits or {}).get("not_before")
    if raw is None:
        return None
    try:
        moment = dt.datetime.fromisoformat(str(raw).strip())
    except ValueError:
        return None
    if moment.tzinfo is None:
        return None
    return moment


def wait_satisfied(wu: "WorkUnit", now: "dt.datetime") -> bool:
    """True when the time part of the unit's `waits:` no longer holds it back
    at `now`. A `check` is a separate question: see `apply_waits`."""
    not_before = wait_not_before(wu)
    return not_before is None or now >= not_before


#: How long a wait check may run when its `wait_checks:` entry names no
#: `timeout_seconds`, and how often one runs when the unit names no `every`.
WAIT_CHECK_TIMEOUT_SECONDS = 300
WAIT_CHECK_EVERY_MINUTES = 15


#: How much of a wait check's output the `wait_check_ran` event keeps.
WAIT_CHECK_TAIL_CHARS = 2000

#: The tail of the output (stdout and stderr together) of the wait check
#: `_run_wait_check` ran last. `apply_waits` clears it before each check and
#: reads it after; a replacement runner that never sets it leaves it empty.
_wait_check_output = ""


def _run_wait_check(command: str, cwd: "Path", timeout: float) -> int:
    """Run a wait check's command through the shell from `cwd`; return its exit
    code, leaving the tail of its output in `_wait_check_output`. Raises
    `subprocess.TimeoutExpired` after killing the whole process group. Tests
    replace this; nothing else runs a wait check."""
    global _wait_check_output
    _wait_check_output = ""
    with tempfile.TemporaryFile() as sink:
        try:
            return _run_wait_check_into(command, cwd, timeout, sink)
        finally:
            _wait_check_output = _tail_of(sink, WAIT_CHECK_TAIL_CHARS)


def _tail_of(sink, chars: int) -> str:
    """The last `chars` characters of what was written to the open file `sink`."""
    try:
        size = sink.seek(0, os.SEEK_END)
        sink.seek(max(0, size - 4 * chars))
        text = sink.read().decode("utf-8", errors="replace")
    except (OSError, ValueError):
        return ""
    return text[-chars:]


def _run_wait_check_into(command: str, cwd: "Path", timeout: float,
                         sink) -> int:
    kwargs = (
        {"creationflags": getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0x200)}
        if sys.platform == "win32" else {"start_new_session": True})
    argv, shell = command, True  # nosec B604 — the project's own verification.yml
    if sys.platform == "win32":
        bash = resolve_bash()
        if not bash:
            return 127
        argv, shell = [bash, "-c", command], False
    proc = subprocess.Popen(  # nosec B602
        argv, shell=shell, cwd=str(cwd), stdin=subprocess.DEVNULL,
        stdout=sink, stderr=subprocess.STDOUT,
        env=child_env_without_pin_marker(), **kwargs)
    try:
        return proc.wait(timeout=timeout)
    except subprocess.TimeoutExpired:
        if sys.platform == "win32":
            subprocess.run(["taskkill", "/T", "/F", "/PID", str(proc.pid)],
                           capture_output=True, check=False)
        else:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
            except (ProcessLookupError, PermissionError):
                proc.kill()
        proc.wait()
        raise


def wait_check_entry(cfg: "dict | None", name: str) -> "dict | None":
    """The `wait_checks:` entry called `name` in `verification.yml`'s config, or
    None. The command comes from here only, never from a unit."""
    for entry in (cfg or {}).get("wait_checks") or []:
        if isinstance(entry, dict) and str(entry.get("name", "")) == name \
                and entry.get("command"):
            return entry
    return None


def _positive_int(value, default: int) -> int:
    try:
        number = int(str(value).strip())
    except (TypeError, ValueError):
        return default
    return number if number >= 1 else default


def _parse_moment(raw: str) -> "dt.datetime | None":
    try:
        moment = dt.datetime.fromisoformat(str(raw).strip())
    except ValueError:
        return None
    return moment if moment.tzinfo is not None else None


def wait_waits_on(waits: "dict | None") -> dict:
    """What a unit's `waits:` waits on, for STATUS.json and the events:
    `{"not_before": <ISO-8601>, "check": <name>}` with only the keys it has."""
    out: dict = {}
    raw = (waits or {}).get("not_before")
    if raw is not None:
        try:
            moment = dt.datetime.fromisoformat(str(raw).strip())
        except ValueError:
            moment = None
        out["not_before"] = (moment.isoformat() if moment is not None
                             else str(raw).strip())
    check = str((waits or {}).get("check") or "").strip()
    if check:
        out["check"] = check
    return out


def wait_resume_at(wu, now: "dt.datetime") -> str:
    """When the driver will next look at `wu`'s wait: the next tick when there
    is one ahead of `now`, else `now` (a check is due, or its time has come).
    `wu` needs `waits` and `wait_checked_at`."""
    tick = next_wait_tick([wu], now)
    return (tick or now).isoformat()


def apply_waits(units: "list[WorkUnit]", done_ids: "set[str]", backend,
                now: "dt.datetime", dry_run: bool = False,
                cfg: "dict | None" = None,
                emit=None) -> "list[WorkUnit]":
    """Park and resume units whose dependencies are done and that carry
    `waits:`. An unsatisfied wait sets the unit `waiting` (with `waiting_since`
    the first time); a satisfied one returns a `waiting` unit to `pending`,
    leaving `waiting_since` as written. Returns the units whose file changed.
    A dry run changes memory only and runs no check.

    `emit(event_type, wu, payload)`, when given, is called as `unit_waiting`
    (a unit parked), `wait_check_ran` (a check ran) and `unit_wait_satisfied`
    (a waiting unit's wait is over, or its check passed); never on a dry run.

    A `waits.check` names an entry of `cfg`'s `wait_checks:`. Once `not_before`
    (if any) has passed, the entry's command runs (`_run_wait_check`) no more
    often than every `every` minutes, counted from `wait_checked_at`; exit 0
    satisfies the wait, any other exit or a timeout does not. A name `cfg` does
    not list blocks the unit `blocked_human` and says which name."""
    global _wait_check_output
    changed: "list[WorkUnit]" = []

    def _set(wu, key, value):
        if dry_run:
            setattr(wu, key, value)
        else:
            backend.set_wu(wu, key, value)

    def _note(wu):
        if wu not in changed:
            changed.append(wu)

    def _emit(event_type, wu, payload):
        if emit is not None and not dry_run:
            emit(event_type, wu, payload)

    for wu in units:
        if not wu.waits or wu.status not in (*stop_rules.DISPATCHABLE,
                                             stop_rules.WAITING):
            continue
        if not all(d in done_ids for d in wu.depends_on):
            continue
        was_waiting = wu.status == stop_rules.WAITING
        check_passed = False
        satisfied = wait_satisfied(wu, now)
        check = str(wu.waits.get("check") or "").strip()
        if satisfied and check:
            entry = wait_check_entry(cfg, check)
            if entry is None:
                _set(wu, "status", "blocked_human")
                _note(wu)
                print(f"   WAIT BLOCKED — {wu.wu_id} waits on check "
                      f"`{check}`, which is not in `wait_checks:` of "
                      f".specfuse/verification.yml. Add it there (or fix "
                      f"the unit's `waits.check`), then re-run.")
                continue
            last = _parse_moment(wu.wait_checked_at)
            every = _positive_int(wu.waits.get("every"),
                                  WAIT_CHECK_EVERY_MINUTES)
            satisfied = False
            if not dry_run and (
                    last is None
                    or now >= last + dt.timedelta(minutes=every)):
                timeout = _positive_int(entry.get("timeout_seconds"),
                                        WAIT_CHECK_TIMEOUT_SECONDS)
                _wait_check_output = ""
                started = time.monotonic()
                timed_out = False
                try:
                    exit_code = _run_wait_check(
                        str(entry["command"]), REPO_ROOT.resolve(), timeout)
                except subprocess.TimeoutExpired:
                    exit_code, timed_out = None, True
                except OSError:
                    exit_code = None
                _emit("wait_check_ran", wu, {
                    "check": check,
                    "exit_code": exit_code,
                    "timed_out": timed_out,
                    "duration_seconds": round(time.monotonic() - started, 3),
                    "output_tail": _wait_check_output[-WAIT_CHECK_TAIL_CHARS:],
                })
                _set(wu, "wait_checked_at", now.isoformat())
                _set(wu, "wait_check_exit",
                     "timeout" if exit_code is None else str(exit_code))
                _note(wu)
                satisfied = check_passed = exit_code == 0
        if satisfied:
            if wu.status == stop_rules.WAITING:
                _set(wu, "status", "pending")
                _note(wu)
            if was_waiting or check_passed:
                _emit("unit_wait_satisfied", wu, {
                    "waits_on": wait_waits_on(wu.waits)})
        elif wu.status != stop_rules.WAITING:
            if not wu.waiting_since:
                _set(wu, "waiting_since", now.isoformat())
            _set(wu, "status", stop_rules.WAITING)
            _note(wu)
            _emit("unit_waiting", wu, {
                "waits_on": wait_waits_on(wu.waits),
                "resume_at": wait_resume_at(wu, now)})
    return changed


def format_waiting_halt(waiting: "list[WorkUnit]", gate_number: int,
                        resume_command: str) -> str:
    """What a run that ends at return code 4 prints: what is awaited, until
    when, and how to resume."""
    lines = [f"\nGate {gate_number} is waiting, not stuck: no unit can run "
             f"until a wait is over. Nobody needs to act."]
    for wu in waiting:
        until = wait_not_before(wu)
        lines.append(f"  - {wu.wu_id} waits until "
                     f"{until.isoformat() if until else '(a check)'}")
    lines.append(f"Run again later to resume: {resume_command}")
    return "\n".join(lines)


#: How long a unit may stay `waiting` before it becomes a person's problem
#: when its `waits:` names no `give_up_after`.
WAIT_GIVE_UP_DEFAULT = "7d"

#: Default `--wait-limit`: the longest a run sleeps for one tick.
WAIT_LIMIT_DEFAULT = "60m"

HALT_REASON_WAIT_GAVE_UP = "wait_gave_up"

#: Sleeps between wait ticks. Tests replace this; nothing else sleeps for a wait.
_wait_sleep = time.sleep


def parse_wait_limit(value: str) -> int:
    """`--wait-limit` as seconds: `<integer><unit>` (s/m/h/d) or a bare `0`
    (never sleep). Raises ValueError naming the value otherwise."""
    if str(value).strip() == "0":
        return 0
    from specfuse.monitor.durations import parse_duration_seconds
    return parse_duration_seconds(str(value).strip(), "--wait-limit")


def wait_give_up_seconds(wu: "WorkUnit") -> int:
    """The unit's `give_up_after` in seconds; the default when absent or
    invalid (lint reports an invalid one)."""
    from specfuse.monitor.durations import parse_duration_seconds
    raw = (wu.waits or {}).get("give_up_after")
    for candidate in (raw, WAIT_GIVE_UP_DEFAULT):
        if candidate is None:
            continue
        try:
            return parse_duration_seconds(str(candidate).strip(),
                                          "give_up_after")
        except ValueError:
            continue
    return 7 * 86400


def wait_given_up(wu: "WorkUnit", now: "dt.datetime") -> bool:
    """True when `wu` has been `waiting` for longer than its `give_up_after`."""
    if wu.status != stop_rules.WAITING:
        return False
    since = _parse_moment(wu.waiting_since)
    if since is None:
        return False
    return (now - since).total_seconds() > wait_give_up_seconds(wu)


def next_wait_tick(waiting: "list[WorkUnit]",
                   now: "dt.datetime") -> "dt.datetime | None":
    """The earliest moment a waiting unit's wait is worth looking at again: its
    `not_before` when that is ahead, else (a check, `not_before` past) the last
    check's time plus `every`. None when no unit has a tick ahead of `now`."""
    ticks = []
    for wu in waiting:
        not_before = wait_not_before(wu)
        if not_before is not None and not_before > now:
            ticks.append(not_before)
            continue
        if not (wu.waits or {}).get("check"):
            continue
        last = _parse_moment(wu.wait_checked_at)
        if last is None:
            continue
        every = _positive_int(wu.waits.get("every"), WAIT_CHECK_EVERY_MINUTES)
        due = last + dt.timedelta(minutes=every)
        if due > now:
            ticks.append(due)
    return min(ticks) if ticks else None


def format_wait_given_up_brief(wu: "WorkUnit", gate_number: int,
                               remaining_wu_ids: list, resume_command: str,
                               now: "dt.datetime") -> str:
    """The brief for a unit whose wait outlived `give_up_after`: what it
    waited on, for how long, and the last check's exit and time."""
    waits = wu.waits or {}
    awaited = []
    not_before = wait_not_before(wu)
    if not_before is not None:
        awaited.append(f"a time ({not_before.isoformat()})")
    check = str(waits.get("check") or "").strip()
    if check:
        awaited.append(f"the check `{check}`")
    awaited_text = " and ".join(awaited) or "its `waits:`"
    since = _parse_moment(wu.waiting_since)
    if check:
        if wu.wait_checked_at:
            last = (f"The last check ran at {wu.wait_checked_at} and "
                    + ("timed out" if wu.wait_check_exit == "timeout"
                       else f"exited {wu.wait_check_exit or 'with no recorded code'}")
                    + ".")
        else:
            last = "The check never ran."
    else:
        last = "No check was configured."
    give_up = waits.get("give_up_after") or WAIT_GIVE_UP_DEFAULT
    remaining = ", ".join(remaining_wu_ids) if remaining_wu_ids else "(none)"
    lines = [
        f"WAIT GAVE UP — {wu.wu_id} ({wu.title})",
        "",
        f"{wu.wu_id} has waited on {awaited_text} since "
        f"{since.isoformat() if since else wu.waiting_since or '(unknown)'}, "
        f"longer than its `give_up_after` ({give_up}); it is now "
        f"`blocked_human`. Gate {gate_number} is open.",
        last,
        f"Work units still waiting behind it: {remaining}.",
        "",
        "Options:",
        "1. Look into why the wait never ended, then re-arm the unit "
        "(`/unblock-wu`): its clock starts again. Pros: the run resumes by "
        "itself. Cons: it waits again.",
        "2. Abandon the unit (`/unblock-wu`, choose abandon). Pros: the rest "
        "of the gate proceeds. Cons: anything depending on it is stranded.",
        "Recommended: option 1, after checking what the wait expected.",
        "",
        f"Resume after re-arming:\n  {resume_command}",
    ]
    return "\n".join(lines)


def halt_for_wait_given_up(wu: "WorkUnit", backend: "Backend",
                           gate_number: int, feature_id: str,
                           events_path: Path, remaining_wu_ids: list,
                           resume_command: str, now: "dt.datetime") -> int:
    """Run-loop halt: a wait outlived `give_up_after`. Sets the unit
    `blocked_human` (clearing `waiting_since`, so re-arming starts a fresh
    clock), emits the same `human_escalation` a human unit does, prints the
    brief and returns 1."""
    message = format_wait_given_up_brief(
        wu, gate_number, remaining_wu_ids, resume_command, now)
    backend.set_wu(wu, "status", "blocked_human")
    backend.set_wu(wu, "waiting_since", "")
    flush_events(events_path, [build_event(
        "human_escalation", wu.wu_id, {
            "reason": HALT_REASON_WAIT_GAVE_UP,
            "gate": gate_number,
            "remaining_wu_ids": remaining_wu_ids,
            "resume_command": resume_command,
            "message": message,
        })])
    commit_bookkeeping(
        [wu.file, events_path],
        f"chore(loop): gate {gate_number} halted, wait gave up "
        f"({wu.wu_id})\n\nFeature: {feature_id}",
    )
    print(f"\n{message}")
    return 1


def reset_interrupted_units(units: "list[WorkUnit]", backend) -> "list[WorkUnit]":
    """Return every `in_progress` unit to `pending` with `attempts: 0` (#3602).

    A unit is `in_progress` only while a driver is running it, and a driver
    killed mid-attempt never moves it to an outcome. Call this only while
    holding the working tree's `.specfuse/.loop.lock`: then no other driver in
    this tree can be running the unit, so the status is provably orphaned and
    resetting it is the recovery `describe_stranded_units` used to ask the
    operator to make by hand. The killed attempt does not count: the attempt
    loop numbers a fresh dispatch from 1. `blocked_human` is a deliberate stop
    and is never touched here.
    """
    reset = []
    for wu in units:
        if wu.status == "in_progress":
            backend.set_wu(wu, "status", "pending")
            backend.set_wu(wu, "attempts", 0)
            reset.append(wu)
    return reset


def describe_stranded_units(
    stranded: "list[WorkUnit]", *, gate_number: int,
    abandoned_ids: "set[str] | None" = None,
) -> str:
    """Explain why a gate halted, naming the cause that applies (#3323).

    The halt used to print one sentence for every non-`done`, non-`abandoned`
    unit — "This usually means one of their dependencies was abandoned" — with
    a single special case for a `human`-type unit at `blocked_human`
    (FEAT-2026-0085/T04). Reported from a real run whose feature had no
    abandoned unit at all: the operator was sent to inspect a dependency graph
    that was correct, for a cause that did not apply.

    Three causes, and they are not interchangeable:

    * a non-`human` unit at `blocked_human` escalated and is waiting on a
      re-arm — the reason is stamped in its frontmatter and belongs in the
      message;
    * a unit left `in_progress` was interrupted mid-attempt (a killed driver
      leaves it there), and needs resetting rather than diagnosing;
    * a `pending` unit whose dependency really was abandoned is the original
      message, kept verbatim for the one case it was right about.

    Everything else `pending` is *downstream* of one of those. It is attributed
    to the unit blocking it rather than listed as its own problem — a list of
    six ids, five of which are merely waiting, is what made the original
    message hard to act on.

    `escalation_reason` is re-read from frontmatter rather than taken from the
    `WorkUnit`: the driver stamps it via `backend.set_wu` at escalation time
    and the in-memory object predates that write.
    """
    abandoned_ids = abandoned_ids or set()
    blocked, interrupted, waiting_on_abandoned, other = [], [], [], []
    waiting = [wu for wu in stranded if wu.status == "waiting"]
    for wu in stranded:
        if wu.status == "waiting":
            continue  # named as waiting below, not as a problem
        if wu.status == "blocked_human":
            blocked.append(wu)
        elif wu.status == "in_progress":
            interrupted.append(wu)
        elif any(d in abandoned_ids for d in (wu.depends_on or [])):
            waiting_on_abandoned.append(wu)
        else:
            other.append(wu)

    cause_ids = {wu.wu_id for wu in blocked + interrupted
                 + waiting_on_abandoned + waiting}
    lines = [f"\nGate {gate_number} halted: {len(stranded)} work unit(s) "
             f"never became ready."]

    # A unit waiting on a time or a check is not a fault (FEAT-LOOP-2026-0263):
    # name it and what sits behind it as waiting, and ask nobody to act.
    for wu in waiting:
        lines.append(
            f"\n  {wu.wu_id} is waiting on a time or a check; nothing is "
            f"wrong. A later run resumes it once its wait is over.")
        lines.append(_downstream_line(wu.wu_id, other, cause_ids))

    for wu in blocked:
        reason = ""
        try:
            fm, _ = read_frontmatter(wu.file)
            reason = fm.get("escalation_reason") or ""
        except OSError:
            pass
        detail = f" ({reason})" if reason else ""
        lines.append(
            f"\n  {wu.wu_id} is blocked_human{detail}. Fix the cause, then "
            f"re-arm it with /unblock-wu and re-run.")
        lines.append(_downstream_line(wu.wu_id, other, cause_ids))

    for wu in interrupted:
        lines.append(
            f"\n  {wu.wu_id} was left in_progress by an interrupted run — a "
            f"driver killed mid-attempt does not move it to an outcome. A run "
            f"without --dry-run resets it to pending and dispatches it.")
        lines.append(_downstream_line(wu.wu_id, other, cause_ids))

    if waiting_on_abandoned:
        ids = ", ".join(wu.wu_id for wu in waiting_on_abandoned)
        blockers = ", ".join(sorted(abandoned_ids))
        lines.append(
            f"\n  {ids} depend on an abandoned unit ({blockers}); abandoning a "
            f"WU strands anything that still depends on it. Fix PLAN.md's "
            f"dependency graph (or un-abandon the blocking WU) and re-run.")

    unattributed = [wu for wu in other
                    if not any(d in cause_ids for d in (wu.depends_on or []))]
    if unattributed and not (blocked or interrupted or waiting_on_abandoned
                             or waiting):
        ids = ", ".join(wu.wu_id for wu in unattributed)
        lines.append(
            f"\n  {ids} never became ready and no blocked, interrupted or "
            f"abandoned dependency explains it. Check PLAN.md's dependency "
            f"graph.")

    return "".join(line for line in lines if line)


def _downstream_line(cause_id: str, others: "list[WorkUnit]",
                     cause_ids: "set[str]") -> str:
    """The units waiting behind *cause_id*, named as waiting rather than broken."""
    behind = [wu.wu_id for wu in others
              if cause_id in (wu.depends_on or [])]
    if not behind:
        return ""
    return f"\n      Waiting behind it: {', '.join(behind)}."



def refusal_history_repeats(refusal_history: "list[tuple[str, list]]") -> bool:
    """#597's halt condition on the newest two guard refusals."""
    return len(refusal_history) >= 2 and detect_deterministic_refusal_repeat(
        refusal_history[-1][0], refusal_history[-2][0],
        refusal_history[-1][1],
        prior_files_touched=refusal_history[-2][1])


def replan_before_last_attempt(
    wu: WorkUnit, attempt: int, *, wu_max_attempts: int,
    replan_history: list[dict], attempt_notes: list, cum_usage: dict,
    attempts_usage: list, attempt_outcomes: list, wu_events: list,
    replanned_this_wu: bool, backend, work_dir: Path, feature_dir: Path,
    events_path: Path, units: list, done_ids, gate, feature_id: str,
) -> "tuple[str | None, WorkUnit]":
    """Re-plan ahead of a unit's last permitted attempt (FEAT-2026-0104/T02).

    Returns ``(status, wu)``: status is "blocked" when the re-plan escalated,
    "replanned" when the body was rewritten (*wu* is then the reloaded unit),
    and None when the trigger does not apply. Shared by `run()`'s
    failed-verification path and its early deliverable refusals
    (FEAT-LOOP-2026-0251), which otherwise never reach the trigger.
    """
    if should_replan_instead_of_retry(wu, attempt, wu_max_attempts):
        try:
            replan_result = run_replan_turn(wu, replan_history)
        except ReplanUnchangedError:
            note_paths = persist_attempt_notes(
                work_dir, wu.wu_id, attempt_notes)
            backend.set_wu(wu, "status", "blocked_human")
            backend.set_wu(wu, "attempts", attempt)
            backend.set_wu(wu, "escalation_reason",
                           "replan_unchanged_body")
            write_cost_to_wu(backend, wu, cum_usage)
            _unchanged_message = escalate_unit(
                wu, gate.number, sorted(done_ids),
                [w.wu_id for w in units
                 if w.wu_id != wu.wu_id
                 and w.status not in (DONE, "abandoned")],
                "replan_unchanged_body",
                resume_command_for(feature_id),
                wu_max_attempts, attempt_outcomes,
                replanned_this_wu,
            )
            wu_events.append(build_event(
                "human_escalation", wu.wu_id, {
                    "reason": "replan_unchanged_body",
                    "attempts": attempt,
                    "attempts_usage": attempts_usage,
                    "message": _unchanged_message,
                }))
            flush_events(events_path, wu_events)
            _progress_path = record_progress_entry(
                feature_dir, wu, attempt, "replan_unchanged_body")
            commit_bookkeeping(
                [wu.file, events_path, _progress_path, *note_paths],
                f"chore(loop): {wu.wu_id} blocked_human "
                f"(replan_unchanged_body, attempt {attempt})"
                f"\n\nFeature: {wu.wu_id}",
            )
            print(f"   BLOCKED — re-plan turn at attempt "
                  f"{attempt}/{wu_max_attempts} returned a "
                  f"body identical to its input; refusing to "
                  f"dispatch an attempt that cannot differ "
                  f"from the one before it")
            return "blocked", wu
        # The dispatched session's transcript IS the rewrite
        # (T03): fold it into this unit's own attempt-note
        # record so it rides with the evidence any later
        # escalation for this unit persists to disk.
        attempt_notes.append((
            attempt,
            "## Re-plan turn transcript\n\n"
            + replan_result["transcript"]
        ))
        require_tree_intact(wu.file)
        write_wu_body(wu.file, replan_result["body"])
        wu = reload_unit_after_replan(units, feature_dir, wu)
        # gate_eval.py's evaluate_auto_close reads this as
        # check 2 (a WU that needed a re-plan disqualifies
        # its gate from auto-close) — the consumer predates
        # this emitter by two years (FEAT-2026-0018/T02).
        wu_events.append(build_event("replan", wu.wu_id, {
            "attempt": attempt,
            "max_attempts": wu_max_attempts,
        }))
        print(f"   RE-PLANNED {wu.wu_id} after attempt "
              f"{attempt}/{wu_max_attempts} — next dispatch "
              f"uses a rewritten body")
        return "replanned", wu
    return None, wu


def progress_outlook_inputs(feature_dir: Path) -> dict:
    """What `progress` needs to say where a run entered now stops: the plan
    graph and units as they are on disk now, the arm predicate for the entered
    gate, and its budget and spend. Gathers; every decision is `stop_rules`'."""
    feat_fm, gates = load_graph(feature_dir)
    units_by_gate: dict = {}
    done_ids: set = set()
    for g in gates:
        rows = []
        for ref in g.refs:
            path = feature_dir / ref["file"]
            fm = read_frontmatter(path)[0] if path.is_file() else {}
            row = {"id": ref["id"], "status": fm.get("status", "pending"),
                   "type": fm.get("type", "implementation"),
                   "depends_on": list(ref.get("depends_on", []) or [])}
            waits = fm.get("waits")
            if row["status"] == stop_rules.WAITING and isinstance(waits, dict):
                row["waits_on"] = wait_waits_on(waits)
                row["resume_at"] = wait_resume_at(
                    types.SimpleNamespace(
                        waits=waits,
                        wait_checked_at=str(
                            fm.get("wait_checked_at", "") or "").strip()),
                    _now())
            rows.append(row)
            if row["status"] == DONE:
                done_ids.add(row["id"])
        units_by_gate[g.number] = rows
    inputs = {"gates": gates, "units_by_gate": units_by_gate,
              "plan_fm": feat_fm, "done_ids": done_ids}
    entered = stop_rules.select_gate(gates)
    if entered is None:
        return inputs
    inputs["entered_gate"] = entered.number
    feature_id = feat_fm.get("feature_id", feature_dir.name)
    # The arm predicate reads the tree, for the gate after the entered one.
    following = next((g for g in gates if g.number > entered.number), None)
    inputs["next_gate_drafted"] = bool(
        following is not None and any(
            row["status"] == "draft"
            for row in units_by_gate.get(following.number, [])))
    inputs["arm_payload"] = build_arm_predicate_event(
        feature_dir, feature_id, entered.number)["payload"]
    try:
        budget = gate_budget_usd(entered.file)
        inputs["budget_usd"] = budget
        if budget is not None:
            inputs["spent_usd"] = gate_spent_usd(
                feat_fm, {"file": entered.file.name,
                          "work_units": entered.refs}, feature_dir)
    except (TypeError, OSError):
        inputs["budget_usd"] = None
    return inputs


def _latest_green_result_ref(
    events_path: Path, event_type: str, gate_number: int, tree: str,
    gate_set: str,
) -> "dict | None":
    """`{event_type, timestamp}` of the latest *event_type* event in this
    feature's log for the same gate, tree and gate set with `ok: true`, else
    None (FEAT-LOOP-2026-0266/T03). A reuse event names this so a reader can
    follow a skipped run back to the run it stands for."""
    try:
        lines = events_path.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    for line in reversed(lines):
        try:
            evt = json.loads(line)
        except ValueError:
            continue
        if not isinstance(evt, dict) or evt.get("event_type") != event_type:
            continue
        payload = evt.get("payload")
        if (isinstance(payload, dict) and payload.get("ok") is True
                and payload.get("gate") == gate_number
                and payload.get("tree") == tree
                and payload.get("gate_set") == gate_set):
            return {"event_type": event_type,
                    "timestamp": evt.get("timestamp")}
    return None


def pre_close_verification(
    wu, gate, feature_dir: Path, feature_id: str, events_path: Path,
    backend, cfg: dict, print_batch_summary=None,
) -> "int | None":
    """The seat before a gate's closing unit (FEAT-LOOP-2026-0266/T01): repair
    the criteria record, run the once-per-gate broad run and, for a terminal
    `close`, the `tier: close` suite.

    Lifted out of `run()` unchanged so the oracle's re-close cases can call it
    directly. Returns None to proceed, or the exit code `run()` must return
    after the gate was halted for the operator.
    """
    if print_batch_summary is None:
        def print_batch_summary() -> None:
            return None
    # A re-armed close (#3508): repair the criteria record a
    # superseded attempt left (#3279) BEFORE the broad run
    # measures the tree. Repairing only at dispatch deadlocks —
    # the broad run's corpus close-l sweep rejects that very
    # mismatch, so dispatch is never reached.
    _precreate_criteria_state_stub(feature_dir, gate.number, wu.attempts)
    _criteria_path = feature_dir / criteria_state.criteria_filename(gate.number)
    _broad_bookkeeping = [gate.file, events_path] + (
        [_criteria_path] if _criteria_path.is_file() else [])
    _broad_t0 = time.monotonic()
    with set_run_activity("broad_run"):
        _broad_ok, _broad_failing, _broad_ran = gate_broad_run_check(
            gate.file, feature_dir, cfg)
    _broad_duration = round(time.monotonic() - _broad_t0, 3)
    _broad_tree = _reuse_tree_key() or "unresolvable"
    _broad_set = _reuse_gate_set_digest(cfg, "broad")
    _broad_events = []
    if not _broad_ran:
        # A skip says which run it stands for (FEAT-LOOP-2026-0266/T03).
        _broad_rec = read_gate_broad_run(gate.file) or {}
        _broad_events.append(build_event(
            "broad_run_reused", feature_id, {
                "gate": gate.number,
                "tree": _broad_tree,
                "gate_set": _broad_set,
                "ran_at": _broad_rec.get("ran_at"),
                "reused_event": _latest_green_result_ref(
                    events_path, "broad_run_result", gate.number,
                    _broad_tree, _broad_set),
            }))
    if _broad_ran:
        # Emitted once per actual run (never on a dedup skip)
        # regardless of outcome — the per-probe record,
        # mirroring baseline_attribution's own "emit on fresh
        # probe" shape (T01).
        _broad_events.append(build_event(
            "broad_run_result", feature_id, {
                "gate": gate.number,
                "tree": _broad_tree,
                "gate_set": _broad_set,
                "ok": _broad_ok,
                "failing": [
                    {k: v for k, v in g.items()
                     if k != "could_not_run"}
                    for g in _broad_failing],
                "duration_seconds": _broad_duration,
            }))
        _broad_events.extend(
            build_phase_gate_events("broad", feature_id))
    if not _broad_ok:
        backend.set_gate(gate, "awaiting_review")
        _broad_cnr = next(
            (g["could_not_run"] for g in _broad_failing
             if g.get("could_not_run")), None)
        if _broad_cnr is not None:
            # The environment refused a gate: say so, not
            # "the gate is red" (FEAT-LOOP-2026-0267/T03).
            escalation_message = format_could_not_run_brief(
                wu, _broad_cnr,
                resume_command_for(feature_id))
            _broad_events.append(build_event(
                "human_escalation", feature_id, {
                    "reason": "could_not_run",
                    "gate": gate.number,
                    "failing_gate": _broad_cnr["gate"],
                    "marker": _broad_cnr["marker"],
                    "failure_class":
                        _broad_cnr["failure_class"],
                    "failing_gates": [
                        {k: v for k, v in g.items()
                         if k != "could_not_run"}
                        for g in _broad_failing],
                    "message": escalation_message,
                    "tree": _broad_tree,
                }))
        else:
            escalation_message = format_broad_run_failure(
                gate.number, _broad_failing, _broad_tree)
            _broad_events.append(build_event(
                "human_escalation", feature_id, {
                    "reason": "broad_run_gate_failure",
                    "gate": gate.number,
                    "failing_gates": _broad_failing,
                    "message": escalation_message,
                    "tree": _broad_tree,
                }))
        _broad_events.append(build_arm_predicate_event(
            feature_dir, feature_id, gate.number))
        flush_events(events_path, _broad_events)
        commit_bookkeeping(
            _broad_bookkeeping,
            f"chore(loop): gate {gate.number} broad run "
            f"failed — awaiting_review\n\nFeature: {feature_id}",
        )
        print(f"\n{escalation_message}")
        print_batch_summary()
        return 1
    elif _broad_ran:
        flush_events(events_path, _broad_events)
        commit_bookkeeping(
            _broad_bookkeeping,
            f"chore(loop): gate {gate.number} broad run "
            f"clean\n\nFeature: {feature_id}",
        )
    elif _broad_events:
        flush_events(events_path, _broad_events)
        commit_bookkeeping(
            _broad_bookkeeping,
            f"chore(loop): gate {gate.number} broad run "
            f"reused\n\nFeature: {feature_id}",
        )

    if wu.type != "close":
        return None
    # `tier: close` suite (decisions 1, 16): only a terminal `close`, once per
    # tree, after the broad run and before the close is auto-closed or
    # dispatched. No `tier: close` gate declared means no block and no event.
    if not resolve_gate_tiers(cfg.get("code") or [], "close"):
        return None
    _cs_bookkeeping = [gate.file, events_path]
    _cs_t0 = time.monotonic()
    with set_run_activity("close_suite"):
        _cs_ok, _cs_failing, _cs_ran = gate_close_suite_check(
            gate.file, feature_dir, cfg)
    _cs_duration = round(time.monotonic() - _cs_t0, 3)
    _cs_tree = _reuse_tree_key() or "unresolvable"
    _cs_set = _reuse_gate_set_digest(cfg, "close")
    _cs_events = []
    if not _cs_ran:
        _cs_rec = read_gate_close_suite(gate.file) or {}
        _cs_events.append(build_event(
            "close_suite_reused", feature_id, {
                "gate": gate.number,
                "tree": _cs_tree,
                "gate_set": _cs_set,
                "ran_at": _cs_rec.get("ran_at"),
                "reused_event": _latest_green_result_ref(
                    events_path, "close_suite_result", gate.number,
                    _cs_tree, _cs_set),
            }))
    if _cs_ran:
        _cs_events.append(build_event(
            "close_suite_result", feature_id, {
                "gate": gate.number,
                "tree": _cs_tree,
                "gate_set": _cs_set,
                "ok": _cs_ok,
                "failing": [
                    {k: v for k, v in g.items() if k != "could_not_run"}
                    for g in _cs_failing],
                "duration_seconds": _cs_duration,
            }))
        _cs_events.extend(build_phase_gate_events("close", feature_id))
    if not _cs_ok:
        backend.set_gate(gate, "awaiting_review")
        _cs_cnr = next(
            (g["could_not_run"] for g in _cs_failing
             if g.get("could_not_run")), None)
        _cs_plain = [
            {k: v for k, v in g.items() if k != "could_not_run"}
            for g in _cs_failing]
        if _cs_cnr is not None:
            # The environment refused a gate: say so, not "the gate is red".
            _cs_message = format_could_not_run_brief(
                wu, _cs_cnr, resume_command_for(feature_id))
            _cs_events.append(build_event(
                "human_escalation", feature_id, {
                    "reason": "could_not_run",
                    "gate": gate.number,
                    "failing_gate": _cs_cnr["gate"],
                    "marker": _cs_cnr["marker"],
                    "failure_class": _cs_cnr["failure_class"],
                    "failing_gates": _cs_plain,
                    "message": _cs_message,
                    "tree": _cs_tree,
                }))
        else:
            _cs_message = format_close_suite_failure(
                gate.number, _cs_failing, _cs_tree)
            _cs_events.append(build_event(
                "human_escalation", feature_id, {
                    "reason": "close_suite_gate_failure",
                    "gate": gate.number,
                    "failing_gates": _cs_plain,
                    "message": _cs_message,
                    "tree": _cs_tree,
                }))
        _cs_events.append(build_arm_predicate_event(
            feature_dir, feature_id, gate.number))
        flush_events(events_path, _cs_events)
        commit_bookkeeping(
            _cs_bookkeeping,
            f"chore(loop): gate {gate.number} close suite "
            f"failed — awaiting_review\n\nFeature: {feature_id}",
        )
        print(f"\n{_cs_message}")
        print_batch_summary()
        return 1
    if _cs_events:
        flush_events(events_path, _cs_events)
        commit_bookkeeping(
            _cs_bookkeeping,
            f"chore(loop): gate {gate.number} close suite "
            f"{'clean' if _cs_ran else 'reused'}\n\nFeature: {feature_id}",
        )
    return None


@halt_on_damaged_tree
def run(
    feature_arg: str | None,
    dry_run: bool,
    force_full_close: str | None = None,
    prepare: bool = False,
    prepare_only: bool = False,
    no_baseline_probe: bool = False,
    wait_limit_seconds: int = 3600,
) -> int:
    # Fail-fast on a malformed verification.yml BEFORE we touch any WU state.
    # The per-gate `verify()` call lazy-loads the same file; if it's malformed,
    # the crash lands mid-WU with `status: in_progress` already on disk,
    # corrupting the recovery surface (see specfuse/loop#35). Validating once
    # here collapses that into "bad config, no work started."
    try:
        startup_cfg = load_verification()
    except _miniyaml.MiniYAMLError as exc:
        print(
            f"loop.py: .specfuse/verification.yml is malformed — {exc}",
            file=sys.stderr,
        )
        print(
            "Fix the file and re-run. No WUs were touched.",
            file=sys.stderr,
        )
        return 1
    # `verify()` first orders a gate set after a session has already run, so
    # the session limit is validated here too (FEAT-LOOP-2026-0105/T09).
    try:
        order_gate_set([], startup_cfg)
    except ValueError as exc:
        print(
            f"CONFIGURATION ERROR: {exc} in .specfuse/verification.yml. "
            f"This is not a work-unit failure — fix verification.yml and "
            f"re-run.",
            file=sys.stderr,
        )
        return 1
    feature_dir = find_feature(feature_arg)
    feat_fm, gates = load_graph(feature_dir)
    feature_id = feat_fm.get("feature_id", feature_dir.name)
    if force_full_close is not None and force_full_close != feature_id:
        sys.exit(
            f"loop.py: --force-full-close {force_full_close} does not match "
            f"feature being processed {feature_id}"
        )
    _override_ns = argparse.Namespace(force_full_close=force_full_close)
    _override_active, _override_reason = resolve_auto_close_override(_override_ns, feature_dir)
    events_path = feature_dir / "events.jsonl"
    _progress.remember_run(
        feature_id, feature_dir, events_path, load_graph=load_graph)
    work_dir = feature_dir / "work"
    backend = make_backend(feat_fm)
    # A dry run makes no external writes: the lifecycle hooks relabel the
    # feature issue on GitHub (#3794).
    if not dry_run:
        backend.on_feature_start(feature_id, feat_fm)

    # P1 (FEAT-LOOP-2026-0262/T05): the decision lives in stop_rules.
    gate = stop_rules.select_gate(gates)
    if gate is None:
        # Observation-only path (#276). This poll used to write PLAN.md
        # `status: complete` here — a value absent from
        # `lint_plan.VALID_FEATURE_STATUS`, so re-running the driver against an
        # already-closed feature overwrote the `done` its terminal close wrote
        # with a status no consumer recognizes: plan-lint rejects it and
        # `/wrap-feature`'s `done` check refuses the feature.
        #
        # The write is deleted rather than corrected to `done`. Terminal state
        # has exactly ONE driver-side owner — `fire_terminal_flips`, with
        # `revert_terminal_surfaces` as its deliberate inverse
        # ([FEAT-2026-0023/G1-CLOSE]) — and a second writer on a different path
        # is the divergence that rule exists to prevent, whatever value it
        # writes. Correcting the string would also mask a real problem: if the
        # gates are all `passed` but PLAN is not `done`, the flips did not fire
        # and the operator needs to see that, not have it silently papered over.
        # `--recheck-verdict` (FEAT-2026-0070) is the sanctioned repair, and it
        # routes through the owner.
        print(f"{feature_id}: all gates passed — feature complete.")
        if not dry_run:
            backend.on_feature_complete(feature_id)
        return 0

    # Under an agent-run profile, let this gate's sessions (the judge's
    # included) re-run the gate's own feature_oracle, which the profile built
    # from verification.yml does not allow (#3816). No-op on a hand-run driver.
    if Path(gate.file).is_file():
        session_profile.allow_gate_oracle(read_gate_feature_oracle(gate.file))

    lock_fd = None
    if not dry_run:
        # dry-run performs no mutation; inspecting while a real run is active must stay allowed.
        try:
            lock_fd = acquire_tree_lock(SPECFUSE_DIR)
        except BlockingIOError:
            _progress.disown_status()
            print(
                "another loop driver is already running in this working tree "
                "(.specfuse/.loop.lock held)",
                file=sys.stderr,
            )
            return 1
        require_git_ready()
        sweep_session_worktrees()
        claim_gate_tmpdir()
        # --prepare / --prepare-only: create the feature branch + commit the
        # folder up front so the guards below pass (the do-it-for-me path
        # draft-feature can't take). --prepare-only stops after, so you can
        # review the commit before the loop dispatches anything.
        if prepare or prepare_only:
            # Genuinely-unrelated dirty paths (not the /pick-feature flips, not
            # auto_sync's scaffold overlay) still stop --prepare — but with a
            # clean, actionable message and a non-zero exit, not a traceback.
            try:
                prepare_feature(feat_fm, feature_dir, feature_id)
            except FeatureBranchError as exc:
                print(f"--prepare cannot proceed:\n{exc}", file=sys.stderr)
                return 1
        if prepare_only:
            print("Prepared: feature is on its branch and committed. "
                  "Re-run `specfuse run` to start the gate.")
            return 0
        # Pre-flight guards — both run BEFORE ensure_feature_branch so the
        # refusal happens before any branch mutation, and both protect against
        # the per-attempt `git reset --hard` destroying uncommitted state:
        #   #71 — an untracked feature folder would be swept into a squash then
        #         deleted by the reset (and crash the next frontmatter write).
        #   #74 — uncommitted arm-gate / WU-revision edits (armed statuses, AC
        #         revisions) would be silently discarded by the reset.
        #   #1414 — a sandboxed launch leaves every dispatched session's Bash
        #         tool dead; the parent shell working proves nothing about the
        #         children, and the run burns full attempts before failing.
        require_session_env_writable()
        require_feature_folder_committed(feature_dir, feat_fm, feature_id)
        require_feature_folder_unmodified(feature_dir, feat_fm, feature_id)
        try:
            ensure_feature_branch(feat_fm, feature_dir)
        except FeatureBranchError as exc:
            print(f"specfuse run cannot enter the feature branch:\n{exc}",
                  file=sys.stderr)
            return 1
        # Build-pin identity (FEAT-2026-0109/T08): once per process, when this
        # process is itself a materialized pin, record what it is actually
        # executing — the pin's tree hash and its path — so an operator (or a
        # test) reading events.jsonl never has to infer the build from `ps`
        # output. The recorded path is `running_package_dir()`, the pin, never
        # the working tree's `specfuse/loop/`. Recorded only once the run is
        # on the feature branch, so the commit never lands on the branch the
        # run started from (#3628); a --prepare-only run dispatches nothing
        # and records no pin.
        if os.environ.get(PINNED_BUILD_ENV_VAR):
            from specfuse.loop.build_provenance import running_package_dir
            flush_events(events_path, [build_event(
                "driver_build_pinned", feature_id, {
                    "tree": os.environ[PINNED_BUILD_ENV_VAR],
                    "path": str(running_package_dir()),
                })])
            # Committed immediately, same as the baseline-snapshot write just
            # below: an uncommitted events.jsonl line would not survive the
            # first WU attempt's `git reset --hard head_before` if that attempt
            # fails.
            commit_bookkeeping(
                [events_path],
                f"chore(loop): {feature_id} build pin recorded\n\n"
                f"Feature: {feature_id}",
            )

    session_batch: "_SessionBatch | None" = None
    # Every judged batch member's outcome, for a halt's printed summary.
    batch_outcomes: "dict[str, str | None]" = {}
    # A member's judging ended in a halt that waits for the rest of its batch.
    halt_after_batch = False

    def _print_batch_summary() -> None:
        if session_batch:
            batch_outcomes.update(session_batch.outcomes)
        if batch_outcomes:
            print("\n" + format_batch_summary(batch_outcomes))

    try:
        if not dry_run:
            _progress.begin_run(
                feature_id, feature_dir, events_path,
                build_event=build_event, flush_events=flush_events,
                heartbeat_seconds=resolve_heartbeat_seconds(load_verification()),
                outlook=lambda: progress_outlook_inputs(
                    feature_dir.absolute()),
                **run_identity())

        # Per-project cost-tracking toggle (top-level key in verification.yml,
        # default True). When True, the driver records cumulative cost / tokens
        # on each WU's frontmatter at outcome time and a per-attempt breakdown
        # in events.jsonl; when False the driver passes plain text mode to
        # `claude -p` and writes no cost fields.
        cfg = load_verification()
        cost_tracking = cfg.get("cost_tracking", True) is not False

        # Shadow wiring (FEAT-2026-0053/T04): snapshot the as-activated plan
        # graph on first touch so the arm predicate (below, at every
        # awaiting_review flip) has a baseline to diff against.
        # write_baseline_if_absent is a no-op once the file exists; a freshly
        # written baseline is committed here (same shape as the gate probe's
        # green-path commit just below) so it survives the next attempt's
        # `git reset --hard` instead of sitting untracked.
        if not dry_run:
            baseline_path = feature_dir / "PLAN.baseline.json"
            baseline_was_absent = not baseline_path.is_file()
            write_baseline_if_absent(feature_dir, load_plan_graph(feature_dir))
            if baseline_was_absent:
                commit_bookkeeping(
                    [baseline_path],
                    f"chore(loop): {feature_id} plan baseline snapshot"
                    f"\n\nFeature: {feature_id}",
                )

        # #3331: a malformed unit is an authoring error, not a crash. `load_wu`
        # raises ValueError with a message that already says what is wrong and
        # why; printing it beats a stack trace whose last frame is a list
        # comprehension. `specfuse lint` now reports the same invariants, so
        # this path is the backstop rather than the first notice.
        try:
            units = [load_wu(feature_dir, ref) for ref in gate.refs]
        except ValueError as malformed:
            print(f"\nGate {gate.number} cannot start: {malformed}")
            print("Run `specfuse lint` on this feature to see every such "
                  "problem at once.")
            return 1
        # #3886: `defaults.environment_markers` is otherwise read only after a
        # gate fails, so a malformed entry cost an attempt and then escaped as
        # a traceback. Read it before anything is dispatched.
        try:
            resolve_environment_markers(load_verification())
        except ValueError as malformed:
            print(f"\nGate {gate.number} cannot start: {malformed}")
            return 1
        print(f"== {feature_id} — Gate {gate.number} [{gate.status}] "
              f"({len(units)} work units) ==")
        # #3320: the binding-block budget check had no caller. Reported once per
        # gate and never blocking -- 15 of 17 measured projects are over the cap.
        _binding_note = binding_block_advisory()
        if _binding_note:
            print(_binding_note)

        # Arm check: a gate plan-next drafted starts with draft WUs. Don't execute drafts.
        # P2 (FEAT-LOOP-2026-0262/T05): the decision lives in stop_rules.
        _entry_stop = stop_rules.gate_entry_stop(units, gate_number=gate.number)
        if _entry_stop is not None and not dry_run:
            drafts = _entry_stop.wu_ids
            review = feature_dir / f"GATE-{gate.number:02d}-REVIEW.md"
            print(f"\nGate {gate.number} is drafted but not armed. {len(drafts)} work "
                  f"unit(s) are in `draft`.")
            if review.exists():
                print(f"Read {review} for the planner's findings, review the draft WU "
                      f"files, then flip the ones you accept to `status: pending` and "
                      f"re-run.")
            return 2

        # #3602: a unit still `in_progress` belongs to a killed run — this
        # process holds the tree lock, so nothing else is running it. Reset and
        # commit it (so a failed attempt's `git reset --hard` cannot restore the
        # stale status) instead of halting with "never became ready".
        if not dry_run:
            interrupted = reset_interrupted_units(units, backend)
            if interrupted:
                ids = ", ".join(wu.wu_id for wu in interrupted)
                commit_bookkeeping(
                    [wu.file for wu in interrupted],
                    f"chore(loop): reset {ids} to pending (left in_progress "
                    f"by an interrupted run)\n\nFeature: {feature_id}",
                )
                for wu in interrupted:
                    print(f"   {wu.wu_id} was left in_progress by an "
                          f"interrupted run; reset to pending and re-queued.")

        # Done-set must include WUs from every PREVIOUS gate that are already done —
        # cross-gate `depends_on` references are valid (e.g. gate 2's implementation
        # WU may depend on gate 1's). Without this, the ready() filter sees the
        # cross-gate dep as unmet and silently no-ops the gate (then set_gate
        # awaiting_review fires on an empty run, leaving real WUs un-dispatched).
        done_ids: set[str] = set()
        for g in gates:
            if g.number > gate.number:
                continue
            for ref in g.refs:
                wu_path = feature_dir / ref["file"]
                if not wu_path.is_file():
                    continue
                wfm, _ = read_frontmatter(wu_path)
                if wfm.get("status") == DONE:
                    done_ids.add(ref["id"])
        # Dispatch-order tracking for the gate-completion staleness summary
        # (FEAT-2026-0075/T03): the order this run actually dispatched units
        # in, never re-derived from PLAN.md's dependency graph — intent is
        # not history. Units already DONE before this run started (populated
        # above) are not "dispatched" by this process and are excluded.
        dispatch_order: list[str] = []
        driver_edits: list[tuple[str, list[str]]] = []
        # Driver edits already recorded (non-halting) while this process runs
        # pinned (FEAT-2026-0109/T08) — so a stable driver_edits tail is not
        # re-emitted on every subsequent pending-unit's pre-dispatch check.
        pinned_edits_recorded: set[str] = set()
        blocked = False
        close_wu_for_terminal: WorkUnit | None = None
        close_wu_completed = None  # any close with a well-formed verdict (#3243)
        judge_unavailable_reason = None  # terminal met left unjudged (#3620)
        _terminal_auto_closed_wu: WorkUnit | None = None  # FEAT-2026-0018/T11H

        # No gate-entry baseline probe (FEAT-2026-0109/T01 — supersedes the
        # FEAT-2026-0051/T01 pre-flight probe that used to run here). The
        # `code` set no longer runs before the first WU is dispatched; a
        # pre-existing failure is now discovered and attributed lazily, the
        # first time a unit's own verification fails — see
        # `attribute_failure_to_baseline` in the attempt-failure path below.

        def _brake_due() -> bool:
            """True when the budget or driver-restart brake would halt before
            the next unit."""
            if gate.status == "awaiting_review":
                return False
            gate_dict = {"file": gate.file.name, "work_units": gate.refs}
            return (_should_halt_for_budget(feat_fm, gate_dict, feature_dir)
                    or (bool(driver_edits)
                        and not os.environ.get(PINNED_BUILD_ENV_VAR)))

        while True:
            if session_batch:  # the previous walk judged all of it
                session_batch.walk(None, events_path, feature_id)
                batch_outcomes.update(session_batch.outcomes)
                session_batch.close()
                session_batch = None
            def _wait_event(event_type, wu, payload):
                flush_events(events_path, [build_event(
                    event_type, wu.wu_id, payload)])
                _progress.report_event(event_type, wu.wu_id)

            _waited = apply_waits(units, done_ids, backend, _now(),
                                  dry_run=dry_run, cfg=cfg, emit=_wait_event)
            if _waited and not dry_run:
                commit_bookkeeping(
                    [wu.file for wu in _waited] + [events_path],
                    "chore(loop): " + ", ".join(
                        f"{wu.wu_id} {wu.status}" for wu in _waited)
                    + f"\n\nFeature: {feature_id}",
                )
            # A wait that outlived `give_up_after` is a person's problem; the
            # run halts as for a human unit (FEAT-LOOP-2026-0263/T03).
            if not dry_run:
                _gave_up = next((u for u in units
                                 if wait_given_up(u, _now())), None)
                if _gave_up is not None:
                    _print_batch_summary()
                    return halt_for_wait_given_up(
                        _gave_up, backend, gate.number, feature_id,
                        events_path,
                        [w.wu_id for w in units
                         if w.wu_id != _gave_up.wu_id
                         and w.status not in (DONE, "abandoned")],
                        resume_command_for(feature_id), _now())
            pending = ready(units, done_ids)
            if not pending:
                # Only waiting units stand in the way: sleep through a near
                # tick and look again, inside this same gate; a far tick (or
                # `--wait-limit 0`) falls through to the exit-4 stop below.
                if not dry_run and wait_limit_seconds > 0:
                    _wstop = stop_rules.waiting_stop(
                        units, done_ids, gate_number=gate.number)
                    if _wstop is not None:
                        _wnow = _now()
                        _tick = next_wait_tick(
                            [u for u in units if u.wu_id in _wstop.wu_ids],
                            _wnow)
                        if _tick is not None:
                            _delay = (_tick - _wnow).total_seconds()
                            if _delay <= wait_limit_seconds:
                                print(f"\nGate {gate.number} is waiting; "
                                      f"sleeping {int(_delay)}s until "
                                      f"{_tick.isoformat()}.")
                                _wait_sleep(max(_delay, 0))
                                continue
                break
            # The brakes act before a batch launches, never between the
            # members of a running one (FEAT-LOOP-2026-0105/T05).
            if not dry_run and not _brake_due():
                session_batch, batch_excluded = _form_session_batch(
                    pending, cfg, cost_tracking, feature_dir, feat_fm,
                    {"file": gate.file.name, "work_units": gate.refs})
                if session_batch and session_batch.members:
                    flush_events(events_path, [build_event(
                        "parallel_batch", feature_id, {
                            "members": session_batch.members,
                            "excluded": batch_excluded,
                        })])
            # Judged one at a time, in plan order; only a batch's attempt-1
            # sessions run ahead of this walk.
            for wu in pending:
                if session_batch:
                    session_batch.walk(wu.wu_id, events_path, feature_id)
                in_batch = bool(session_batch) and (
                    wu.wu_id in session_batch.members)
                # A halt finishes the batch first: while members are still to
                # be judged, a unit that is or would meet a halt is passed
                # over. The next walk reaches it, and halts there.
                if session_batch and not in_batch and (
                        halt_after_batch
                        or (session_batch.outstanding()
                            and (_brake_due() or wu.type in (
                                HUMAN_WU_TYPE, "close",
                                "close-intermediate")))):
                    continue
                _progress.clear_unit()
                # Per-gate cost budget brake — halt-between-WUs.
                # Mirrors MAX_ATTEMPTS' shape (a brake, not an estimator). Fires
                # before the next WU's set_wu(in_progress) so an in-progress WU
                # always runs to a terminal outcome (squash contract intact).
                # Skipped when the gate is already awaiting_review: the closing
                # sequence already flipped the gate; the reviewer will observe the
                # overshoot via the spent vs budget numbers in the next review.
                if not dry_run and gate.status != "awaiting_review":
                    gate_dict = {"file": gate.file.name, "work_units": gate.refs}
                    # P4 (FEAT-LOOP-2026-0262/T05): the brake's decision lives
                    # in stop_rules.pre_dispatch_stop; this seat reads the
                    # budget and the spend and acts on the answer.
                    _budget_stop = None
                    if not in_batch:
                        budget = gate_budget_usd(
                            feature_dir / gate_dict["file"])
                        spent = (gate_spent_usd(feat_fm, gate_dict, feature_dir)
                                 if budget is not None else None)
                        _budget_stop = stop_rules.pre_dispatch_stop(
                            None, gate_status=gate.status, budget_usd=budget,
                            spent_usd=spent, wu_id=wu.wu_id,
                            gate_number=gate.number)
                    if (_budget_stop is not None
                            and _budget_stop.kind == stop_rules.STOP_BUDGET):
                        backend.set_gate(gate, "awaiting_review")
                        flush_events(events_path, [build_event(
                            "human_escalation", feature_id, {
                                "reason": "gate_budget_exceeded",
                                "budget_usd": budget,
                                "spent_usd": round(spent, 6),
                                "next_wu_id": wu.wu_id,
                            }),
                            build_arm_predicate_event(feature_dir, feature_id, gate.number)])
                        commit_bookkeeping(
                            [gate.file, events_path],
                            f"chore(loop): gate {gate.number} budget exceeded "
                            f"— awaiting_review\n\nFeature: {feature_id}",
                        )
                        print(f"\nGate {gate.number} budget exceeded: spent "
                              f"${spent:.4f} >= budget ${budget:.4f}. "
                              f"Halted before {wu.wu_id}.")
                        _print_batch_summary()
                        return 1

                    # Driver-restart halt (FEAT-2026-0075/T06): sibling of the
                    # budget brake above, same seam. A prior squash in this
                    # pass touched the driver's own importable surface (the
                    # squash-site warning just above recorded it into
                    # `driver_edits`). This process's `sys.modules` still
                    # holds the pre-edit code, so dispatching `wu` next would
                    # execute stale modules — halt instead of dispatching
                    # into a process that cannot observe its own change. Not
                    # reached when driver_edits is empty (the common case:
                    # 49 of 90 gates repo-wide never edit the driver) or on
                    # the gate's final unit (nothing left in `pending` after
                    # it, so this check is never reached for it at all).
                    #
                    # FEAT-2026-0109/T08: the halt's premise — "this process
                    # will execute code it cannot observe" — is false when
                    # this process is itself a recorded pin: the NEXT process
                    # re-pins from the post-squash `HEAD^{tree}` anyway, so
                    # this one keeps dispatching against its own snapshot and
                    # records the edit instead of stopping for a human.
                    # `driver_edit.py`'s detection is untouched — only the
                    # response to it moves.
                    if driver_edits and os.environ.get(PINNED_BUILD_ENV_VAR):
                        for _edit_wu_id, _edit_paths in driver_edits:
                            if _edit_wu_id in pinned_edits_recorded:
                                continue
                            pinned_edits_recorded.add(_edit_wu_id)
                            _next_tree = head_tree_hash(REPO_ROOT)
                            flush_events(events_path, [build_event(
                                "driver_staleness_detected", feature_id, {
                                    "gate": gate.number,
                                    "wu_id": _edit_wu_id,
                                    "driver_paths": _edit_paths,
                                    "halted": False,
                                    "reason": HALT_REASON_DRIVER_RESTART,
                                    "pinned_tree": os.environ[PINNED_BUILD_ENV_VAR],
                                    "next_pin_tree": _next_tree,
                                })])
                    elif driver_edits and not in_batch:
                        _print_batch_summary()
                        _edit_wu_id, _edit_paths = driver_edits[-1]
                        _remaining_ids = [
                            w.wu_id for w in pending[pending.index(wu):]]
                        return _halt_for_driver_restart(
                            gate_number=gate.number,
                            feature_id=feature_id,
                            events_path=events_path,
                            wu_id=_edit_wu_id,
                            driver_paths=_edit_paths,
                            remaining_wu_ids=_remaining_ids,
                            resume_command=resume_command_for(feature_id),
                        )

                # Human-step halt (FEAT-2026-0085/T04): the one work-unit type
                # the driver never dispatches. Sits at the same pre-dispatch
                # seam as the budget and driver-restart brakes, and ahead of
                # every dispatch path below — the property this type exists to
                # guarantee is that no session is ever spawned for it, so the
                # check has to precede the branch that would spawn one. Skipped
                # in dry_run, which dispatches nothing anyway.
                # P3 (FEAT-LOOP-2026-0262/T05): the decision lives in
                # stop_rules.pre_dispatch_stop (no budget here: the brake was
                # decided at its own seat above).
                _human_stop = (None if dry_run
                               else stop_rules.pre_dispatch_stop(
                                   wu.type, wu_id=wu.wu_id,
                                   gate_number=gate.number))
                if (_human_stop is not None
                        and _human_stop.kind == stop_rules.STOP_HUMAN_UNIT):
                    _print_batch_summary()
                    return halt_for_human_unit(
                        wu=wu,
                        backend=backend,
                        gate_number=gate.number,
                        feature_id=feature_id,
                        events_path=events_path,
                        done_wu_ids=sorted(done_ids),
                        remaining_wu_ids=[
                            w.wu_id for w in units
                            if w.wu_id != wu.wu_id
                            and w.status not in (DONE, "abandoned")],
                        resume_command=resume_command_for(feature_id),
                    )

                print(f"\n[{time.strftime('%H:%M:%S')}] -- {wu.wu_id} "
                      f"[{wu.type}] model={wu.model} effort={wu.effort}")
                # Summary line: the WU's title, so the log says WHAT is being
                # worked, not just its id. Skipped when title just echoes the id
                # (the parse default when a WU has no `# Title` heading).
                if wu.title and wu.title != wu.wu_id:
                    print(f"   ↳ {wu.title}")
                if dry_run:
                    # A `human` unit would never be dispatched, so saying it
                    # "would dispatch" misreports the very thing a dry run is
                    # for — confirming what the next real run does.
                    print("   (dry run — human step, would halt)"
                          if wu.type == HUMAN_WU_TYPE
                          else "   (dry run — would dispatch)")
                    wu.status = DONE
                    done_ids.add(wu.wu_id)
                    continue

                # Once-per-gate broad run (FEAT-2026-0109/T06): gates before
                # dispatching this gate's first closing-type unit — a
                # `close`/`close-intermediate`, whether it goes on to the
                # auto-close branches below or the ordinary session-dispatch
                # path — so the full `code` set is measured against the tree
                # the gate is about to be judged on, not an earlier one and
                # not one written after the close. Tree-keyed dedup lives in
                # `gate_broad_run_check`, so a resumed gate at an unchanged
                # tree (e.g. after a driver-restart halt) does not re-pay it.
                if not dry_run and wu.type in ("close", "close-intermediate"):
                    _pre_close_rc = pre_close_verification(
                        wu, gate, feature_dir, feature_id, events_path,
                        backend, cfg, _print_batch_summary)
                    if _pre_close_rc is not None:
                        return _pre_close_rc

                # FEAT-2026-0018/T05 — intermediate auto-close branch
                if wu.type == "close-intermediate" and not _override_active:
                    _plan_next_wu = next(
                        (w for w in units if w.type == "plan-next"),
                        None,
                    )
                    _auto_closed, _ = maybe_auto_close_intermediate(
                        feature_dir, feature_id, gate, gates,
                        events_path, REPO_ROOT, wu, _plan_next_wu,
                    )
                    if _auto_closed:
                        commit_bookkeeping(
                            [feature_dir / "RETROSPECTIVE.md",
                             wu.file, events_path],
                            f"chore(loop): {wu.wu_id} auto-closed "
                            f"(predicate=v1)\n\nFeature: {feature_id}",
                        )
                        # Mirror the on-disk status flip into the in-memory
                        # WorkUnit so ready()'s u.status in DISPATCHABLE filter
                        # excludes it on the next while-loop pass — without
                        # this, the same WU re-appears in pending, the helper
                        # is called a second time, and (absent its idempotency
                        # guard) a duplicate auto_close_decision event +
                        # duplicate bookkeeping commit are produced (issue #23).
                        wu.status = DONE
                        done_ids.add(wu.wu_id)
                        dispatch_order.append(wu.wu_id)
                        continue
                elif wu.type == "plan-next":
                    # FEAT-LOOP-2026-0272/T05 — an adopted feature's plan-next
                    # that has nothing to plan auto-closes; any other runs.
                    _auto_closed, _ = maybe_auto_close_plan_next(
                        feature_dir, feature_id, gate, gates,
                        events_path, REPO_ROOT, wu,
                        override_active=_override_active,
                    )
                    if _auto_closed:
                        _review_path = feature_dir / gate_review_filename(
                            gate.number + 1)
                        commit_bookkeeping(
                            [p for p in (_review_path, wu.file, events_path)
                             if p.exists()],
                            f"chore(loop): {wu.wu_id} auto-closed "
                            f"(plan-next, predicate=v1)\n\nFeature: {feature_id}",
                        )
                        # Mirror disk -> memory so ready() filters this WU on
                        # the next pass (see the intermediate branch, #23).
                        wu.status = DONE
                        done_ids.add(wu.wu_id)
                        dispatch_order.append(wu.wu_id)
                        continue
                elif wu.type == "close-intermediate" and _override_active:
                    flush_events(events_path, [build_event(
                        "auto_close_decision", wu.wu_id, {
                            "gate": gate.number,
                            "gate_type": "intermediate",
                            "auto": False,
                            "reasons": [_override_reason],
                            "predicate_version": "v1",
                            "override": True,
                        }
                    )])

                # FEAT-2026-0246/T01 — judge-editing stop. One seat for both
                # terminal-close paths below (auto-close and dispatched close).
                if (not dry_run and wu.type == "close" and gate is gates[-1]
                        and stop_for_terminal_judge_edit(
                            wu, backend, feature_dir, feature_id, gate.number,
                            events_path, done_ids)):
                    blocked = True
                    continue

                # FEAT-2026-0018/T11H — terminal auto-close branch (relocated from post-loop)
                # Guard wu.verdict is None: only attempt auto-close for WUs that have
                # not yet been dispatched (no verdict written). WUs with a pre-existing
                # verdict (e.g. met_locally from a prior attempt) fall through to
                # normal dispatch so their verdict semantics are honoured.
                if (wu.type == "close" and gate is gates[-1]
                        and not _override_active and wu.verdict is None):
                    _auto_closed, _decision = maybe_auto_close_terminal(
                        feature_dir, feature_id, gate, gates,
                        events_path, wu, repo_root=REPO_ROOT,
                    )
                    if _auto_closed:
                        commit_bookkeeping(
                            [feature_dir / "RETROSPECTIVE.md",
                             wu.file, events_path],
                            f"chore(loop): {wu.wu_id} auto-closed "
                            f"(predicate=v1)\n\nFeature: {feature_id}",
                        )
                        # Terminal flips fire in post-loop after set_gate(awaiting_review)
                        _terminal_auto_closed_wu = wu
                        # See intermediate branch above: mirror disk → memory
                        # so ready() filters this WU on the next pass (issue #23).
                        wu.status = DONE
                        done_ids.add(wu.wu_id)
                        dispatch_order.append(wu.wu_id)
                        continue
                elif (wu.type == "close" and gate is gates[-1]
                        and _override_active and wu.verdict is None):
                    flush_events(events_path, [build_event(
                        "auto_close_decision", wu.wu_id, {
                            "gate": gate.number,
                            "auto": False,
                            "reasons": [_override_reason],
                            "predicate_version": "v1",
                            "override": True,
                        }
                    )])
                    # Fall through to existing close-WU dispatch path

                # Spinning re-arm reproduction gate (#200): a WU that escalated
                # on spinning_signature_repeat may not be re-dispatched until
                # the exact escalated failure was reproduced (or the operator
                # explicitly overrode). Fires BEFORE any dispatch state change;
                # on refusal the WU goes back to blocked_human with an
                # actionable message and the gate halts as usual.
                repro_ok, repro_reason = rearm_reproduction_gate(wu)
                if not repro_ok:
                    backend.set_wu(wu, "status", "blocked_human")
                    flush_events(events_path, [build_event(
                        "re_arm_rejected", wu.wu_id, {
                            "reason": "spinning_reproduction_missing",
                            "detail": repro_reason,
                        })])
                    commit_bookkeeping(
                        [wu.file, events_path],
                        f"chore(loop): {wu.wu_id} re-arm rejected "
                        f"(spinning reproduction missing)"
                        f"\n\nFeature: {wu.wu_id}",
                    )
                    print(f"   RE-ARM REJECTED — {repro_reason}")
                    blocked = True
                    continue

                # produces: shape gate (#593). Same posture as the re-arm gate
                # above: fires BEFORE any dispatch state change, so a WU the
                # driver is guaranteed to refuse costs $0.00 instead of a full
                # session. Every input is static frontmatter plus the
                # filesystem, and the agent cannot edit its own frontmatter --
                # so retrying is provably useless. A real feature paid $6.42
                # across three byte-identical refusals before spinning fired.
                shape_ok, shape_reason = assert_produces_shape(wu)
                if not shape_ok:
                    backend.set_wu(wu, "status", "blocked_human")
                    _shape_message = escalate_unit(
                        wu, gate.number, sorted(done_ids),
                        [w.wu_id for w in units
                         if w.wu_id != wu.wu_id
                         and w.status not in (DONE, "abandoned")],
                        "produces_shape_invalid", resume_command_for(feature_id),
                        resolve_max_attempts(wu, load_verification()), [],
                    )
                    flush_events(events_path, [build_event(
                        "human_escalation", wu.wu_id, {
                            "reason": "produces_shape_invalid",
                            "blocked_reason": shape_reason,
                            "attempts": 0,
                            "failure_class": "guard_refusal",
                            "failure_signature": "assert_produces_shape",
                            "message": _shape_message,
                        })])
                    commit_bookkeeping(
                        [wu.file, events_path],
                        f"chore(loop): {wu.wu_id} blocked "
                        f"(produces: shape invalid)"
                        f"\n\nFeature: {wu.wu_id}",
                    )
                    print(f"   BLOCKED before dispatch (no cost) — {shape_reason}")
                    blocked = True
                    continue

                # Fold the prior cycle's cost before head_before is taken, and
                # commit it: written after head_before, a failed attempt's
                # `git reset --hard head_before` erased the fold, and a cycle
                # that then ended blocked lost the prior cycle's spend (#3552).
                _is_rearm = detect_rearm_dispatch(wu)
                if _is_rearm:
                    fold_cumulative_on_rearm(wu, backend)
                    commit_bookkeeping(
                        [wu.file],
                        f"chore(loop): {wu.wu_id} fold re-armed cycle cost"
                        f"\n\nFeature: {feature_id}",
                    )
                head_before = git("rev-parse", "HEAD")
                # Snapshot the operator's untracked files alongside head_before:
                # squash_commit must not absorb WIP that pre-dates this dispatch
                # (#150). Captured here, not inside squash_commit, because by
                # then the agent's own new files are indistinguishable from it.
                untracked_before = untracked_paths()
                # Ignored counterpart (#3330 defect 1), taken in the same
                # breath: only the attempt-failure reset that precedes the
                # baseline attribution probe consumes it, but it has to be
                # captured HERE, before the agent runs, or the attempt's own
                # build output is already indistinguishable from what was
                # on disk when it started.
                ignored_before = ignored_paths()
                # Stamp the resolved execution metadata into the WU frontmatter so
                # it is visible when you read the .md (not only on the console /
                # in events.jsonl): the model + effort it runs with (override or
                # type default), which verification gate set is its exit oracle,
                # the driver version that executed it, and when it was dispatched.
                # Written after head_before so they ride the WU's squash commit;
                # idempotent on retries/re-arms (same values overwrite cleanly,
                # started_at refreshes to the latest dispatch).
                #
                # Uncommitted, so a failed attempt's `reset --hard head_before`
                # erases it: `_stamp_dispatch` re-applies it at the top of every
                # attempt, or a retry is verified with the unit reading
                # `pending` and an oracle scoped to started units checks
                # nothing (#3856). started_at stays the unit's first dispatch.
                _started_at = dt.datetime.now(dt.timezone.utc).isoformat()

                def _stamp_dispatch(wu: "WorkUnit" = wu,
                                    _started_at: str = _started_at) -> None:
                    backend.set_wu(wu, "status", "in_progress")
                    backend.set_wu(wu, "model", wu.model)
                    backend.set_wu(wu, "effort", wu.effort)
                    backend.set_wu(wu, "gate_set",
                                   GATES_FOR_TYPE.get(wu.type, "code"))
                    backend.set_wu(wu, "driver_version", DRIVER_VERSION)
                    backend.set_wu(wu, "started_at", _started_at)

                _stamp_dispatch()
                # Events and per-attempt notes are buffered in memory during the
                # WU's lifecycle and flushed at outcome time. This prevents the
                # `git reset --hard` between failed attempts from silently
                # wiping appended events / status flips — anything that should
                # be durable is either committed in the squash (PASS) or in a
                # bookkeeping commit (BLOCKED/SPINNING).
                _wu_fm_rearm, _ = read_frontmatter(wu.file)
                re_arm_count = int(_wu_fm_rearm.get("re_arm_count") or 0)
                wu_events = [build_event("task_started", wu.wu_id,
                                         {"type": wu.type, "model": wu.model,
                                          "re_arm_count": re_arm_count})]
                if _is_rearm:
                    _rearm_history = _wu_fm_rearm.get("re_arm_history") or []
                    _rearm_reason = ""
                    if isinstance(_rearm_history, list) and _rearm_history:
                        _last_entry = _rearm_history[-1]
                        if isinstance(_last_entry, dict):
                            _rearm_reason = str(_last_entry.get("reason", ""))
                    wu_events.append(build_event("re_arm_dispatched", wu.wu_id, {
                        "re_arm_count": re_arm_count,
                        "reason": _rearm_reason,
                    }))
                    # On disk before the seed below reads it: it is a floor
                    # for "unsettled" (FEAT-LOOP-2026-0271), and the fold above
                    # is already committed, so a process that dies before the
                    # first outcome must not lose it.
                    flush_events(events_path, wu_events)
                    wu_events.clear()
                if wu.unsandboxed:
                    # Audit signal: WU opted out of the claude -p sandbox.
                    # Event logged before first attempt so the trail exists
                    # even if the attempt crashes. Rationale carried verbatim.
                    wu_events.append(build_event("unsandboxed_dispatch", wu.wu_id, {
                        "rationale": wu.unsandboxed_rationale,
                    }))
                    print(f"   ⚠ UNSANDBOXED dispatch — rationale: "
                          f"{wu.unsandboxed_rationale}")
                attempt_notes: list[tuple[int, str]] = []
                attempt_outcomes: list[str] = []
                # Set once a re-plan turn succeeds (below). Unlike wu_events,
                # never cleared mid-loop by the per-failed-attempt flush/clear
                # (FEAT-2026-0104/T06) — the exhaustion brief needs to know
                # whether a re-plan fired at any point in this WU's attempts,
                # not only in the final one still buffered when it renders.
                replanned_this_wu = False
                # Per-failed-attempt (class, signature, full note) — the raw
                # material `synthesize_replan_brief` reads (FEAT-2026-0104/T03).
                # Populated by the two outcome paths that reach the re-plan
                # trigger: a failed verification and an early deliverable
                # refusal (FEAT-LOOP-2026-0251).
                replan_history: list[dict] = []
                # Cost accumulators: per-attempt list goes to events.jsonl,
                # cumulative sum to WU frontmatter at outcome time.
                attempts_usage: list[dict] = []
                # Seeded with what this cycle already spent: the committed
                # fields, and the attempts a driver process that died before
                # the unit settled had flushed (FEAT-LOOP-2026-0271). The
                # frontmatter and `task_completed` then cover every attempt,
                # not only this process's.
                cum_usage, recovered_attempts = seed_recovered_usage(
                    wu, events_path)
                if recovered_attempts:
                    print(f"   recovered {len(recovered_attempts)} unsettled "
                          f"attempt(s) from a previous run, "
                          f"${sum(r['cost_usd'] for r in recovered_attempts):.2f}")

                failure_note = None
                prior_failure_signature: tuple[str | None, str | None] | None = None
                prior_failing_tests: "list[str] | None" = None
                prior_failure_excerpt: "str | None" = None
                # (summary, files_touched) per guard refusal, newest last (#597).
                refusal_history: list[tuple[str, list]] = []
                # Resolved once per unit, then used at every site below in
                # place of the constant (#2651): unit frontmatter, then the
                # project's verification.yml `defaults.max_attempts`, then
                # MAX_ATTEMPTS. A malformed value raises here rather than
                # silently reverting to 3.
                wu_max_attempts = resolve_max_attempts(wu, load_verification())
                heartbeat_seconds = resolve_heartbeat_seconds(load_verification())
                # Convergent-iteration state (#2650); inert unless the unit
                # opts in. `_best_diff` is the working-tree diff of the best
                # attempt so far, replayed when a later attempt regresses so a
                # worse iteration cannot destroy a better one.
                convergence = ConvergenceState()
                _best_diff = ""
                _converge_blocked = False
                # Last attempt's gate-failure identity, read by the for-else
                # exhaustion path below so `spinning_detected` carries it too
                # (FEAT-2026-0116/T02) — initialised here so an all-zero-token
                # exhaustion (no gate failure ever parsed) reads None/[] rather
                # than an unbound name.
                _fc = _fs = None
                _failing_tests: "list[str]" = []
                for attempt in range(1, wu_max_attempts + 1):
                    # #597: a guard refusal that repeated on a provably
                    # untouched tree cannot be fixed by running again -- the
                    # agent cannot edit its own frontmatter. Checked BEFORE the
                    # attempt counter is bumped and before dispatch, so the
                    # session that would buy nothing is never paid for.
                    if refusal_history_repeats(refusal_history):
                        _rsum = refusal_history[-1][0]
                        # The refused attempt's tree was retained for a repair
                        # that will not run now (#3850).
                        _drr_ref = settle_tree_before_escalation(
                            wu.wu_id, attempt - 1, head_before, events_path,
                            wu.file, untracked_before)
                        note_paths = persist_attempt_notes(
                            work_dir, wu.wu_id, attempt_notes)
                        backend.set_wu(wu, "status", "blocked_human")
                        backend.set_wu(wu, "attempts", attempt - 1)
                        backend.set_wu(wu, "escalation_reason",
                                       "deterministic_refusal_repeat")
                        write_cost_to_wu(backend, wu, cum_usage)
                        _drr_message = escalate_unit(
                            wu, gate.number, sorted(done_ids),
                            [w.wu_id for w in units
                             if w.wu_id != wu.wu_id
                             and w.status not in (DONE, "abandoned")],
                            "deterministic_refusal_repeat",
                            resume_command_for(feature_id),
                            wu_max_attempts, attempt_outcomes,
                            replanned_this_wu,
                        )
                        if _drr_ref:
                            _drr_message += saved_work_sentence(
                                head_before, _drr_ref)
                        wu_events.append(build_event(
                            "human_escalation", wu.wu_id, {
                                "reason": "deterministic_refusal_repeat",
                                "blocked_reason": _rsum,
                                "attempts": attempt - 1,
                                "attempts_usage": attempts_usage,
                                "message": _drr_message,
                                **({"saved_ref": _drr_ref} if _drr_ref else {}),
                            }))
                        flush_events(events_path, wu_events)
                        _progress_path = record_progress_entry(
                            feature_dir, wu, attempt - 1,
                            "deterministic_refusal_repeat",
                        )
                        commit_bookkeeping(
                            [wu.file, events_path, _progress_path, *note_paths],
                            f"chore(loop): {wu.wu_id} blocked_human "
                            f"(deterministic_refusal_repeat, "
                            f"attempt {attempt - 1})"
                            f"\n\nFeature: {wu.wu_id}",
                        )
                        print(f"   BLOCKED — identical guard refusal on an "
                              f"untouched tree at attempt {attempt - 1}"
                              f"/{wu_max_attempts}; a retry cannot change the "
                              f"inputs. Not dispatching attempt {attempt}.")
                        blocked = True
                        break
                    if attempt > 1:
                        _stamp_dispatch(wu)
                    backend.set_wu(wu, "attempts", attempt)
                    print(f"   [{time.strftime('%H:%M:%S')}] attempt "
                          f"{attempt}/{wu_max_attempts} model={wu.model} "
                          f"effort={wu.effort} — fresh session")
                    if attempt > 1 and failure_note:
                        reason = failure_note.strip().splitlines()[0][:200]
                        print(f"   retry reason: {reason}")
                    # What a kept earlier attempt left on disk, so this
                    # attempt's retry note lists only its own changes (#3612).
                    tree_before = snapshot_dirty_tree(head_before)
                    _progress.begin_attempt(wu.wu_id, attempt, wu_max_attempts)
                    t0 = time.monotonic()
                    wu.last_gate_results = []
                    _progress.set_activity(
                        "close" if wu.type in {"close", "close-intermediate"}
                        else "attempt")
                    _progress.start_heartbeat(heartbeat_seconds, functools.partial(
                        heartbeat_files_touched, head_before,
                        (wu.file, events_path, feature_dir / PROGRESS_FILENAME)))
                    # Attempt 1 of a batch member is already running in its
                    # own worktree; every retry dispatches here, serially.
                    batched = (session_batch.take(wu.wu_id, functools.partial(
                        record_apply_conflict, wu, attempt, cum_usage,
                        wu_events))
                        if session_batch and attempt == 1 else None)
                    if session_batch and not batched:
                        with set_run_activity("batch_wait"):
                            session_batch.wait()
                    try:
                        outcome, payload, usage = execute_unit_attempt(
                            wu, feature_dir, failure_note,
                            **({"dispatch_fn": batched} if batched else {}),
                            cost_tracking=cost_tracking,
                            head_before=head_before, prerun_cfg=cfg,
                            gate_file=gate.file,
                            untracked_before=untracked_before,
                        )
                    finally:
                        _progress.stop_heartbeat()
                        _progress.set_activity("between")
                    require_tree_intact(wu.file)
                    wu_events.extend(build_attempt_gate_events(wu, attempt))
                    duration = round(time.monotonic() - t0, 3)
                    attempt_record: dict = {"attempt": attempt,
                                            "duration_seconds": duration}
                    if usage:
                        attempt_record.update(usage)
                        cum_usage["cost_usd"] += float(usage.get("cost_usd", 0.0))
                        cum_usage["input_tokens"] += int(usage.get("input_tokens", 0))
                        cum_usage["output_tokens"] += int(usage.get("output_tokens", 0))
                    attempts_usage.append(attempt_record)
                    cum_usage["duration_seconds"] = round(
                        cum_usage["duration_seconds"] + duration, 3)
                    attempt_outcomes.append(outcome)
                    # Measured HERE, before any guard branch calls
                    # reset_preserving_events -- afterwards the evidence is
                    # gone and files_touched would read empty by construction,
                    # which is what made #597's second condition vacuous.
                    # `worktree=True`: uncommitted tracked edits count too,
                    # or an attempt that only edited tracked files would read
                    # as an untouched tree (FEAT-LOOP-2026-0251).
                    _refusal_touched = git_diff_names(
                        head_before, "HEAD", worktree=True,
                        exclude=(wu.file, events_path))

                    if outcome == "zero_token":
                        # Agent never produced output (input_tokens=0). Skip
                        # RESULT parsing, buffer an event, reset the tree, and
                        # treat as a failed attempt for the purposes of the
                        # attempt loop — counter already incremented at top.
                        wu_events.append(emit_attempt_outcome(
                            wu, attempt, "zero_token_skip",
                            attempts_usage[-1],
                        ))
                        reset_preserving_events(head_before, events_path,
                                                untracked_before=untracked_before)
                        print(f"   ZERO-TOKEN attempt {attempt}/{wu_max_attempts} "
                              f"— no agent output, skipping")
                        continue

                    if outcome == "prep_halted":
                        # Pre-dispatch `prep`/`oracles` halt (FEAT-2026-0057/T04):
                        # execute_unit_attempt returned before dispatch() ever ran
                        # — no session spawned, no cost incurred. Mirrors the
                        # `blocked` branch's bookkeeping shape but with a distinct
                        # reason so it is never confused with an agent-reported
                        # block or an exit-time verification failure.
                        reset_preserving_events(head_before, events_path,
                                                untracked_before=untracked_before)
                        backend.set_wu(wu, "status", "blocked_human")
                        backend.set_wu(wu, "attempts", attempt)
                        # Outcome first, so the marker post-dates it.
                        wu_events.append(emit_attempt_outcome(
                            wu, attempt, "prep_halted",
                            attempts_usage[-1],
                            extras={
                                "halt_class": payload.get("halt_class"),
                                "summary": payload.get("message"),
                            },
                        ))
                        write_cost_to_wu(backend, wu, cum_usage)
                        _prep_message = escalate_unit(
                            wu, gate.number, sorted(done_ids),
                            [w.wu_id for w in units
                             if w.wu_id != wu.wu_id
                             and w.status not in (DONE, "abandoned")],
                            "prep_halted", resume_command_for(feature_id),
                            wu_max_attempts, attempt_outcomes,
                            replanned_this_wu,
                        )
                        wu_events.append(build_event("human_escalation", wu.wu_id, {
                            "reason": "prep_halted",
                            "blocked_reason": payload.get("message"),
                            "attempts": attempt,
                            "attempts_usage": attempts_usage,
                            "message": _prep_message,
                        }))
                        flush_events(events_path, wu_events)
                        commit_bookkeeping(
                            [wu.file, events_path],
                            f"chore(loop): {wu.wu_id} blocked_human "
                            f"(prep halt)\n\nFeature: {wu.wu_id}",
                        )
                        print(f"   PREP HALT — {payload.get('message')}")
                        blocked = True
                        break

                    if outcome == "blocked":
                        # The reset below discards the session's work, which a
                        # blocked session has often finished but for one
                        # criterion. Keep a copy under a ref first, and name
                        # what it changed (#3657). Files the operator already
                        # had untracked survive the reset, so they are left out.
                        _blocked_touched = [
                            p for p in _refusal_touched
                            if p not in (untracked_before or ())]
                        _saved_ref = attempt_work_ref(wu.wu_id, attempt)
                        if not save_attempt_work(
                                head_before, _saved_ref, _blocked_touched,
                                f"{wu.wu_id} attempt {attempt} (blocked)\n\n"
                                f"Saved by the loop driver before its reset."):
                            _saved_ref = None
                        # Reset agent work first; THEN write our bookkeeping; THEN
                        # reset wipe the flip — the silent-state-loss bug.
                        # Use reset_preserving_events to keep prior WU's
                        # flushed-but-uncommitted events.jsonl entries.
                        reset_preserving_events(head_before, events_path,
                                                untracked_before=untracked_before)
                        backend.set_wu(wu, "status", "blocked_human")
                        backend.set_wu(wu, "attempts", attempt)
                        # Outcome first, so the marker post-dates it.
                        wu_events.append(emit_attempt_outcome(
                            wu, attempt, "blocked",
                            attempts_usage[-1],
                            files_touched=_blocked_touched,
                            agent_status="blocked",
                            agent_blocked_reason=payload,
                            extras=({"saved_ref": _saved_ref}
                                    if _saved_ref else None),
                        ))
                        write_cost_to_wu(backend, wu, cum_usage)

                        # FEAT-2026-0115/T01: a blocked RESULT that names a
                        # drafted fix unit inserts it ahead of this unit and
                        # re-arms this unit behind it, instead of escalating
                        # — but only under `autonomy_default: auto`; under
                        # `review` it falls through to today's escalation
                        # unchanged (T03 words the brief for that case).
                        # T02: writing the draft into the graph and deciding
                        # whether to arm it are now two steps, with
                        # `evaluate_fix_unit_insertion` judging the draft
                        # in-graph before either the flip or the escalation
                        # brief's `insertion_refused` naming why not.
                        _fix_unit_draft = None
                        _insertion = None
                        _insertion_refused = None
                        if (resolve_fix_unit_insertion(load_verification())
                                and feat_fm.get("autonomy_default") == "auto"):
                            _fix_unit_draft = parse_blocked_next(wu.result_block)
                        if _fix_unit_draft is not None:
                            try:
                                write_fix_unit_draft_entry(
                                    feature_dir, feature_dir / "PLAN.md",
                                    gate, wu, _fix_unit_draft,
                                )
                            except FixUnitInsertionError:
                                _fix_unit_draft = None
                            else:
                                _ir_ok, _ir_class, _ir_reason = (
                                    evaluate_fix_unit_insertion(
                                        feature_dir, gate, wu, _fix_unit_draft,
                                    ))
                                if _ir_ok:
                                    _insertion = finalize_fix_unit_insertion(
                                        feature_dir, wu, _fix_unit_draft)
                                else:
                                    revert_fix_unit_draft_entry(
                                        feature_dir / "PLAN.md", gate, wu,
                                        _fix_unit_draft)
                                    _insertion_refused = {
                                        "draft_file": _fix_unit_draft["file"],
                                        "class": _ir_class,
                                        "reason": _ir_reason,
                                    }
                                    _fix_unit_draft = None
                        if _fix_unit_draft is not None:
                            _fix_ref = {"id": _fix_unit_draft["id"],
                                        "file": _fix_unit_draft["file"],
                                        "depends_on": []}
                            _fix_wu = load_wu(feature_dir, _fix_ref)
                            units.append(_fix_wu)
                            wu.depends_on.append(_fix_unit_draft["id"])
                            wu = reload_unit_after_replan(units, feature_dir, wu)
                            wu_events.append(build_event(
                                "fix_unit_inserted", wu.wu_id, {
                                    "fix_unit_id": _insertion["fix_unit_id"],
                                    "file": _insertion["file"],
                                    "gate": gate.number,
                                    "insertion_count": _insertion["insertion_count"],
                                }))
                            # No `re_arm_dispatched` here: `insert_fix_unit`
                            # wrote `re_arm_history` with this reason as its
                            # last entry, so the dispatch-top `_is_rearm`
                            # block emits that event itself, once, when this
                            # unit is actually re-dispatched — not now.
                            flush_events(events_path, wu_events)
                            _progress_path = record_progress_entry(
                                feature_dir, wu, attempt, "fix_unit_inserted")
                            commit_bookkeeping(
                                [wu.file, _fix_wu.file, feature_dir / "PLAN.md",
                                 events_path, _progress_path],
                                f"chore(loop): {wu.wu_id} fix unit inserted "
                                f"({_insertion['fix_unit_id']})\n\n"
                                f"Feature: {wu.wu_id}",
                            )
                            print(f"   FIX UNIT INSERTED — "
                                  f"{_insertion['fix_unit_id']} ahead of "
                                  f"{wu.wu_id}; re-armed "
                                  f"(re_arm_count={_insertion['insertion_count']})")
                            break

                        # FEAT-2026-0115/T03: a `blocked_next` was named but
                        # never inserted because the feature is under
                        # `review` (not `autonomy_default: auto`) — the
                        # brief says so instead of looking like a plain
                        # block. T02's evaluator refusal (above) already set
                        # `_insertion_refused` with a real class when that is
                        # why insertion did not happen; only fill in the
                        # review-mode shape when nothing already did.
                        if _insertion_refused is None:
                            _ir_draft = parse_blocked_next(wu.result_block)
                            _insertion_refused = (
                                {"draft_file": _ir_draft["file"], "class": None,
                                 "reason": "review mode"}
                                if _ir_draft is not None
                                and feat_fm.get("autonomy_default") != "auto"
                                else None
                            )
                        _blocked_message = escalate_unit(
                            wu, gate.number, sorted(done_ids),
                            [w.wu_id for w in units
                             if w.wu_id != wu.wu_id
                             and w.status not in (DONE, "abandoned")],
                            "agent_reported_blocked", resume_command_for(feature_id),
                            wu_max_attempts, attempt_outcomes,
                            replanned_this_wu,
                            insertion_refused=_insertion_refused,
                        )
                        if _saved_ref:
                            _blocked_message += (
                                f"\n\nThe attempt's work was saved before the "
                                f"reset: `git diff {head_before[:12]} "
                                f"{_saved_ref}` shows it, and `git diff "
                                f"{head_before[:12]} {_saved_ref} | git apply` "
                                f"puts it back.")
                        wu_events.append(build_event("human_escalation", wu.wu_id, {
                            "reason": "agent_reported_blocked",
                            "blocked_reason": payload,
                            "attempts": attempt,
                            "attempts_usage": attempts_usage,
                            "message": _blocked_message,
                            **({"insertion_refused": _insertion_refused}
                               if _insertion_refused is not None else {}),
                            **({"saved_ref": _saved_ref} if _saved_ref else {}),
                        }))
                        flush_events(events_path, wu_events)
                        _progress_path = record_progress_entry(
                            feature_dir, wu, attempt, "agent_reported_blocked")
                        commit_bookkeeping(
                            [wu.file, events_path, _progress_path],
                            f"chore(loop): {wu.wu_id} blocked_human "
                            f"(agent-reported)\n\nFeature: {wu.wu_id}",
                        )
                        print(f"\n{_blocked_message}")
                        print(f"   BLOCKED by agent — "
                              f"{payload or '(no reason given)'}")
                        blocked = True
                        break

                    if outcome == "produces_not_in_diff":
                        # Refused before verify() (FEAT-LOOP-2026-0251/T01).
                        _prod_summary, _prod_note, _prod_event = (
                            refuse_produces_not_in_diff(
                                wu, attempt, attempts_usage[-1],
                                payload["remaining"], payload["touched"],
                                cfg=cfg, head_before=head_before,
                                events_path=events_path,
                                untracked_before=untracked_before,
                                tree_before=tree_before,
                                verification_ran=False,
                            ))
                        wu_events.append(_prod_event)
                        # `+=` for the reason given at the late site.
                        refusal_history += [(_prod_summary, _refusal_touched)]
                        attempt_notes.append((attempt, _prod_note))
                        failure_note = _prod_note
                        print(
                            f"   PRODUCES NOT IN DIFF attempt "
                            f"{attempt}/{wu_max_attempts} — {_prod_summary}"
                        )
                        _early_refusal = (_prod_event, _prod_note)

                    if outcome in ("no_deliverable_files",
                                   "deliverable_missing"):
                        # Refused before verify() (FEAT-LOOP-2026-0251/T02).
                        _refuse = (
                            refuse_deliverable_missing
                            if outcome == "deliverable_missing"
                            else refuse_no_deliverable_files)
                        _early_note, _early_event = _refuse(
                            wu, attempt, attempts_usage[-1],
                            payload["summary"], _refusal_touched,
                            cfg=cfg, head_before=head_before,
                            events_path=events_path,
                            untracked_before=untracked_before,
                            tree_before=tree_before,
                            verification_ran=False,
                            changed=payload["touched"],
                        )
                        wu_events.append(_early_event)
                        # `+=` for the reason given at the late
                        # `produces_not_in_diff` site: the `.append(` count
                        # tracks one late site per guard.
                        refusal_history += [
                            (payload["summary"], _refusal_touched)]
                        attempt_notes.append((attempt, _early_note))
                        failure_note = _early_note
                        print(
                            f"   {outcome.replace('_', ' ').upper()} attempt "
                            f"{attempt}/{wu_max_attempts} — "
                            f"{payload['summary']}"
                        )
                        _early_refusal = (_early_event, _early_note)

                    if outcome in ("produces_not_in_diff",
                                   "no_deliverable_files",
                                   "deliverable_missing"):
                        # An early refusal replaces the failed verification a
                        # missing deliverable used to cause, so it keeps that
                        # path's re-plan (FEAT-LOOP-2026-0251). A repeat on an
                        # unmoved tree is left to #597's halt at the top of
                        # the next attempt, as the failed path leaves a
                        # spinning signature to its own halt.
                        _ev_payload = _early_refusal[0]["payload"]
                        replan_history.append({
                            "attempt": attempt,
                            "failure_class": _ev_payload.get("failure_class"),
                            "failure_signature": _ev_payload.get(
                                "failure_signature"),
                            "note": _early_refusal[1],
                        })
                        if not refusal_history_repeats(refusal_history):
                            _replan, wu = replan_before_last_attempt(
                                wu, attempt, wu_max_attempts=wu_max_attempts,
                                replan_history=replan_history,
                                attempt_notes=attempt_notes, cum_usage=cum_usage,
                                attempts_usage=attempts_usage,
                                attempt_outcomes=attempt_outcomes,
                                wu_events=wu_events,
                                replanned_this_wu=replanned_this_wu, backend=backend,
                                work_dir=work_dir, feature_dir=feature_dir,
                                events_path=events_path, units=units,
                                done_ids=done_ids, gate=gate, feature_id=feature_id)
                            if _replan == "blocked":
                                blocked = True
                                break
                            if _replan == "replanned":
                                replanned_this_wu = True
                                failure_note = None
                        continue

                    if outcome == "passed":
                        # Flip status to DONE BEFORE the squash so the flip is
                        # included in the commit content — survives the next WU's
                        # reset.
                        backend.set_wu(wu, "status", DONE)
                        write_cost_to_wu(backend, wu, cum_usage)
                        # Written BEFORE squash so the note rides the WU's own
                        # squash commit rather than sitting as a pre-existing
                        # untracked file a later squash's `git add -A` won't
                        # pick up (#150), and rather than an extra standalone
                        # commit that would shift the pinned-build seam's
                        # "next tree" (test_pin_honesty_and_integrity).
                        record_progress_entry(feature_dir, wu, attempt, "passed")
                        _kept_result = persist_result_block(work_dir, wu, attempt)
                        try:
                            sha = squash_commit(
                                wu, head_before, untracked_before=untracked_before,
                                extra_paths=(_kept_result,) if _kept_result else ())
                        except SquashCommitError as exc:
                            # The squash commit was rejected (typically a
                            # pre-commit hook). Treat as a failed attempt rather
                            # than crashing the driver (issue #51): reset the
                            # tree — which also discards the premature DONE flip
                            # written just above — record the failure with git's
                            # stderr, and retry within budget (MAX_ATTEMPTS
                            # exhaustion escalates to blocked_human).
                            reset_preserving_events(head_before, events_path,
                                                    untracked_before=untracked_before)
                            # Redact any quoted leak-scan match before it lands
                            # in events.jsonl / the attempt note, so the captured
                            # FINDINGS text can't re-trip the next bookkeeping
                            # commit (#76 — the systemic self-poison).
                            summary = redact_leak_findings(str(exc))
                            wu_events.append(emit_attempt_outcome(
                                wu, attempt, "squash_commit_failed",
                                attempts_usage[-1],
                                failure_class="squash_commit_failed",
                                failure_signature="squash_commit_rejected",
                                files_touched=_refusal_touched,
                                extras={"summary": summary},
                            ))
                            refusal_history.append((summary, _refusal_touched))
                            attempt_notes.append((attempt, summary))
                            failure_note = summary
                            print(f"   SQUASH COMMIT REJECTED attempt "
                                  f"{attempt}/{wu_max_attempts}")
                            continue
                        # Driver-editing staleness warning (FEAT-2026-0075/T02):
                        # the squash just landed, so its diff is ground truth for
                        # what this WU changed. If it touched the driver's own
                        # importable surface, this process's sys.modules still
                        # holds the pre-edit code — print the hazard NOW, while
                        # the operator can still restart before the next
                        # dispatch, rather than only at gate completion.
                        if sha is not None:
                            _changed = changed_paths_for_commit(sha, REPO_ROOT)
                            _driver_paths = driver_paths_in(_changed)
                            # #3673: a batched member that edited a driver
                            # module it did not declare is refused. Squashing
                            # it would leave the rest of the batch judged by
                            # modules that predate the edit; a pinned run
                            # re-pins from the new tree anyway, so only an
                            # unpinned one refuses. The work is kept under the
                            # attempt ref, the attempt is not counted, the
                            # batch finishes, and the run halts before the next
                            # dispatch; the next run retries it serially.
                            _undeclared = [p for p in _driver_paths
                                           if p not in wu.produces]
                            if (in_batch and attempt == 1 and _undeclared
                                    and not os.environ.get(PINNED_BUILD_ENV_VAR)):
                                _ref = attempt_work_ref(wu.wu_id, attempt)
                                subprocess.run(
                                    ["git", "update-ref", _ref, sha],
                                    capture_output=True, text=True, check=False)
                                reset_preserving_events(
                                    head_before, events_path,
                                    untracked_before=untracked_before)
                                _summary = (
                                    f"{wu.wu_id} edited driver code it does not "
                                    f"declare in produces: "
                                    f"{', '.join(_undeclared)}. Refused in the "
                                    f"parallel batch so the other members are "
                                    f"not judged by stale modules; its work is "
                                    f"kept at {_ref}, and the next run retries "
                                    f"it serially. Declare these paths in "
                                    f"produces: if the unit is meant to edit "
                                    f"them.")
                                # The literal, not the constant: the outcome
                                # contract test reads emitted names from source.
                                wu_events.append(emit_attempt_outcome(
                                    wu, attempt, "undeclared_driver_edit",
                                    attempts_usage[-1],
                                    failure_class="undeclared_driver_edit",
                                    failure_signature="undeclared_driver_edit",
                                    files_touched=_refusal_touched,
                                    extras={"driver_paths": _undeclared,
                                            "saved_ref": _ref,
                                            "summary": _summary},
                                ))
                                backend.set_wu(wu, "attempts", attempt - 1)
                                backend.set_wu(wu, "status", "pending")
                                write_cost_to_wu(backend, wu, cum_usage)
                                flush_events(events_path, wu_events)
                                commit_bookkeeping(
                                    [wu.file, events_path],
                                    f"chore(loop): {wu.wu_id} refused in batch "
                                    f"({UNDECLARED_DRIVER_EDIT})"
                                    f"\n\nFeature: {feature_id}",
                                )
                                print(f"   REFUSED ({UNDECLARED_DRIVER_EDIT}) — "
                                      f"{_summary}")
                                halt_after_batch = True
                                break
                            _pinned_tree = os.environ.get(PINNED_BUILD_ENV_VAR)
                            _next_pin_tree = (
                                head_tree_hash(REPO_ROOT) if _pinned_tree
                                else None)
                            _warning = format_driver_staleness_warning(
                                wu.wu_id, _driver_paths,
                                pinned_tree=_pinned_tree,
                                next_pin_tree=_next_pin_tree)
                            if _warning:
                                print(_warning)
                                # Recorded for the gate-completion summary
                                # (FEAT-2026-0075/T03) — the immediate print
                                # above and this recording are independent;
                                # neither replaces the other.
                                driver_edits.append((wu.wu_id, _driver_paths))
                        # Smoke-import runner (FEAT-2026-0008/T03): after a
                        # successful verify() AND squash, run each
                        # `python3 -c "from X import Y"` line declared in the WU
                        # body. A non-zero exit fails the attempt — the squash
                        # is rolled back via `git reset --hard head_before` so
                        # the verify-passing-but-smoke-failing tree does not
                        # remain in history. Rollback FIRST (before event log
                        # and before the next attempt iterates) per WU
                        # escalation trigger 3.
                        smoke_cmds = extract_smoke_imports(wu.body)
                        if smoke_cmds:
                            smoke_ok, smoke_summary = run_smoke_imports(
                                smoke_cmds, Path("."),
                            )
                            if not smoke_ok:
                                reset_preserving_events(head_before, events_path,
                                                        untracked_before=untracked_before)
                                wu_events.append(emit_attempt_outcome(
                                    wu, attempt, "smoke_import_failed",
                                    attempts_usage[-1],
                                    failure_class="smoke_import_failed",
                                    failure_signature="run_smoke_imports",
                                    files_touched=_refusal_touched,
                                    extras={"summary": smoke_summary},
                                ))
                                refusal_history.append(
                                    (smoke_summary, _refusal_touched))
                                attempt_notes.append((attempt, smoke_summary))
                                failure_note = smoke_summary
                                print(f"   SMOKE FAIL attempt "
                                      f"{attempt}/{wu_max_attempts}")
                                continue
                        # Closing deliverable guard (FEAT-2026-0015/T07):
                        # fires after smoke, before terminal-flip bookkeeping.
                        closing_ok, closing_summary = assert_closing_deliverables(
                            wu, feature_dir, REPO_ROOT, head_before,
                        )
                        if not closing_ok:
                            reset_preserving_events(head_before, events_path,
                                                    untracked_before=untracked_before)
                            # `assertion` names the primary (first) failing
                            # assertion. With aggregation (#72) closing_summary
                            # may list several; the first `assert_*` token is the
                            # primary one and keeps the event field queryable.
                            _assert_m = re.search(r"assert_\w+", closing_summary)
                            _closing_assertion = (
                                _assert_m.group(0) if _assert_m
                                else closing_summary.split(":", 1)[0].strip()
                            )
                            wu_events.append(emit_attempt_outcome(
                                wu, attempt, "closing_deliverable_missing",
                                attempts_usage[-1],
                                failure_class="guard_refusal",
                                # The SPECIFIC failing assertion, not a constant:
                                # assert_changelog_entry_for_contract_changes and
                                # assert_cost_analysis_section_when_met are
                                # different failures and must not share a cluster.
                                failure_signature=_closing_assertion,
                                failure_excerpt=extract_failure_excerpt(closing_summary),
                                files_touched=_refusal_touched,
                                extras={
                                    "assertion": _closing_assertion,
                                    "summary": closing_summary,
                                },
                            ))
                            refusal_history.append(
                                (closing_summary, _refusal_touched))
                            attempt_notes.append((attempt, closing_summary))
                            failure_note = closing_summary
                            print(
                                f"   CLOSING DELIVERABLE MISSING attempt "
                                f"{attempt}/{wu_max_attempts} — {closing_summary}"
                            )
                            continue
                        # Deliverable-presence gate (FEAT-2026-0022/T02):
                        # fires after smoke and closing-deliverable guards,
                        # before the empty-files catch-all so the named-path
                        # diagnostic wins. Every path the WU declared in
                        # `produces:` must exist on disk and be non-empty; an
                        # absent or zero-length declared deliverable refuses the
                        # pass (the partial-bundle hollow pass,
                        # FEAT-2026-0020/T12). Opt-out: a WU with empty
                        # `produces:` never fires this — existing behavior for
                        # every current WU is unchanged.
                        deliv_ok, deliv_summary = assert_declared_deliverables(wu)
                        if not deliv_ok:
                            _deliv_note, _deliv_event = (
                                refuse_deliverable_missing(
                                    wu, attempt, attempts_usage[-1],
                                    deliv_summary, _refusal_touched,
                                    cfg=cfg, head_before=head_before,
                                    events_path=events_path,
                                    untracked_before=untracked_before,
                                    tree_before=tree_before,
                                    verification_ran=True,
                                    changed=(git_diff_names(head_before, sha)
                                             if sha else []),
                                ))
                            wu_events.append(_deliv_event)
                            refusal_history.append(
                                (deliv_summary, _refusal_touched))
                            attempt_notes.append((attempt, _deliv_note))
                            # #1415: hand the next attempt the present/absent
                            # split and what was actually written, not the
                            # one-line summary a human already sees.
                            failure_note = _deliv_note
                            print(
                                f"   DELIVERABLE MISSING attempt "
                                f"{attempt}/{wu_max_attempts} — {deliv_summary}"
                            )
                            continue
                        # Empty-files escalation (FEAT-2026-0022/T03): compute
                        # the post-squash touched-paths list ONCE here and reuse
                        # it for the passed event below. An implementation WU
                        # whose squash names only its own WU file + events.jsonl
                        # produced no deliverable — refuse the pass, MAX_ATTEMPTS
                        # exhaustion escalates via existing machinery.
                        touched = git_diff_names(head_before, sha) if sha else []
                        # Justified-unchanged `produces:` entries this attempt
                        # (#3268); filled by the produces guard below, recorded
                        # on the passed event.
                        _produces_justified: list = []
                        impl_ok, impl_summary = assert_implementation_touched_files(
                            wu, touched,
                        )
                        if not impl_ok:
                            _impl_note, _impl_event = (
                                refuse_no_deliverable_files(
                                    wu, attempt, attempts_usage[-1],
                                    impl_summary, _refusal_touched,
                                    cfg=cfg, head_before=head_before,
                                    events_path=events_path,
                                    untracked_before=untracked_before,
                                    tree_before=tree_before,
                                    verification_ran=True,
                                    changed=touched,
                                ))
                            wu_events.append(_impl_event)
                            refusal_history.append(
                                (impl_summary, _refusal_touched))
                            attempt_notes.append((attempt, _impl_note))
                            failure_note = _impl_note
                            print(
                                f"   NO DELIVERABLE FILES attempt "
                                f"{attempt}/{wu_max_attempts}"
                            )
                            continue
                        # Produces-vs-diff cross-check (#198): the presence gate
                        # above cannot see a WU that declared pre-existing files
                        # it never touched (the FEAT-2026-0049/T06 done-without-
                        # delivering shape). Every produces: entry must match a
                        # path in this WU's squash diff; otherwise refuse the
                        # pass, roll back the squash, retry within budget.
                        # An unmatched entry the RESULT justified under
                        # `produces_unchanged:` is accepted, not refused —
                        # the escape hatch result-contract.md closing
                        # obligation 1 always promised and the driver never
                        # read (#3268). Only the still-unjustified entries
                        # refuse; the accepted ones are recorded on the
                        # passed event.
                        _prod_remaining, _produces_justified, _produces_amended = (
                            decide_produces_in_diff(
                                wu, touched, wu.result_block, cfg))
                        for _pj in _produces_justified:
                            print(f"   produces: {_pj['path']} unchanged, "
                                  f"justified — {_pj['justification'][:120]}")
                        if _produces_amended:
                            apply_produces_amendment(wu, _produces_amended)
                        if _prod_remaining:
                            prod_summary, _prod_note, _prod_event = (
                                refuse_produces_not_in_diff(
                                    wu, attempt, attempts_usage[-1],
                                    _prod_remaining, touched,
                                    cfg=cfg, head_before=head_before,
                                    events_path=events_path,
                                    untracked_before=untracked_before,
                                    tree_before=tree_before,
                                    verification_ran=True,
                                ))
                            wu_events.append(_prod_event)
                            # `+=`, not the `.` `append(` call other guard
                            # sites use: that exact call shape is what
                            # test_every_guard_refusal_records_into_the_refusal_ledger
                            # counts, scoped to GUARD_REFUSAL_OUTCOMES (#597)
                            # — `produces_not_in_diff` is deliberately outside
                            # that set (its summary embeds a varying path
                            # list, not the fixed deterministic text that
                            # test classifies). This records the same tuple
                            # into the same list without joining that count.
                            refusal_history += [(prod_summary, _refusal_touched)]
                            attempt_notes.append((attempt, _prod_note))
                            failure_note = _prod_note
                            print(
                                f"   PRODUCES NOT IN DIFF attempt "
                                f"{attempt}/{wu_max_attempts} — {prod_summary}"
                            )
                            continue
                        # Auto-mode LEARNINGS staging invariant
                        # (FEAT-2026-0053/T09): checked HERE, at the WU's own
                        # squash, with the correct pre-squash head_before —
                        # NOT via the POST_PASS_INVARIANTS_BY_TYPE["close"]
                        # dispatch site, which fires after fire_terminal_flips
                        # with head_before rebound to the already-current
                        # HEAD (a same-commit diff that can never see this
                        # WU's own changes). close-intermediate has no
                        # terminal-flip step, so this is its only guard site.
                        if wu.type in ("close", "close-intermediate"):
                            stage_ok, stage_reason = assert_learnings_staged_under_auto(
                                wu, feature_dir, REPO_ROOT, head_before,
                            )
                            if not stage_ok:
                                reset_preserving_events(
                                    head_before, events_path,
                                    untracked_before=untracked_before,
                                )
                                wu_events.append(emit_attempt_outcome(
                                    wu, attempt, "learnings_not_staged",
                                    attempts_usage[-1],
                                    failure_class="guard_refusal",
                                    failure_signature="assert_learnings_staged_under_auto",
                                    failure_excerpt=extract_failure_excerpt(stage_reason),
                                    files_touched=_refusal_touched,
                                    extras={"summary": stage_reason},
                                ))
                                refusal_history.append(
                                    (stage_reason, _refusal_touched))
                                attempt_notes.append((attempt, stage_reason))
                                failure_note = stage_reason
                                print(
                                    f"   LEARNINGS NOT STAGED attempt "
                                    f"{attempt}/{wu_max_attempts} — {stage_reason}"
                                )
                                continue
                        if wu.type == "close" and gate is gates[-1]:
                            # close-p halt (FEAT-LOOP-2026-0272/T04): a `light`
                            # close with an unplanned, unacknowledged change
                            # stops for a person here — after the closing
                            # guards, before the judge. No attempt is charged;
                            # the close's squash is discarded.
                            _unplanned = unplanned_contract_changes(
                                wu, feature_dir, gate.number)
                            if _unplanned:
                                # Drop the squash: the close re-runs from the
                                # operator's decision, and a re-dispatch that
                                # rewrote an already-committed retrospective
                                # would present close-c an empty diff. The
                                # changes are named in the escalation.
                                reset_preserving_events(
                                    head_before, events_path,
                                    untracked_before=untracked_before)
                                # #3990: the attempt is given back, not
                                # charged, but its session's cost is recorded
                                # like `could_not_run`'s, so the unit's cost
                                # stays the sum of its outcomes (0271). Built
                                # before the cost write so its timestamp falls
                                # before `cost_settled_through`: it is settled.
                                wu_events.append(emit_attempt_outcome(
                                    wu, attempt, "unplanned_contract_change",
                                    attempts_usage[-1],
                                    extras={"changes": list(_unplanned)},
                                ))
                                write_cost_to_wu(backend, wu, cum_usage)
                                halt_for_unplanned_contract_change(
                                    wu, backend, feature_dir, feature_id,
                                    gate.number, events_path, _unplanned,
                                    done_ids, attempts_charged=attempt - 1,
                                    pending_events=wu_events)
                                blocked = True
                                break
                        if wu.type == "close":
                            # The judge (FEAT-2026-0100/T02) runs HERE: after
                            # the closing-deliverable guards above (so it never
                            # judges a structurally incomplete close) and
                            # before the re-read below (so a lowered verdict
                            # reaches the flips, FOLLOW-UPS filing and
                            # gate-status through the one field they all read).
                            # Terminal closes only — an intermediate gate keeps
                            # its ceremony until its next-gate plan is itself
                            # judged.
                            _judged = None
                            _judge_t0 = time.monotonic()
                            if gate is gates[-1]:
                                try:
                                    _judged = judge_close(
                                        wu, feature_dir, REPO_ROOT, gate=gate,
                                        cfg=cfg,
                                    )
                                except Exception as _exc:  # noqa: BLE001
                                    # A defect in the judge path neither vetoes
                                    # nor passes the close: it is recorded as
                                    # unjudged and, over a `met`, withholds
                                    # the terminal flips below (#3620).
                                    _judged = {
                                        "unjudged": True,
                                        "gate": gate.number,
                                        "close_verdict": wu.verdict,
                                        "judge_verdict": None,
                                        "verdict": wu.verdict,
                                        "lowered": False,
                                        "disagreed": False,
                                        "findings": 0,
                                        "reason": (f"judge_close raised: "
                                                   f"{type(_exc).__name__}: {_exc}"),
                                    }
                                    print(f"   JUDGE ERROR — {_judged['reason']}")
                                record_judge_cost_fold(
                                    backend, wu, attempts_usage[-1], cum_usage,
                                    _judged, feature_id)
                                _judged = {**_judged, "duration_seconds": round(
                                    time.monotonic() - _judge_t0, 3)}
                                wu_events.append(build_event(
                                    "judged", wu.wu_id, _judged))
                            # Re-read frontmatter post-squash: the agent writes
                            # `verdict:` to the WU file DURING dispatch, but
                            # `wu.verdict` was populated by `load_wu` BEFORE
                            # dispatch. Without this re-read, the agent's
                            # verdict write is invisible to the close-path
                            # check and `fire_terminal_flips` never fires.
                            # Surfaced FEAT-2026-0015/G2-CLOSE: verdict: met
                            # written by agent; in-memory wu.verdict stayed
                            # None; terminal flips skipped silently.
                            wu_fm_post, _ = read_frontmatter(wu.file)
                            wu.verdict = wu_fm_post.get("verdict") or None
                            close_wu_completed = wu
                            # #3620: a terminal `met` no judge reviewed (timed
                            # out, could not run, unreadable, or a defect in
                            # its path) is neither vetoed nor passed. The
                            # verdict stays as the close wrote it, the flips
                            # are withheld and the run halts for a human.
                            if (gate is gates[-1] and _judged is not None
                                    and _judged.get("unjudged")
                                    and verdict_permits_terminal_flips(
                                        wu.verdict)):
                                judge_unavailable_reason = (
                                    _judged.get("reason") or "no judge verdict")
                                wu_events.append(build_event(
                                    "human_escalation", wu.wu_id, {
                                        "reason":
                                            HALT_REASON_JUDGE_UNAVAILABLE_TERMINAL,
                                        "gate": gate.number,
                                        "close_verdict": wu.verdict,
                                        "judge_reason": judge_unavailable_reason,
                                        "message": judge_unavailable_message(
                                            gate.number,
                                            judge_unavailable_reason),
                                    }))
                            if (verdict_permits_terminal_flips(wu.verdict)
                                    and judge_unavailable_reason is None):
                                close_wu_for_terminal = wu
                            else:
                                # Hedged verdict: revert EVERY terminal surface
                                # the agent's close ceremony may have flipped,
                                # not just PLAN.md (#195 — reverting one of two
                                # surfaces left roadmap `done` vs PLAN `active`).
                                reverted = revert_terminal_surfaces(
                                    wu, feature_dir, REPO_ROOT,
                                )
                                if reverted:
                                    commit_bookkeeping(
                                        reverted,
                                        f"chore(loop): {wu.wu_id} revert terminal"
                                        f" surfaces (hedged verdict)"
                                        f"\n\nFeature: {wu.wu_id}",
                                    )
                        elif _legacy_4wu_terminal_close_complete(
                            wu, units, gate, gates,
                        ):
                            # Legacy 4-WU close sequence completed on terminal gate
                            # (issue #16). The pre-FEAT-2026-0015 shape
                            # (retrospective + lessons + docs + plan-next) has no
                            # close-type WU and no verdict field. Treat the
                            # plan-next pass as terminating-equivalent so the
                            # post-loop block fires fire_terminal_flips.
                            close_wu_for_terminal = wu
                        # FEAT-2026-0018/T07 — plan-next-draft lint hook (warn-only v1)
                        if wu.type == "plan-next":
                            try:
                                # Package-relative + function-local: lint_plan
                                # imports `from .loop import VERDICT_VALUES`, so a
                                # module-top import would be circular; the old
                                # flat (top-level) form broke once the driver
                                # ships as a pip package (#100).
                                from .lint_plan import lint_plan_next_draft
                                _warns = lint_plan_next_draft(feature_dir, gate.number)
                            except Exception as _exc:  # noqa: BLE001 — warn-only
                                # driver guard: a lint-hook bug must not crash
                                # the run; the exception is bound and surfaced
                                # to the operator via the warning, not swallowed.
                                _warns = [f"lint_plan_next_draft raised: {_exc}"]
                            for _w in _warns:
                                print(f"   WARN (plan-next-draft lint): {_w}")
                            if _warns:
                                wu_events.append(build_event(
                                    "plan_next_draft_lint", wu.wu_id,
                                    {"gate": gate.number, "warns": list(_warns),
                                     "blocking": False},
                                ))
                        _pass_extras = (
                            {"produces_justified": _produces_justified}
                            if _produces_justified else {}
                        )
                        if _produces_amended:
                            _pass_extras["produces_amended"] = _produces_amended
                        if wu.auto_repaired_files_changed:
                            _pass_extras["auto_repaired_files_changed"] = (
                                wu.auto_repaired_files_changed
                            )
                            print(
                                "   auto-repaired files_changed — dropped "
                                f"untouched non-deliverable(s): "
                                f"{', '.join(wu.auto_repaired_files_changed)}"
                            )
                        wu_events.append(emit_attempt_outcome(
                            wu, attempt, "passed",
                            attempts_usage[-1],
                            files_touched=touched,
                            agent_status="complete",
                            agent_blocked_reason=None,
                            extras=(_pass_extras or None),
                        ))
                        # Lifetime fields (#199): a retrospective must be able
                        # to compute rework-vs-new-work and planned-vs-actual
                        # per WU from this one event, without reconciling
                        # re-arm generations by hand. cumulative_* frontmatter
                        # holds prior cycles' totals (folded at re-arm
                        # dispatch); this cycle's numbers are added here.
                        _fm_done, _ = read_frontmatter(wu.file)
                        _prior_cost = _fm_done.get("cumulative_cost_usd")
                        _prior_cost = (float(_prior_cost)
                                       if isinstance(_prior_cost, (int, float))
                                       and not isinstance(_prior_cost, bool)
                                       else 0.0)
                        _prior_attempts = _fm_done.get("cumulative_attempts")
                        _prior_attempts = (int(_prior_attempts)
                                           if isinstance(_prior_attempts, int)
                                           and not isinstance(_prior_attempts, bool)
                                           else 0)
                        _planned = _fm_done.get("planned_cost_usd")
                        _planned = (float(_planned)
                                    if isinstance(_planned, (int, float))
                                    and not isinstance(_planned, bool)
                                    else None)
                        wu_events.append(build_event("task_completed", wu.wu_id, {
                            "attempts": attempt,
                            "attempts_usage": attempts_usage,
                            "type": wu.type,
                            "re_arm_count": re_arm_count,
                            "cost_usd": round(cum_usage["cost_usd"], 6),
                            "cumulative_cost_usd": round(
                                _prior_cost + cum_usage["cost_usd"], 6),
                            "last_attempt_cost_usd": round(float(
                                attempts_usage[-1].get("cost_usd", 0.0)), 6),
                            "recovered_cost_usd": round(sum(
                                r["cost_usd"] for r in recovered_attempts), 6),
                            "recovered_attempts": recovered_attempts,
                            "attempts_lifetime": _prior_attempts + attempt,
                            "planned_cost_usd": _planned,
                            "wall_seconds": unit_wall_seconds(
                                events_path, wu.wu_id, re_arm_count,
                                wu_events),
                        }))
                        done_ids.add(wu.wu_id)
                        dispatch_order.append(wu.wu_id)
                        flush_events(events_path, wu_events)
                        _progress.report_event("unit_completed", wu.wu_id)
                        # Post-dispatch budget breach check (#T03, #2174): the
                        # pre-dispatch brake above only ever sees spend
                        # BEFORE the next WU it would halt in front of, so a
                        # gate's own final WU can breach budget with no
                        # subsequent dispatch left to catch it. Evaluated
                        # once every OTHER WU in this gate is done — a gate
                        # with more pending WUs already gets the pre-dispatch
                        # halt on its next iteration, so this never
                        # double-reports the same overrun. Called AFTER the
                        # flush above so this WU's own attempt_outcome/cost
                        # is already on disk for gate_spent_usd to sum.
                        _gate_dict = {"file": gate.file.name,
                                      "work_units": gate.refs}
                        _report_post_dispatch_budget_breach_if_final(
                            feat_fm, _gate_dict, feature_dir, gate.number,
                            units, done_ids, wu, events_path,
                        )
                        print(f"   PASS — committed {sha}")
                        break

                    if outcome == "files_changed_mismatch":
                        # RESULT declared files_changed paths that show no diff
                        # against head_before. Treat as a failed attempt: skip
                        # squash, reset the tree, record evidence, retry within
                        # budget. payload is the list of unchanged paths.
                        _mm_paths = list(payload)
                        note = (
                            "The RESULT block declared these `files_changed` "
                            "paths, but each shows NO diff against HEAD before "
                            "this attempt:\n"
                            + _annotate_unchanged_paths(_mm_paths)
                            + "\n\nDeclaring an unchanged path is what fails this "
                              "guard. For each path: if it did NOT need changing, "
                              "OMIT it from `files_changed` (declare only files you "
                              "actually edit); if it SHOULD have changed, make the "
                              "edit this attempt. A `(missing)` path was never "
                              "created; a `(no diff)` path exists but is unchanged."
                        )
                        # Populate failure_class/signature/excerpt (#182): a
                        # driver-side rejection previously emitted all-null, so
                        # events.jsonl — and gate-status, which reads only it —
                        # showed empty columns exactly where the diagnosis lives.
                        _mm_sig = ", ".join(
                            sorted({Path(str(p)).name for p in _mm_paths})
                        )[:100] or "unchanged"
                        _mm_excerpt = extract_failure_excerpt(note)
                        note, _mm_retained = _resolve_guard_refusal_tree(
                            cfg, head_before, events_path,
                            untracked_before, note,
                            failure_class="files_changed_mismatch",
                        )
                        wu_events.append(emit_attempt_outcome(
                            wu, attempt, "files_changed_mismatch",
                            attempts_usage[-1],
                            failure_class="files_changed_mismatch",
                            failure_signature=_mm_sig,
                            failure_excerpt=_mm_excerpt,
                            extras={"unchanged_paths": _mm_paths,
                                    "tree_retained": _mm_retained},
                        ))
                        attempt_notes.append((attempt, note))
                        failure_note = note
                        print(f"   FILES_CHANGED MISMATCH attempt "
                              f"{attempt}/{wu_max_attempts} — {len(payload)} path(s) "
                              f"unchanged")
                        continue

                    # outcome == "failed": evidence in payload, retry within budget.
                    # Per-attempt notes are buffered (not written to disk) so they
                    # ride with the spinning-escalation commit if we exhaust
                    # attempts; on eventual PASS they're discarded as scratch.
                    # Fold the rejected working-tree diff into the buffered
                    # evidence NOW, before the reset below discards it (#168).
                    # Signature/excerpt parsing stays on the raw payload.
                    _cnr = detect_could_not_run(payload, cfg)
                    if _cnr is not None:
                        # FEAT-LOOP-2026-0267: the environment refused the gate.
                        # Given back like `undeclared_driver_edit`, never
                        # retried, no spinning/re-plan/baseline probe.
                        reset_preserving_events(
                            head_before, events_path,
                            untracked_before=untracked_before)
                        attempt_notes.append((attempt, payload))
                        note_paths = persist_attempt_notes(
                            work_dir, wu.wu_id, attempt_notes)
                        wu_events.append(emit_attempt_outcome(
                            wu, attempt, "could_not_run",
                            attempts_usage[-1],
                            failure_class=_cnr["failure_class"],
                            failure_signature=_cnr["marker"],
                            failure_excerpt=_cnr["output"],
                            extras={"gate": _cnr["gate"],
                                    "command": _cnr["command"],
                                    "marker": _cnr["marker"],
                                    "output": _cnr["output"]},
                        ))
                        _cnr_message = format_could_not_run_brief(
                            wu, _cnr, resume_command_for(feature_id))
                        wu_events.append(build_event(
                            "human_escalation", wu.wu_id, {
                                "reason": "could_not_run",
                                "gate": _cnr["gate"],
                                "marker": _cnr["marker"],
                                "failure_class": _cnr["failure_class"],
                                "attempts": attempt - 1,
                                "attempts_usage": attempts_usage,
                                "message": _cnr_message,
                            }))
                        backend.set_wu(wu, "attempts", attempt - 1)
                        backend.set_wu(wu, "status", "blocked_human")
                        backend.set_wu(wu, "escalation_reason",
                                       "could_not_run")
                        write_cost_to_wu(backend, wu, cum_usage)
                        flush_events(events_path, wu_events)
                        _progress_path = record_progress_entry(
                            feature_dir, wu, attempt, "could_not_run")
                        commit_bookkeeping(
                            [wu.file, events_path, _progress_path,
                             *note_paths],
                            f"chore(loop): {wu.wu_id} blocked_human "
                            f"(could_not_run, attempt {attempt} not charged)"
                            f"\n\nFeature: {wu.wu_id}",
                        )
                        print(f"\n{_cnr_message}")
                        blocked = True
                        break
                    _diff = capture_working_tree_diff(head_before)
                    _evidence = payload
                    if _diff:
                        _evidence = (
                            payload
                            + "\n\n## Rejected working-tree diff "
                              "(discarded by git reset on block)\n\n"
                            + "```diff\n" + _diff + "\n```\n"
                        )
                    attempt_notes.append((attempt, _evidence))
                    _fc, _fs = parse_gate_failure_signature(payload)
                    _ex = extract_failure_excerpt(payload)
                    _failing_tests = (
                        failing_tests_for_gate_report(payload) if _fc == "tests"
                        else []
                    )
                    replan_history.append({
                        "attempt": attempt,
                        "failure_class": _fc,
                        "failure_signature": _fs,
                        "note": _evidence,
                    })
                    # `failure_note` is built AFTER the retain/reset decision
                    # below (#2650): its lead depends on whether the tree
                    # survived, and #175 fix 1's directive is only true for
                    # the discard path.
                    wu_events.append(emit_attempt_outcome(
                        wu, attempt, "failed",
                        attempts_usage[-1],
                        failure_class=_fc,
                        failure_signature=_fs,
                        failure_excerpt=_ex,
                        files_touched=git_diff_names(head_before, "HEAD"),
                        agent_status="complete",
                        agent_blocked_reason=None,
                        failing_tests=_failing_tests,
                    ))
                    # T04/T02: halt early when the same failing set repeats.
                    if detect_spinning_signature_repeat(
                            (_fc, _fs), prior_failure_signature,
                            _failing_tests, prior_failing_tests,
                            _ex, prior_failure_excerpt):
                        _sig_message = escalate_unit(
                            wu, gate.number, sorted(done_ids),
                            [w.wu_id for w in units
                             if w.wu_id != wu.wu_id
                             and w.status not in (DONE, "abandoned")],
                            "spinning_signature_repeat", resume_command_for(feature_id),
                            wu_max_attempts, attempt_outcomes,
                            replanned_this_wu,
                        )
                        wu_events.append(build_event("human_escalation", wu.wu_id, {
                            "reason": "spinning_signature_repeat",
                            "failure_class": _fc,
                            "failure_signature": _fs,
                            "failing_tests": _failing_tests,
                            "attempts": attempt,
                            "attempts_usage": attempts_usage,
                            "message": _sig_message,
                        }))
                        reset_preserving_events(head_before, events_path,
                                                untracked_before=untracked_before)
                        # Persist buffered evidence (verify output + rejected
                        # diff) AFTER the reset — work/ is gitignored so the
                        # reset leaves it untouched, and this makes a
                        # signature-repeat block diagnosable like the
                        # exhausted-attempts path (#168).
                        note_paths = persist_attempt_notes(
                            work_dir, wu.wu_id, attempt_notes)
                        backend.set_wu(wu, "status", "blocked_human")
                        backend.set_wu(wu, "attempts", attempt)
                        # Stamp the escalation identity into frontmatter (#200):
                        # the re-arm reproduction gate needs the exact signature
                        # at the NEXT dispatch, and events.jsonl is not read on
                        # the dispatch path. Rides the same bookkeeping commit.
                        backend.set_wu(wu, "escalation_reason",
                                       "spinning_signature_repeat")
                        backend.set_wu(wu, "escalation_failure_class", _fc or "")
                        backend.set_wu(wu, "escalation_failure_signature",
                                       _fs or "")
                        write_cost_to_wu(backend, wu, cum_usage)
                        flush_events(events_path, wu_events)
                        # Post-dispatch budget breach check (#2174): a
                        # blocked_human terminal outcome ends this gate's
                        # advancement just as surely as a `done` one, so the
                        # gate's own final WU must be checked here too — not
                        # only on the all-`done` shape (see
                        # `_report_post_dispatch_budget_breach_if_final`).
                        _gate_dict = {"file": gate.file.name,
                                      "work_units": gate.refs}
                        _report_post_dispatch_budget_breach_if_final(
                            feat_fm, _gate_dict, feature_dir, gate.number,
                            units, done_ids, wu, events_path,
                        )
                        _progress_path = record_progress_entry(
                            feature_dir, wu, attempt, "spinning_signature_repeat")
                        commit_bookkeeping(
                            [wu.file, events_path, _progress_path, *note_paths],
                            f"chore(loop): {wu.wu_id} blocked_human "
                            f"(spinning_signature_repeat, attempt {attempt})"
                            f"\n\nFeature: {wu.wu_id}",
                        )
                        print(f"   BLOCKED — spinning signature repeat at "
                              f"attempt {attempt}/{wu_max_attempts}")
                        blocked = True
                        break
                    if (_fc, _fs) != ("other", "no_gate_marker"):
                        prior_failure_signature = (_fc, _fs)
                        prior_failing_tests = _failing_tests
                        prior_failure_excerpt = _ex
                    flush_events(events_path, wu_events)
                    wu_events.clear()
                    # Convergent units iterate instead of restarting (#2650).
                    # `retained` also flips the retry directive: telling a
                    # session its work "was DISCARDED" when the tree is still
                    # there makes it re-author from scratch.
                    _retained = False
                    if wu.iterate_on_failure:
                        _findings = parse_convergence_findings(payload)
                        _action, convergence = decide_convergence_action(
                            _findings, convergence)
                        if _action == "retain":
                            _retained = True
                            _best_diff = capture_working_tree_diff(head_before)
                            print(f"   iterating — findings {_findings}, "
                                  f"tree retained")
                        elif _action == "restore":
                            reset_preserving_events(
                                head_before, events_path,
                                untracked_before=untracked_before)
                            if _best_diff and apply_diff(_best_diff):
                                _retained = True
                                print(f"   no progress (findings {_findings}) "
                                      f"— restored best tree "
                                      f"({convergence.best_findings})")
                            else:
                                print(f"   no progress (findings {_findings}) "
                                      f"— reset to base")
                        elif _action == "escalate":
                            _converge_blocked = True
                        else:  # "reset" — no metric, cannot judge convergence
                            reset_preserving_events(
                                head_before, events_path,
                                untracked_before=untracked_before)
                            print("   no FINDINGS metric — reset to base")
                    else:
                        # `ignored_before` is passed HERE and nowhere else: this
                        # is the one reset whose tree is then measured by the
                        # attribution probe below, so it is the one place where
                        # the attempt's own gitignored output would be read as
                        # pre-existing breakage (#3330 defect 1).
                        reset_preserving_events(
                            head_before, events_path,
                            untracked_before=untracked_before,
                            ignored_before=ignored_before)
                        # Retroactive baseline attribution (FEAT-2026-0109/T01):
                        # decide, right after the reset above restores the
                        # tree the unit was dispatched against, whether this
                        # failure pre-existed the unit's own work. Reuses
                        # gate_baseline_check's tree-sha dedup (via
                        # attribute_failure_to_baseline) so a second failing
                        # unit at the same head_before does not re-probe.
                        # Convergent (`iterate_on_failure`) units are out of
                        # scope: their post-attempt tree is not reliably
                        # head_before, which attribution requires.
                        if baseline_probe_enabled(no_baseline_probe, cfg):
                            _attr_failing, _attr_fresh = (
                                attribute_failure_to_baseline(
                                    gate.file, feature_dir, cfg, head_before,
                                    wu.wu_id))
                            if _attr_fresh:
                                wu_events.append(build_event(
                                    "baseline_attribution", wu.wu_id, {
                                        "gate": gate.number,
                                        "failing": _attr_failing,
                                        "attributed_to": wu.wu_id,
                                    }))
                                wu_events.extend(
                                    build_phase_gate_events("baseline", wu.wu_id))
                            if _attr_failing:
                                # Pre-existing: this attempt did not cause the
                                # failure, so it is not counted against the
                                # unit's attempts (PLAN.md — the accepted
                                # cost is the one dispatch already spent, not
                                # a spent retry budget on top of it).
                                backend.set_wu(wu, "attempts", attempt - 1)
                                write_cost_to_wu(backend, wu, cum_usage)
                                backend.set_gate(gate, "awaiting_review")
                                escalation_message = (
                                    format_preexisting_gate_failure(
                                        gate.number, _attr_failing, feat_fm,
                                        done_unit_ids=[
                                            u.wu_id for u in units
                                            if u.status == "done"],
                                        attributed_to=wu.wu_id))
                                wu_events.append(build_event(
                                    "human_escalation", feature_id, {
                                        "reason": "preexisting_gate_failure",
                                        "gate": gate.number,
                                        "failing_gates": _attr_failing,
                                        "message": escalation_message,
                                        "attributed_to": wu.wu_id,
                                    }))
                                wu_events.append(build_arm_predicate_event(
                                    feature_dir, feature_id, gate.number))
                                flush_events(events_path, wu_events)
                                note_paths = persist_attempt_notes(
                                    work_dir, wu.wu_id, attempt_notes)
                                commit_bookkeeping(
                                    [wu.file, gate.file, events_path,
                                     *note_paths],
                                    f"chore(loop): gate {gate.number} "
                                    f"preexisting gate failure attributed to "
                                    f"{wu.wu_id} — awaiting_review"
                                    f"\n\nFeature: {feature_id}",
                                )
                                print(f"\n{escalation_message}")
                                if not session_batch:
                                    return 1
                                halt_after_batch = True
                                break
                            if _attr_fresh:
                                commit_bookkeeping(
                                    [gate.file],
                                    f"chore(loop): gate {gate.number} "
                                    f"baseline attributed clean after "
                                    f"{wu.wu_id}\n\nFeature: {feature_id}",
                                )
                    if _converge_blocked:
                        # A plateau escalates on the tree the attempt left
                        # (#3850).
                        _plateau_ref = settle_tree_before_escalation(
                            wu.wu_id, attempt, head_before, events_path,
                            wu.file, untracked_before)
                        note_paths = persist_attempt_notes(
                            work_dir, wu.wu_id, attempt_notes)
                        backend.set_wu(wu, "status", "blocked_human")
                        backend.set_wu(wu, "attempts", attempt)
                        backend.set_wu(wu, "escalation_reason",
                                       "convergence_plateau")
                        write_cost_to_wu(backend, wu, cum_usage)
                        _plateau_message = escalate_unit(
                            wu, gate.number, sorted(done_ids),
                            [w.wu_id for w in units
                             if w.wu_id != wu.wu_id
                             and w.status not in (DONE, "abandoned")],
                            "convergence_plateau", resume_command_for(feature_id),
                            wu_max_attempts, attempt_outcomes,
                            replanned_this_wu,
                        )
                        if _plateau_ref:
                            _plateau_message += saved_work_sentence(
                                head_before, _plateau_ref)
                        wu_events.append(build_event(
                            "human_escalation", wu.wu_id, {
                                "reason": "convergence_plateau",
                                "attempts": attempt,
                                "best_findings": convergence.best_findings,
                                "attempts_usage": attempts_usage,
                                "message": _plateau_message,
                                **({"saved_ref": _plateau_ref}
                                   if _plateau_ref else {}),
                            }))
                        flush_events(events_path, wu_events)
                        _progress_path = record_progress_entry(
                            feature_dir, wu, attempt, "convergence_plateau")
                        commit_bookkeeping(
                            [wu.file, events_path, _progress_path, *note_paths],
                            f"chore(loop): {wu.wu_id} blocked_human "
                            f"(convergence_plateau, attempt {attempt})"
                            f"\n\nFeature: {wu.wu_id}",
                        )
                        print(f"   BLOCKED — stopped converging at attempt "
                              f"{attempt}/{wu_max_attempts} "
                              f"(best findings {convergence.best_findings})")
                        blocked = True
                        break
                    # Re-plan trigger (FEAT-2026-0104/T02): ceiling-relative,
                    # not opt-in — `should_replan_instead_of_retry` applies to
                    # every unit whose next attempt would be its last
                    # permitted one, replacing T01's `replan_stub_trigger`
                    # tracer flag. Fires once this attempt — the unit's
                    # second-to-last permitted one — has failed, rewrites the
                    # body ahead of the LAST attempt, and reloads so both this
                    # local `wu` and the `units` list `ready()`/`stranded`
                    # read see the fresh object (#3 in PLAN.md's retrospective
                    # on the reverted first attempt). Does NOT touch the
                    # attempt counter — attempt still runs to
                    # `wu_max_attempts` on its own budget, so this cannot spin
                    # forever the way rewinding attempts to 0 did (#1 in the
                    # same retrospective). Only reached once the
                    # `detect_deterministic_refusal_repeat` and
                    # `spinning_signature_repeat` checks above have both
                    # declined to `break` this attempt loop — a repeated
                    # guard refusal or spinning signature escalates there and
                    # never reaches this trigger.
                    _replan, wu = replan_before_last_attempt(
                        wu, attempt, wu_max_attempts=wu_max_attempts,
                        replan_history=replan_history,
                        attempt_notes=attempt_notes, cum_usage=cum_usage,
                        attempts_usage=attempts_usage,
                        attempt_outcomes=attempt_outcomes,
                        wu_events=wu_events,
                        replanned_this_wu=replanned_this_wu, backend=backend,
                        work_dir=work_dir, feature_dir=feature_dir,
                        events_path=events_path, units=units,
                        done_ids=done_ids, gate=gate, feature_id=feature_id)
                    if _replan == "blocked":
                        blocked = True
                        break
                    if _replan == "replanned":
                        replanned_this_wu = True
                        failure_note = None
                        continue
                    failure_note = (
                        synthesize_retry_directive(_fc, retained=_retained)
                        + "\n\n## Gate output from the previous attempt\n\n"
                        + payload
                    )
                    print(f"   FAIL attempt {attempt}/{wu_max_attempts}")
                else:
                    # for-else: ran out of attempts without break = spinning.
                    # A failed or zero-token last attempt was reset in its
                    # branch above; a guard-refused one kept its tree for a
                    # repair that will not run, so save and reset it here
                    # (#3850). Flush attempt notes to disk for human
                    # inspection, mark the WU blocked_human, then commit it.
                    #
                    # Distinguish two spinning shapes in the event payload:
                    #   all_attempts_zero_token — every attempt billed 0 input
                    #     tokens (CLI/quota/connectivity issue, not a real
                    #     verification failure); no per-attempt notes to write.
                    #   spinning_detected — at least one attempt produced
                    #     output that failed verify(); per-attempt evidence is
                    #     buffered in attempt_notes.
                    all_zero = bool(attempt_outcomes) and all(
                        o == "zero_token" for o in attempt_outcomes)
                    reason = ("all_attempts_zero_token" if all_zero
                              else "spinning_detected")
                    _spin_ref = settle_tree_before_escalation(
                        wu.wu_id, attempt, head_before, events_path,
                        wu.file, untracked_before)
                    note_paths = persist_attempt_notes(
                        work_dir, wu.wu_id, attempt_notes)
                    backend.set_wu(wu, "status", "blocked_human")
                    backend.set_wu(wu, "attempts", wu_max_attempts)
                    write_cost_to_wu(backend, wu, cum_usage)
                    _spinout_brief = format_spinout_escalation_brief(
                        wu=wu,
                        gate_number=gate.number,
                        done_wu_ids=sorted(done_ids),
                        remaining_wu_ids=[
                            w.wu_id for w in units
                            if w.wu_id != wu.wu_id
                            and w.status not in (DONE, "abandoned")],
                        reason=reason,
                        wu_max_attempts=wu_max_attempts,
                        attempt_outcomes=attempt_outcomes,
                        replanned=replanned_this_wu,
                        resume_command=resume_command_for(feature_id),
                    )
                    if _spin_ref:
                        _spinout_brief += saved_work_sentence(
                            head_before, _spin_ref)
                    wu_events.append(build_event("human_escalation", wu.wu_id, {
                        "reason": reason,
                        "failure_class": _fc,
                        "failure_signature": _fs,
                        "failing_tests": _failing_tests,
                        "attempts": wu_max_attempts,
                        "attempts_usage": attempts_usage,
                        "message": _spinout_brief,
                        **({"saved_ref": _spin_ref} if _spin_ref else {}),
                    }))
                    flush_events(events_path, wu_events)
                    # Post-dispatch budget breach check (#2174): see the
                    # spinning_signature_repeat block above — attempt
                    # exhaustion is the other blocked_human terminal shape
                    # the original all-`done` guard missed.
                    _gate_dict = {"file": gate.file.name,
                                  "work_units": gate.refs}
                    _report_post_dispatch_budget_breach_if_final(
                        feat_fm, _gate_dict, feature_dir, gate.number,
                        units, done_ids, wu, events_path,
                    )
                    _progress_path = (
                        record_progress_entry(feature_dir, wu, wu_max_attempts, reason)
                        if not all_zero else None
                    )
                    commit_bookkeeping(
                        [wu.file, events_path,
                         *([_progress_path] if _progress_path else []),
                         *note_paths],
                        f"chore(loop): {wu.wu_id} blocked_human "
                        f"({reason}, {wu_max_attempts} attempts)"
                        f"\n\nFeature: {wu.wu_id}",
                    )
                    print(f"\n{_spinout_brief}")
                    blocked = True

            if halt_after_batch:
                session_batch.walk(None, events_path, feature_id)
                _print_batch_summary()
                return 1

        if blocked:
            _print_batch_summary()
            print("\nGate halted: work unit(s) need human attention.")
            return 1

        # A WU that `depends_on` an `abandoned` sibling never becomes ready —
        # ready() only treats `done` as a satisfied dependency (#2396) — so the
        # frontier can go empty with substantive WUs (often the whole closing
        # sequence) still `pending`. Nothing above sets `blocked` for that
        # case, so without this check the run falls through to the
        # gate-complete path below and announces a closing sequence that never
        # ran. Refuse instead: "nothing left ready" and "the gate finished"
        # are different states and must not print the same message.
        # P5 (FEAT-LOOP-2026-0262/T05): the decision lives in stop_rules.
        _blocked_stop = stop_rules.blocked_stop(
            units, done_ids, gate_number=gate.number)
        stranded = ([u for u in units if u.wu_id in _blocked_stop.wu_ids]
                    if _blocked_stop is not None else [])
        # A `human` unit already halted on in an earlier run sits at
        # `blocked_human` (FEAT-2026-0085/T04), which `ready()` never returns,
        # so the frontier goes empty and it lands here. Its cause is known and
        # is not an abandoned dependency — re-print its brief rather than send
        # the operator to inspect a dependency graph that is fine.
        awaiting_human = [u for u in stranded
                          if u.type == HUMAN_WU_TYPE and u.status == "blocked_human"]
        if awaiting_human and not dry_run:
            for _hwu in awaiting_human:
                print("\n" + format_human_unit_brief(
                    _hwu, gate.number, sorted(done_ids),
                    [u.wu_id for u in stranded if u.wu_id != _hwu.wu_id],
                    resume_command_for(feature_id),
                ))
            return 1
        # Only waiting units (and what sits behind them) stand in the way: the
        # run is not stuck and nobody is needed, so it ends with its own code
        # and a later run resumes the units (FEAT-LOOP-2026-0263).
        _waiting_stop = stop_rules.waiting_stop(
            units, done_ids, gate_number=gate.number)
        if _waiting_stop is not None:
            _print_batch_summary()
            print(format_waiting_halt(
                [u for u in units if u.wu_id in _waiting_stop.wu_ids],
                gate.number, resume_command_for(feature_id)))
            _progress.note_waiting_stop()
            return EXIT_WAITING
        if stranded:
            # #3323: name the cause that applies rather than always blaming an
            # abandoned dependency. `units` is this gate's full set, so the
            # abandoned ids come from it.
            print(describe_stranded_units(
                stranded, gate_number=gate.number,
                abandoned_ids={u.wu_id for u in units if u.status == "abandoned"},
            ))
            return 1

        if dry_run:
            print(f"\n(dry run) Gate {gate.number} would complete and await review.")
            return 0

        # Driver staleness gate summary (FEAT-2026-0075/T03): names which
        # units in THIS gate edited the driver and which units this same
        # process dispatched afterward, so a close reads the fact instead of
        # reconstructing it from `ps` output and `started_at` timestamps
        # (`[FEAT-2026-0057/G1-CLOSE/driver-edits-need-a-restart]` rule (b)).
        # Independent of T02's immediate warning at the squash site — this is
        # the gate-end half, printed before the gate flips to awaiting_review.
        staleness_gate_events: list = []
        # #1039: `driver_edits` is this process's list; a gate that halted for
        # a restart reaches completion in a fresh process with an empty one.
        # The halt events carry what the earlier process saw.
        _gate_edits = merge_gate_driver_edits(
            driver_edits, gate_driver_edits_from_events(feature_dir, gate.number))
        if _gate_edits:
            # Units this process dispatched after its OWN first edit executed
            # the pre-edit module; units dispatched by a fresh process after
            # a halt did not, so only this process's edits define the cut.
            if driver_edits and driver_edits[0][0] in dispatch_order:
                _first_edit_idx = dispatch_order.index(driver_edits[0][0])
                _dispatched_after = dispatch_order[_first_edit_idx + 1:]
            else:
                _dispatched_after = []
            _pinned_tree = os.environ.get(PINNED_BUILD_ENV_VAR)
            _next_pin_tree = (
                head_tree_hash(REPO_ROOT) if _pinned_tree else None)
            _staleness_summary = format_driver_staleness_summary(
                _gate_edits, _dispatched_after,
                pinned_tree=_pinned_tree, next_pin_tree=_next_pin_tree)
            if _staleness_summary:
                print(f"\n{_staleness_summary}")
                staleness_gate_events.append(build_event(
                    "driver_staleness_detected", feature_id, {
                        "gate": gate.number,
                        "edits": [{"wu_id": wu_id, "driver_paths": paths}
                                  for wu_id, paths in _gate_edits],
                        "dispatched_after": _dispatched_after,
                    }))

        backend.set_gate(gate, "awaiting_review")
        # After the gate write and its outlook refresh (set_gate), so the
        # event carries the `halt_at` the status file now holds (T09).
        _progress.report_event("gate_reached", gate=gate.number)
        # on_gate_passed fires here: WUs all done, gate now awaiting human review
        backend.on_gate_passed(feature_id, gate.number)
        arm_event = build_arm_predicate_event(feature_dir, feature_id, gate.number)
        gate_events = [build_event("gate_reached", feature_id, {"gate": gate.number}),
                       arm_event, *staleness_gate_events]

        # Live arm (FEAT-2026-0053/T06): `auto` + a clean predicate verdict
        # carries the draft->pending / gate awaiting_review->passed writes into
        # THIS bookkeeping commit — tag-before-write so a crash leaves exactly
        # one of two states (see docs/dev/auto-arm-recovery.md). The two
        # escalation flip sites return before reaching this line, so they
        # never consult the dial.
        did_arm = False
        armed_paths: list = []
        # P6/P7 (FEAT-LOOP-2026-0262/T05): the decision lives in stop_rules;
        # the predicate itself stays in arm_eval (its payload is read here).
        if stop_rules.gate_end_arms(feat_fm, arm_event["payload"]):
            arm_timestamp = dt.datetime.now(dt.timezone.utc).isoformat()
            txn = plan_arm_transaction(
                feature_dir, gate.number,
                arm_payload=arm_event["payload"], timestamp=arm_timestamp,
            )
            if txn.paths:
                # -c tag.gpgSign=false: the revert tag is a plain lightweight
                # marker, not a release artifact — force that regardless of
                # the repo's global `tag.gpgSign`, which would otherwise
                # demand an annotated, signed tag (and a passphrase prompt)
                # for what needs to be neither.
                git("-c", "tag.gpgSign=false", "tag", "-f", txn.tag_name)
                armed_paths = apply_arm_transaction(txn)
                armed_wu_ids = []
                for wu_path in txn.draft_wu_paths:
                    wfm, _ = read_frontmatter(wu_path)
                    armed_wu_ids.append(wfm.get("id", wu_path.stem))
                gate_events.append(build_event("gate_auto_armed", feature_id, {
                    "gate": gate.number,
                    "tag": txn.tag_name,
                    "armed_wu_ids": armed_wu_ids,
                    "predicate_version": arm_event["payload"]["predicate_version"],
                }))
                did_arm = True

        flush_events(events_path, gate_events)
        if did_arm:
            commit_message = (
                f"chore(loop): gate {gate.number} auto-armed gate "
                f"{gate.number + 1} (tag {txn.tag_name})\n\nFeature: {feature_id}"
            )
        else:
            commit_message = (
                f"chore(loop): gate {gate.number} awaiting_review"
                f"\n\nFeature: {feature_id}"
            )
        commit_bookkeeping(
            [gate.file, events_path, *armed_paths],
            commit_message,
        )
        # P8 (FEAT-LOOP-2026-0262/T05): the decision lives in stop_rules.
        is_terminal_gate = stop_rules.terminal_gate(gate, gates)
        # FEAT-2026-0018/T11H: in-loop auto-close sets _terminal_auto_closed_wu;
        # fire terminal flips here after gate is at awaiting_review.
        if _terminal_auto_closed_wu is not None:
            rc = _fire_and_verify_terminal_flips(
                _terminal_auto_closed_wu, feature_dir, events_path, feature_id,
                gate.number, sorted(done_ids),
            )
            if rc:
                return rc
        elif (close_wu_for_terminal is None and is_terminal_gate
              and (_stranded := stranded_terminal_close(
                  gate, feature_dir, events_path)) is not None):
            # An earlier run judged this close met and died before the flips
            # (#3890); this run did not dispatch it, so fire them here.
            print(f"\n   {_stranded.wu_id} was judged and closed by an "
                  f"earlier run whose terminal flips never fired — firing "
                  f"them now.")
            rc = _fire_and_verify_terminal_flips(
                _stranded, feature_dir, events_path, feature_id,
                gate.number, sorted(done_ids),
            )
            if rc:
                return rc
        elif close_wu_for_terminal is not None:
            # Post-pass driver-state invariant guard (FEAT-2026-0017/T01):
            # fires AFTER fire_terminal_flips so the side-effect checks (gate
            # `passed`, roadmap row `done`, archive anchor) observe the flips.
            rc = _fire_and_verify_terminal_flips(
                close_wu_for_terminal, feature_dir, events_path, feature_id,
                gate.number, sorted(done_ids),
            )
            if rc:
                return rc
        # FEAT-2026-0085/T03: file one tracked issue per FOLLOW-UPS.md entry
        # (not_met) or per PLAN.md Post-merge checklist (met), after the
        # terminal flips above have already run. Best-effort — a filing
        # failure must never take down a close that otherwise passed; the
        # artifact on disk (FOLLOW-UPS.md) remains the record either way.
        # Gated on ANY completed close, not only a `met` one (#3243): a not_met
        # close is the verdict FOLLOW-UPS.md exists for.
        if close_wu_completed is not None or _terminal_auto_closed_wu is not None:
            try:
                file_followup_issues(feature_dir, REPO_ROOT)
            except Exception as exc:  # noqa: BLE001 - never blocks the driver
                logging.debug("file_followup_issues raised: %s", exc)
        used_combined_close = any(
            (feature_dir / ref["file"]).is_file()
            and read_frontmatter(feature_dir / ref["file"])[0].get("type") == "close"
            for ref in gate.refs
        )
        # Re-read PLAN.md status after the close ceremony: a `close` or
        # `plan-next` WU may have flipped it to `done` (single-gate combined
        # close always does; multi-gate terminal plan-next does on the
        # terminal gate). The branching below honors what the close ceremony
        # actually decided rather than guessing from gate shape alone.
        plan_fm_after, _ = read_frontmatter(feature_dir / "PLAN.md")
        feature_done = plan_fm_after.get("status") == "done"
        review = feature_dir / f"GATE-{gate.number:02d}-REVIEW.md"
        if feature_done:
            ceremony = ("combined close ceremony"
                        if used_combined_close
                        else "retro, lessons, docs, plan-next")
            print(f"\nGate {gate.number} complete ({ceremony}); "
                  f"PLAN.md status: done.")
            print(
                "Terminal — feature ready to wrap. Next step:\n"
                "  - /wrap-feature        push branch + "
                "open PR + merge advisory (single-confirm per step).\n"
                "  - Or manually: read RETROSPECTIVE.md, "
                "git push, gh pr create."
            )
            curate_hint = learnings_curate_hint()
            if curate_hint:
                print(curate_hint)
        elif is_terminal_gate:
            # Verdict-aware (#1416): a hedged verdict means the flips were
            # withheld deliberately, and the old message told the operator to
            # undo that by hand.
            close_verdict = None
            for ref in gate.refs:
                ref_file = feature_dir / ref["file"]
                if not ref_file.is_file():
                    continue
                ref_fm, _ = read_frontmatter(ref_file)
                if ref_fm.get("type") == "close":
                    close_verdict = ref_fm.get("verdict") or None
                    break
            if judge_unavailable_reason is not None:
                print(judge_unavailable_message(
                    gate.number, judge_unavailable_reason))
                return 1
            print(terminal_gate_message(gate.number, close_verdict))
        else:
            print(f"\nGate {gate.number} complete (retro, lessons, docs, "
                  f"plan-next).")
            print(
                f"Next gate drafted. Next step:\n"
                f"  - /arm-gate            walk drafts, accept/revise/reject, "
                f"flip accepted WUs to `pending`,\n"
                f"                          mark this gate `passed`. "
                f"Reads {review.name} for planner findings.\n"
                f"  - Resume               specfuse run"
            )
        return 0
    except BookkeepingCommitError as exc:
        # A bookkeeping commit (gate/WU status flip + events.jsonl audit) was
        # rejected — typically the pre-commit leak-scan hook tripping on staged
        # events content (#75; sibling of squash_commit's #51 rejection
        # handling). Halt the gate cleanly with an actionable message instead of
        # letting the error escape run()/main() as a raw traceback. The staged
        # bookkeeping stays in the working tree (staged-but-uncommitted) for the
        # operator to inspect; nothing is silently lost.
        print(
            "\nloop.py: a bookkeeping commit was rejected — halting the gate "
            "cleanly (no crash).",
            file=sys.stderr,
        )
        print(str(exc), file=sys.stderr)
        print(
            "\nThe gate/WU status flips and the events.jsonl audit are staged "
            "but uncommitted in the working tree. Inspect the rejecting hook "
            "above, resolve the cause (e.g. a leak-scan FINDINGS line quoted "
            "into events.jsonl — see #76), then commit the staged bookkeeping "
            "manually or re-run the loop.",
            file=sys.stderr,
        )
        return 1
    except BatchSessionError as exc:
        traceback.print_exception(exc.__cause__)
        print(f"\nloop.py: {exc} — halting the gate.", file=sys.stderr)
        return 1
    finally:
        if session_batch:  # a halt or an exception left the batch open
            if session_batch.outstanding():
                session_batch.abort()
            else:
                session_batch.close()
        # Before the lock is released, so no second driver's status is
        # overwritten.
        _progress.end_run()
        if lock_fd is not None:
            lock_fd.close()


def _parse_version(s: str) -> tuple[int, ...]:
    """Lenient dotted-int parse for version compare. Non-numeric leading junk in a
    component (e.g. a `-rc1` suffix) is dropped; missing components count as 0. No
    third-party `packaging` dependency — the driver stays stdlib-only."""
    parts: list[int] = []
    for tok in str(s).strip().split("."):
        m = re.match(r"\d+", tok)
        parts.append(int(m.group()) if m else 0)
    return tuple(parts) or (0,)


def auto_sync(
    repo: Path | None = None,
    *,
    dry_run: bool = False,
    no_autosync: bool = False,
) -> None:
    """Version-sync .specfuse/ to the installed scaffold on every run.

    Decision tree:
      no_autosync=True / config autosync:false -> skip entirely
      missing .specfuse/           -> scaffold.init (create)
      older, no modified files     -> scaffold.upgrade_specfuse (overlay)
      older, with modified files + TTY  -> prompt per file (overwrite/keep)
      older, with modified files, no TTY -> partial overlay (skip modified, warn)
      equal                        -> no-op
      newer than installed         -> warn + refuse (never downgrade)

    The .specfuse/config file (optional) is parsed for an ``autosync: false``
    entry that disables auto-sync project-wide. Absent config means auto-sync
    is on (default). The ``no_autosync`` parameter takes precedence.
    """
    if no_autosync:
        return

    target = Path(repo) if repo is not None else REPO_ROOT
    specfuse_dir = target / ".specfuse"

    # Check .specfuse/config for project-level opt-out (absent → on).
    config_path = specfuse_dir / "config"
    if config_path.exists():
        try:
            cfg = _miniyaml.parse(config_path.read_text(encoding="utf-8")) or {}
        except Exception:  # noqa: BLE001 — malformed config → treat as absent
            cfg = {}
        if cfg.get("autosync") is False:
            return

    if not specfuse_dir.exists():
        if dry_run:
            print(f"auto_sync [dry-run]: .specfuse/ missing -> would scaffold.init({target})")
            return
        if sys.stdin.isatty():
            ans = input(
                f"auto_sync: no .specfuse/ found in {target}. "
                f"Scaffold will create it now. Proceed? [Y/n] "
            ).strip().lower()
            if ans in ("n", "no"):
                print(
                    "auto_sync: scaffold skipped. To suppress this prompt, "
                    "pass --no-autosync or set 'autosync: false' in .specfuse/config.",
                    file=sys.stderr,
                )
                return
        else:
            print(
                f"auto_sync: no TTY — self-provisioning .specfuse/ in {target}.",
                file=sys.stderr,
            )
        _scaffold.init(target)
        _scaffold.refresh_claude_plugin_config(target)  # wire_claude already ran; ensures AC3 call
        return

    installed = _scaffold.scaffold_version()
    version_path = specfuse_dir / "VERSION"

    raw = version_path.read_text(encoding="utf-8").strip() if version_path.exists() else ""
    raw = raw.splitlines()[0].strip() if raw else ""

    if not raw:
        current_tuple: tuple[int, ...] = (0,)
        current_str = "(missing)"
    else:
        current_tuple = _parse_version(raw)
        current_str = raw

    installed_tuple = _parse_version(installed)

    if current_tuple > installed_tuple:
        # Raise, do not warn-and-continue (#2643). The old code printed
        # "Update specfuse to continue." and then `return`ed — exiting
        # auto_sync, not the run — so main() dispatched anyway against the
        # older scaffold. The stated contract was not the implemented one,
        # and a version guard that proceeds is not a guard. The skew is not
        # cosmetic: .specfuse/VERSION gates templates, rules and the
        # closing-requirement surfaces a close ceremony reads, so a close
        # under a stale scaffold can assert against obligations that have
        # since changed. Callers who genuinely want to proceed already have
        # --no-autosync / `autosync: false`, both of which return above.
        raise ScaffoldVersionSkew(
            f".specfuse/VERSION {current_str} is newer than the installed "
            f"scaffold {installed}. Refusing to run against a scaffold older "
            f"than this tree — templates, rules and closing requirements are "
            f"versioned with it. Upgrade with `pip install -U specfuse`, or "
            f"pass --no-autosync (or set `autosync: false` in "
            f".specfuse/config) to run anyway."
        )

    if current_tuple == installed_tuple:
        if dry_run:
            changes = _scaffold.refresh_claude_plugin_config(target, dry_run=True)
            if changes:
                print(
                    f"auto_sync [dry-run]: would correct plugin config drift: {', '.join(changes)}"
                )
            return
        changes = _scaffold.refresh_claude_plugin_config(target)
        if changes:
            print(
                f"WARNING: auto_sync: plugin config drift corrected: {', '.join(changes)}",
                file=sys.stderr,
            )
        return

    # Older — upgrade needed.
    modified = _scaffold.detect_modified(target)

    if not modified:
        if dry_run:
            print(
                f"auto_sync [dry-run]: scaffold {current_str} -> {installed} "
                f"(no modified files) -> would upgrade_specfuse"
            )
            changes = _scaffold.refresh_claude_plugin_config(target, dry_run=True)
            if changes:
                print(
                    f"auto_sync [dry-run]: would correct plugin config drift: {', '.join(changes)}"
                )
            return
        _scaffold.upgrade_specfuse(target)
        changes = _scaffold.refresh_claude_plugin_config(target)
        if changes:
            print(
                f"WARNING: auto_sync: plugin config drift corrected: {', '.join(changes)}",
                file=sys.stderr,
            )
        _persist_scaffold_sync(installed, target)
        return

    # Older with modified files.
    if sys.stdin.isatty():
        # Interactive: prompt the operator per file (or accept bulk answers).
        files_to_keep: list[str] = []
        overwrite_all = False
        keep_all = False
        for f in modified:
            if overwrite_all:
                continue
            if keep_all:
                files_to_keep.append(f)
                print(f"  auto_sync: (kept) {f}", file=sys.stderr)
                continue
            ans = input(
                f"auto_sync: '{f}' was locally modified. "
                f"Overwrite with scaffold {installed}? [y/N/all/keep-all] "
            ).strip().lower()
            if ans == "all":
                overwrite_all = True
            elif ans == "keep-all":
                keep_all = True
                files_to_keep.append(f)
                print(f"  auto_sync: (kept) {f}", file=sys.stderr)
            elif ans == "y":
                pass  # upgrade_specfuse will overwrite; do not save
            else:
                files_to_keep.append(f)
                print(f"  auto_sync: (kept) {f}", file=sys.stderr)

        if dry_run:
            kept = len(files_to_keep)
            print(
                f"auto_sync [dry-run]: would overlay {len(modified) - kept} file(s), "
                f"keep {kept} file(s)"
            )
            changes = _scaffold.refresh_claude_plugin_config(target, dry_run=True)
            if changes:
                print(
                    f"auto_sync [dry-run]: would correct plugin config drift: {', '.join(changes)}"
                )
            return

        saved: dict[str, bytes] = {
            rel: (specfuse_dir / rel).read_bytes()
            for rel in files_to_keep
            if (specfuse_dir / rel).exists()
        }
        _scaffold.upgrade_specfuse(target)
        for rel, content in saved.items():
            (specfuse_dir / rel).write_bytes(content)
        changes = _scaffold.refresh_claude_plugin_config(target)
        if changes:
            print(
                f"WARNING: auto_sync: plugin config drift corrected: {', '.join(changes)}",
                file=sys.stderr,
            )
        _persist_scaffold_sync(installed, target)
    else:
        # Non-interactive (CI / claude -p): skip modified files + warn; never block.
        print(
            f"WARNING: auto_sync: {len(modified)} modified versioned file(s) skipped during "
            f"scaffold upgrade ({current_str} -> {installed}). Review manually:",
            file=sys.stderr,
        )
        for f in modified:
            print(f"  (skipped) {f}", file=sys.stderr)

        if dry_run:
            print(
                f"auto_sync [dry-run]: would overlay unmodified versioned files "
                f"({len(modified)} file(s) skipped)"
            )
            changes = _scaffold.refresh_claude_plugin_config(target, dry_run=True)
            if changes:
                print(
                    f"auto_sync [dry-run]: would correct plugin config drift: {', '.join(changes)}"
                )
            return

        saved = {
            rel: (specfuse_dir / rel).read_bytes()
            for rel in modified
            if (specfuse_dir / rel).exists()
        }
        _scaffold.upgrade_specfuse(target)
        for rel, content in saved.items():
            (specfuse_dir / rel).write_bytes(content)
        changes = _scaffold.refresh_claude_plugin_config(target)
        if changes:
            print(
                f"WARNING: auto_sync: plugin config drift corrected: {', '.join(changes)}",
                file=sys.stderr,
            )
        _persist_scaffold_sync(installed, target)


def _force_utf8_console() -> None:
    """Force stdout/stderr to UTF-8 so the driver's non-ASCII console glyphs
    (↳, ═, ⚠, — …) don't crash on Windows, whose default console codepage is
    cp1252 (`UnicodeEncodeError: 'charmap' codec can't encode ...`). No-op on
    POSIX, which is already UTF-8. `reconfigure` exists on the standard
    text streams (Python ≥ 3.7); guard for the case where stdout has been
    replaced by a stream that lacks it (e.g. a captured buffer in tests)."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


#: Set on the child's environment by `_reexec_pinned` and read back by both
#: the pinned process (to skip re-pinning — a single hop, provably
#: terminating) and the pre-dispatch driver-restart check (to know this
#: process is a pin, so a driver edit records rather than halts).
#: FEAT-2026-0109/T08.
PINNED_BUILD_ENV_VAR = "SPECFUSE_LOOP_PINNED_TREE"


def child_env_without_pin_marker() -> dict:
    """This process's environment with the pin marker removed, for any child
    that runs the PROJECT's own code (FEAT-2026-0109/T08, gate-3 broad run).

    The marker is set by `_reexec_pinned` on the re-exec and is meaningful to
    exactly one process: the driver itself, as its recursion guard and as the
    "this run is pinned, so record a driver edit instead of halting" signal.
    It is passed by environment, so without this it is inherited by every
    descendant — including the gate subprocesses that run the project's test
    suite.

    That is not cosmetic. `test_driver_edit_halts_before_next_dispatch`
    asserts the halt fires; run inside a pinned driver's gate subprocess it
    saw the marker, took the pinned "record, do not halt" branch, and failed —
    a failure invisible to `smoke-test.sh`, to CI, and to any local run,
    because none of those has the marker set. Gate 3's once-per-gate broad run
    found it, correctly, and the reproduction is one line:

        env SPECFUSE_LOOP_PINNED_TREE=<hash> python3 -m unittest \\
            tests.test_driver_restart_halt_wiring   # -> FAILED

    Generally: a test that exercises a pin-conditional branch must control the
    marker, never inherit it, or it measures the driver's runtime state
    instead of the state it set up. Stripping it at the spawn boundary makes
    that the default rather than something each test must remember.
    """
    env = dict(os.environ)
    env.pop(PINNED_BUILD_ENV_VAR, None)
    return env


#: The name prefix of a run's gate temp folder under the scratch root (#3789).
GATE_TMP_PREFIX = "run"
#: This run's gate temp folder, claimed by `claim_gate_tmpdir`.
_gate_tmp: "_scratch.ScratchDir | None" = None


def claim_gate_tmpdir(main: "Path | None" = None) -> "Path | None":
    """Claim this run's gate temp folder and return it, or None outside a
    repository (#3789).

    Gate commands run the project's own tools, and whatever they write to
    `TMPDIR` landed in the system temp dir, which every agent in a sandbox
    shares. They get `<git-common-dir>/specfuse-tmp/run-<pid>-<id>/` instead,
    held under an owner lock and removed when this process exits. A killed
    run's folder is swept here by the next run.
    """
    global _gate_tmp
    if _gate_tmp is not None:
        return _gate_tmp.path
    root = _scratch.scratch_root(main if main is not None else Path.cwd())
    if root is None:
        return None
    _scratch.sweep(root, GATE_TMP_PREFIX)
    try:
        _gate_tmp = _scratch.claim(root, GATE_TMP_PREFIX)
    except OSError:
        return None
    atexit.register(_release_gate_tmpdir)
    return _gate_tmp.path


def _release_gate_tmpdir() -> None:
    """Remove this run's gate temp folder, if one was claimed."""
    global _gate_tmp
    held, _gate_tmp = _gate_tmp, None
    if held is not None:
        held.release()


def gate_child_env(env: dict) -> dict:
    """*env* (`child_env_without_pin_marker()` at the gate runner) plus this
    run's temp folder, for a gate command (#3789).

    `TMPDIR` (and `TEMP`/`TMP` on Windows) point into the claimed folder.
    That folder is inside the repository's git dir, so
    `GIT_CEILING_DIRECTORIES` stops git's upward search at the scratch root:
    a test that makes a temporary directory and expects it to be outside any
    repository still finds none.
    """
    env = dict(env)
    if _gate_tmp is None:
        return env
    tmp = str(_gate_tmp.path)
    env["TMPDIR"] = tmp
    if sys.platform == "win32":
        env["TEMP"] = env["TMP"] = tmp
    ceilings = [c for c in env.get("GIT_CEILING_DIRECTORIES", "").split(os.pathsep) if c]
    env["GIT_CEILING_DIRECTORIES"] = os.pathsep.join(
        [*ceilings, str(_gate_tmp.path.parent)])
    return env


def _reexec_pinned(argv: list) -> "int | None":
    """Materialize a pin of `specfuse/` outside the working tree and re-run
    *argv* from it, once. Returns the child's exit code, or `None` when this
    process should just keep going unpinned (FEAT-2026-0109/T08).

    Declines silently (returns `None`) in every case where pinning cannot be
    reached without asking an operator to type something different:
    already inside a pin (the env var is set — re-pinning would recurse),
    no driver source tree at the cwd (a downstream project: nothing to
    pin, matching `build_provenance`'s existing silence-by-construction),
    or no resolvable `HEAD^{tree}` (no git, not a repo, no commits yet).
    A `subprocess.run` — not `exec` — so this hop is bounded to depth one and
    terminates provably: the parent blocks on the child and returns its exit
    code, and the child carries the env var forward so it cannot re-enter.
    """
    if os.environ.get(PINNED_BUILD_ENV_VAR):
        return None
    from specfuse.loop import build_provenance

    repo_root = build_provenance.repo_root_for()
    if repo_root is None:
        return None
    tree_hash = build_provenance.head_tree_hash(repo_root)
    if tree_hash is None:
        return None
    try:
        pin_dir = build_provenance.materialize_pin(repo_root, tree_hash)
    except OSError:
        # Pinning unavailable (unwritable cache, disk full, ...): run
        # unpinned rather than fail the whole invocation over it — the same
        # posture `build_provenance` already takes toward its own warning.
        return None
    launcher = pin_dir / build_provenance.PIN_LAUNCHER_NAME
    env = dict(os.environ)
    env[PINNED_BUILD_ENV_VAR] = tree_hash
    result = subprocess.run(
        [sys.executable, str(launcher), *argv], env=env, check=False)
    return result.returncode


def main() -> int:
    _force_utf8_console()

    from specfuse.loop.build_provenance import warn_if_out_of_tree
    warn_if_out_of_tree()
    ap = argparse.ArgumentParser(description="Specfuse loop driver (single-repo).")
    ap.add_argument("--feature", help="Feature dir name or bare FEAT-ID (e.g. "
                    "FEAT-2026-0039) under .specfuse/features/ "
                    "(optional if exactly one feature is active).")
    ap.add_argument("--watch", action="store_true",
                    help="Follow a running driver's progress from a second "
                    "terminal, for --feature or the single active feature. "
                    "Reads the status file only; runs and writes nothing.")
    ap.add_argument("--json", action="store_true",
                    help="With --watch: print one compact JSON line "
                    "({status, stale, age_seconds}) per status change "
                    "instead of text. Exits 0 after the line whose phase "
                    "is stopped.")
    ap.add_argument("--show-narrow", metavar="WU_ID",
                    help="Print the command each narrow-tier gate declaring "
                    "narrow_command would run for this work unit on the current "
                    "working tree, then exit. Takes no run lock and writes "
                    "nothing.")
    ap.add_argument("--dry-run", action="store_true",
                    help="Walk the current gate without dispatching or writing.")
    ap.add_argument("--hold", action="store_true",
                    help="In a Herdr terminal, stay in the foreground after the "
                    "run stops, so Herdr keeps showing it as needing you, until "
                    "Enter. Same as SPECFUSE_HERDR_HOLD=1. Not for scripts.")
    ap.add_argument("--force-full-close", metavar="FEATURE_ID",
                    help="Bypass predicate consultation and run the existing close "
                    "path for the named feature. Must match the feature being processed.")
    ap.add_argument("--no-autosync", action="store_true",
                    help="Skip auto-sync entirely (no scaffold create or overlay).")
    ap.add_argument("--prepare", action="store_true",
                    help="Create the active feature's branch (from PLAN.md "
                    "'branch:') and commit its folder, then run — the do-it-for-me "
                    "path after /draft-feature, which leaves the folder "
                    "uncommitted on the current branch.")
    ap.add_argument("--prepare-only", action="store_true",
                    help="Like --prepare (create branch + commit the folder) but "
                    "STOP afterwards without dispatching — review the commit, then "
                    "re-run `specfuse run` to start.")
    ap.add_argument("--no-baseline-probe", action="store_true",
                    help="Skip the pre-flight baseline gate probe entirely — "
                    "dispatch proceeds exactly as it did before the probe existed. "
                    "Weakens no gate: verify()'s per-WU pass/fail semantics are "
                    "unchanged; only the preexisting_gate_failure pre-dispatch "
                    "halt is disabled, since with no probe there is no failing "
                    "set for it to fire on.")
    ap.add_argument("--wait-limit", default=WAIT_LIMIT_DEFAULT, metavar="DURATION",
                    help="When only `waiting` units (waits: not_before / check) "
                    "block progress, sleep until the next tick if it is within "
                    "this long (<integer><s|m|h|d>, default 60m); otherwise "
                    "exit with code 4. `0` never sleeps.")
    ap.add_argument("--recheck-verdict", metavar="FEATURE_ID",
                    help="Re-read the named feature's terminal close WU verdict "
                    "from disk and fire the terminal flips (gate/roadmap-row/"
                    "PLAN.md/archive) if it now permits them, without "
                    "re-dispatching the close WU. For a verdict upgraded "
                    "post-close (not_met -> met once the tracked follow-ups "
                    "were discharged). No-op if already done or still not_met; "
                    "refuses on a verdict retired by FEAT-2026-0085 and names "
                    "the migration note.")
    args = ap.parse_args()
    if args.json and not args.watch:
        ap.error("--json is only valid with --watch")
    if not FEATURES_DIR.exists():
        sys.exit(f"No {FEATURES_DIR}. Run from your repo root.")

    # Before the build pin and auto_sync too, for the watcher's reason below.
    if args.show_narrow:
        return show_narrow(args.show_narrow, args.feature)

    # Before the build pin and auto_sync: both write, and the watcher must not.
    if args.watch:
        return _progress.watch(
            find_feature(args.feature),
            resolve_heartbeat_seconds(load_verification()),
            json_lines=args.json)

    # Build-pin re-entry (FEAT-2026-0109/T08): after argparse (so `--help`
    # and a bad flag exit here, in-process, without ever touching a pin) and
    # after the FEATURES_DIR guard, but before any work that would run
    # against the wrong build — auto_sync, recheck-verdict, and dispatch all
    # come after this.
    _pinned_rc = _reexec_pinned(sys.argv[1:])
    if _pinned_rc is not None:
        return _pinned_rc

    if args.recheck_verdict:
        feature_dir = _resolve_feature_dir(args.recheck_verdict)
        result = recheck_terminal_verdict(feature_dir, REPO_ROOT)
        print(result["reason"])
        if result["modified"]:
            print("Modified: " + ", ".join(str(p) for p in result["modified"]))
        return 0
    try:
        auto_sync(dry_run=args.dry_run, no_autosync=args.no_autosync)
    except ScaffoldVersionSkew as exc:
        # A precondition, not a diagnostic (#2643): the guard's message says
        # the run cannot continue, so the run does not continue.
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    try:
        wait_limit_seconds = parse_wait_limit(args.wait_limit)
    except ValueError as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1
    _progress.forget_run()
    raised = True
    try:
        rc = run(args.feature, args.dry_run,
                 force_full_close=args.force_full_close,
                 prepare=args.prepare, prepare_only=args.prepare_only,
                 no_baseline_probe=args.no_baseline_probe,
                 wait_limit_seconds=wait_limit_seconds)
        raised = False
        return rc
    finally:
        if not args.dry_run:
            _progress.notify_stop(raised=raised, feature_arg=args.feature)
            if _herdr.hold_requested(args.hold):
                _herdr.hold()


if __name__ == "__main__":
    raise SystemExit(main())
