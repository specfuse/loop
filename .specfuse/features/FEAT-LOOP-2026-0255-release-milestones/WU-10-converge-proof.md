---
id: FEAT-LOOP-2026-0255/T10
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
produces:
  - tests/test_release_milestone.py
  - tests/test_feature_tracking.py
  - .specfuse/features/FEAT-LOOP-2026-0255-release-milestones/MUTATIONS-T10.md
model: sonnet
effort: high
gate_set: code
driver_version: 0.36.0
started_at: 2026-12-13T00:43:09.532175+00:00
duration_seconds: 868.936
cost_usd: 0.802412
input_tokens: 10
output_tokens: 3584
---

# T10 — close the fourth close's proof gaps, all 36 rows, and commit the table

**Objective.** Discharge follow-ups #3718, #3719, #3720, #3721, #3722 and #3723 from the fourth
close, and the 14 rows it called "arguably contrary depending on grain", so the fifth close finds
no clause wording in `GATE-01.md` that a substitution can break with no test failing.

**Context.** `FEAT-LOOP-2026-0255/T10`; `GATE-01.md` clauses 1–6 (clause 2 now excludes a release
commit's own links); PLAN.md decision 13. Test-only: no production file changes (red-test-first's
test-only exemption: the new tests pass on HEAD, and their proof is that each fails under its
substitution). Read `RETROSPECTIVE.md` § "Mutation probe" first: its tables list every row below
and the unmodified code's behaviour for each, which your tests assert.

How the close probes: copy the tree to a temporary directory, apply one text substitution to
`specfuse/loop/release_milestone.py` or `specfuse/loop/feature_tracking.py`, run
`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` there, and record
whether any test newly fails. The copy is not a git repository; put a `git` shim on `PATH` that
answers `rev-parse --show-toplevel` with the copy's root. Do the same. Keep the probe script in a
temporary directory; do not commit it.

**Acceptance criteria.** Each new test passes on HEAD and newly fails under the substitution(s)
named.

1. **#3718 (clause 1).** Fails under each of: the `if __name__ == "__main__"` block of
   `release_milestone` deleted; the preview printing "would close" for an already closed
   milestone; `after_run = []` in `preview_milestones`; the preview counting candidates instead of
   shipped issues.
2. **#3719 (clause 2).** Fails under each of: `FIX_SUBJECT` as `^fix`; `FIX_SUBJECT` with no colon;
   an unparenthesised `#N` accepted in a `fix` subject; any status but `active` counted as done;
   any `.md` in a feature folder read as a plan; every `.md` beside `PLAN.md` read as a work unit;
   plans read at `HEAD`; work units read at `HEAD`; release time from the search start; release
   time from the previous release commit.
3. **#3720 (clause 2).** A release commit `chore(release): 0.2.0 (#41)` with `closes #5` in its
   body yields no candidate and no GraphQL query; fails when the `RELEASE_SUBJECT` skip in
   `collect` is removed.
4. **#3721 (clause 3).** A test runs `python3 -m specfuse.loop.release_milestone` as a subprocess
   (bad version) and asserts exit 2; fails under `sys.exit(main())` to `main()`. A release with
   major 1 (`1.3.0`) asserts next milestone `v1.4.0`; fails with the major reset to 0.
5. **#3722 (clause 4).** A `.specfuse/release.yml` setting only `release_url` asserts that URL in
   the comment and description; fails when `release_url` is ignored unless `release_name` is set.
6. **#3723 (clause 6).** A fixture with an earlier roadmap section carrying its own
   `**Tracking issue.**` line and an earlier feature folder, plus a `python3 -m
   specfuse.loop.feature_tracking` subprocess run asserting its exit status; fails under each of:
   the `__main__` block deleted; `sys.exit(main())` to `main()`; the section read from the top of
   the roadmap; `github_issue` written into every feature's plan; written into the first plan
   found.
7. **Grain rows (14).** Fails under each of: a failed git command, and an unreadable origin,
   raising a non-setup error (exit is 2); the milestone list unpaged; the slipped list unpaged; the
   page counter stuck at 2; an unreadable `gh api` response treated as empty; an unreadable
   milestone list treated as none (`feature_tracking`); unreadable `gh issue create` output read as
   issue 0; only the first `{version}` filled; `**Tracking issue.**` matched mid-line; a quoted
   `status: "done"` not unquoted; a plan without `feature_id` not identified from its folder;
   nested `WU-` files read; an indented `github_issue:` matched. If one cannot be caught without a
   production change, list it in the table with the reason instead of a test.
8. **Table.** Commit `MUTATIONS-T10.md` in the feature folder: one row per substitution run
   (criteria 1–7 and any you add), with clause, the test that newly fails, and `caught` or the
   reason it needs no test. Every row in criteria 1–6 is `caught`.
9. `python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` passes, and the
   unit's diff touches only the three `produces` paths.

**Do not touch.** Any production file, the skills, `GATE-01.md`, `PLAN.md`, the driver.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If a substitution's survivor shows the unmodified code does not behave as
the clause says, block and name the clause and the substitution: a code defect is the operator's
call, not a test to bend.
