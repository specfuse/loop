<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0202, bug lane skips fixed issues

## Gate 1

## Verdict

`met` (advisory). Every clause of `GATE-01.md` has a test class that asserts it against a stub
runner, no test calls GitHub, and no skip survives. The 25 tests of the two modules pass. Seventeen
single-substitution probes of the unmodified code found it behaving as every clause says; three
substitutions survive, which are proof gaps and follow-ups under `GATE-01.md` (`FOLLOW-UPS.md`).
Nothing was observed against the real GitHub timeline (see "What the loop did NOT verify").

## Measurements

All lines below were run in this close (the first of the gate). No git command was typed. The
probe copy lived under `$TMPDIR`; no source or test file in the checkout was edited.

carried forward: 0 criteria, re-measured: 10

### feature_oracle: PASS

`python3 -m unittest tests.test_bug_lane_skip_fixed -v -b`: exit 0, `Ran 10 tests`, `OK`, no skip
count.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_bug_lane_skip_labels tests.test_bug_lane_skip_fixed -b` | exit 0, `Ran 25 tests`, `OK` |
| `grep -nE "unittest\.skip\|skipTest\|skipIf\|skipUnless\|@skip\|expectedFailure" tests/test_bug_lane_skip_fixed.py tests/test_bug_lane_skip_labels.py` | exit 1, no output: no skip survives in either file |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |
| `python3 -m specfuse.loop.loop --show-narrow FEAT-LOOP-2026-0202/G1-CLOSE` | printed nothing: the close has no narrow test selection |

The `plannext` gate set is `plan-lint` only; the driver runs it. This session did not run the full
suite or any `tier: broad` gate. The driver's broad run of 2026-12-23 03:50 (`GATE-01.md`,
`events.jsonl`) is `ok: true`, `failing: []`.

### Re-verification worklist

| Criteria | Evidence this close |
|---|---|
| T01#1–T01#5 | `MergedFixEscalatesTest`, `NotAFixTest`, `TimelineUnreadableTest`, `TimelineCachedTest`: the 10-test feature oracle |
| T02#1–T02#5 | `SkipLabelsValidationTest`, `BugsAdvertiseSkipTest`, `TriageIntakeSkipTest`, `SummarySkipTest`, `DocsTest`: the 25-test command |

"Red first" (T01#1, T02#1) was not re-run: it asks for the new module to fail on the pre-change
tree, which this close cannot check without a git checkout. The tests pass now.

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/`, `tests/`, `docs/`, the policy
files), then both test modules with `-b`. The unmodified copy: exit 0, `OK`.

| Id | Substitution | Clause | Result |
|---|---|---|---|
| p1 | `merged_at <= labelled_at` becomes `<` (a merge at the labelling instant counts) | 1, 2 | **survives** |
| p2 | merge-after-labelling filter removed | 2 | caught |
| p3 | same-repository check removed | 2 | caught |
| p4 | an unmerged PR counts as a fix | 2 | caught |
| p5 | a cross-reference from an issue counts as a fix | 2 | caught |
| p6 | timeline cache removed | 3 | caught |
| p7 | the could-not-check line not reported | 2 | caught |
| p8 | merge date dropped from the detail | 1 | caught |
| p9 | `advertise` no longer skips a labelled issue | 4 | caught |
| p10 | the skip line's wording changed | 4 | caught |
| p11 | triage intake no longer skips | 4 | caught |
| p12 | run summary no longer leaves the issue out | 4 | caught |
| p13 | `skip_labels` validation removed | 4 | caught |
| p14 | validation accepts an empty string | 4 | caught |
| p15 | escalation outcome reports `spend=1` | 1 | caught |
| p16 | escalation outcome reports `cost_usd=1.0` | 1 | **survives** |
| p17 | `advertise` makes an extra timeline call per issue | 3 | **survives** |

A first version of p14 hit another line of `agent_policy.py` and errored; it was redone on the
validation line and is caught. In each survivor the unmodified code does what the clause says
(an equal timestamp is not "after"; `cost_usd` defaults to `0.0`; `advertise` makes no timeline
call), so each is a proof gap, not a contradiction.

## Definition of done, clause by clause

| Clause | Test class | Result |
|---|---|---|
| 1. Merged fix, no session | `MergedFixEscalatesTest` (`test_merged_after_labelling`, `test_no_labelled_event`, `test_repository_name_differs_only_in_case`): status, `target_issue`, PR number and date in the detail and `done_so_far`, `spend == 0`, no `claude` call, lane not run | Code holds. Proof gap p16 (`cost_usd` not asserted), p1 (equality boundary) |
| 2. What does not count | `NotAFixTest` (open PR, closed-unmerged PR, issue, other repository, merged before labelling), `TimelineUnreadableTest` (dispatches, one line containing "could not") | Code holds. Proof gap p1 |
| 3. One call per candidate | `TimelineCachedTest` (two `execute` calls, one timeline call) | Code holds. Proof gap p17: the clause says "`execute` or `advertise`"; only `execute` is exercised |
| 4. `skip_labels` | `SkipLabelsValidationTest`, `BugsAdvertiseSkipTest`, `TriageIntakeSkipTest`, `SummarySkipTest`; "without the key nothing changes" by `test_without_key_advertised`, `test_unlabelled_bug_still_listed`, `test_other_issue_still_gets_item` | Holds, each of the three surfaces and the `ERROR:` text |
| 5. Documented | `DocsTest`; read in this close: `.specfuse/agent-policy.yml.example` line 33 is the commented `# skip_labels: ["status:resolved"]`, and `docs/lifecycles.md` has a "What the bug lane skips" paragraph | Holds. The test checks the words `skip_labels` and `merged` only, not the commented form |

**No `unittest.skip` survives** in `tests/test_bug_lane_skip_fixed.py` or
`tests/test_bug_lane_skip_labels.py` (grep above, exit 1).

## Consumer-visible contract changes

Two, each with one fragment written by `python3 -m specfuse.loop.changelog_fragments add`:

1. **The merged-fix skip and its escalation** (`changed`, #3772): an issue with a merged
   same-repository PR cross-reference after its `triage:bug` labelling is escalated once instead of
   dispatched. This is on for every repository with no opt-in (`GATE-01.md`, runtime probe note).
   Fragment: `changelog.d/FEAT-LOOP-2026-0202-the-bug-lane-no-longer-starts-a-fix-bug.md`.
2. **`rules.bugs.skip_labels`** (`added`, #3447): new optional policy key, validated by
   `validate_agent_policy`. Fragment:
   `changelog.d/FEAT-LOOP-2026-0202-new-optional-policy-key-rules-bugs-skip.md`.

## What the loop did NOT verify

- **The real GitHub timeline shape.** Every test feeds `BugsProvider` a stub runner returning
  hand-written events (`_label`, `_xref` in `tests/test_bug_lane_skip_fixed.py`). Nothing checked
  that `gh api --paginate repos/{repo}/issues/{n}/timeline` returns `cross-referenced` events with
  `source.issue.pull_request.merged_at` and `source.issue.repository.full_name`, that
  `label.name` and `created_at` are on `labeled` events, or that paginated output is the
  back-to-back arrays `_decode_json_stream` expects. PLAN.md's post-merge checklist covers it: on
  the #3772 consumer, a merged-fix issue still open starts no `/fix-bug` session and gets one
  escalation comment naming the PR.
- Whether a PR that merges with `refs #N` but did not fix the bug is common; the escalation names
  the PR so a person decides, and nothing measured the false-skip rate.
- A timeline with more than one page, or `gh` rate limiting; only the unreadable case is stubbed.
- The escalation comment as rendered on GitHub: only the payload fields are asserted.
- That the `status:resolved` label of #3447 is the label the consumer uses; the key is empty by
  default.
- The two copies of `lifecycles.md` (`docs/` and `specfuse/loop/data/docs/`) were synced by hand in
  a fix commit; `DocsTest` reads only `docs/lifecycles.md`.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` summed per unit from `events.jsonl`.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 4.50 | 0.28 | 1 |
| T02 | 4.00 | 0.33 | 1 |
| G1-CLOSE | 5.00 | not yet recorded | 1 |
| **Total** | **13.50** (`planned_cost_usd` of PLAN.md) | **0.61 before the close and judge** | |

The implementation units used 0.61 of 8.50 planned. The gate budget (`cost_budget_usd`) is 18.00.
The driver spend outside the units is not in `events.jsonl` as dollars.

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| broad-run `tests`, with `coverage` not reached | 1 | 15:40 run on 2026-12-22: `failures=2`. Fixed in `f97146c8` (case-insensitive repository match, the worktree test's `gh` count, the synced doc copy) |
| broad-run `tests` timeout | 1 | 03:23 run on 2026-12-23: a hang in `test_human_work_unit`, passing alone in 10 s and unrelated to this branch (per the reopening commit). The next run, 03:50, was clean |

Halts that were not failures: the terminal judge-editing stop over `specfuse/loop/agent_policy.py`
(T02's produce), cleared by the operator's `judge_edit_acknowledged`. The broad run passed at
16:03 on 2026-12-22 and again at 03:50 on 2026-12-23.

## What happened

- T01 and T02 each passed on attempt 1; the driver recorded that `agent_policy.py` changed after
  the build pin (`driver_staleness_detected`, not halted).
- The first broad run failed; one fix commit outside the units corrected three defects the units
  had left, including a case-sensitive repository comparison that the new tests now cover.
- The close was held before its first session by `judge_editing_terminal`, then the gate was
  reopened over an unrelated broad-run timeout. This is the gate's first close session.
