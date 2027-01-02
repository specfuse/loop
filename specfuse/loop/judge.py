#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The judge's evidence bundle, prompt, and RESULT parser (FEAT-2026-0100/T01).

Three pure pieces, no I/O beyond reading the feature dir's own artifacts and
no driver state: `build_judge_bundle` collects the evidence a fresh evaluator
is allowed to see, `render_judge_prompt` turns it into that session's prompt,
and `parse_judge_result` reads the verdict back out. The close path that
dispatches the session and acts on the verdict is T02's; nothing here writes a
file, runs a command, or knows what a `WorkUnit` is.

**What the judge may see.** The gate's `## Definition of done`, the
`GATE-NN-CRITERIA.md` entries (via `criteria_state.parse_criteria_state` — the
shipped parser, not a fork), the gate's diff as the caller captured it, and the
close's `## Measurements` section. **What it may not see** is the close's own
opinion of its work: any `Verdict` or `Retrospective` section is stripped out of
every evidence string before it reaches the prompt (`strip_forbidden_sections`),
including when it arrives inside a diff hunk. A judge that reads "verdict: met —
every criterion holds" before deciding is the same session grading itself with
extra steps, which is the failure this feature exists to remove.

**Escapes and truncation** follow `loop.py`: evidence and captured output are
capped at the 8,000-character failure-note limit (`JUDGE_MAX_EVIDENCE_CHARS`),
and every `reason` this module produces is a single line, so `loop.py`'s
`_yaml_double_quote` renders it as a valid one-line frontmatter scalar. Those
helpers are deliberately not imported: `loop.py` imports this module, so the
reverse import would be a cycle.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Optional

from . import _miniyaml, criteria_state
from . import closing_requirements as creq
from ._wu_sections import slice_wu_section
from .criteria_state import CriterionStateEntry

#: The only two verdicts a judge may return. Deliberately narrower than
#: `loop.VERDICT_VALUES`: the judge answers the binary question, and a hedge
#: is an unparseable answer, not a third state.
JUDGE_VERDICT_VALUES: frozenset = frozenset({"met", "not_met"})

#: Per-evidence-string character cap. Mirrors the 8,000-character failure-note
#: limit in `loop.truncate_failure_note` (see the module docstring on why it is
#: mirrored rather than imported).
JUDGE_MAX_EVIDENCE_CHARS = 8000

#: Section titles carrying the close's own judgement of its work. Matched on a
#: heading's first word, so `## Verdict and rationale` is caught too.
FORBIDDEN_SECTION_TITLES: frozenset = frozenset({"verdict", "retrospective"})

#: What replaces a stripped section. Plain ASCII, no triple-backtick, so it
#: cannot disturb the judge's own RESULT block.
REDACTION_MARKER = "[redacted: the close's own prose, which the judge does not read]"

RETROSPECTIVE_FILENAME = "RETROSPECTIVE.md"
DEFINITION_OF_DONE_SECTION = "Definition of done"
MEASUREMENTS_SECTION = "Measurements"
DROPPED_PRODUCES_SECTION = "Deliverables dropped by amendment"
_MEASUREMENTS_HEADING_RE = re.compile(
    rf"(?mi)^#{{1,6}}\s*{re.escape(MEASUREMENTS_SECTION)}\b[^\n]*\n?")

_FRONTMATTER_DELIM_RE = re.compile(r"^---\s*$")
_GRAPH_BLOCK_RE = re.compile(r"```ya?ml\s*\n(.*?)\n```", re.DOTALL)

_JUDGE_RESULT_BLOCK_RE = re.compile(r"```result\s*\n(.*?)\n```", re.DOTALL)
_VERDICT_LINE_RE = re.compile(r"(?m)^\s*verdict:\s*(.*?)\s*$")
_SETTLED_LINE_RE = re.compile(r"(?m)^\s*settled_by_driver_record:[ \t]*(.*?)\s*$")
_FINDING_HEADING_RE = re.compile(r"(?m)^###\s+(.+?)\s*$")

# A heading line, optionally carrying a unified-diff prefix (`+`, `-`, or the
# context space) so a retrospective's headings are recognised inside a diff too.
_HEADING_LINE_RE = re.compile(r"^[+\- ]?(#{1,6})\s*(.+?)\s*$")
# Where a redacted run ends when no further heading appears: the next file or
# hunk boundary in a diff.
_DIFF_BOUNDARY_RE = re.compile(r"^(?:diff --git |@@ |--- |\+\+\+ |index )")


#: Gate `oracle_env` values naming an environment a judge session cannot
#: reach, so the driver's own passing run of the gate's oracle is evidence.
JUDGE_UNREACHABLE_ORACLE_ENVS = frozenset({"macos_local", "linux_docker"})


def decide_driver_oracle(
    oracle_env, run_ok, run_tree_key, judge_tree_key,
) -> "tuple[bool, str | None]":
    """Whether the judge is shown the driver's `feature_oracle` run.

    Returns `(True, None)`, or `(False, reason)` with the first failing
    condition: `no_oracle_run` (`run_ok` is None — no record of the run),
    `no_oracle_env`, `env_reachable`, `oracle_failed`, `tree_changed`.
    """
    if run_ok is None:
        return False, "no_oracle_run"
    if not isinstance(oracle_env, str) or not oracle_env.strip():
        return False, "no_oracle_env"
    if oracle_env not in JUDGE_UNREACHABLE_ORACLE_ENVS:
        return False, "env_reachable"
    if not run_ok:
        return False, "oracle_failed"
    if not run_tree_key or not judge_tree_key or run_tree_key != judge_tree_key:
        return False, "tree_changed"
    return True, None


@dataclass(frozen=True)
class DriverOracleRecord:
    """The driver's own `feature_oracle` run, handed to the judge as evidence."""

    command: str
    exit_code: int
    oracle_env: str
    tree_key: str


@dataclass(frozen=True)
class LongSuiteRecord:
    """A suite the driver ran and passed at the judged tree, whose run took
    longer than half the judge's time budget (#3851): the judge takes that run
    as the evidence instead of re-running it."""

    #: The suite as its verification-runs line names it, e.g.
    #: "Close suite (`functional`)".
    name: str
    duration_seconds: float
    budget_seconds: float


@dataclass(frozen=True)
class JudgeBundle:
    """The complete evidence a judge session is given, and nothing else."""

    gate_number: int
    definition_of_done: str
    criteria: list[CriterionStateEntry]
    diff_text: str
    measurements: str
    produces_dropped: str
    driver_oracle: Optional[DriverOracleRecord] = None
    #: The driver's broad-run / close-suite record lines at this tree
    #: (FEAT-LOOP-2026-0266/T04); None renders no section.
    verification_runs: Optional[str] = None
    #: Records among `verification_runs` the judge takes instead of re-running
    #: (#3851); empty renders no rule.
    long_suite_runs: tuple[LongSuiteRecord, ...] = ()


@dataclass(frozen=True)
class JudgeFinding:
    """One `### <criterion>` block a judge wrote to explain a `not_met`."""

    criterion: str
    #: The finding's section exactly as the judge wrote it, heading included.
    text: str


@dataclass(frozen=True)
class JudgeResult:
    """A parsed judge session outcome.

    `verdict` is `met`, `not_met`, or `None`. `None` means the output could not
    be read as a verdict — empty, no `result` block, no `verdict:` field, or a
    value outside `JUDGE_VERDICT_VALUES` — and `reason` says which. A `None`
    verdict is not a `not_met`: T02 leaves the close's own verdict standing.
    """

    verdict: Optional[str]
    findings: list[JudgeFinding] = field(default_factory=list)
    raw: str = ""
    reason: Optional[str] = None
    #: Criteria the judge settled from a driver record — the oracle run, or a
    #: long suite's run (#3851) — on the optional `settled_by_driver_record:`
    #: line; empty when absent.
    settled_by_driver_record: list[str] = field(default_factory=list)


def truncate_evidence(text: str, max_chars: int = JUDGE_MAX_EVIDENCE_CHARS) -> str:
    """Return *text* unchanged when within the cap; otherwise head + marker + tail.

    Head and tail split the budget evenly, which keeps a diff's first hunk and
    a test run's final summary — the two ends a reader actually needs. The
    marker is plain ASCII with no triple-backtick, so truncating a captured
    session's output cannot forge or break a fenced block.
    """
    if len(text) <= max_chars:
        return text
    half = max_chars // 2
    head, tail = text[:half], text[len(text) - half:]
    elided = len(text) - len(head) - len(tail)
    return f"{head}\n... [{elided} chars elided] ...\n{tail}"


def _heading_first_word(title: str) -> str:
    words = re.sub(r"[^0-9A-Za-z ]+", " ", title).split()
    return words[0].lower() if words else ""


def strip_forbidden_sections(text: str) -> str:
    """Remove every `Verdict` / `Retrospective` section from *text*.

    Line-oriented rather than regex-over-the-whole-string because the same
    headings must be caught inside a unified diff, where each line carries a
    `+`/`-`/space prefix. A stripped run ends at the next heading or, in a
    diff, at the next file/hunk boundary — so the code half of a diff that also
    touched `RETROSPECTIVE.md` survives intact.
    """
    out: list[str] = []
    skipping = False
    skip_level = 0
    for line in text.splitlines():
        m = _HEADING_LINE_RE.match(line)
        if m:
            level = len(m.group(1))
            if skipping and level <= skip_level:
                skipping = False
            if not skipping and _heading_first_word(m.group(2)) in FORBIDDEN_SECTION_TITLES:
                out.append(REDACTION_MARKER)
                skipping = True
                skip_level = level
                continue
            if skipping:
                continue
        elif skipping and _DIFF_BOUNDARY_RE.match(line):
            skipping = False
        if not skipping:
            out.append(line)
    result = "\n".join(out)
    if text.endswith("\n") and not result.endswith("\n"):
        result += "\n"
    return result


# The driver, not the close, owns terminal-flip state: `fire_terminal_flips`
# writes PLAN.md's status, the roadmap row and the gate's own status AFTER a
# judge returns, and only when the verdict is `met`. So at judge time all three
# necessarily read un-flipped, on every close of every feature.
# `GATE.template.md` nevertheless copies a criterion about them into every
# gate's definition of done, and a judge that reads it literally lowers the
# verdict -- which guarantees the state stays as found, so a re-close runs a
# fresh judge against identical evidence and reaches the identical verdict.
# FEAT-2026-0104 deadlocked there for one close (#3307). Strip the criterion
# here; `render_judge_prompt` says why, because stripping alone only stops the
# reminder -- the judge can still go and read the roadmap itself.
_DRIVER_OWNED_STATUS_CRITERION = re.compile(
    r"^[ \t]*[-*][ \t]+Documentation and roadmap status[^\n]*\n?", re.M)


def _strip_driver_owned_status_criterion(text: str) -> str:
    return _DRIVER_OWNED_STATUS_CRITERION.sub("", text or "")


def _clean_evidence(text: str) -> str:
    return truncate_evidence(strip_forbidden_sections(text or ""))


def _read_text(path: Path) -> str:
    """Read a feature artifact, treating an absent file as empty.

    Absent is a normal state for every artifact the judge reads: a gate that
    never recorded per-criterion state has no `GATE-NN-CRITERIA.md`, and an
    auto-closing feature may have no retrospective yet. None of that is an
    error the judge should raise on — it is simply less evidence.
    """
    try:
        return path.read_text()
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
        return ""


def _read_frontmatter(path: Path) -> dict:
    """Parse *path*'s frontmatter block, or `{}` for an absent/malformed file.

    A trimmed-down `loop.read_frontmatter`: this module cannot import `loop`
    (`loop.py` imports `judge`, so the reverse would be a cycle), and the only
    thing needed here is the parsed mapping, not `loop`'s line-numbered errors.
    """
    try:
        lines = path.read_text().splitlines()
    except (FileNotFoundError, NotADirectoryError, IsADirectoryError):
        return {}
    if not lines or not _FRONTMATTER_DELIM_RE.match(lines[0]):
        return {}
    j = 1
    while j < len(lines) and not _FRONTMATTER_DELIM_RE.match(lines[j]):
        j += 1
    if j >= len(lines):
        return {}
    try:
        return _miniyaml.parse("\n".join(lines[1:j])) or {}
    except _miniyaml.MiniYAMLError:
        return {}


def collect_produces_dropped(
    feature_dir: Path, gate_number: int,
) -> list[tuple[str, str, str]]:
    """Return `(unit_id, path, reason)` for every `produces_dropped:` entry a
    unit in gate *gate_number*'s graph carries, in `PLAN.md` ref order.

    Reads `PLAN.md`'s `gates` graph to find the gate's work-unit refs, then
    each ref's own file for its `produces_dropped:` frontmatter — the same
    list `apply_produces_amendment` (FEAT-2026-0114/T01) writes. A missing
    `PLAN.md`, an unmatched gate, or a ref file that is absent or carries no
    drops all yield fewer entries, not an exception: an amendment record is
    optional evidence, like every other artifact this module reads.
    """
    feature_dir = Path(feature_dir)
    body = _read_text(feature_dir / "PLAN.md")
    m = _GRAPH_BLOCK_RE.search(body)
    if not m:
        return []
    try:
        graph = _miniyaml.parse(m.group(1)) or {}
    except _miniyaml.MiniYAMLError:
        return []

    gate = next(
        (g for g in graph.get("gates", []) if g.get("gate") == gate_number), None)
    if gate is None:
        return []

    results: list[tuple[str, str, str]] = []
    for ref in gate.get("work_units", []) or []:
        ref_file = ref.get("file")
        if not ref_file:
            continue
        unit_id = ref.get("id", ref_file)
        wu_fm = _read_frontmatter(feature_dir / ref_file)
        for entry in wu_fm.get("produces_dropped") or []:
            if not isinstance(entry, dict):
                continue
            path = entry.get("path")
            reason = entry.get("reason")
            if not isinstance(path, str) or not path.strip():
                continue
            results.append((unit_id, path.strip(), (reason or "").strip()))
    return results


def closing_gate_section(retro_text: str, gate_number: Optional[int]) -> Optional[str]:
    """The closing gate's own `## Gate N` block of a RETROSPECTIVE.md (#3841).

    A multi-gate feature's retrospective appends one block per gate. The block
    runs from its `Gate N` heading to the next `Gate M` heading (M != N) at the
    same or a shallower level, so a gate's own `### Gate N measurements`
    subheading or its `## Cost analysis` stays inside it. None when the
    retrospective has no heading for this gate (a single-gate feature).
    """
    if gate_number is None:
        return None
    m = creq.gate_section_heading_re(gate_number).search(retro_text)
    if not m:
        return None
    level = len(m.group(0)) - len(m.group(0).lstrip("#"))
    rest = retro_text[m.end():]
    end_re = re.compile(rf"^#{{1,{level}}} Gate (\d+)\b", re.MULTILINE)
    for e in end_re.finditer(rest):
        if int(e.group(1)) != gate_number:
            return rest[:e.start()]
    return rest


def closing_measurements(retro_text: str, gate_number: Optional[int]) -> str:
    """The closing gate's measurements in a RETROSPECTIVE.md (#3841).

    In a multi-gate retrospective the first "Measurements" heading is gate 1's,
    so both the judge and `lint --closing` read the closing gate's block
    instead: from its Measurements heading to the next heading no deeper than
    the gate's own (a per-gate `### Measurements` has its `### feature_oracle:`
    verdict as a sibling, not a child, so it cannot end at the next `###`), or
    the whole block when it has no such heading. Without a block for this gate
    the first `Measurements` section is sliced, as before; an empty string
    means there is none and the caller keeps its own fallback.
    """
    block = closing_gate_section(retro_text, gate_number)
    if block is None:
        return slice_wu_section(retro_text, MEASUREMENTS_SECTION)
    m = _MEASUREMENTS_HEADING_RE.search(block)
    if not m:
        return block
    gate_level = len(creq.gate_section_heading_re(gate_number).search(
        retro_text).group(0).split(" ")[0])
    own_level = len(m.group(0)) - len(m.group(0).lstrip("#"))
    after = block[m.end():]
    end = re.compile(rf"^#{{1,{min(gate_level, own_level)}}}\s", re.M).search(after)
    return after[:end.start()] if end else after


def _render_produces_dropped(dropped: list[tuple[str, str, str]]) -> str:
    if not dropped:
        return "(none)"
    return "\n".join(f"- {unit_id}: `{path}` — {reason}" for unit_id, path, reason in dropped)


def build_judge_bundle(
    feature_dir: Path,
    gate_number: int,
    *,
    diff_text: str,
    measurements: Optional[str] = None,
    driver_oracle: Optional[DriverOracleRecord] = None,
    verification_runs: Optional[str] = None,
    long_suite_runs: tuple[LongSuiteRecord, ...] = (),
) -> JudgeBundle:
    """Collect the four evidence pieces a judge is allowed to see.

    `diff_text` is the gate's diff, captured by the caller (T02 owns which
    revision range that is). `measurements` is the close's measurements: pass
    the retrospective's text and the `## Measurements` section is sliced out of
    it; pass an already-sliced body and it is kept as-is; pass nothing and this
    reads `RETROSPECTIVE.md` from *feature_dir*. Whichever way it arrives, the
    close's `Verdict` and `Retrospective` prose is stripped, never carried.

    A missing `GATE-NN.md` yields an empty definition of done and a missing
    `GATE-NN-CRITERIA.md` yields an empty criteria list — an absent artifact is
    less evidence, not an exception.
    """
    feature_dir = Path(feature_dir)

    gate_text = _read_text(feature_dir / f"GATE-{gate_number:02d}.md")
    definition_of_done = slice_wu_section(gate_text, DEFINITION_OF_DONE_SECTION).strip()

    criteria_path = feature_dir / criteria_state.criteria_filename(gate_number)
    criteria = criteria_state.parse_criteria_state(_read_text(criteria_path))

    source = measurements
    if source is None:
        source = _read_text(feature_dir / RETROSPECTIVE_FILENAME)
    sliced = closing_measurements(source, gate_number)
    # No `## Measurements` heading in the source means the caller handed over
    # the section's body already; using the source as-is is what keeps the
    # evidence rather than silently dropping it. Either way it is stripped.
    measurements_text = sliced.strip() if sliced.strip() else source

    dropped = collect_produces_dropped(feature_dir, gate_number)

    return JudgeBundle(
        gate_number=gate_number,
        definition_of_done=_clean_evidence(
            _strip_driver_owned_status_criterion(definition_of_done)),
        criteria=criteria,
        diff_text=_clean_evidence(diff_text),
        measurements=_clean_evidence(measurements_text),
        produces_dropped=_clean_evidence(_render_produces_dropped(dropped)),
        driver_oracle=driver_oracle,
        verification_runs=verification_runs,
        long_suite_runs=tuple(long_suite_runs),
    )


#: Heading for the carried-entries sub-list `_render_criteria` appends
#: (FEAT-2026-0117/T03) — named so a judge who does not trust a carried
#: green can find its `proved_at_sha` without re-reading the full list above.
CARRIED_ENTRIES_HEADING = "Carried forward from a previous attempt"


def _render_carried_entries(carried: list[CriterionStateEntry]) -> str:
    lines = [f"### {CARRIED_ENTRIES_HEADING}", ""]
    for entry in carried:
        line = (
            f"- **{entry.criterion_id}** — proved_at_sha: "
            f"`{entry.proved_at_sha or '(none)'}`"
        )
        if entry.covers:
            line += f", covers: {', '.join(entry.covers)}"
        lines.append(line)
    return "\n".join(lines) + "\n"


def _render_criteria(criteria: list[CriterionStateEntry]) -> str:
    if not criteria:
        return (
            "No per-criterion state was recorded for this gate. Judge from the "
            "definition of done, the diff, and the measurements below.\n"
        )
    rendered = criteria_state.render_criteria_state(criteria)
    carried = [c for c in criteria if c.carried_from_attempt is not None]
    if carried:
        rendered += "\n" + _render_carried_entries(carried)
    return rendered


def _render_driver_oracle_rule(record: DriverOracleRecord) -> str:
    return (
        "7. The oracle in the section titled \"The driver's own feature_oracle "
        f"run\" needs an environment (`{record.oracle_env}`) this session does "
        "not have. The driver ran it on exactly this tree and it passed, so "
        "take that run as the evidence for criteria resting on it and do not "
        "re-run it. List those criteria on a `settled_by_driver_record:` line "
        "in the result block.\n"
    )


def _render_driver_oracle_section(record: DriverOracleRecord) -> str:
    return (
        "## The driver's own feature_oracle run\n\n"
        f"- command: `{record.command}`\n"
        f"- exit {record.exit_code}\n"
        f"- environment: `{record.oracle_env}`\n"
        f"- tree key: `{record.tree_key}`\n\n"
    )


def _render_long_suite_rule(number: int, runs: tuple[LongSuiteRecord, ...]) -> str:
    suites = "; ".join(
        f"{r.name}, took {r.duration_seconds:.0f}s" for r in runs)
    return (
        f"{number}. These suites in the section titled \"The driver's "
        "verification runs\" ran on exactly this tree and passed, and each "
        f"took longer than half of your {runs[0].budget_seconds:.0f}-second "
        f"time budget: {suites}. Take the driver's run as the evidence for "
        "criteria resting on one of them and do not re-run it. List those "
        "criteria on a `settled_by_driver_record:` line in the result block.\n"
    )


def _render_verification_runs_section(
    runs: str, long_rule: Optional[int] = None,
) -> str:
    tail = "."
    if long_rule is not None:
        tail = f", except a suite rule {long_rule} names."
    return (
        "## The driver's verification runs\n\n"
        f"{runs.strip()}\n\n"
        "These are the suites the driver ran at this tree. They are evidence, "
        "not a verdict: reproduce any of them yourself if a criterion rests on "
        f"one{tail}\n\n"
    )


def render_judge_prompt(bundle: JudgeBundle) -> str:
    """Render the session prompt for a judge dispatch.

    States the job (decide the binary verdict from the evidence, re-running any
    oracle a criterion names), the finding shape for a `not_met`, and the one
    thing the judge must not open. That prohibition is worded without quoting
    the banned headings, because a prompt that quotes them would put the very
    strings this bundle strips back into the judge's context.
    """
    prompt = f"""\
You are the judge for gate {bundle.gate_number}. A separate session did the work
and wrote a close; you decide whether the gate's definition of done is met. You
did not do this work and have no stake in the answer.

## Your job

1. Read the definition of done, the per-criterion state, the diff, and the
   measurements below. That is the whole evidence bundle — the session that
   did the work is not here to explain itself, and its explanation is not
   evidence.
2. Re-run every oracle a criterion names. A criterion whose oracle you did not
   run is not proved; recorded state from a previous attempt is a claim, and
   your own run is the evidence.
3. Decide `met` or `not_met`. `met` means every item in the definition of done
   is demonstrably true on this tree. Anything else is `not_met` — there is no
   partial verdict, and a criterion you could not verify is `not_met`, not a
   hedge.
4. Do not open `{RETROSPECTIVE_FILENAME}`. Its closing sections carry the other
   session's own opinion of its work; reading them is how a judge stops being
   one. The measurements it recorded are already below.
5. Change nothing. You run no git command, edit no file, and fix nothing you
   find. You report.
6. `PLAN.md`'s status, the roadmap row, and this gate's own status are not
   evidence and are not yours to grade. The driver writes all three after you
   return, and only if you answer `met` — so while you are looking at them they
   necessarily read un-flipped, on every close of every feature. Reading one of
   them as a failure is a verdict that manufactures its own evidence: it keeps
   them un-flipped, and the next judge sees exactly what you saw.

## Definition of done (gate {bundle.gate_number})

{bundle.definition_of_done or "(none recorded)"}

## Per-criterion state

{_render_criteria(bundle.criteria)}
## Gate diff

```
{bundle.diff_text or "(empty)"}
```

## Measurements recorded by the close

{bundle.measurements or "(none recorded)"}

## {DROPPED_PRODUCES_SECTION}

{bundle.produces_dropped}

## Your answer

End your turn with one fenced `result` block and nothing after it. For `met`:

```result
verdict: met
```

For `not_met`, follow the verdict with one `### <criterion>` section per
failure — the criterion's ID from the per-criterion state above, or its text
when it has no ID — each naming the command you ran and the exit code you saw:

```result
verdict: not_met

### T01#1

<what is not true, in your own words>

- command: `<the command you ran>`
- exit: <its exit code>
```

Report only failures you observed. A finding with no command behind it is an
opinion, and the close already had one of those.
"""
    record = bundle.driver_oracle
    if record is not None:
        prompt = prompt.replace(
            "\n## Definition of done (gate",
            _render_driver_oracle_rule(record) + "\n## Definition of done (gate", 1)
        prompt = prompt.replace(
            "## Your answer\n",
            _render_driver_oracle_section(record) + "## Your answer\n", 1)
    long_rule = None
    if bundle.verification_runs and bundle.long_suite_runs:
        long_rule = 8 if record is not None else 7
        prompt = prompt.replace(
            "\n## Definition of done (gate",
            _render_long_suite_rule(long_rule, bundle.long_suite_runs)
            + "\n## Definition of done (gate", 1)
    if bundle.verification_runs:
        prompt = prompt.replace(
            "## Your answer\n",
            _render_verification_runs_section(
                bundle.verification_runs, long_rule)
            + "## Your answer\n", 1)
    return prompt


def _single_line(text: str, limit: int = 200) -> str:
    """Collapse to one line so `loop._yaml_double_quote` can render it."""
    collapsed = " ".join(text.split())
    return collapsed if len(collapsed) <= limit else collapsed[: limit - 3] + "..."


def _parse_findings(block_body: str) -> list[JudgeFinding]:
    headings = list(_FINDING_HEADING_RE.finditer(block_body))
    findings: list[JudgeFinding] = []
    for i, m in enumerate(headings):
        end = headings[i + 1].start() if i + 1 < len(headings) else len(block_body)
        findings.append(
            JudgeFinding(criterion=m.group(1), text=block_body[m.start():end].strip())
        )
    return findings


def parse_judge_result(text: str) -> JudgeResult:
    """Read a judge session's output into a verdict and its findings.

    Forgiving in the same way `loop.parse_result_block` is: the input is a
    language model's free-form stdout, so every malformed shape degrades to
    `verdict=None` with a `reason` rather than raising. `None` is a real
    outcome the close path handles (the close's own verdict stands), which is
    why it carries a reason instead of a default verdict — defaulting to `met`
    would launder a broken judge into a pass, and defaulting to `not_met` would
    let a flaky session veto finished work.
    """
    raw = truncate_evidence(text or "")
    if not (text or "").strip():
        return JudgeResult(verdict=None, raw=raw, reason="judge produced no output")

    matches = list(_JUDGE_RESULT_BLOCK_RE.finditer(text))
    if not matches:
        return JudgeResult(
            verdict=None, raw=raw, reason="no fenced result block in judge output"
        )
    body = matches[-1].group(1)  # LAST block — a judge may reconsider before it

    m = _VERDICT_LINE_RE.search(body)
    if not m:
        return JudgeResult(
            verdict=None, raw=raw, reason="result block has no verdict field"
        )

    value = m.group(1).strip().strip("`'\"").strip()
    if value not in JUDGE_VERDICT_VALUES:
        return JudgeResult(
            verdict=None,
            raw=raw,
            reason=_single_line(f"unrecognized judge verdict: {value or '(empty)'}"),
        )

    settled: list[str] = []
    sm = _SETTLED_LINE_RE.search(body)
    if sm:
        settled = [c.strip().strip("`'\"").strip()
                   for c in sm.group(1).strip().strip("[]").split(",")]
        settled = [c for c in settled if c]

    return JudgeResult(verdict=value, findings=_parse_findings(body), raw=raw,
                       settled_by_driver_record=settled)
