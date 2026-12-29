---
id: FEAT-LOOP-2026-0264/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/loop/rearm.py
  - tests/test_rearm_refusals.py
  - tests/test_rearm_oracle.py
duration_seconds: 55.292
cost_usd: 0.22993
input_tokens: 14
output_tokens: 6420
re_arm_history:
  -
    timestamp: 2026-12-29T00:09:43+00:00
    prior_status: blocked_human
    prior_attempts: 1
    prior_cost_usd: 0.257352
    prior_duration_seconds: 55.754
    reason: "done really means closed. If extra work is required, it should become a new WU"
re_arm_count: 1
cumulative_cost_usd: 0.257352
cumulative_duration_seconds: 55.754
cumulative_input_tokens: 14
cumulative_output_tokens: 7609
cumulative_attempts: 1
folded_through_re_arm: 1
model: sonnet
effort: medium
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-29T00:09:53.787115+00:00
---

# T02 — refusals, spinning attestation and `--dry-run`

**Objective.** `rearm` refuses, writing nothing, every re-arm the rules forbid; records the
spinning-escalation attestation; and `--dry-run` shows the planned write without making it.

**Context.** `FEAT-LOOP-2026-0264/T02`; `GATE-01.md` clause 2; PLAN.md decision 2 and assumption
A3 (re-armable: `blocked_human` for every non-`human` type, `done` for `close` /
`close-intermediate`). The rules come from `plugins/specfuse/skills/unblock-wu/SKILL.md`: the
mandatory-rationale rule, "A `type: human` unit is never re-armed", and the spinning-escalated
block (#200). The driver's check this must satisfy is `rearm_reproduction_gate` in
`specfuse.loop.loop` (`escalation_reason: spinning_signature_repeat`,
`escalation_failure_signature`, `reproduced_signature`, `re_arm_override`). `--reproduced` and
`--override` are mutually exclusive argparse flags; either on a unit without that
`escalation_reason` is refused. All refusals exit 2 with one plain-English line on stderr, before
any write. `--dry-run` prints one line per key it would set, add or remove (and the gate change once
T03 adds it) and exits 0 without writing. Extend `specfuse/loop/rearm.py` (T01); import T01's fixture helpers from
`tests/test_rearm_oracle.py` rather than editing that file.

**Acceptance criteria.**

1. Red first: `tests/test_rearm_refusals.py::Refusals::test_empty_reason_is_refused` (new) fails
   on HEAD and passes after this unit's edits.
2. `Refusals`: an empty reason, a whitespace-only reason, a `type: human` unit (stderr names
   `/unblock-wu <WU-ID> --done --evidence`), a `pending` unit and a `done` implementation unit
   (stderr names the re-armable statuses) each exit non-zero with every fixture file byte-identical.
3. `Spinning`: a spinning-escalated unit with neither flag is refused unchanged; with `--reproduced`
   it gets `reproduced_signature` equal to its `escalation_failure_signature`, with `--override` it
   gets `re_arm_override: true`, and `loop.rearm_reproduction_gate` on the result returns
   `(True, "")`; either flag on a unit that is not spinning-escalated is refused.
4. `DryRun`: `--dry-run` on a re-armable unit exits 0, prints `status`, `attempts`, `re_arm_count`
   and the history entry it would write, and leaves every file byte-identical.

**Do not touch.** `specfuse.loop.loop`, both skill copies and `docs/` (T05). In
`tests/test_rearm_oracle.py` (T01) change only the `REARMED_ONCE` fixture's `type: implementation` to
`type: close` (operator decision at re-arm: a `done` implementation unit is never re-armable, "done
really means closed"); leave every other line of that file as T01 wrote it.

**Verification.** The narrow tier for `implementation`, plus
`python3 -m unittest tests.test_rearm_refusals tests.test_rearm_oracle -b`.

**Escalation triggers.** If `rearm_reproduction_gate` would still refuse a unit written with
`--reproduced` (for example a signature that does not survive the frontmatter round trip), block
with the signature that failed rather than weakening the driver's comparison.
