#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Closing-ceremony requirement registry (FEAT-2026-0054/T01).

One machine-readable home for every closing-artifact requirement that the
post-squash guards in ``specfuse/loop/loop.py`` enforce for ``close``,
``close-intermediate``, and ``plan-next`` work units. The guards import the
constants and helpers below instead of spelling headings, filenames, and
verdict values inline, so a later lint mode and skeleton writer can read
``CLOSING_REQUIREMENTS`` and stay in lockstep with what the guards actually
check — durable rule FEAT-2026-0070/G1-CLOSE-INTERMEDIATE.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

# --------------------------------------------------------------------------- #
# Shared literal values — the single spelling every guard body imports        #
# --------------------------------------------------------------------------- #

#: The verdict a close may record. Binary since FEAT-2026-0085: across 273
#: features, 48% of verdict-bearing closes hedged, and 59 of those were later
#: flipped to `met` with nothing re-run. What a hedge used to carry now has
#: three honest channels instead — a `not_met` close with a tracked follow-up
#: per failed criterion, a `human` work unit for a step a human must perform,
#: and an auto-close stub that states what the gates proved.
VERDICT_VALUES = frozenset({"met", "not_met"})

#: The two values FEAT-2026-0085 retired. They stay *readable*: 42 closes are
#: `status: done` carrying one, and `load_wu` / `recheck_terminal_verdict`
#: must parse them rather than crash. They are not *writable* —
#: `assert_verdict_well_formed` rejects them on a close dispatched now, and
#: `VERDICT_VALUES` deliberately does not contain them, so no guard that reads
#: the legal set can accept one by accident.
LEGACY_VERDICT_VALUES = frozenset({"met_locally", "partially_met"})

#: Where an operator holding a standing hedged close goes. Named in every
#: refusal that reports a legacy value, because "not in VERDICT_VALUES" alone
#: tells them what is wrong and nothing about what to do.
VERDICT_MIGRATION_NOTE = "docs/methodology.md § Migrating a hedged close"

RETROSPECTIVE_FILENAME = "RETROSPECTIVE.md"

#: Where a `not_met` close records one tracked follow-up per failed criterion.
#: Named here — the single-spelling home every guard imports — so the artifact
#: and the messages that point at it cannot drift apart. FEAT-2026-0085/T03
#: creates the artifact and the requirement that a `not_met` close carry it.
FOLLOW_UPS_FILENAME = "FOLLOW-UPS.md"
FOLLOW_UP_ENTRY_RE = re.compile(r"^### ", re.MULTILINE)
FOLLOW_UP_ENTRY_END_RE = re.compile(r"^#{1,3}\s", re.MULTILINE)

#: `## Post-merge checklist` — the optional PLAN.md section a `met` close
#: files as one `specfuse:post-merge` issue (FEAT-2026-0085/T03).
POST_MERGE_CHECKLIST_HEADING = "Post-merge checklist"
POST_MERGE_CHECKLIST_HEADING_RE = re.compile(
    rf"^##+ {re.escape(POST_MERGE_CHECKLIST_HEADING)}\b.*$", re.MULTILINE,
)

FOLLOW_UP_LABEL = "specfuse:follow-up"
POST_MERGE_LABEL = "specfuse:post-merge"


FOLLOW_UP_NESTED_HEADING_RE = re.compile(r"^#{4,6}\s", re.MULTILINE)


def is_followup_grouping(entry: str) -> bool:
    """True when a `### ` entry holds `####` (or deeper) headings: it groups
    entries rather than naming one, and is not a follow-up to file (#3622)."""
    return bool(FOLLOW_UP_NESTED_HEADING_RE.search(entry))


def parse_followup_entries(text: str) -> list[str]:
    """Split `FOLLOW-UPS.md` into its `### `-headed entry bodies, in order.

    Each returned entry is the exact text a follow-up issue's body carries —
    heading through the next `### ` (or end of file), whitespace-trimmed.
    Text before the first `### ` (a title, an intro line) is discarded.
    """
    matches = list(FOLLOW_UP_ENTRY_RE.finditer(text))
    entries = []
    for m in matches:
        # An entry ends at the next heading of any level up to `###`, not
        # only the next `### `: a closing `## Discharged` section used to be
        # filed as the tail of the last entry's issue body (#1729).
        nxt = FOLLOW_UP_ENTRY_END_RE.search(text, m.end())
        end = nxt.start() if nxt else len(text)
        entries.append(text[m.start():end].strip("\n") + "\n")
    return entries


def find_post_merge_checklist_section(plan_body: str) -> str | None:
    """Body text of PLAN.md's `## Post-merge checklist` section, or None."""
    m = POST_MERGE_CHECKLIST_HEADING_RE.search(plan_body)
    if not m:
        return None
    start = m.end()
    next_heading = re.search(r"^##+\s", plan_body[start:], re.MULTILINE)
    end = start + next_heading.start() if next_heading else len(plan_body)
    return plan_body[start:end].strip("\n") + "\n"
LEARNINGS_PATH = ".specfuse/LEARNINGS.md"
LEARNINGS_PENDING_FILENAME = "LEARNINGS-pending.md"
ROADMAP_PATH = ".specfuse/roadmap.md"
DOCS_PREFIX = "docs/"
NOTHING_GENERALIZES_PHRASE = "nothing generalizes"

#: The `autonomy_default` value under which `close-i` / `close-intermediate-e`
#: forbid a closing WU from touching `LEARNINGS_PATH` directly.
AUTO_AUTONOMY = "auto"


def learnings_staging_is_required(autonomy_default: str | None) -> bool:
    """True when a closing WU's lessons belong in `LEARNINGS_PENDING_FILENAME`.

    `close-i` / `close-intermediate-e` forbid appending to `LEARNINGS_PATH`
    under `auto`, so the feature-local staging file is where a generalizable
    lesson lands. `close-b` / `close-intermediate-b` read the same predicate,
    which is what keeps the two requirements from contradicting: without it,
    `auto` closes off the append route and leaves the
    `NOTHING_GENERALIZES_PHRASE` note as the only way to satisfy `close-b` —
    forcing a close whose lessons *do* generalize to write a sentence saying
    they do not (#1419).
    """
    return autonomy_default == AUTO_AUTONOMY

COST_ANALYSIS_HEADING = "Cost analysis"
COST_ANALYSIS_HEADING_RE = re.compile(
    r"^##+ " + re.escape(COST_ANALYSIS_HEADING), re.MULTILINE | re.IGNORECASE,
)

FAILURE_CLASS_HEADING = "Failure-class breakdown"
FAILURE_CLASS_HEADING_LEVEL = 3
FAILURE_CLASS_HEADING_MARKDOWN = "#" * FAILURE_CLASS_HEADING_LEVEL + " " + FAILURE_CLASS_HEADING
FAILURE_CLASS_HEADING_RE = re.compile(
    rf"^#{{{FAILURE_CLASS_HEADING_LEVEL}}} {re.escape(FAILURE_CLASS_HEADING)}\b",
    re.MULTILINE,
)
NO_FAILURES_SENTINEL = (
    f"{FAILURE_CLASS_HEADING_MARKDOWN}\n\n(no non-passing attempts in scope)\n"
)

GATE_SECTION_HEADING_LEVELS = "1,3"


def gate_section_heading_re(gate_n: int) -> re.Pattern:
    """Regex matching the `## Gate N` / `### Gate N` retrospective section."""
    return re.compile(
        rf"^#{{{GATE_SECTION_HEADING_LEVELS}}} Gate {gate_n}\b", re.MULTILINE,
    )


#: The feature-oracle verdict line a close's `## Measurements` section must
#: carry when the gate declares `feature_oracle` (FEAT-2026-0101/T02). The
#: gate's `feature_oracle` *is* the feature-level re-run
#: `close-discipline.md` §1 requires — see
#: [FEAT-2026-0057/G1-CLOSE/feature-oracle-is-a-different-question].
FEATURE_ORACLE_KEY = "feature_oracle"
FEATURE_ORACLE_VERDICT_RE = re.compile(
    rf"^###\s+{re.escape(FEATURE_ORACLE_KEY)}:\s*(PASS|FAIL)\s*$", re.MULTILINE,
)

#: A re-close's `## Measurements` carry-accounting line (FEAT-2026-0117/T03),
#: required only when `GATE-NN-CRITERIA.md` has at least one
#: `carried_from_attempt` entry — a first close has no new obligation.
#: `entries` is duck-typed (`criteria_state.CriterionStateEntry`, or anything
#: with a `carried_from_attempt` attribute): this registry stays a pure-data
#: module with no import of the artifact schema it describes.
def carry_summary_is_required(entries) -> bool:
    """True when at least one entry carries a green forward from a prior
    attempt — the trigger for the `## Measurements` carry-accounting line."""
    return any(entry.carried_from_attempt is not None for entry in entries)


def render_carry_summary(entries) -> str:
    """The exact `## Measurements` line a close pastes when `entries` carries
    any criterion forward: `carried forward: N criteria, re-measured: M`."""
    carried = sum(1 for entry in entries if entry.carried_from_attempt is not None)
    return f"carried forward: {carried} criteria, re-measured: {len(entries) - carried}"


GATE_REVIEW_FILENAME_TEMPLATE = "GATE-{next_gate:02d}-REVIEW.md"


def gate_review_filename(next_gate: int) -> str:
    """Filename of the review doc a plan-next WU must draft for the next gate."""
    return GATE_REVIEW_FILENAME_TEMPLATE.format(next_gate=next_gate)


# --------------------------------------------------------------------------- #
# §3 contract-change enumeration -> CHANGELOG.md linkage (FEAT-2026-0064/T02) #
# --------------------------------------------------------------------------- #

#: `close-discipline.md` §3's heading, formalized so it is machine-findable —
#: matches the `## ` or `### ` level already in use across existing closes.
CONSUMER_VISIBLE_HEADING = "Consumer-visible contract changes"
CONSUMER_VISIBLE_HEADING_RE = re.compile(
    rf"^#{{2,3}} {re.escape(CONSUMER_VISIBLE_HEADING)}\b.*$", re.MULTILINE,
)

#: §3's required exact line when a feature makes no consumer-visible change.
#: Matched by substring, case-insensitively, so an em-dash/hyphen variant
#: still counts — the words are the contract, not the punctuation.
CONSUMER_VISIBLE_NA_PHRASE = "n/a — no consumer-visible contract change"

CHANGELOG_PATH = "CHANGELOG.md"


def find_consumer_visible_section(retrospective_text: str) -> str | None:
    """Body text of the §3 section, or None if the heading is absent.

    A missing heading is out of this check's scope — enforcing that §3 was
    *written at all* is a separate, larger surface than the one this feature
    builds: linking an enumeration that already exists to `CHANGELOG.md`.
    """
    m = CONSUMER_VISIBLE_HEADING_RE.search(retrospective_text)
    if not m:
        return None
    start = m.end()
    next_heading = re.search(r"^##+\s", retrospective_text[start:], re.MULTILINE)
    if next_heading:
        return retrospective_text[start:start + next_heading.start()]
    return retrospective_text[start:]


def consumer_visible_section_is_na(section_text: str) -> bool:
    """True if a §3 section body is the explicit `n/a` line, not a real list."""
    lowered = section_text.lower()
    return "n/a" in lowered and "no consumer-visible contract change" in lowered


# --------------------------------------------------------------------------- #
# close-p: planned versus shipped (FEAT-LOOP-2026-0272/T04)                   #
# --------------------------------------------------------------------------- #

#: The tags a §3 bullet ends with under the `light` profile: `— planned:
#: "<quote>"` or `— unplanned`. A planned quote must occur in the feature's
#: plan text; an unplanned change is not a failure but halts the close for a
#: person (PLAN.md decisions 5, 18).
CONTRACT_TAG_PLANNED = "planned"
CONTRACT_TAG_UNPLANNED = "unplanned"

#: Frontmatter key an operator writes on the close unit to acknowledge
#: unplanned changes. The close never writes it.
CONTRACT_CHANGES_ACKNOWLEDGED_KEY = "contract_changes_acknowledged"

_CONTRACT_SEP = r"(?:\s*[\u2014\u2013]\s*|\s+--?\s+)"
_CONTRACT_PLANNED_RE = re.compile(
    rf"^(?P<change>.+?){_CONTRACT_SEP}planned:\s*"
    r"[\"\u201c](?P<quote>.*)[\"\u201d]\s*\.?$",
    re.IGNORECASE,
)
_CONTRACT_UNPLANNED_RE = re.compile(
    rf"^(?P<change>.+?){_CONTRACT_SEP}unplanned\b[\s.]*$", re.IGNORECASE,
)
_CONTRACT_BULLET_RE = re.compile(r"^[-*]\s+(.*)$")

#: Closing unit types, whose files are not part of the plan a quote is held to.
_NON_PLAN_UNIT_TYPES = frozenset({"close", "close-intermediate", "plan-next"})


def _collapse(text: str) -> str:
    return " ".join(text.split()).lower()


def parse_contract_changes(section_text: str) -> list[tuple[str, str | None, str | None]]:
    """The section's bullets as ``(change, tag, quote)``, in order.

    ``tag`` is ``"planned"`` (with its ``quote``), ``"unplanned"`` (``quote``
    None), or None for a bullet carrying neither. A bullet's continuation
    lines (indented, non-bullet) are joined to it; text outside any bullet is
    ignored.
    """
    bullets: list[str] = []
    for line in section_text.splitlines():
        m = _CONTRACT_BULLET_RE.match(line)
        if m:
            bullets.append(m.group(1))
        elif bullets and line.strip() and line[:1] in (" ", "\t"):
            bullets[-1] += " " + line.strip()
    out: list[tuple[str, str | None, str | None]] = []
    for raw in bullets:
        text = " ".join(raw.split())
        m = _CONTRACT_PLANNED_RE.match(text)
        if m and m.group("quote").strip():
            out.append((m.group("change").strip(), CONTRACT_TAG_PLANNED,
                        m.group("quote").strip()))
            continue
        m = _CONTRACT_UNPLANNED_RE.match(text)
        if m:
            out.append((m.group("change").strip(), CONTRACT_TAG_UNPLANNED, None))
            continue
        out.append((text, None, None))
    return out


def plan_text_corpus(feature_dir) -> str:
    """The text a ``planned:`` quote is checked against: ``PLAN.md``, every
    ``GATE-*.md`` and the feature's non-closing unit files (``WU-*.md`` whose
    ``type:`` is not a closing type). Unreadable files are skipped."""
    root = Path(feature_dir)
    parts: list[str] = []
    paths = [root / "PLAN.md", *sorted(root.glob("GATE-*.md")),
             *sorted(root.glob("WU-*.md"))]
    for path in paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError:
            continue
        if path.name.startswith("WU-"):
            m = re.search(r"^type:\s*(\S+)", text, re.MULTILINE)
            if m and m.group(1).strip("\"'") in _NON_PLAN_UNIT_TYPES:
                continue
        parts.append(text)
    return "\n".join(parts)


def contract_change_problems(
    retrospective_text: str, corpus: str,
) -> tuple[list[str], list[str]]:
    """``(malformed, unplanned)`` for a close's §3 section under ``light``.

    *malformed* is one reason per defect: an absent section, an empty one, an
    untagged bullet, a ``planned:`` quote *corpus* does not contain. The
    ``n/a`` line yields ``([], [])``. *unplanned* is the change text of every
    well-formed ``unplanned`` bullet. Quote matching collapses whitespace and
    ignores case.
    """
    section = find_consumer_visible_section(retrospective_text)
    if section is None:
        return ([f"'{CONSUMER_VISIBLE_HEADING}' section is absent from "
                 f"{RETROSPECTIVE_FILENAME}"], [])
    if consumer_visible_section_is_na(section):
        return ([], [])
    changes = parse_contract_changes(section)
    if not changes:
        return ([f"'{CONSUMER_VISIBLE_HEADING}' lists no change and is not the "
                 f"'{CONSUMER_VISIBLE_NA_PHRASE}' line"], [])
    haystack = _collapse(corpus)
    malformed: list[str] = []
    unplanned: list[str] = []
    for change, tag, quote in changes:
        shown = change if len(change) <= 80 else change[:77] + "..."
        if tag is None:
            malformed.append(
                f"bullet '{shown}' is untagged — end it with "
                f"'— planned: \"<quote from the plan>\"' or '— unplanned'")
        elif tag == CONTRACT_TAG_UNPLANNED:
            unplanned.append(change)
        elif _collapse(quote or "") not in haystack:
            malformed.append(
                f"bullet '{shown}' quotes \"{quote}\" as planned but PLAN.md, "
                f"GATE-NN.md and the feature's unit files do not contain it")
    return (malformed, unplanned)


def acknowledged_contract_changes(frontmatter: dict) -> list[str]:
    """The operator-written ``contract_changes_acknowledged`` list of a close
    unit's frontmatter; a malformed value covers nothing."""
    raw = (frontmatter or {}).get(CONTRACT_CHANGES_ACKNOWLEDGED_KEY)
    if not isinstance(raw, list):
        return []
    return [r.strip() for r in raw if isinstance(r, str) and r.strip()]


def unacknowledged_changes(unplanned: list[str], acknowledged: list[str]) -> list[str]:
    """The *unplanned* changes no *acknowledged* entry names. An entry names a
    change when, whitespace collapsed and case ignored, it equals the change
    or occurs in it."""
    acks = [_collapse(a) for a in acknowledged]
    return [c for c in unplanned
            if not any(a and a in _collapse(c) for a in acks)]


def changelog_has_entry_for(unreleased_entries, feature_id: str) -> bool:
    """True if any Unreleased entry's trace names *feature_id* (or a sub-WU of it)."""
    return any(
        entry.trace == feature_id or entry.trace.startswith(feature_id + "/")
        for entry in unreleased_entries
    )


def changelog_exists(repo_root) -> bool:
    """True if the project has a changelog in either form: `CHANGELOG.md` or `changelog.d/*.md`."""
    root = Path(repo_root)
    return (root / CHANGELOG_PATH).exists() or any((root / "changelog.d").glob("*.md"))


def changelog_has_entry_for_feature(repo_root, feature_id: str) -> bool:
    """True if *feature_id* has an entry in `CHANGELOG.md`'s Unreleased section or a valid fragment.

    The one reader behind close-k, `lint --closing` and the auto-close guard
    (FEAT-LOOP-2026-0249). Both forms are read in every mode. A missing or
    unparseable changelog and a malformed fragment count as no entry; this
    never raises.
    """
    from . import changelog_fragments
    from .changelog import parse_changelog

    root = Path(repo_root)
    entries = list(changelog_fragments.fragment_entries(root))
    changelog = root / CHANGELOG_PATH
    if changelog.is_file():
        try:
            unreleased = parse_changelog(changelog.read_text(encoding="utf-8")).unreleased()
        except Exception:  # noqa: BLE001 - a guard reports a gap, never crashes on one
            unreleased = None
        entries += unreleased.entries if unreleased else []
    return changelog_has_entry_for(entries, feature_id)


# --------------------------------------------------------------------------- #
# Requirement records                                                         #
# --------------------------------------------------------------------------- #


#: Every close profile; a requirement that names none applies under both.
#: Spelled here, not imported from ``close_profile``, which imports ``loop``.
ALL_PROFILES = frozenset({"full", "light"})
FULL_ONLY = frozenset({"full"})
FULL_PROFILE = "full"


@dataclass(frozen=True)
class Requirement:
    """One closing-artifact requirement, as data.

    ``applies_when`` names the condition under which the requirement fires:
    ``always``, ``verdict_met``, ``failures_present``, or
    ``criteria_artifact_present`` (the gate's
    ``GATE-NN-CRITERIA.md`` exists). ``phase`` is ``pre-squash`` (checked by
    ``assert_closing_deliverables`` right after the WU's own squash) or
    ``post-pass`` (checked by ``verify_post_pass_invariants`` after the
    gate-boundary state flips run).
    """

    id: str
    wu_type: str
    phase: str
    description: str
    enforced_by: str
    applies_when: str = "always"
    file: Optional[str] = None
    file_derivation: Optional[str] = None
    heading: Optional[str] = None
    heading_level: Optional[int] = None
    frontmatter_field: Optional[str] = None
    allowed_values: Optional[frozenset] = field(default=None)
    #: The close profiles (``close_profile.CLOSE_PROFILES``) this requirement
    #: applies under. Default: both. close-b / close-intermediate-b carry
    #: ``{"full"}`` — a ``light`` close does not owe a lesson
    #: (FEAT-LOOP-2026-0272 decisions 4, 17).
    profiles: frozenset = field(default=ALL_PROFILES)


CLOSING_REQUIREMENTS: dict[str, list[Requirement]] = {
    "close": [
        Requirement(
            id="close-a", wu_type="close", phase="pre-squash",
            description="RETROSPECTIVE.md exists and is non-empty in the feature dir",
            file=RETROSPECTIVE_FILENAME,
            enforced_by="assert_retrospective_exists",
        ),
        Requirement(
            id="close-b", wu_type="close", phase="pre-squash",
            description=(
                "LEARNINGS.md gains >=1 line in the squash — or, under "
                f"autonomy_default={AUTO_AUTONOMY} where close-i forbids that, "
                f"{LEARNINGS_PENDING_FILENAME} does — or RETROSPECTIVE.md "
                f"says '{NOTHING_GENERALIZES_PHRASE}'"
            ),
            file=LEARNINGS_PATH,
            enforced_by="assert_learnings_appended_or_noop",
            profiles=FULL_ONLY,
        ),
        Requirement(
            id="close-c", wu_type="close", phase="pre-squash",
            description=(
                f"A documentation deliverable ({DOCS_PREFIX}*, {ROADMAP_PATH}, "
                f"{LEARNINGS_PATH}, or a {RETROSPECTIVE_FILENAME}) appears in "
                "the squash diff"
            ),
            enforced_by="assert_doc_or_roadmap_diff",
        ),
        Requirement(
            id="close-d", wu_type="close", phase="pre-squash",
            description="verdict frontmatter field is present and in VERDICT_VALUES",
            frontmatter_field="verdict", allowed_values=VERDICT_VALUES,
            enforced_by="assert_verdict_well_formed",
        ),
        Requirement(
            id="close-e", wu_type="close", phase="pre-squash",
            description=(
                f"RETROSPECTIVE.md has a '{COST_ANALYSIS_HEADING}' heading "
                "when verdict==met AND gate_eval.reflection_required says "
                "the gate went off-plan (FEAT-2026-0106/T03) — an on-plan "
                "close skips this reflective section"
            ),
            file=RETROSPECTIVE_FILENAME, heading=COST_ANALYSIS_HEADING,
            applies_when="verdict_met",
            enforced_by="assert_cost_analysis_section_when_met",
        ),
        Requirement(
            id="close-f", wu_type="close", phase="pre-squash",
            description=(
                f"RETROSPECTIVE.md has a '{FAILURE_CLASS_HEADING}' heading "
                "when non-passing attempts are present AND "
                "gate_eval.reflection_required says the gate went off-plan "
                "(FEAT-2026-0106/T03) — an on-plan close skips this "
                "reflective section"
            ),
            file=RETROSPECTIVE_FILENAME, heading=FAILURE_CLASS_HEADING,
            heading_level=FAILURE_CLASS_HEADING_LEVEL,
            applies_when="failures_present",
            enforced_by="assert_failure_class_breakdown_when_failures_present",
        ),
        Requirement(
            id="close-h", wu_type="close", phase="post-pass",
            description=(
                "Terminal gate status, roadmap row, and roadmap-archive anchor "
                "flip when verdict=met"
            ),
            applies_when="verdict_met",
            enforced_by="assert_terminal_flips_fired",
        ),
        Requirement(
            id="close-i", wu_type="close", phase="post-pass",
            description=(
                f"Under autonomy_default=auto, {LEARNINGS_PATH} is not "
                f"modified — lessons stage to {LEARNINGS_PENDING_FILENAME} "
                "in the feature directory instead"
            ),
            file=LEARNINGS_PATH,
            enforced_by="assert_learnings_staged_under_auto",
        ),
        # The requirement ID between close-i and close-k is deliberately
        # unused. It required a per-entry classification on the hedged-verdict
        # follow-up record, and FEAT-2026-0085 retired the verdicts that record
        # served. The ID is not reused: it appears in event logs and
        # retrospectives written before the narrowing, and rebinding it would
        # make that history say something it never said.
        Requirement(
            id="close-k", wu_type="close", phase="pre-squash",
            description=(
                f"When the '{CONSUMER_VISIBLE_HEADING}' section (close-discipline.md "
                f"§3) is not the '{CONSUMER_VISIBLE_NA_PHRASE}' line, "
                f"{CHANGELOG_PATH}'s Unreleased section or a valid changelog.d/ "
                "fragment gains an entry carrying this feature's FEAT-ID — the same enumeration §3 already "
                "requires, appended where a consumer reads it, not re-derived"
            ),
            file=RETROSPECTIVE_FILENAME,
            enforced_by="assert_changelog_entry_for_contract_changes",
        ),
        Requirement(
            id="close-p", wu_type="close", phase="pre-squash",
            description=(
                f"Under light, every bullet of the '{CONSUMER_VISIBLE_HEADING}' "
                "section ends '— planned: \"<quote>\"' with a quote PLAN.md, "
                "GATE-NN.md or a non-closing unit file contains, or "
                "'— unplanned'; the section is present and the n/a line "
                "passes. An unplanned change does not fail the close: the "
                "driver halts it for an operator before the judge unless the "
                f"close unit's {CONTRACT_CHANGES_ACKNOWLEDGED_KEY} names it "
                "(FEAT-LOOP-2026-0272 decisions 5, 18)"
            ),
            file=RETROSPECTIVE_FILENAME,
            enforced_by="assert_contract_changes_planned",
            profiles=frozenset({"light"}),
        ),
        Requirement(
            id="close-m", wu_type="close", phase="pre-squash",
            description=(
                f"When verdict is not_met, {FOLLOW_UPS_FILENAME} exists in "
                "the feature dir with at least one '### ' entry — one "
                "tracked follow-up per failed criterion"
            ),
            file=FOLLOW_UPS_FILENAME,
            applies_when="verdict_not_met",
            enforced_by="assert_followups_recorded",
        ),
        Requirement(
            id="close-l", wu_type="close", phase="pre-squash",
            description=(
                "Every entry in GATE-NN-CRITERIA.md carries a kind: in "
                "criteria_state.ORACLE_KINDS and a state: in "
                "criteria_state.CRITERION_STATES, and every entry whose kind "
                "has no knowable scope and whose state reads pass carries an "
                "attempt: equal to the current attempt"
            ),
            applies_when="criteria_artifact_present",
            enforced_by="check_criteria_state_well_formed",
        ),
        Requirement(
            id="close-n", wu_type="close", phase="pre-squash",
            description=(
                f"When the gate's GATE-NN.md declares {FEATURE_ORACLE_KEY}, "
                "RETROSPECTIVE.md's Measurements section records a "
                "PASS/FAIL verdict line naming it — the gate's "
                f"{FEATURE_ORACLE_KEY} is the feature-level re-run "
                "close-discipline.md §1 requires "
                "[FEAT-2026-0057/G1-CLOSE/feature-oracle-is-a-different-question]"
            ),
            file=RETROSPECTIVE_FILENAME,
            enforced_by="check_feature_oracle_verdict_recorded",
        ),
        Requirement(
            id="close-o", wu_type="close", phase="pre-squash",
            description=(
                "When GATE-NN-CRITERIA.md carries at least one entry forward "
                "from a prior attempt, RETROSPECTIVE.md's Measurements "
                "section records the render_carry_summary(entries) line — "
                "'carried forward: N criteria, re-measured: M' — so the "
                "close states what it inherited (FEAT-2026-0117/T03)"
            ),
            file=RETROSPECTIVE_FILENAME,
            applies_when="criteria_artifact_present",
            enforced_by="check_carry_summary_recorded",
        ),
    ],
    "close-intermediate": [
        Requirement(
            id="close-intermediate-a", wu_type="close-intermediate", phase="pre-squash",
            description="RETROSPECTIVE.md has a 'Gate N' heading for this gate",
            file=RETROSPECTIVE_FILENAME, heading="Gate {gate_n}",
            enforced_by="assert_retrospective_gate_section",
        ),
        Requirement(
            id="close-intermediate-b", wu_type="close-intermediate", phase="pre-squash",
            description=(
                "LEARNINGS.md gains >=1 line in the squash — or, under "
                f"autonomy_default={AUTO_AUTONOMY} where close-intermediate-e "
                f"forbids that, {LEARNINGS_PENDING_FILENAME} does — or "
                f"RETROSPECTIVE.md says '{NOTHING_GENERALIZES_PHRASE}'"
            ),
            file=LEARNINGS_PATH,
            enforced_by="assert_learnings_appended_or_noop",
            profiles=FULL_ONLY,
        ),
        Requirement(
            id="close-intermediate-c", wu_type="close-intermediate", phase="pre-squash",
            description=(
                f"A documentation deliverable ({DOCS_PREFIX}*, {ROADMAP_PATH}, "
                f"{LEARNINGS_PATH}, or a {RETROSPECTIVE_FILENAME}) appears in "
                "the squash diff"
            ),
            enforced_by="assert_doc_or_roadmap_diff",
        ),
        Requirement(
            id="close-intermediate-d", wu_type="close-intermediate", phase="pre-squash",
            description=(
                f"RETROSPECTIVE.md has a '{FAILURE_CLASS_HEADING}' heading "
                "when non-passing attempts are present AND "
                "gate_eval.reflection_required says the gate went off-plan "
                "(FEAT-2026-0106/T03) — an on-plan close skips this "
                "reflective section"
            ),
            file=RETROSPECTIVE_FILENAME, heading=FAILURE_CLASS_HEADING,
            heading_level=FAILURE_CLASS_HEADING_LEVEL,
            applies_when="failures_present",
            enforced_by="assert_failure_class_breakdown_when_failures_present",
        ),
        Requirement(
            id="close-intermediate-e", wu_type="close-intermediate", phase="post-pass",
            description=(
                f"Under autonomy_default=auto, {LEARNINGS_PATH} is not "
                f"modified — lessons stage to {LEARNINGS_PENDING_FILENAME} "
                "in the feature directory instead"
            ),
            file=LEARNINGS_PATH,
            enforced_by="assert_learnings_staged_under_auto",
        ),
        Requirement(
            id="close-intermediate-f", wu_type="close-intermediate", phase="pre-squash",
            description=(
                "Every entry in GATE-NN-CRITERIA.md carries a kind: in "
                "criteria_state.ORACLE_KINDS and a state: in "
                "criteria_state.CRITERION_STATES, and every entry whose kind "
                "has no knowable scope and whose state reads pass carries an "
                "attempt: equal to the current attempt"
            ),
            applies_when="criteria_artifact_present",
            enforced_by="check_criteria_state_well_formed",
        ),
    ],
    "plan-next": [
        Requirement(
            id="plan-next-a", wu_type="plan-next", phase="pre-squash",
            description="GATE-(N+1)-REVIEW.md exists and is non-empty, or no next gate",
            file_derivation=GATE_REVIEW_FILENAME_TEMPLATE,
            enforced_by="assert_gate_review_exists",
        ),
        Requirement(
            id="plan-next-b", wu_type="plan-next", phase="pre-squash",
            description="Next gate has >=1 drafted WU in PLAN.md, or PLAN.md/roadmap is terminal",
            enforced_by="assert_next_gate_drafted_or_terminal",
        ),
    ],
}


def all_requirements() -> list[Requirement]:
    """Flatten CLOSING_REQUIREMENTS into a single list, registry order preserved."""
    out: list[Requirement] = []
    for reqs in CLOSING_REQUIREMENTS.values():
        out.extend(reqs)
    return out


def requirements_for(wu_type: str, profile: str = FULL_PROFILE) -> list[Requirement]:
    """The requirements a *wu_type* is held to under close *profile*.

    ``full`` (the default) returns every requirement, in registry order.
    """
    return [
        req for req in CLOSING_REQUIREMENTS.get(wu_type, [])
        if profile in req.profiles
    ]


def requirement_profiles(wu_type: str, enforced_by: str) -> frozenset:
    """Profiles under which *wu_type*'s guard named *enforced_by* is required.

    The union over the registry entries of that type naming the guard. A guard
    the registry does not name for the type is required under every profile.
    """
    entries = [
        req for req in CLOSING_REQUIREMENTS.get(wu_type, [])
        if req.enforced_by == enforced_by
    ]
    if not entries:
        return ALL_PROFILES
    out: frozenset = frozenset()
    for req in entries:
        out = out | req.profiles
    return out
