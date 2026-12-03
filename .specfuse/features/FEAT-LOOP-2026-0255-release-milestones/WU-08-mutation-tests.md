---
id: FEAT-LOOP-2026-0255/T08
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - tests/test_release_milestone.py
  - tests/test_feature_tracking.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T16:57:25.606604+00:00
duration_seconds: 63.668
cost_usd: 0.321099
input_tokens: 14
output_tokens: 5771
---

# T08 — tests that fail when the clause 1 and 2 rules are removed

**Objective.** Discharge follow-ups #3712 and #3713 from the second close (`not_met`): the code
already behaves as clauses 1, 2 and 6 say, but the close removed parts of it one at a time in a
temporary copy and no test failed. Add the tests that would.

**Context.** `FEAT-LOOP-2026-0255/T08`; GATE-01.md clauses 1, 2, 6; issues #3712, #3713. Test-only:
no production file changes (the red-test-first rule's test-only exemption — the new tests pass
on HEAD; their proof is that each fails under its mutation). Both `produces` paths exist; this
unit edits them. The rules live in `specfuse/loop/release_milestone.py`:
`release_range` (`elif m.group(1) != version:`), `collect` (`CLOSES_ISSUE` over
`f"{subject}\n{body}"`, `if FIX_SUBJECT.match(subject):`, `refs[:-1] if pr else refs`), and the
`skip #N: <why> (<reasons>)` line in `shipped_issues`.

**Acceptance criteria.** Each test below passes on HEAD, and fails when the named substitution
is applied to a temporary copy of the code (record each mutation run's result in the RESULT
notes; restore the file after, so the diff touches only the two test files).

1. `TestDryRun`: a history with two release commits of the same version before the one being
   released, asserting the reported `since` is the commit before both. Mutation:
   `elif m.group(1) != version:` → `else:`.
2. `TestDryRun` or `TestCandidates`: asserts a whole `skip #N: <why> (<reasons>)` line. Mutation:
   drop ` ({reasons})` from that print.
3. `TestCandidates`: a closing keyword in a commit **subject** (not body) links its issue.
   Mutation: scan `CLOSES_ISSUE` over the body only.
4. `TestCandidates`: `fixes #N` and `resolves #N` (and `fixed`/`resolved`) each link their issue.
   Mutations: remove the `fix(?:e[sd])?` alternative; remove the `resolve[sd]?` alternative.
5. `TestCandidates`: a non-`fix` subject such as `feat: x (#7) (#12)` does not link #7.
   Mutation: `if FIX_SUBJECT.match(subject):` → `if True:`.
6. `TestCandidates`: a `fix(...)` subject with no trailing PR number links the issue it names,
   e.g. `fix(x): y (#7) in z` (the `(#7)` is not at the end, so `PR_NUMBER` finds no PR) links #7. Mutation: `refs[:-1] if pr else refs` → `refs[:-1]`.
7. `FeatureTrackingTest`: a feature with no folder (no `PLAN.md`) gets its tracking line and no
   PLAN.md write is attempted or created.
8. `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and
   `git diff` against the unit's start touches only the two test files.

**Do not touch.** Any production file, the skills, `GATE-01.md`, the driver.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a mutation above leaves a new test passing because the code does not
in fact behave as the clause says, block and name the clause: that is a code defect for the
operator, not a test to bend.
