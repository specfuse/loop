---
feature_id: FEAT-LOOP-2026-0267
title: A gate the sandbox or environment refuses is "could not run", not a failed attempt
slug: could-not-run
branch: feat/FEAT-LOOP-2026-0267-could-not-run
roadmap_goal: A gate that fails because the session's sandbox or environment refused it ends the attempt as `could_not_run` with a `sandbox` or `environment` class, is not charged, is not retried in the same environment, and halts naming the gate, the marker and how to re-run it outside the sandbox.
autonomy_default: auto
status: active
github_issue: 3870
planned_cost_usd: 30.00
---

# Plan: could not run

A gate or oracle that cannot execute in the session's sandbox (loopback bind refused, Docker or a
local database unreachable, an external tool down) ends today as a failed attempt with
`failure_class: other` or `tests` (#3870). The unit is charged an attempt, the retry meets the same
refusal, the escalation reads as a red gate, and when the baseline probe runs it blames the
integration branch. Three component repos in one consumer project each wrote the same local lesson.
This feature recognises the refusal and gives it its own outcome. FEAT-LOOP-2026-0268 (#3869)
depends on the outcome and classes defined here.

## Decisions (2026-12-26)

The issue answered the elicitation questions. Every decision is the drafter's recommendation,
recorded here as an assumption; decision 2's names were also posted on #3869 for the orchestrator
contract.

1. **A new attempt outcome, `could_not_run`.** Emitted when a verification gate fails and its output
   matches an environment marker. Added to the outcome table in `docs/methodology.md` in the same
   change, as the table requires (an added value; existing values are unchanged).
2. **Two failure classes, `sandbox` and `environment`.** `sandbox`: the session's sandbox refused an
   operation the gate needs (EPERM/EACCES or "Operation not permitted" on bind, listen, mkdir,
   mktemp, socket). `environment`: something outside the code was unreachable (connection refused to
   localhost/127.0.0.1/::1, the Docker daemon, a database pool, an external tool). Only
   `could_not_run` carries them; they are the loop's definition of "not the code's fault".
3. **Markers.** A built-in generic catalogue (decision 2's patterns) plus project markers declared in
   `.specfuse/verification.yml` under `defaults.environment_markers:` (a list of `{pattern, class}`,
   `class` `sandbox` or `environment`; `pattern` a regular expression). Markers are read only when a
   gate failed: a passing gate is never reclassified.
4. **Not charged, not retried here, a person decides where to run it.** The attempt counter is given
   back (as `undeclared_driver_edit` does), the unit becomes `blocked_human`, and the run halts with
   return code 1 and a `human_escalation` reason `could_not_run`. The brief says "could not run:
   <gate>, <marker>", the output line that matched, and the command to re-run the driver outside the
   sandbox. No retry, no re-plan, no spinning detection and no baseline probe run for it.
5. **Evidence on the event.** The `could_not_run` `attempt_outcome` carries `gate`, `command`,
   `marker` and `output` (the matching line, trimmed to one line), the values a re-arm records as
   `re_arm_history[].failure_evidence` (FEAT-LOOP-2026-0268).
6. **The broad run too.** A failing once-per-gate broad run whose failing gate matches a marker halts
   as "could not run" with the same brief (reason `could_not_run`), instead of reading as a red gate.
7. **Out of scope:** a `met_locally` close verdict. The verdict contract is binary (`met` /
   `not_met`; `met_locally` is a legacy value the driver refuses, roadmap "Verdict-state ↔ PLAN.md
   coupling"). A gate that could not run is listed in the close's "What the loop did NOT verify"
   instead. Also out: a clean-tree gate that cannot run (#3568) and project degradation markers on
   passing gates (#2856), which already exist separately.
8. **Autonomy `auto`.** `loop.py` is a judge module: the terminal judge-editing stop will halt
   before the close and needs the operator's `judge_edit_acknowledged`.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "EPERM\|EACCES\|Operation not permitted\|Connection refused\|Docker daemon\|could not run\|DEGRADED_ORACLE_MARKERS\|_COULD_NOT_EXECUTE" specfuse/loop`.
- **Verdict:** nothing classifies a failing gate by environment. Reused: `require_session_env_writable`
  (the precedent for a halt that names "re-run outside the sandbox"), `DEGRADED_ORACLE_MARKERS` /
  `detect_degraded_oracle` (the marker-catalogue shape), the uncharged-attempt path of
  `undeclared_driver_edit`, `parse_gate_failure_signature` (where the class is decided), and the
  human-escalation brief of the broad run.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0267/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0267/T02
        file: WU-02-markers.md
        depends_on: [FEAT-LOOP-2026-0267/T01]
      - id: FEAT-LOOP-2026-0267/T03
        file: WU-03-broad-run-and-no-retry.md
        depends_on: [FEAT-LOOP-2026-0267/T02]
      - id: FEAT-LOOP-2026-0267/T04
        file: WU-04-contract-docs-and-lint.md
        depends_on: [FEAT-LOOP-2026-0267/T03]
      - id: FEAT-LOOP-2026-0267/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0267/T04]
```

## Post-merge checklist

- In the consumer project from #3870, a run started inside the sandbox on a unit whose test runner
  binds loopback halts with "could not run: tests, …" and no charged attempt, and the same unit run
  outside the sandbox passes after a re-arm.

## Notes

- Ceremony: four implementation units, one gate, one terminal `close`.
- Every unit edits `loop.py`, so they run in sequence.
