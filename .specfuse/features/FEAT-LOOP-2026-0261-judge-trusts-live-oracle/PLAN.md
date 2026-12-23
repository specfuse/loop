---
feature_id: FEAT-LOOP-2026-0261
title: Terminal judge takes the driver's passing `feature_oracle` result when the oracle needs an environment the judge session lacks
slug: judge-trusts-live-oracle
branch: feat/FEAT-LOOP-2026-0261-judge-trusts-live-oracle
roadmap_goal: A feature whose `feature_oracle` needs a live local stack can pass a judged close without `judge_disabled`; the judge takes the driver's own passing run on the exact judged tree as that oracle's evidence, says so, and the event log records it, while every oracle the judge can run is still re-run.
autonomy_default: auto
status: active
github_issue: 3768
planned_cost_usd: 21.00
---

# Plan: The judge takes the driver's passing live `feature_oracle`

The terminal judge's prompt (`render_judge_prompt`, `specfuse/loop/judge.py`) tells it to re-run
every oracle a criterion names and to count one it could not verify as `not_met`. A
`feature_oracle` that needs a local host, containers or listeners cannot be re-run from the
judge's sandboxed session: it sees a connection failure and lowers a met close, though the
driver's own `feature_oracle` gate passed on the same tree minutes earlier (#3768: driver
`feature_oracle PASS`, judge `not_met` on `curl` returning 000, the operator's hand re-run 10
passed). The only way out today is `judge_disabled`, which removes the judge for every
criterion. Nothing on the driver side records where a gate's oracle runs: `oracle_env` exists
only as a work-unit field the driver never reads.

## Decisions (2026-12-22)

The roadmap detail section and #3768 answered the elicitation questions. The operator decided
the load-bearing question (2026-12-22): **(i)** the judge trusts the driver's record only when
the oracle declares an environment the judge cannot enter, it passed, and it ran on the exact
judged tree. The rest are the drafter's recommendations, recorded for review.

1. **The gate declares where its oracle runs.** `GATE-NN.md` frontmatter gains an optional
   `oracle_env:` beside `feature_oracle`, with the work-unit field's vocabulary
   (`docs/methodology.md`). Absent means "the judge can run it", today's behaviour.
2. **The judge's session never has `macos_local` or `linux_docker`.** It runs sandboxed, with
   other processes' containers and local listeners hidden (#3768). So the trusted set is fixed
   in code, `JUDGE_UNREACHABLE_ORACLE_ENVS = {"macos_local", "linux_docker"}`, the same two values
   `lint_plan._OBSERVABLE_ORACLE_ENVS` already treats as live local environments. No probe of the
   judge's session: a probe that fails for an unrelated reason would widen the trust silently.
3. **"The same tree" is a working-tree key.** The close attempt's oracle runs on the working
   tree before the close is squashed, and the judge reads that same tree. The driver records a
   key for it (HEAD plus uncommitted changes outside `.specfuse/`) when the oracle runs and
   computes it again just before dispatching the judge; equal keys are the same tree.
4. **Trusted means shown as evidence; anything else is unchanged.** When all three conditions
   hold, the bundle carries the record (command, exit code, environment, tree key) and the
   prompt tells the judge to take it as the evidence for criteria that rest on that oracle, not
   to re-run it, and to list those criteria on a `settled_by_driver_record:` line in its result
   block. When any condition fails, the bundle carries no record and the prompt is exactly
   today's: the judge re-runs the oracle, a failed driver run stays failed, a pass from another
   tree is never shown.
5. **Only `feature_oracle`.** The other driver gates (tests, lint, coverage) are commands the
   judge can run itself; they keep today's re-run rule.
6. **The `judged` event says what was trusted.** Its payload gains `driver_oracle` (`trusted`
   true/false, and when false the first condition that failed) and `settled_by_driver_record`
   (the criteria the judge listed, empty when none).
7. **Out of scope:** #3684 (judge failing criteria for other access reasons); letting a
   project add environments to the trusted set; any change to how the close session itself
   verifies.
8. **Autonomy `auto`.** T01–T03 edit `specfuse/loop/judge.py`, a judge path, so the close will
   stop for the operator's acknowledgement.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "oracle_env\|feature_oracle\|build_judge_bundle\|render_judge_prompt\|judge_close\|_current_tree_hash" specfuse/loop/`.
- **Verdict:** no driver path reads `oracle_env`; the judge bundle carries the definition of done,
  criteria state, diff, measurements and dropped produces, never a gate result. Reused: the
  `feature_oracle` gate the driver already runs on every close attempt, `JudgeBundle` /
  `render_judge_prompt`, the `judged` payload, `lint_plan`'s environment vocabulary, and the
  `.specfuse/`-excluding tree key idea from `_current_tree_hash`.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned or flipped.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0261/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0261/T02
        file: WU-02-trust-conditions.md
        depends_on: [FEAT-LOOP-2026-0261/T01]
      - id: FEAT-LOOP-2026-0261/T03
        file: WU-03-judged-event.md
        depends_on: [FEAT-LOOP-2026-0261/T02]
      - id: FEAT-LOOP-2026-0261/T04
        file: WU-04-lint-and-docs.md
        depends_on: [FEAT-LOOP-2026-0261/T01]
      - id: FEAT-LOOP-2026-0261/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0261/T03, FEAT-LOOP-2026-0261/T04]
```

## Post-merge checklist

- On the consumer from #3768, set `oracle_env: macos_local` on the gate and re-run a judged close:
  the judge answers `met` naming the driver's record, and the `judged` event shows
  `driver_oracle.trusted: true`.

## Notes

- Ceremony: four implementation units, one gate, one terminal `close`.
- T01–T03 all edit `judge.py` and the driver's close path, so they run in order.
