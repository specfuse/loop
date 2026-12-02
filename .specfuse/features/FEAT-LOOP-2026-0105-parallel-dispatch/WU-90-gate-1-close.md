---
id: FEAT-LOOP-2026-0105/G1-CLOSE
type: close
status: done
attempts: 1
planned_cost_usd: 8.00
auto_close_disabled: true
verdict: met
judge_edit_acknowledged:
  paths:
    - .specfuse/verification.yml.example
    - produces_driver_helper
    - specfuse/loop/data/verification.yml.example
    - specfuse/loop/loop.py
  reason: "Validated that tests seem to be working as expected"
re_arm_count: 1
re_arm_history:
  -
    timestamp: 2026-12-02T00:42:09+00:00
    prior_status: blocked_human
    prior_attempts: 0
    prior_cost_usd: 0.0
    prior_duration_seconds: 0.0
    reason: "Validated that tests seem to be working as expected"
cumulative_cost_usd: 0.0
cumulative_duration_seconds: 0.0
cumulative_input_tokens: 0
cumulative_output_tokens: 0
cumulative_attempts: 0
cost_usd: 1.775227
duration_seconds: 1238.44
input_tokens: 2
output_tokens: 252
folded_through_re_arm: 1
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.34.0
started_at: 2026-12-02T00:56:12.295225+00:00
---

# G1-CLOSE — terminal close

**Context.** The feature's only gate: with `defaults.max_parallel_sessions` above 1, independent
eligible units run their sessions at once in separate worktrees and are judged serially through
the unchanged verify, guards and squash path; with it absent, nothing changes.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per Definition-of-done clause in `GATE-01.md`, what was proven
   and by which test class, and that no `unittest.skip` survives in
   `tests/test_parallel_dispatch_oracle.py` (`grep -c "unittest.skip"` is 0). It lists every
   pre-existing test that was changed (clause 10), with why.
2. From the oracle's `TestConcurrentSessions` and `TestObservable` runs, it states the measured
   `wall_seconds` against `sum_session_seconds`: the in-loop evidence for the success measure.
   From this feature's own `events.jsonl`, it counts `parallel_batch` events (expected none:
   this repository leaves the setting unset and every unit edits `loop.py`), as the baseline
   the post-merge checklist compares against.
3. Each consumer-visible change (`defaults.max_parallel_sessions`, the `parallel_batch`,
   `parallel_batch_finished` and `parallel_apply_conflict` records, the start-up worktree sweep)
   is written with `python3 -m specfuse.loop.changelog_fragments add`, tracing to
   `FEAT-LOOP-2026-0105`.
4. A `## Cost analysis` reconciles every unit against `planned_cost_usd` and `events.jsonl`.
5. "What the loop did NOT verify" names, at minimum: wall-clock saving with real `claude -p`
   sessions on a real feature, API rate-limit behaviour with several sessions, machine load when
   sessions run their own test suites at once, and a real Ctrl-C mid-batch. Each points at
   `PLAN.md`'s post-merge checklist or a follow-up.
6. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Do not touch.** Source files under `specfuse/` and `scripts/`. Permitted closing surfaces:
`RETROSPECTIVE.md`, `LEARNINGS-pending.md`, `changelog.d/`, `.specfuse/roadmap.md`.

**Verification.** `specfuse lint --closing`, plus the gate set in `.specfuse/verification.yml`.

**Escalation triggers.** A surviving skip, a serial run whose event sequence differs from
before, or a worktree left by any oracle run: record `not_met` with a follow-up.
