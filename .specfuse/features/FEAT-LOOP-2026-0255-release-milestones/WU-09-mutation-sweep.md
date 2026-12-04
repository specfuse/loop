---
id: FEAT-LOOP-2026-0255/T09
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - tests/test_release_milestone.py
  - tests/test_feature_tracking.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T22:48:33.372913+00:00
duration_seconds: 1773.548
cost_usd: 1.007797
input_tokens: 16
output_tokens: 10483
---

# T09 — close the third close's proof gaps, then sweep for the rest

**Objective.** Discharge follow-ups #3714–#3717 from the third close (`not_met`, proof gaps only),
and run the same kind of mutation probe the close runs, across both modules, so the next close
finds no wording of `GATE-01.md` that can be broken with no test failing.

**Context.** `FEAT-LOOP-2026-0255/T09`; GATE-01.md clauses 1–6; PLAN.md decision 12. Test-only: no
production file changes (red-test-first's test-only exemption: the new tests pass on HEAD, and
their proof is that each fails under its mutation). Both `produces` paths exist; this unit edits
them. Read `RETROSPECTIVE.md` § "Mutation probe" and § "Probe: the behaviour behind the rows not
caught" first: it lists the 90 substitutions the third close made, the six it found uncaught, and
the unmodified code's behaviour for each, which your tests assert.

How the close probes: copy the tree to a temporary directory, apply one text substitution to
`specfuse/loop/release_milestone.py` or `specfuse/loop/feature_tracking.py`, run
`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` there, and record
whether any test newly fails. The copy is not a git repository; put a `git` shim on `PATH` that
answers `rev-parse --show-toplevel` with the copy's root, as the close did. Do the same. Keep any
probe script in a temporary directory; do not commit it.

**Acceptance criteria.** Each new test passes on HEAD. Record every mutation run in the RESULT
notes as a table: substitution, clause, the test that newly fails.

1. **#3714:** a test with one issue linked in two or more ways asserts its whole line with every
   reason; it fails when `shipped_issues` prints only the first reason.
2. **#3715:** a test history with a merged side branch carrying `closes #N` and a
   `chore(release):` commit of another version asserts the side issue is not a candidate and the
   side commit is not taken as the previous release; it fails when `--first-parent` is dropped
   from `collect`'s `git log`, and separately from `_history`'s.
3. **#3716:** a test with two failing GitHub calls asserts both `FAILED` lines and exit 1 (fails
   under `failures[:1]` in `_report`); a test with an open pull request on the release milestone
   asserts it is not printed as slipped while an open issue is (fails under `if True:` in place
   of `if "pull_request" not in issue:`).
4. **#3717:** a test asserts the milestone list `feature_tracking` asks for is `state=open`, or the
   stub honours the query and a closed lower milestone is passed over; it fails under
   `state=all`.
5. **Sweep.** After 1–4, make your own pass over both modules: for every sentence of clauses 1–6
   in `GATE-01.md`, at least one substitution that would make the code contradict it (flip a
   condition, drop a regex alternative or anchor, drop a CLI flag or query parameter, truncate a
   list, change a printed literal, swap an order). At least 60 substitutions, beyond the third
   close's 90. Add a test for every one left uncaught that breaks clause wording. A substitution
   that breaks no clause wording is listed as such, with the reason, and needs no test.
6. Final row count in the RESULT table: every clause-breaking substitution caught.
7. `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and the
   unit's diff touches only the two test files.

**Do not touch.** Any production file, the skills, `GATE-01.md`, the driver.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a substitution's survivor shows the unmodified code does not behave as
the clause says, block and name the clause and the substitution: a code defect is the operator's
call, not a test to bend.
