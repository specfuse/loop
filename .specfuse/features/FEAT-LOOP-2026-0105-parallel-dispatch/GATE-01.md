---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_parallel_dispatch_oracle -v -b"
cost_budget_usd: 36.00
baseline:
  sha: 55a1d0a1153d720e1e47322a6e29c1bac7303552
  probed_at: 2026-12-01T06:17:59.982091+00:00
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:2e29b2f7e073a0cbe290f01d3b397e1cdd10c81c:3d60ef96fb667d2524acf7a606d205fec42b1100:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:7ee14e0d7e59bfc330dbadd58c9db4278c2b7879:826f057519956f39badfc1ac656468bc1e15783e:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:93fcfb63521a02b780b7962e3794e641dec64513:a52cbb6c172c5543f25f20e1f18957b5df9d3967:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:ce85b2068cb44091589f5b60fd82462386d1fd6d:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f1cfc38b1da61a718b98c09303f6c674f432304f:fa2f4f88657587b6e3b560977858810846b1d366:fa39d01ddd8afe181e12dd625b08c587a30ee646
  entry_sha: 3e8ffb1645806fb7834a8746c63de0705e661a20
  source: attributed:FEAT-LOOP-2026-0105/T04
  failing: []
broad_run:
  tree: 09e9ca17d418b6ea5878a00a9329c84fe96cb4b9:12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:2e29b2f7e073a0cbe290f01d3b397e1cdd10c81c:3d60ef96fb667d2524acf7a606d205fec42b1100:3daf9785a67695a509498e0e923a755d3e507530:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:826f057519956f39badfc1ac656468bc1e15783e:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:93fcfb63521a02b780b7962e3794e641dec64513:a52cbb6c172c5543f25f20e1f18957b5df9d3967:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e11e074d7318174b85fc180281911847211b5b11:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f1cfc38b1da61a718b98c09303f6c674f432304f:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-02T00:56:11.923652+00:00
  ok: true
  failing: []
---

# Gate 1 — independent units run their sessions at once and are judged one at a time

## Definition of done

**Stated as an outcome.** Every clause is proven by a real `loop.run()` in a temporary git
repository, with only the `claude -p` boundary stubbed (a `dispatch` stub that accepts `cwd=`,
writes its unit's files under that directory, and sleeps a known time), and with
`max_parallel_sessions` written to the repository's `.specfuse/verification.yml` and read
through `load_verification()`, never handed over as a Python dict.

1. **Off means unchanged.** With `defaults.max_parallel_sessions` absent or `1`, or with a
   `dispatch` that does not accept `cwd=`, the run is serial exactly as before: no worktree is
   created (`git worktree list` shows one entry throughout), no `parallel_batch*` event is
   written, and the dispatch order and event sequence of a three-unit gate equal today's.
2. **Concurrent sessions.** With `max_parallel_sessions: 3`, three independent eligible units
   with stub sessions of about 1.5 s each: the peak number of sessions running at once is 3;
   `loop.run()` returns 0 in under 0.75 × the sum of the session times; all three units end
   `done`, with one squash commit each, in plan order; each squash commit contains only that
   unit's own files.
3. **Same prompt.** For a unit with an `oracles:` capture, a re-verification worklist and a
   pre-created dispatch skeleton, the prompt a batched session receives equals the prompt the
   serial path builds for the same unit on the same tree, and the files pre-created in its
   worktree equal those the serial path pre-creates in the main tree.
4. **Diffs apply onto a moved `HEAD`.** A member's added, modified, deleted, renamed,
   binary, mode-changed and untracked files all land in the main tree after an earlier
   member's squash has moved `HEAD`. A diff that does not apply leaves the main tree as it was,
   writes an `attempt_outcome` with outcome `parallel_apply_conflict` carrying the session's
   cost, and re-dispatches that unit serially once, without counting an attempt against its
   `max_attempts`.
5. **Strict eligibility.** A unit is left out of a batch, and runs serially, when its type is
   not `implementation` or a `qa_*` type; when it shares a `produces:` path with an
   earlier member; when a `produces:` path is on the driver surface `driver_edit.py` detects;
   or when adding its `planned_cost_usd` would exceed the gate's remaining budget. A
   `parallel_batch` event lists the members and every ready unit left out, with its reason. A
   single eligible unit forms no batch.
6. **A halt finishes the batch first.** When one member reports `blocked` or escalates, every
   other member whose session has run is judged (each gets its own `attempt_outcome`) before
   `loop.run()` returns 1. The budget brake halts before a next batch starts and kills no
   running session. On `KeyboardInterrupt` mid-batch, running sessions are killed, each
   worktree's diff is saved under `refs/specfuse/attempts/<WU-ID>/<N>`, and no worktree is
   left behind.
7. **No worktree outlives a run.** Worktrees are created under
   `$(git rev-parse --git-common-dir)/specfuse-sessions/` and removed on every exit path
   (pass, fail, conflict, block, budget halt, interrupt). At start-up the driver removes any
   left there by a killed run and logs each one. After every oracle run, `git worktree list`
   shows only the main tree and `git branch` shows no branch this feature created.
8. **Observable.** While a batch runs, the progress status (`progress.py`, and Herdr through
   it) names every running session. A `parallel_batch_finished` event records the members,
   each member's outcome, `wall_seconds` and `sum_session_seconds`.
9. **Documented.** Both `verification.yml.example` copies document
   `defaults.max_parallel_sessions` and how it differs from `defaults.max_parallel`;
   `docs/methodology.md` and its shipped copy `specfuse/loop/data/docs/methodology.md` describe
   batches, eligibility, the halt rule and the conflict fallback. A `max_parallel_sessions`
   that is not an integer of at least 1 is a CONFIGURATION ERROR naming
   `.specfuse/verification.yml` and the key, before any unit is dispatched. "Documented" covers
   exactly these four files plus the error text; no other surface is in scope.
10. **Nothing else changes.** Every pre-existing test passes unchanged, apart from edits forced
    by new report text a text-matching assertion picks up; no such edit removes or weakens an
    assertion, and the close names each one.

The `feature_oracle` proves 1, 2 and 7 for the happy path and is extended by each unit for its
clause. It is red on the current tree: `FEAT-LOOP-2026-0105/T01` is the walking skeleton that
creates `tests/test_parallel_dispatch_oracle.py` and turns clauses 1 and 2 green, with every
other clause's class `unittest.skip` naming its owner (T02–T07). A skip surviving to the close
is a hollow oracle.

### Absent-key default (the contract clause 1 asserts)

| Key | Absent means | Reproduces |
|---|---|---|
| `defaults.max_parallel_sessions` | `1` | the serial walk of `ready()`'s frontier, no worktree |

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Concurrency is read from the stub, not the report.** Clause 2's peak is counted by the
  stub (increment on entry, decrement on exit, under a lock), not inferred from timestamps in
  events.
- **Positive controls.** Clause 2 is paired with the same gate at `max_parallel_sessions: 1`,
  whose peak must be 1; clause 5 pairs each exclusion with the one-field change that admits
  the unit.
- **Every unit edits `loop.run()`.** The narrow tier is a smoke test here, not an exit oracle
  (LEARNINGS `[FEAT-LOOP-2026-0104/G1]`); each unit runs the full suite once before reporting.
- **New public functions and new `subprocess` calls** trip `test_caller_check_ratchet` and
  `test_pin_marker_spawn_sites`, which only the full suite runs (FEAT-LOOP-2026-0254's T04H).
  Spawn git through `child_env_without_pin_marker()`.
- **No reading chosen silently.** A unit that finds a clause ambiguous blocks and names it.
- **Expected self-halt.** `loop.py` and the `verification.yml` examples are judge surfaces;
  acknowledge the stop with your own reason and `/unblock-wu`.

## Reflection notes

<Written by the human at review time.>
