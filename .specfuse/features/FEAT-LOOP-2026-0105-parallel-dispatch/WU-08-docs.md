---
id: FEAT-LOOP-2026-0105/T08
type: implementation
status: done
attempts: 1
planned_cost_usd: 1.50
produces:
  - .specfuse/verification.yml.example
  - specfuse/loop/data/verification.yml.example
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
duration_seconds: 2428.912
cost_usd: 0.662519
input_tokens: 14
output_tokens: 4198
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T13:16:57.776379+00:00
---

# T08 — document parallel sessions

**Objective.** Turn Definition-of-done clause 9's documentation half green.

**Context.** `FEAT-LOOP-2026-0105/T08`; decisions 2–5 in `PLAN.md`, read against what T01–T05
actually shipped in `specfuse/loop/loop.py` (the code wins where they differ; name any
difference in the RESULT's notes).

- In both `verification.yml.example` copies, beside `defaults.max_parallel`: document
  `defaults.max_parallel_sessions` (default 1; what a batch is; the four eligibility rules; that
  judging stays serial), and one sentence saying how it differs from `defaults.max_parallel`.
  The two copies say the same thing.
- In `docs/methodology.md` and `specfuse/loop/data/docs/methodology.md`, in the section that
  describes the dispatch loop: batches, eligibility, the halt rule (the batch finishes first;
  the budget brake stops the next batch), the conflict fallback, where worktrees live, and the
  `parallel_batch` / `parallel_batch_finished` events.
- The validation half of clause 9 (a bad value is a CONFIGURATION ERROR) is T09's check in
  `order_gate_set` and lives in code; check it exists and say so, do not implement it here.

**Acceptance criteria.**

1. `diff <(sed -n '/max_parallel_sessions/,/^$/p' .specfuse/verification.yml.example) <(sed -n '/max_parallel_sessions/,/^$/p' specfuse/loop/data/verification.yml.example)`
   prints nothing, and the block is non-empty.
2. `grep -c "max_parallel_sessions" docs/methodology.md specfuse/loop/data/docs/methodology.md`
   is at least 1 for each file, the two files' new sections are identical, and
   `grep -n "parallel_batch_finished\|parallel_apply_conflict" docs/methodology.md` finds both.

Red-test exempt: documentation only.

**Do not touch.** Any file under `specfuse/loop/` other than the two data copies named above;
`.specfuse/verification.yml` (a judge surface, set after merge).

**Verification.** The narrow tier for `implementation`. This unit's narrow selection is empty, so the
driver falls back to the full command: that is intended (LEARNINGS `[FEAT-LOOP-2026-0104/G1]`,
the gate's first driver-run full suite before the close).

**Escalation triggers.** If T01–T05's code contradicts a decision in `PLAN.md`, block and name
it rather than documenting either side.
