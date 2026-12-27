<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0081, feature-ID collision prevention

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All three clauses hold on the current tree: each has a test
that asserts it, no skip is declared or fired, and the read-through of the code found no clause
contradicted, with one reading the judge should look at first (clause 1, "an unreadable input", in
Measurements below: an unreadable `PLAN.md` or features folder gives no finding). The mutation probes
found seven proof gaps where the code is correct. `GATE-01.md` says such a gap is a follow-up and does
not by itself make the verdict `not_met`, so they are in `FOLLOW-UPS.md`.

## Measurements

Run in this close, fresh. The mutated copy of the tree and the probe script lived under `$TMPDIR`; no
source or test file in the checkout was edited, and the only files this close wrote are this
folder's bookkeeping and the two `changelog.d/` fragments. The head commit is `d091acd2`, read from
`.git/`; the working tree differs from it only by those files.

carried forward: 0 criteria, re-measured: 5

`GATE-01-CRITERIA.md` carries six criteria (T02#1 to T02#6), all `unverified` when the close began and
none carried from an earlier attempt. Five were re-measured here and are now `pass` (each a `narrow`
oracle, recorded in the file with the head sha and `attempt: 1`). The "red first" criterion (T02#1)
asks that the new module fail on the old tree; this session did not run the old tree, so it stays
`unverified`. T01's criteria are not in the file; its oracle is the feature oracle below.

### feature_oracle: PASS

`python3 -m unittest tests.test_lint_roadmap_id_binding -v -b`: exit 0, `Ran 8 tests`, `OK`, no skips.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_ids_confirm -v -b` | exit 0, `Ran 14 tests`, `OK` |
| `python3 -m unittest tests.test_ids_confirm tests.test_ids -b` (T02#6) | exit 0, `Ran 28 tests`, `OK` |
| `python3 -m unittest tests.test_skills_vendored_in_sync -b` (T02#6) | exit 0, `Ran 4 tests`, `OK` |
| `python3 -m unittest tests.test_lint_roadmap tests.test_lint_roadmap_unkeyed_rows tests.test_scaffold_data_in_sync tests.test_skills_vendored_in_sync tests.test_ids -b` | exit 0, `Ran 51 tests`, `OK` (the existing roadmap-lint tests pass untouched, T01) |
| each of `TakenTest`, `FreeTest`, `DegradeTest`, `SkillTest` of `tests.test_ids_confirm`, one command each | each exit 0, `OK` (6, 3, 3, 2 tests) |
| `python3 -c "from specfuse.loop.lint_roadmap import _check_id_slug_binding"` | exit 0 |
| `python3 .specfuse/scripts/roadmap_link_gate.py` | exit 0, "0 error(s), 0 warning(s)" |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid" |
| `cmp plugins/specfuse/skills/draft-feature/SKILL.md .specfuse/skills/draft-feature/SKILL.md` | exit 0, identical |
| `python3 -m specfuse.loop.changelog_fragments check` after the two entries below | exit 0 |
| `python3 -m specfuse.loop.ids confirm FEAT-LOOP-2026-9999` (a real run, no injected runner, in this session's sandbox) | exit 0, no claim line; `git fetch` and `git show` raised no warning; both `gh search` calls printed `warning: ... exit 1` (a TLS certificate failure in the sandbox) and the ID stayed free |
| `grep -n "skip" tests/test_lint_roadmap_id_binding.py tests/test_ids_confirm.py` | no output: no `unittest.skip`, `skipIf`, `skipUnless`, `skipTest` or `expectedFailure` in either module, and neither run printed `skipped=` |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run (`GATE-01.md` `broad_run`, `events.jsonl` `broad_run_result`, 20:13 UTC)
reports `ok: true` with no failing gate; it ran 1786.3 seconds.

### Per clause

| Clause | Test that proves it | Held |
|---|---|---|
| 1, binding lint | `tests/test_lint_roadmap_id_binding.py`: `test_same_id_two_slugs_is_an_error` (ERROR severity, both slugs, both source files named); `test_roadmap_vs_archive`, `test_roadmap_vs_folder_name`, `test_folder_name_vs_plan_frontmatter`, `test_roadmap_vs_plan_frontmatter` (one pair of the four sources each); `test_consistent_id_binding_is_clean`; `test_this_repository_has_no_id_slug_divergence`; `test_unreadable_roadmap_returns_finding_not_exception` | yes, with one reading below. Every pair of sources conflicts as an ERROR whose message names each source and the slug it claims; a consistent tree and this repository give none. Reading, not a test failure: `_check_id_slug_binding` never raises, but an unreadable `PLAN.md` (a directory in its place) or an unreadable features folder gives no finding at all, only no claim; I ran both and `lint_roadmap` returned `[]`. The test for "an unreadable input" feeds an unreadable `roadmap.md`, which the pre-existing early return in `_lint_roadmap_impl` already turns into a finding, so that test does not exercise the new check. `WU-01` scoped the criterion to the roadmap; whether clause 1's "an unreadable input" reaches the other sources is the judge's reading. Recorded as follow-up 1. |
| 2, confirm before write | `tests/test_ids_confirm.py`: `TakenTest` (`test_this_tree`, `test_this_tree_folder_name`, `test_sibling_worktree`, `test_origin_main`, `test_github`, `test_github_ignores_prefix_match`); `FreeTest` (`test_free_everywhere`, `test_cli_free_exits_0`, `test_cli_taken_exits_1`); `DegradeTest` (`test_fetch_failure`, `test_missing_gh`, `test_gh_error`) | yes. Each source gives one claim naming the source (the worktree path and the issue number are in the result); a free ID exits 0 with no output; a taken one exits 1 with one line; a failing fetch, a missing `gh` and a failing `gh` each warn and leave the ID free. The tests inject git and gh runners and use no network (no `socket`, no real `gh`). Gaps: follow-ups 3 to 5. |
| 3, the skill calls it | `SkillTest.test_copies_identical`, `SkillTest.test_step6_confirms_before_write` in `tests/test_ids_confirm.py` | yes. Both copies are byte-identical (`cmp` and the test); step 6 names `ids confirm`, puts it before "Create the feature folder", and says "narrows the race window" and "does not close". Gap: follow-up 6 (the stop-on-exit-1 instruction is not pinned). |

No `unittest.skip`, `skipIf`, `skipUnless`, `skipTest` or `expectedFailure` survives in
`tests/test_lint_roadmap_id_binding.py` or `tests/test_ids_confirm.py`.

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/`, the two test modules, both skill
copies, the roadmap files, and a read-only link to the features folder), then both modules (22
tests). The unmodified copy was green first, and a no-op replacement ("control") survived, as it
must. A run that did not finish in 120 seconds would have been listed as "hung"; none was. One probe
(a failed fetch counted as taken) was written with an undefined name, failed for that reason, and is
not counted.

| Substitution | Result |
|---|---|
| finding severity ERROR changed to a warning | caught |
| message "claimed by more than one slug" reworded | caught |
| slug case-folding removed | **survives (gap, follow-up 2)** |
| roadmap and archive paths not scanned / archive not scanned | caught / caught |
| folder names not scanned | caught |
| `PLAN.md` slug not scanned | caught |
| check not called from `lint_roadmap` | caught |
| finding without the list of sources | caught |
| conflict on any two entries (distinct-slug test dropped) | caught |
| `PLAN.md` frontmatter read past the closing `---` | **survives (gap, follow-up 2)** |
| `confirm_free`: this tree not checked | caught |
| `confirm_free`: sibling worktrees not checked | caught |
| `confirm_free`: the current worktree counted as a sibling | **survives (gap, follow-up 3)** |
| `confirm_free`: `origin/main` rows not matched | caught |
| `confirm_free`: fetch skipped | caught |
| `confirm_free`: GitHub not searched | caught |
| `confirm_free`: GitHub prefix match accepted | caught |
| `confirm_free`: PR search dropped | caught |
| `confirm_free`: issue body not read | **survives (gap, follow-up 4)** |
| `confirm_free`: warning not printed | caught |
| CLI exit 0 when taken | caught |
| CLI claim line without the source | caught |
| CLI prints a line when free | caught |
| skill: "narrows the race window" removed (both copies) | caught |
| skill: "does not close" removed (both copies) | caught |
| skill: one copy differs | caught |
| skill: the confirm bullet moved after "Create the feature folder" (both copies) | caught |
| skill: "On exit 1, stop" removed (both copies) | **survives (gap, follow-up 6)** |
| skill: "take a fresh ID with `ids next`" removed (both copies) | **survives (gap, follow-up 6)** |
| skill: the "only warns" sentence removed (both copies) | **survives (gap, follow-up 6)** |

Thirty-one substitutions besides the control and the invalid probe: twenty-four caught, seven survive
as gaps. For every survivor the unmodified code is correct: each was read against the code and the
clause wording.

## What the loop did NOT verify

- **The real two-worktree drafting race** (`PLAN.md`'s post-merge checklist): draft a feature in a
  second worktree while a first worktree holds an uncommitted folder with the proposed ID, and
  `/draft-feature` should stop at step 6 and name the other worktree. Every sibling-worktree test
  builds a second directory by hand and feeds `git worktree list` output through a fake runner. No
  test ran `git worktree add`, ran `/draft-feature`, or had a model follow step 6. It cannot be
  observed before merge.
- **A live GitHub search.** Every GitHub test injects a fake `gh` that returns canned JSON. The one
  real run in this close reached `gh` and got a TLS failure from the sandbox on both searches, so it
  shows the degrade-to-warning path against a real binary but never a successful search. The real
  `gh search issues|prs --json number,title,body` argument shape, the JSON it returns, its result
  limit (the default is 30, so a very common ID could be cut off) and its ranking were not observed.
- **The real `git fetch origin main` and `git show origin/main:...`** as the loop uses them. The real
  run above did not warn on either, which says they exited 0 in this checkout, not that the roadmap
  rows were parsed from real output; the tests feed a hand-written roadmap table.
- **The race window itself.** `confirm_free` is a point-in-time read, like the scan it re-checks; a
  draft that confirms and a second that confirms before either writes still collides. The skill says
  so and the lint is the backstop, but no test starts two drafts.
- **A claim made by a closed or merged issue or PR, or by an archived roadmap row on `origin/main`.**
  The `origin/main` source reads roadmap rows only (not `roadmap-archive.md` or folder names there),
  as the clause says; whether `gh search` finds closed items was not observed.
- **A prose path in a non-`Folder` cell.** The lint scans every `features/<ID>-<slug>` path on any
  line of both roadmap files, which is wider than the clause's "`Folder` cell". No test puts a
  differing path in another cell, so a prose mention of an old slug would be an ERROR; whether
  that is wanted was not decided.
- **A real renumbering** (the case that started the feature). The lint is proved on fixtures and on
  this repository's consistent tree; nobody left a stale slug in a real tree and ran
  `specfuse lint`.
- The red half of the "red first" criterion (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

Two additions; one changelog entry each in `changelog.d/`, tracing to `FEAT-LOOP-2026-0081`.

1. A new roadmap-lint ERROR, "`<ID>` is claimed by more than one slug", from `lint_roadmap` and so from
   `roadmap-link-gate` (added). It fires when one feature ID has two slugs across the roadmap and
   archive paths, the feature folder names and PLAN.md `slug:`; the message lists every source and
   its slug. A consistent tree is unaffected, and the 2026-12-27 probe and
   `test_this_repository_has_no_id_slug_divergence` found none here. A downstream repository with a
   stale slug from a hand renumbering will see a new error on upgrade.
2. `python3 -m specfuse.loop.ids confirm <ID>` and `ids.confirm_free(repo_root, feature_id)` (added).
   Exit 0 free, 1 taken (one `<ID> taken: <source>` line per claim), 2 for a malformed ID; a failing
   fetch or a missing or failing `gh` prints a warning on stderr and never makes the ID taken.
   `/draft-feature` step 6 now runs it immediately before the folder write, in both skill copies, and
   says this narrows the race window and does not close it.

**Upgrade effect to read before release.** The new ERROR is the only change that can turn a
passing consumer lint red. `ids confirm` shells out to `git` and `gh` when run, and only when a
drafting session runs it.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The two producing units cost $0.5428 against $10.00 planned for them; the feature's plan total is
$15.00 (`planned_cost_usd` in `PLAN.md`: $5.00 for each of T01, T02 and this close), and the gate's
`cost_budget_usd` is $17.00. Both units passed on attempt 1, so no re-dispatch spend.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $5.00 | $0.2696 | 1 |
| T02 | $5.00 | $0.2732 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the two units | $10.00 | $0.5428 | |

- Spend is 5.4% of the two units' plan, 3.6% of the feature's plan and 3.2% of the gate budget. The plan
  over-allocated. `task_completed` carries the same figure per unit as `attempt_outcome` (each unit's
  `attempts_usage` has one entry equal to its `cost_usd`), and each unit's `cost_usd` frontmatter
  (0.269585, 0.27323) agrees, so the sources agree.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, this session read the rules and the two modules, ran the
  oracles and about thirty probe runs of two small modules; the figure is not measured.
- What `events.jsonl` does not price: the broad run (20:13 UTC, 1786.3 seconds, `ok: true`) and the
  judge session, which has not run. It has 36 `gate_result` events across the two units and the broad
  run; none is priced.
- Off-plan signal: one `judge_editing_terminal` escalation (20:13 UTC), because T01 and T02 edited
  driver modules (`lint_roadmap.py`, `ids.py`); the operator acknowledged it at 20:37 UTC, a 24-minute
  wait with no spend. Two `driver_staleness_detected` events (reason `driver_restart_required`, after
  T01 and after T02) record the same edits; no unit failed because of them.

### Failure-class breakdown

No attempt failed: `events.jsonl` has two `attempt_outcome` events, both `passed` on attempt 1. The one
broad run was clean.

## Reflection for the next feature

The close found the clauses covered and seven places where a test pins less than the clause, plus one
reading of "an unreadable input" that the tests do not reach. None needs a production change to
satisfy the gate as written; follow-up 1 is the one that may need a decision.
