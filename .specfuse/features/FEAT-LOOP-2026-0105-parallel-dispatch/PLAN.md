---
feature_id: FEAT-LOOP-2026-0105
title: Parallel dispatch of the ready frontier
slug: parallel-dispatch
branch: feat/FEAT-LOOP-2026-0105-parallel-dispatch
roadmap_goal: A gate with three independent units finishes in about the time of its slowest unit, because their agent sessions run at once while the driver still judges each one serially through the unchanged verify, guards and squash path.
autonomy_default: auto
status: active
planned_cost_usd: 36.00
github_issue: 3666
---

# Plan: Parallel dispatch of the ready frontier

Dispatch is serial. `ready()` returns every unit whose dependencies are met, and the run loop
walks that list one unit at a time (`loop.py`: "sequential v1; the frontier is independent ->
fan-out later"). The agent session is most of a unit's time: about 18 of 26 awake minutes per
unit in the 2026-09-26 impact assessment, which named this feature as one of the few changes
that moves agent time at all.

The driver cannot simply run its attempt loop on several units at once. Every git call and
every verification run uses the process's working directory (`git()` takes no root,
`REPO_ROOT` is module-level), and one working tree is serialized by `.specfuse/.loop.lock`.
So this feature runs only the **sessions** in parallel, each in its own worktree, and keeps
**judging** serial in the main tree.

## Decisions (2026-11-30)

All six were chosen by the operator in the drafting interview.

1. **Success measure.** A gate with three independent units finishes in about the time of its
   slowest unit. The gate's oracle measures it with stub sessions of known duration.
2. **Parallel sessions, serial judging** (option C). When a batch forms, the driver starts each
   member's attempt-1 session at once, each in a worktree created from the same `HEAD`. It
   then walks the members in plan order as today: wait for that member's session, apply its
   diff to the main tree, and hand the stored result to `execute_unit_attempt` through its
   existing `dispatch_fn=` seam, so parse, verify, guards and squash run unchanged. Retries
   (attempt 2 and later) are serial, in the main tree, as today. `dispatch()` gains a `cwd=`
   argument; the batched path is taken only when the active `dispatch` accepts it, checked
   structurally as `_accepts_gate_file` does, so every existing test stub keeps the serial path.
3. **Off by default** (option A). `defaults.max_parallel_sessions` in `verification.yml`,
   default 1 (serial, today's behaviour). Named apart from the existing `defaults.max_parallel`
   (FEAT-LOOP-2026-0253), which runs one gate set's verification gates concurrently. An invalid
   value is a CONFIGURATION ERROR, validated where `max_parallel` is.
4. **A halt finishes the batch first** (option A). When one member blocks or escalates, the
   driver still judges every other member whose session has run, then halts. The budget brake
   is the exception: it stops the gate before the *next* batch starts, and never kills a
   session already running, because the batch's cost was projected before launch (decision 5).
5. **Strict eligibility** (option A). A unit joins a batch only when (a) its type is
   `implementation` or a `qa_*` type (`docs` is a closing-sequence type here); (b) no `produces:` path is shared with another
   member; (c) no `produces:` path is on the driver's own importable surface (`driver_edit.py`'s
   detection), whose squash triggers the driver-restart halt; and (d) the gate's remaining
   budget covers the batch's summed `planned_cost_usd`, the batch shrinking in plan order until
   it fits. A unit left out runs serially. A batch of one is not a batch: no worktree.
6. **Autonomy `auto`.** A fresh judge writes the terminal verdict from evidence only.
   `loop.py` and `specfuse/loop/data/verification.yml.example` are judge surfaces, so the
   terminal judge-editing stop fires before the close: acknowledge it with your own reason and
   `/unblock-wu`.

**Drafter's choices inside those decisions (assumptions for review):**

- **A diff that will not apply** is discarded, its session's cost recorded in an
  `attempt_outcome` with outcome `parallel_apply_conflict`, and the unit is re-dispatched
  serially without consuming an attempt. At most once per unit per batch; the serial run is
  ordinary from there.
- **Worktrees live outside the working tree**, under
  `$(git rev-parse --git-common-dir)/specfuse-sessions/`, so the untracked and ignored snapshots
  the driver takes of the main tree never see them.
- **SIGINT or a crash mid-batch** kills the running sessions, saves each worktree's diff under
  `refs/specfuse/attempts/<WU-ID>/<N>` (the shape #3657 introduced), and removes the worktrees.
  The next run's `reset_interrupted_units` handles the `in_progress` units as today.
- **One gate**: eight substantive units and a terminal `close` (`docs/methodology.md` §6).

**Out of scope:** judging in parallel (one child driver per unit); parallel retries; parallelism
across gates or features; closing units in a batch; on by default; setting
`max_parallel_sessions` in this repository's own `.specfuse/verification.yml` (a judge surface:
a one-line commit after merge); `/unblock-wu` re-arming from a saved attempt ref.

**Known limit of the evidence.** Decision 5(c) keeps most of this repository's own units serial,
because most of them edit `loop.py`. The speedup will show on the generator and application
repositories first; the post-merge checklist measures it there.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -n "ThreadPoolExecutor\|concurrent.futures\|max_parallel\|def ready\|dispatch_fn\|_accepts_gate_file" specfuse/loop/loop.py`;
  `grep -rln "worktree" specfuse/`.
- **Verdict:** extend and reuse. `_run_gate_set` already runs gates concurrently under
  `defaults.max_parallel` with a `ThreadPoolExecutor` that submits only into a free slot
  (`loop.py`, `resolve_max_parallel`); the new setting copies its resolver and validation
  shape. `execute_unit_attempt(dispatch_fn=...)` is the seam the stored session result enters
  through. `_accepts_gate_file` is the structural-signature precedent for `cwd=`.
  `specfuse/agent/worktree.py` (`item_worktree`, `_retire`, `_commit_leftovers`,
  `_remove_worktree`) is the bug lane's worktree lifecycle, reused where it fits; its leak
  (#3420) is the failure T06 guards. `save_attempt_work` / `attempt_work_ref` (#3657) is the
  saved-diff shape T05 reuses. `driver_edit.py` is the driver-surface detection decision 5(c)
  reuses.
- **New measurement:** the `parallel_batch` and `parallel_batch_finished` events. No existing
  event records concurrency; `attempt_outcome`'s `agent_seconds` (FEAT-LOOP-2026-0250) supplies
  each member's session time.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no check changes severity.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0105/T01
        file: WU-01-parallel-sessions-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0105/T02
        file: WU-02-prompt-parity.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T03
        file: WU-03-diff-apply-and-conflict.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T04
        file: WU-04-eligibility-and-budget.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T06
        file: WU-06-worktree-lifecycle.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T07
        file: WU-07-observability.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T05
        file: WU-05-halt-mid-batch.md
        depends_on: [FEAT-LOOP-2026-0105/T03, FEAT-LOOP-2026-0105/T04, FEAT-LOOP-2026-0105/T06]
      - id: FEAT-LOOP-2026-0105/T09
        file: WU-09-sessions-config-error.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T08
        file: WU-08-docs.md
        depends_on: [FEAT-LOOP-2026-0105/T04, FEAT-LOOP-2026-0105/T05, FEAT-LOOP-2026-0105/T09]
      # --- closing sequence: single terminal close (single-gate feature) ---
      - id: FEAT-LOOP-2026-0105/T10
        file: WU-10-concurrency-proof-under-load.md
        depends_on: [FEAT-LOOP-2026-0105/T01]
      - id: FEAT-LOOP-2026-0105/T11
        file: WU-11-concurrency-proof-margin.md
        depends_on: [FEAT-LOOP-2026-0105/T10]
      - id: FEAT-LOOP-2026-0105/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0105/T01, FEAT-LOOP-2026-0105/T02, FEAT-LOOP-2026-0105/T03, FEAT-LOOP-2026-0105/T04, FEAT-LOOP-2026-0105/T05, FEAT-LOOP-2026-0105/T06, FEAT-LOOP-2026-0105/T07, FEAT-LOOP-2026-0105/T08, FEAT-LOOP-2026-0105/T09, FEAT-LOOP-2026-0105/T10, FEAT-LOOP-2026-0105/T11]
```

## Post-merge checklist

- Set `defaults.max_parallel_sessions: 3` in this repository's `.specfuse/verification.yml` in
  its own commit.
- In the generator (or an application repository), run one feature whose gate has two or more
  independent units with `max_parallel_sessions: 3`. From its `events.jsonl`, report each
  `parallel_batch_finished` event's `wall_seconds` against `sum_session_seconds`, the number of
  `parallel_apply_conflict` outcomes, and the units decision 5 left out and why.
- After one killed run (Ctrl-C mid-batch), confirm `git worktree list` shows only the main
  tree once the next run starts, and that each killed session's work is under
  `refs/specfuse/attempts/`.

## Notes
