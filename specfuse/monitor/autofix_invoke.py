# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Build a headless `fix-bug` invocation and classify its result (FEAT-2026-0042/T04).

Public contract:

- `OUTCOMES` -- the closed tuple of the three outcome strings the `## Headless
  mode` section of `plugins/specfuse/skills/fix-bug/SKILL.md` defines:
  `refused`, `could_not_proceed`, `completed`. No fourth member.
- `build_invocation(...)` -- given an issue number, a repository, and a working
  directory, returns the argv and prompt text for a headless `fix-bug` session.
  It returns them; it does not run them. The slash command it dispatches is
  `DEFAULT_COMMAND` -- the plugin-qualified `/specfuse:fix-bug` -- overridable
  through the `command` keyword for a project whose skill resolves under a
  different spelling.
- `classify_outcome(...)` -- given a completed session's result text, returns
  exactly one member of `OUTCOMES`. An outcome stated on a marker line
  (`outcome: <word>`) wins over outcome words in prose. Fails closed to
  `could_not_proceed` on anything it cannot classify.
- `outcome_naming(...)` -- whether that text named `"none"`, `"one"` or
  `"several"` outcomes, by the same rule (#3771).

This module runs nothing itself: no process spawn, no network, no `gh`, no
`claude` launch, and no import of its own -- `test_subject_runs_nothing_itself`
holds this file to zero top-level `import`/`from` lines, so its argv is
spelled out inline rather than built through
`specfuse.agent.invoke.build_claude_argv` the way the other three invoke
sites do (FEAT-2026-0108/T01's escalation note). The caller
(`specfuse/monitor/autofix_run.py`, T05) is the only place that executes the
argv this module builds.
"""

#: `needs_decision` (#3390) is the fourth, added because the other three are
#: all about the *session*: it was too big (`refused`), something it needed was
#: missing (`could_not_proceed`), or it worked (`completed`). None covers a fix
#: that is small and feasible where **which** fix is right is a decision the
#: issue does not make. Faced with that and unable to ask, a headless session
#: picked — and one such pick reversed a decision a feature gate had recorded,
#: passed all six merge guardrails, and reached `eligible`.
#:
#: No member may contain another as a substring: `classify_outcome` matches by
#: substring and requires exactly one hit, so a containing pair would make
#: every session naming the longer one read as unclassifiable.
OUTCOMES = ("refused", "could_not_proceed", "completed", "needs_decision")

#: The slash command this lane dispatches. The skill ships in the
#: `specfuse@specfuse` plugin, where it is addressed `/specfuse:fix-bug`; the
#: bare `/fix-bug` resolves only in a repository that carries its own
#: project-level `.claude/skills/fix-bug/`, which `specfuse upgrade` reports as
#: unmanaged and which the packaging docs no longer prescribe. Dispatching the
#: bare form parked 55 triaged bugs on 2026-09-17 -- every one came back
#: `Unknown command: /fix-bug` and was labelled `needs-human` for a defect that
#: had nothing to do with it (#3342). A caller whose project-level copy is the
#: one that resolves passes `command=` rather than editing this default.
DEFAULT_COMMAND = "/specfuse:fix-bug"

_SAFETY_FLOOR = (
    "Safety floor (binding, not a judgement call): you must NOT merge a pull "
    "request, enable auto-merge, or push to a protected branch under any "
    "circumstance. The ceiling for this run is an unwanted pull request on a "
    "branch -- nothing more."
)


#: Launches the session with background tasks switched off (#3418). A headless
#: session that backgrounds its test run and ends its turn to wait gets no
#: notification -- `claude -p` exits when the turn does -- so a finished fix
#: ended with no outcome marker and escalated `could_not_proceed`. The skill's
#: own "run gates in the foreground" rule did not stop it; removing
#: `run_in_background` from the session's tools does. Passed as `--settings`
#: so it rides in argv, which every runner forwards unchanged.
_NO_BACKGROUND_SETTINGS = '{"env":{"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS":"1"}}'


def build_invocation(issue_number, repo, working_dir, model="sonnet", effort="medium",
                     command=DEFAULT_COMMAND):
    """Build argv and prompt text for a headless `fix-bug` session.

    Returns a `(argv, prompt)` tuple. `argv` follows the loop driver's own
    dispatch shape (`claude -p` with an explicit model and effort); the prompt
    is meant to be piped to the session on stdin, not appended to argv.
    """
    argv = [
        "claude",
        "-p",
        "--model", model,
        "--effort", effort,
        "--settings", _NO_BACKGROUND_SETTINGS,
    ]
    prompt = (
        f"{command} {issue_number}\n\n"
        f"Repository: {repo}\n"
        f"Working directory: {working_dir}\n"
        f"Issue number: {issue_number}\n\n"
        "Run the fix-bug skill in headless mode (mode: headless) against the "
        f"issue named above. {_SAFETY_FLOOR}\n\n"
        "Resolve to exactly one of the closed outcome set: refused, "
        "could_not_proceed, completed. End your final message with one line "
        "of the form `outcome: <word>` naming it."
    )
    return argv, prompt


#: Line keys whose value is the session's outcome: the line the prompt asks for,
#: and the RESULT block's `blocked_reason:`, which the skill opens with the
#: outcome word ("blocked_reason: refused: Step 2 ...").
_OUTCOME_KEYS = ("outcome", "headless outcome", "headless_outcome", "blocked_reason")
#: Markdown decoration around a marker line ("**Outcome:** `refused`").
_DECORATION = " \t>*`-"


def _starts_with_outcome(value):
    """The outcome *value* opens with, as a whole word, or None."""
    for outcome in OUTCOMES:
        if value.startswith(outcome):
            rest = value[len(outcome):]
            if not rest or not (rest[0].isalnum() or rest[0] == "_"):
                return outcome
    return None


def _marked_outcomes(result_text):
    """Outcomes the session stated on a marker line, in order (#3771).

    A marker line is `outcome: <word>` (or another `_OUTCOME_KEYS` key),
    or a line holding only the word, optionally followed by `: <reason>`.
    Outcome words elsewhere in prose ("rather than could_not_proceed") are not
    markers, which is what the bare substring count got wrong.
    """
    found = []
    for raw in result_text.splitlines():
        line = raw.strip(_DECORATION)
        lowered = line.lower()
        label = next((lab for lab in _OUTCOME_KEYS if lowered.startswith(lab)), None)
        if label is not None:
            rest = line[len(label):].lstrip(_DECORATION)
            if rest[:1] in (":", "="):
                outcome = _starts_with_outcome(rest[1:].strip(_DECORATION))
                if outcome:
                    found.append(outcome)
            continue
        outcome = _starts_with_outcome(line)
        if outcome:
            tail = line[len(outcome):].strip(_DECORATION + ".")
            if not tail or tail.startswith(":"):
                found.append(outcome)
    return found


def outcome_naming(result_text):
    """How many outcomes the session named: `"none"`, `"one"` or `"several"`.

    Marker lines decide when there are any (#3771); otherwise every outcome
    word anywhere in the output counts, as before.
    """
    if not result_text or not result_text.strip():
        return "none"
    named = set(_marked_outcomes(result_text)) or {
        outcome for outcome in OUTCOMES if outcome in result_text
    }
    return {0: "none", 1: "one"}.get(len(named), "several")


def classify_outcome(result_text):
    """Classify a completed headless session's result text into `OUTCOMES`.

    An outcome stated on a marker line wins over outcome words in prose
    (#3771). Fails closed to `could_not_proceed` on empty output, output
    naming no outcome, or output naming more than one outcome (marker lines
    that disagree, or several words with no marker) -- never `completed` for
    an unclassifiable result.
    """
    if outcome_naming(result_text) != "one":
        return "could_not_proceed"
    marked = _marked_outcomes(result_text)
    if marked:
        return marked[-1]
    return next(outcome for outcome in OUTCOMES if outcome in result_text)


def outcome_was_named(result_text) -> bool:
    """Whether the session actually named one of `OUTCOMES` (#3343).

    `classify_outcome` fails closed to `could_not_proceed` for empty output,
    output naming no outcome, and output naming more than one -- which is the
    right reduction and loses a distinction the escalation text needs.

    "The skill ran and reported `could_not_proceed`" and "the session produced
    no usable outcome at all" are different situations with different fixes:
    the first points at the issue, the second at the runner's setup. The
    measured run stated the first for 55 issues when the second was true --
    the headless command did not resolve, so the skill never ran, and every
    escalation recommended promoting a bug to a feature on the strength of a
    missing command.

    Read from the same text by the same rule as `classify_outcome`, so the two
    cannot disagree about what "named" means.
    """
    return outcome_naming(result_text) == "one"


#: How much of the session's own words to carry. Long enough for a paragraph
#: of reasoning, short enough that an escalation stays readable.
STOP_RATIONALE_LIMIT = 700


def extract_stop_rationale(result_text: str, *, limit: int = STOP_RATIONALE_LIMIT) -> str:
    """The session's own account of why it stopped, or `""`.

    `classify_outcome` reduces an entire headless session to one of four
    words and discards everything else -- including the reason. `/fix-bug`'s
    contract is explicit that there is one to keep: *"The recorded reason
    names which criterion fired."*

    Losing it is not cosmetic. Three consecutive refusals in one run produced
    three byte-identical escalations reading only "`/fix-bug` reported
    `refused`", so nothing distinguished a correct refusal on
    architectural work from a questionable one on a two-line prose fix, and
    the operator could not tell which without redoing the analysis by hand.

    Prefers an explicit `blocked_reason:` (the RESULT-block field
    `result-contract.md` defines), followed by the session's closing report --
    the prose before its fenced `result` block, where it frames options and a
    recommendation (#3773). Without a reason field it returns that report
    alone, and without either it falls back to the output's tail, which is
    where a session's closing explanation lands. Returns `""`
    rather than guessing when there is nothing usable -- an empty rationale
    is honest; an invented one is worse than none.
    """
    if not result_text or not result_text.strip():
        return ""

    lines = [line.rstrip() for line in result_text.strip().splitlines()]

    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.lower().startswith("blocked_reason:"):
            reason = stripped.split(":", 1)[1].strip()
            # A wrapped value continues on the following indented lines.
            for continuation in lines[index + 1:]:
                if not continuation.strip() or not continuation.startswith((" ", "\t")):
                    break
                reason = f"{reason} {continuation.strip()}"
            if reason:
                reason = reason[:limit].strip()
                report = _closing_report(lines)
                return f"{reason}\n\n{report}" if report else reason

    report = _closing_report(lines)
    if report:
        return report
    tail = [line.strip() for line in lines if line.strip()][-6:]
    return " ".join(tail)[:limit].strip()


#: How much of a session's closing report to carry next to its
#: `blocked_reason` (#3773). A `could_not_proceed` session often ends with the
#: decision already framed -- options, trade-offs, a recommendation -- and the
#: one-line reason alone drops all of it.
CLOSING_REPORT_LIMIT = 1500


def _closing_report(lines: list, limit: int = CLOSING_REPORT_LIMIT) -> str:
    """The prose before the output's last fenced `result` block, or `""`.

    That prose is the session's own report to whoever reads it next; the block
    after it is the machine-read summary. Line breaks are kept so a numbered
    list of options stays a list. A report over `limit` keeps its end, cut at a
    line boundary, because the recommendation is what a report closes with.
    Without a fenced block there is no telling report from chatter, so nothing
    is returned and the caller keeps its own fallback.
    """
    fence = None
    for index, line in enumerate(lines):
        if line.strip().lower() == "```result":
            fence = index
    if fence is None:
        return ""
    report = "\n".join(lines[:fence]).strip()
    if len(report) > limit:
        cut = report[-limit:]
        newline = cut.find("\n")
        report = "...\n" + (cut[newline + 1:] if newline != -1 else cut)
    return report
