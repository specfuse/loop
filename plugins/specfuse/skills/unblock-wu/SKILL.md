---
name: unblock-wu
description: "Re-arm one or more `blocked_human` work units after a fix (credentials, spec ambiguity, missing dep, etc.) so the loop driver retries them. Flips each WU `status: blocked_human` \u2192 `pending` and `attempts: 0`; if the WU's gate is `awaiting_review` (driver left it stuck after the block), flips the gate back to `open`. Also records a completed `type: human` step with `--done --evidence \"<text>\"`. Per-WU propose-and-confirm. Prints the resume command."
---

<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->


# Unblock work unit (interactive, propose-and-confirm)

Counterpart to `/arm-gate`. `/arm-gate` is for gate-boundary draft
review. This skill is for **mid-gate** recovery: the driver halted
on one or more WUs that escalated to `status: blocked_human`, you
have addressed the root cause (or want to retry as-is), and you want
the driver to pick them up on the next run.

Posture mirrors `/arm-gate`: propose-and-confirm-per-WU. The skill
writes nothing without your explicit decision on each blocked unit.

**Run interactively.** Per-WU prompts are the whole point; `claude
-p` with redirected stdin falls back to a degraded "list blocked
WUs and stop" mode.

## Hard rules

- **Per-WU decision required.** No batch-re-arm-all by default —
  each blocked WU is its own retry/abandon/skip decision. (A
  `--all` shortcut may grow later when evidence shows the
  per-WU prompt is friction without value; today, no.)
- **Modify only the WU `status` + `attempts` fields and, if needed,
  the gate file's `status`.** No body edits, no PLAN graph surgery,
  no roadmap edits. If a blocked WU needs spec changes, exit the
  skill and edit the WU file directly, then re-run.
- **Never hand-edit `GATE-NN-CRITERIA.md`, and do not delete it.**
  Re-arming a `close` resets `attempts`, which leaves that artifact
  recording a superseded attempt — the two then disagree and
  `check_criteria_state_well_formed` refuses the tree
  (`close-l: … attempt '1' != current attempt '0'`), the gate's broad
  run goes red on the corpus lint, and the close never dispatches.
  **The driver now repairs this itself** before the gate's broad run and
  again at dispatch (#3279, #3508): an entry
  whose recorded attempt exceeds the WU's current `attempts` is reset
  to `unverified`, while entries at or below it keep the state the
  close recorded. So there is nothing to do here — and hand-clearing
  the file, which was the only recovery before the fix, now risks
  discarding state a live attempt still owns.
- **Do not retry without acknowledging the root cause.** Before
  flipping a WU to `pending`, the user must confirm what changed
  (credentials updated, spec amended, dep installed, environment
  fixed) or explicitly choose "retry as-is, I want another attempt
  from a clean slate".
- **`attempts: 0` is mandatory.** Without the reset, the next failure
  trips the spinning escalation immediately because the prior
  `MAX_ATTEMPTS` block-paths already incremented the counter.
- **A `type: human` unit is never re-armed.** It is not retryable —
  no session was ever dispatched and none ever will be. Its decision
  vocabulary is done / abandon / skip, and `done` requires
  `evidence:`. See "Recording a completed human step" below.
- **The evidence text is the operator's, verbatim.** Never draft it,
  never summarise it, never fill it in from the WU body. It is the
  record of what a person actually did; an agent that writes it has
  removed the signature it was collecting
  (`.specfuse/rules/operator-escalation.md`).

## When to invoke

When `specfuse run` printed:

```
Gate N halted: M work unit(s) need human attention.
  - FEAT-YYYY-NNNN/TNN
      reason: <why>
```

— or any time a WU file under the active feature sits at `status:
blocked_human` and you've fixed the cause.

Also when `specfuse run` printed a `HUMAN STEP REQUIRED` brief and you
have since performed the step — that is the `--done --evidence` path
below, not a re-arm.

If no blocked WU exists, the skill stops with a hint (probably you
wanted `/arm-gate` for a gate-boundary draft, or `/gate-status` for
a diagnosis pass).

## Method

### 1. Detect the state

- Find the active feature (roadmap `status: active`; if multiple, ask
  via `--feature` or pick interactively).
- Walk PLAN.md's gates graph. For each WU file, read frontmatter.
  Collect every WU with `status: blocked_human` — these are the
  candidates. Note which gate each belongs to and that gate's status.
- A `waiting` WU is not a candidate: it waits on a time or a check and the driver
  resumes it on its own. Report its `waits_on` / `resume_at` and do not re-arm it.
- If no blocked WU exists, stop and explain.

### 2. Surface the diagnosis context

For each blocked WU, before asking the user, pull and quote:

- The WU's `id`, `file`, `attempts`, `cost_usd`, `duration_seconds`.
- **For a `close` / `close-intermediate` unit, the price of re-closing**
  (#3269): the gate's acceptance-criteria count across its substantive
  units (what `specfuse lint` WARNs on above `MAX_CRITERIA_PER_GATE_WARN`),
  and the cost of the gate's last close attempt from `events.jsonl`. A
  re-close re-derives every broad criterion; in one consumer three re-closes
  of a 46-criterion gate cost $8–13 each. Say the number before asking.
- The latest `human_escalation` event for that correlation_id in
  `events.jsonl` — quote `blocked_reason` and `reason`.
- Whether the blocked attempt's work was saved (#3657):
  `python3 -m specfuse.loop.carry_attempt find <feature-dir> <WU-ID>`
  prints its `saved_ref` (exit 0) or nothing (exit 1). When it prints one,
  quote it — it decides whether §3 offers `w`.
- If `work/<wu_id>/attempt-N.md` notes exist, quote the tail of the
  most recent one.
- The matching gate file's `status` (for the gate-reopen step).

This is diagnostic context, not a decision. The user already knows
why they're here; this is a sanity-check that the right WUs are
being touched.

### 3. Per-WU re-arm / abandon / skip

> **Write-ordering invariant (BEFORE driver dispatch).** For `r` and
> `u` choices, the frontmatter write — `status: pending`, `attempts: 0`,
> incremented `re_arm_count`, and appended `re_arm_history` entry — MUST
> complete before the operator runs `specfuse run`. The driver's
> `detect_rearm_dispatch` reads `re_arm_count` from disk on the first
> dispatch of the new cycle; if the write has not landed, the cumulative
> fold misfires. The "Print the resume command" step (§5) follows this
> write; do not print the resume command before the frontmatter write is
> confirmed.

For each candidate, ask:

```
Re-arm sandboxed (r) / Re-arm from saved work (w) / Re-arm UNSANDBOXED (u)
  / Abandon (a) / Skip (s) — FEAT-YYYY-NNNN/TNN ?
  attempts: <N>  cost: <$X>  duration: <Ys>
  (close units only) criteria in gate: <N>  last close attempt: <$X>
  blocked_reason: "<...>"
  re-arm rationale (required for r, w and u — one line):
```

Offer `w` only when §2's `find` printed a saved ref; otherwise leave it out
of the prompt. `r` stays the default.

- **Re-arm sandboxed (default)** — prompt the operator for a one-line
  rationale. If the operator submits an empty string or whitespace-only
  input, print:

  ```
  re-arm rationale required — type a one-line reason or choose s/a
  ```

  and re-prompt the same WU. Do NOT proceed to any frontmatter write
  with an empty rationale. A non-empty rationale is the audit signal;
  `events.jsonl` already carries the prior escalation context.

  On accept of a non-empty rationale (trimmed), perform ONE frontmatter
  write that atomically sets all of the following:

  1. `status: blocked_human` → `pending`
  2. `attempts: N` → `attempts: 0`
  3. `re_arm_count`: read existing value (default `0` when absent),
     write back `re_arm_count + 1`.
  4. Append to `re_arm_history` list (initialise to `[]` when absent):

     ```yaml
     -
       timestamp: <ISO 8601 UTC, e.g. 2026-06-15T12:34:56+00:00>
       prior_status: blocked_human
       prior_attempts: <int — the WU's pre-re-arm `attempts`>
       prior_cost_usd: <float — the WU's pre-re-arm `cost_usd`, default 0.0 when absent>
       prior_duration_seconds: <float — the WU's pre-re-arm `duration_seconds`, default 0.0>
       reason: "<operator's one-line rationale, trimmed>"
       answer_ref: "<optional — INIT-YYYY-NNNN#(needs_human|standing)/<slug>>"
       failure_evidence:   # only when the unit's last attempt_outcome is could_not_run
         gate: "<gate from that event>"
         command: "<command from that event>"
         output: "<output from that event>"
     ```

     `answer_ref` is optional: write it only when the operator names the
     orchestrator reference their reply came from (an `INIT-` feature).
     `failure_evidence` is copied, not authored: when the unit's last
     `attempt_outcome` event in `events.jsonl` is `could_not_run`, copy that
     event's `gate`, `command` and `output` as single-line double-quoted
     strings (newlines escaped). Omit it otherwise. Neither field changes the
     rule on `reason`: it stays the operator's own words, never drafted by
     this skill.

  **Spinning-escalated WU (#200).** If the WU's frontmatter carries
  `escalation_reason: spinning_signature_repeat`, the driver will REFUSE
  the re-arm dispatch (event `re_arm_rejected`, reason
  `spinning_reproduction_missing`) unless one of these is also written:

  - `reproduced_signature: "<exact escalation_failure_signature value>"`
    — only after the operator has actually reproduced the escalated
    failure in full (run the failing command the signature names, whole
    suite, not a subset). Quote the WU frontmatter's
    `escalation_failure_signature` verbatim.
  - `re_arm_override: true` — explicit bypass; record WHY in the re-arm
    rationale.

  So for such WUs, prompt additionally:

  ```
  spinning escalation — signature: "<escalation_failure_signature>"
  Reproduced in full (y = write reproduced_signature) /
  override without reproduction (o = write re_arm_override: true) /
  back (b)?
  ```

  Refuse `y` unless the operator confirms the reproduction ran the
  full failing command (FEAT-2026-0049/WU-06 was re-armed twice on
  test-subset diagnoses; the first full reproduction found the real
  defect immediately). Include the chosen field in the same atomic
  frontmatter write as steps 1-4.

  The `reason` field in the new `re_arm_history` entry is the string the
  driver's `re_arm_dispatched` event reads via `re_arm_history[-1].reason`.
  A re-arm without this write produces a `re_arm_dispatched` event with
  `reason: ""` — treat that as a bug in the skill execution, not expected
  behaviour. WU dispatches under the normal claude-p sandbox on next run.

- **Re-arm from saved work (w)** (#3667) — the next attempt starts from
  where the blocked one stopped instead of a clean tree. Take the same
  non-empty rationale as `r`, then run:

  ```
  python3 -m specfuse.loop.carry_attempt carry <feature-dir> <WU-ID>
  ```

  It applies the saved diff onto the current tree and commits it as
  `chore(loop): <WU-ID> carry blocked attempt <N> work` (only the saved
  work's files). Exit 0: perform exactly `r`'s frontmatter write and
  `re_arm_history` entry, adding ` (carried <saved_ref>)` to the end of the
  rationale. Exit 2: nothing was changed — quote its `not carried: …` line
  in plain English (the files moved on since the attempt, or have
  uncommitted edits) and re-prompt the same WU without `w`. Never apply
  the diff by hand as a fallback. Tell the operator the carried work is
  now ordinary history the next session will see as the starting tree.
- **Re-arm UNSANDBOXED** — sandbox-escape escalation. Use ONLY when
  diagnosis pinpoints the sandbox itself as the block (e.g. `gh
  auth status` succeeds in the operator shell but fails inside
  `claude -p`; an MCP tool that needs unrestricted network; a
  filesystem path outside the allowlist). Process:
  1. Quote the diagnostic evidence that points at sandbox (the
     same evidence the operator just confirmed in `/gate-status`
     or via direct probe like `echo … | claude -p`).
  2. Ask the operator for an explicit one-line **rationale** (this
     is written to the WU frontmatter — it is the durable audit
     signal, not a per-run comment). The rationale must name the
     specific blocked surface: "gh CLI auth requires unsandboxed
     subprocess" beats "needs unsandboxed". Apply the same
     mandatory-rationale rule as the sandboxed branch: empty or
     whitespace-only input prints `re-arm rationale required — type
     a one-line reason or choose s/a` and re-prompts.
  3. Surface the security implication: an unsandboxed agent has
     full shell. The `Do not touch` clause + driver `git reset
     --hard` on failed attempts contain blast radius but do not
     eliminate it. Require explicit yes/no.
  4. On yes: perform ONE frontmatter write that atomically sets:
     - `unsandboxed: true`
     - `unsandboxed_rationale: "<one-line>"` (the rationale the
       operator typed — unchanged, not truncated)
     - `status: pending`, `attempts: 0`
     - `re_arm_count`: incremented by 1 (same rule as sandboxed)
     - `re_arm_history`: append one entry with the same five-field
       shape as the sandboxed branch. The `reason` field is THE
       SAME rationale string the operator typed — one input, two
       homes: `unsandboxed_rationale` for the driver's sandbox gate;
       `re_arm_history[-1].reason` for the cross-cycle audit trail.
     Driver will refuse to dispatch if `unsandboxed_rationale` is
     missing — both `unsandboxed` fields are mandatory. The driver
     emits an `unsandboxed_dispatch` event in `events.jsonl` before
     each attempt.
  5. Append a learning entry to `.specfuse/LEARNINGS.md` (if not
     already there) tagged with the sandbox-trigger pattern so
     future WU drafts anticipate this surface at plan time rather
     than discover it via block-then-rearm cycle.
- **Abandon** — flip `status: blocked_human` → `abandoned`. The WU
  stays in the PLAN graph (no graph surgery here); the loop skips
  it. If abandoning makes the gate uncloseable (a substantive WU
  whose deliverable is required), warn the user but do not block —
  the user owns that call. (For full feature-level abandon, use
  `/abandon-feature` instead.) Does NOT write `re_arm_history` and
  does NOT increment `re_arm_count` — abandon is not a re-arm.
- **Skip** — leave at `blocked_human`, move to next. If any skipped
  WUs remain at the end, the driver will halt again at the same
  point on next run; tell the user so explicitly. Does NOT write
  `re_arm_history` and does NOT increment `re_arm_count` — skip is
  not a re-arm.

### 3b. Recording a completed human step (`--done --evidence`)

A `type: human` work unit is the one the driver never dispatches: it
names a step only a person can perform — reply, click, sign, run
something interactively. The driver stops in front of it, prints the
`HUMAN STEP REQUIRED` brief, and flips it to `blocked_human` with
`attempts: 0`. You perform the step; this skill records it.

**Headless form.** `/unblock-wu --done --evidence "<text>"` — valid
only when exactly one `human` unit is at `blocked_human` under the
active feature (otherwise name it: `/unblock-wu FEAT-YYYY-NNNN/TNN
--done --evidence "<text>"`). Refuse `--done` on any unit whose
`type` is not `human`, and refuse it with an empty or
whitespace-only `--evidence`; both are errors, not prompts to
improvise a value.

**Interactive form.** For each `human` unit at `blocked_human`, print
the unit's Objective and Acceptance criteria, then ask:

```
Done (d) / Abandon (a) / Skip (s) — FEAT-YYYY-NNNN/TNN ?
  objective: <...>
  what counts as done: <...>
  evidence (required for d — what you actually did, one or more lines):
```

- **Done** — write ONE frontmatter change setting `status: done` and
  `evidence: "<the operator's text, unchanged>"`. When the text spans
  several lines (command output, a live proof), write it as a literal
  block, every line indented two spaces and nothing else changed — never
  flatten it onto one line:

  ```yaml
  evidence: |
    <first line of the operator's text>
    <second line, exactly as given>
  ```

  Leave `attempts` at
  `0`: nothing was attempted by an agent, and the driver's per-attempt
  accounting has no entry to make. Do NOT write `re_arm_count` or
  `re_arm_history` — this is not a re-arm. Empty evidence re-prompts
  the same unit with:

  ```
  evidence required — describe what you did, or choose s/a
  ```

  Evidence should be checkable by someone else later: where the reply
  is, who signed, which run was executed. "done" is not evidence.
- **Abandon** — same as §3's abandon. The gate closes without the
  step, and any acceptance criterion that depended on it closes unmet.
- **Skip** — leave it at `blocked_human`. The driver stops at the same
  point on the next run and re-prints the brief.

The lint gate backs this up: a `human` unit at `status: done` with no
non-empty `evidence` is an ERROR (`specfuse lint <feature-dir>`), so a
`done` written without it does not survive the next structural check.

### 4. Reopen the gate (if needed)

After per-WU decisions, look at each gate that had a re-armed WU:

- If the gate's `status: awaiting_review` (the driver flipped it
  during the block path), flip it back to `status: open`. Without
  this flip, the driver's closing-sequence dispatch logic still
  thinks the gate is closing and may behave unpredictably.
- If `status: open` already, leave alone. The human-step halt leaves
  the gate `open`, so a `--done` recording normally needs no flip
  here — check anyway; another block may have flipped it.

### 5. Print the resume command

- One active feature: `specfuse run`
- Multiple active features: `specfuse run --feature FEAT-YYYY-NNNN-<slug>`
  (name the chosen feature).

Mention: `--dry-run` confirms the ready-set before dispatch.

Emit the RESULT block only when this skill was invoked **non-interactively**
— dispatched by the driver, or run headless by a calling program. Its shape
is defined in
[`../../rules/result-contract.md`](../../rules/result-contract.md).
It is the agent-to-driver interface; on an interactive run nothing reads it,
so report to the operator per
[`../../rules/human-output.md`](../../rules/human-output.md) instead.

When emitted, `status: complete` means every blocked WU was decided (re-armed,
abandoned, or knowingly skipped) and any necessary gate-reopen
flips wrote.

## What this skill does NOT do

- **Does not edit WU bodies.** Spec fixes are a direct-edit task,
  not an interactive prompt loop. The skill assumes the spec is
  already correct (or you've decided to retry as-is).
- **Does not run verification.** Just flips status fields. The
  driver runs the gates on the next attempt.
- **Does not touch PLAN.md graph or roadmap.** Mid-gate recovery
  doesn't change feature shape; only WU + gate statuses move.
- **Does not run the loop.** Prints the command; the user runs it.


## Escalation framing (binding — `.specfuse/rules/operator-escalation.md`)

Whenever this skill halts for a human decision — a refusal, a blocked unit, a
review checkpoint, an option that only the operator can pick — present it in the
six parts that rule requires, in plain English, **before** any correlation ID,
guard name, or cost table: what has been done so far; what the issue is about;
what decision is needed and why; why it did not close automatically; the options
with their pros and cons; and a recommendation.

Never author the operator's own justification. Where a field records *why a human
decided something*, that text comes from them.

## Version

**v0.4.** Adds `w`, re-arm from saved work (#3667): offered only when the
unit's latest `human_escalation` names a `saved_ref`, it carries that work
onto the tree through `specfuse.loop.carry_attempt` (refusing, with nothing
changed, when the diff does not apply), then re-arms exactly as `r`.

**v0.3.** Adds the `type: human` path (FEAT-2026-0085/T04): a work
unit the driver never dispatches, halted on with the `HUMAN STEP
REQUIRED` brief and recorded afterwards via `--done --evidence
"<text>"` (§3b). Its decision vocabulary is done / abandon / skip —
never re-arm, since there was no attempt to retry — and `done`
requires non-empty `evidence` the operator writes themselves.
`attempts` stays `0`; `re_arm_count` and `re_arm_history` are not
touched.

**v0.2.** Mandatory rationale on `r` and `u` re-arm choices: empty
or whitespace-only input is rejected with `re-arm rationale required
— type a one-line reason or choose s/a` and the same WU is
re-prompted. On accept, the skill writes a `re_arm_history` entry
(five fields: `timestamp`, `prior_status`, `prior_attempts`,
`prior_cost_usd`, `prior_duration_seconds`, `reason`) and increments
`re_arm_count` atomically with the existing `status`/`attempts`
flip. The `reason` field feeds the driver's `re_arm_dispatched`
event via `re_arm_history[-1].reason`. Abandon (`a`) and skip (`s`)
are unchanged — they are not re-arms and do not touch these fields.
Write ordering: frontmatter write BEFORE the resume command is
printed (see §3 invariant note).

**v0.1.** Five steps; re-arm / abandon / skip is the entire per-WU
decision vocabulary today. Expected to grow once real recoveries
surface needs that don't fit it — e.g. "retry once with a different
model" (a one-shot model override on the WU frontmatter), "retry
with attempts ceiling raised to 5" (a one-shot `MAX_ATTEMPTS`
override) — which are real possibilities but deferred until evidence
warrants. Shared methodology craft (loop is near-term author).
