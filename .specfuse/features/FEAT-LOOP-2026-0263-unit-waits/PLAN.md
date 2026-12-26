---
feature_id: FEAT-LOOP-2026-0263
title: A unit can wait on a time or a check instead of a person — `waits:` front matter and a `waiting` status the driver resumes on its own
slug: unit-waits
branch: feat/FEAT-LOOP-2026-0263-unit-waits
roadmap_goal: A unit that only waits on the world (a time, a soak, a check that will pass later) is parked as `waiting`, not as a person being needed, and the driver resumes it by itself when the wait is over.
autonomy_default: auto
status: active
planned_cost_usd: 45.00
---

# Plan: unit waits

Every unit with a human part is parked `blocked_human` with `human_step_required`, even when the
person's part is done and the unit only waits on the world: a soak, a scheduled time, a check that
will pass later. Coordinators then show a person as needed when nobody is (hub handoff 2026-12-19,
"loop run progress contract", item 9). This feature adds a `waits:` block to unit front matter and a
`waiting` unit status the driver parks and resumes on its own.

## Decisions (2026-12-26)

The roadmap detail section answered the elicitation questions. The operator picked decisions 1 and
2; every other decision is the drafter's recommendation, recorded here as an assumption.

1. **A run left with only waiting units sleeps briefly or exits (operator's pick, option C).** After
   every runnable unit has run, if what blocks progress is only `waiting` units, the driver computes
   the next tick (the earliest `not_before`, or a check's last run plus `every`). When that tick is
   within `--wait-limit` (default `60m`; `0` never sleeps) it sleeps until then and re-evaluates;
   otherwise it exits with a new return code **4** (`EXIT_WAITING`), and STATUS.json says what is
   awaited and the resume time. A later run resumes without a human re-arming anything.
2. **Check commands are named in `.specfuse/verification.yml` (operator's pick, option B).** A unit's
   `waits.check` is a name; the command lives in a new top-level `wait_checks:` list in
   `verification.yml` (`name`, `command`, optional `timeout_seconds`, default 300), the same shape as
   `oracles:`. A unit, including one an agent drafted, can only reference a command a human approved;
   `verification.yml` is a judge path. Lint refuses an unknown name.
3. **The `waits:` block** is a block mapping (the front-matter parser refuses inline `{…}`):
   `not_before` (ISO-8601 with an offset), `check` (a `wait_checks` name), `every` (minutes, integer
   ≥ 1, default 15, only with `check`), `give_up_after` (duration, default `7d`, counted from when the
   unit was first parked). At least one of `not_before` and `check`. Both set: the check starts at
   `not_before`.
4. **Which units may wait.** Any substantive unit (`implementation`, `qa_*`); it is dispatched only
   once its wait is satisfied, and then runs as usual (for example a session that collects the soak's
   evidence). `human`, `close`, `close-intermediate` and `plan-next` units may not carry `waits:`
   (lint). No new unit type.
5. **Status lifecycle.** A unit whose dependencies are done and whose wait is unsatisfied is set
   `waiting` (with `waiting_since`, written once, for `give_up_after`). When the wait is satisfied it
   returns to `pending` and is dispatched in the same run. Past `give_up_after` it becomes
   `blocked_human` with a brief naming what it waited on and the last check result: only then is a
   person needed.
6. **Running a check.** The named command runs from the repository root with its timeout; exit 0
   satisfies the wait; anything else, or a timeout, does not. Each run records its exit code, duration
   and a short output tail in the event log. No agent session and no dollars are spent waiting.
7. **Every decider knows `waiting`.** It is neither done (dependents do not run, a gate does not end)
   nor a human block (`blocked_stop` does not report it as stranded, `gate_eval` does not count it as
   a human escalation, the run's halt is not `human`). Arm, close and merge verdicts never treat it as
   done.
8. **Reporting.** STATUS.json: unit status `waiting` with `waits_on` and `resume_at`; `halt_at` kind
   `waiting`; `stop_reason` `waiting`. Driver events `unit_waiting`, `wait_check_ran` and
   `unit_wait_satisfied`, registered in `driver-event.schema.json`; the progress hook forwards them.
   `eta`, `herdr` and the status-file contract doc know the new kind.
9. **Budgets.** Sleeping spends wall-clock only; the gate's `cost_budget_usd` is untouched. The agent
   runner's `max_minutes` (FEAT-LOOP-2026-0223) still bounds an agent-runner invocation that sleeps;
   `--wait-limit` is how an operator keeps a run short.
10. **Out of scope:** a `wait` unit type with no session, waits on gates or features, a waiting human
    unit, Herdr's own changes (it reads the contract).
11. **Autonomy `auto`.** The feature edits judge modules (`loop.py`, `stop_rules.py`, `lint_plan.py`,
    `gate_eval.py`, `arm_eval.py`, `lint_closing.py`): the terminal judge-editing stop will halt before
    the close and needs the operator's `judge_edit_acknowledged`.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "not_before\|wait_until\|waiting\|resume_at\|sleep(" specfuse/loop specfuse/agent`.
- **Verdict:** nothing parks or resumes a unit on time or a check. Reused: the named-command model
  of `oracles:` (`prerun.py`), the polling shape of `bug_lane_run.pr_ci_conclusion` (injectable clock
  and sleep), the human-unit halt brief (`format_human_unit_brief`), the stop-kind table of
  `stop_rules.py`, and the STATUS.json writer of FEAT-LOOP-2026-0262.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0263/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0263/T02
        file: WU-02-wait-checks.md
        depends_on: [FEAT-LOOP-2026-0263/T01]
      - id: FEAT-LOOP-2026-0263/T03
        file: WU-03-sleep-and-give-up.md
        depends_on: [FEAT-LOOP-2026-0263/T02]
      - id: FEAT-LOOP-2026-0263/T04
        file: WU-04-deciders.md
        depends_on: [FEAT-LOOP-2026-0263/T03]
      - id: FEAT-LOOP-2026-0263/T05
        file: WU-05-status-and-events.md
        depends_on: [FEAT-LOOP-2026-0263/T04]
      - id: FEAT-LOOP-2026-0263/T06
        file: WU-06-lint.md
        depends_on: [FEAT-LOOP-2026-0263/T05]
      - id: FEAT-LOOP-2026-0263/T07
        file: WU-07-docs-and-skills.md
        depends_on: [FEAT-LOOP-2026-0263/T06]
      - id: FEAT-LOOP-2026-0263/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0263/T07]
```

## Post-merge checklist

- On the consumer from the hub handoff, the infra unit split into a human "release" unit and a
  waiting "soak, collect the evidence" unit shows `waiting` with a resume time in Herdr, and resumes
  without anyone re-arming it.

## Notes

- Ceremony: seven implementation units, one gate, one terminal `close`.
- Every unit edits `loop.py` or its deciders, so they run in sequence.
