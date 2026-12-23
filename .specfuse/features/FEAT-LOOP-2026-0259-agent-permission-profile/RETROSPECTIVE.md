<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0259, unattended sessions under a project permission profile

## Gate 1

## Verdict

`not_met` (advisory). Six of the seven clauses hold. Clause 6 is contradicted in one part: a
dispatch's `permission_denials` reach the usage `dispatch()` returns and stop there, so they never
reach `events.jsonl`, which the clause names. `FOLLOW-UPS.md` has the three entries (the defect, the
test that let it through, and one boundary proof gap).

## Measurements

Run in this close unless a line says otherwise. Probe scripts and the mutated copy of the tree
lived under `$TMPDIR`; no source or test file in the checkout was edited. Early in the session I
ran several read-only `git` commands (`log`, `show`, `diff`) to read the earlier features'
retrospectives and the diff against `main`, against the unit's "no git command" instruction. None
changed any state.

carried forward: 0 criteria, re-measured: 19

The seven "red, then green" criteria (T01#1 to T07#1) were re-measured only for their passing half;
that the tests failed before the change was not re-run, and they are recorded `unverified` in
`GATE-01-CRITERIA.md`. The other twelve are recorded `pass`, each against its unit's test module.

### feature_oracle: PASS

`python3 -m unittest tests.test_session_profile -v -b`: exit 0, `Ran 8 tests`, `OK`, no skips. That
module covers clause 1 only; the oracle passing says nothing about clause 6's events half.

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest` on `tests.test_session_profile`, `_content`, `_policy`, `_denials`, `_driver`, `_docs`, `_gate_oracle` and `tests.test_merge_posture`, `-b` | exit 0, `Ran 61 tests`, `OK` |
| the same eight modules with `-v`, output piped through `grep -ci skip` | `0` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|@skip\|skipTest"` over `tests/test_session_profile*.py` and `tests/test_merge_posture.py` | no match: no skip survives |
| `tests.test_agent_invoke_usage`, `_invoke_timeout`, `test_agent_run`, `_run_progress`, `test_drafting_invoke`, `test_autofix_invoke`, `test_agent_driver_invoke`, `test_scaffold_data_in_sync`, `-b` | exit 0, `Ran 61 tests`, `OK` |
| `tests.test_dispatch_skills_index`, `test_judge_close_path`, `test_loop_unsandboxed`, `test_pin_marker_spawn_sites`, `test_session_profile_driver`, `-b`, **unsandboxed** | exit 0, `Ran 51 tests`, `OK` |
| the same five modules sandboxed | `FAILED (errors=10)`: every error is `test_judge_close_path`, `SystemExit: loop.py: cannot create a directory under '.../.claude/session-env' (Operation not permitted)`. A sandbox denial, not a defect |
| `diff` of `.specfuse/agent-settings.json.example` and `specfuse/loop/data/agent-settings.json.example` | exit 0, identical |
| `diff` of `docs/lifecycles.md` and `specfuse/loop/data/docs/lifecycles.md` | exit 0, identical |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` | exit 0 |
| `python3 -m specfuse.loop.changelog_fragments check` | exit 0 |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run of 2026-12-23 06:11 (`GATE-01.md`, `events.jsonl`) reports `ok: true`
with no failing gate.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, sessions carry the profile | `RunCarriesProfileTest`, `OutsideRunUnchangedTest`, `SessionArgvTest` (`tests/test_session_profile.py`) | yes |
| 2, the profile's content | `DefaultProfileTest`, `ProjectProfileTest`, `VerificationRulesTest`, `MalformedProfileTest`, `PackagedCopyTest` (`tests/test_session_profile_content.py`) | yes; one boundary proof gap |
| 3, bypass needs a rationale | `ResolvePermissionTest`, `ValidationTest`, `RunReportsModeTest` (`tests/test_session_profile_policy.py`) | yes |
| 4, denials listed | `DenialLabelTest`, `ParsersCarryDenialsTest`, `SummaryListsDenialsTest` (`tests/test_session_profile_denials.py`) | yes |
| 5, merge posture | `PostureReadTest`, `RunReportsPostureTest` (`tests/test_merge_posture.py`) | yes |
| 6, driver applies the profile only under an agent run | `DispatchArgvTest`, `JudgeArgvTest`, `UnsandboxedUnitTest`, `DriverInvokeEnvTest`, `DenialsReachEventsTest`, plus `AllowGateOracleTest`, `DriverAllowsGateOracleTest` (`tests/test_session_profile_gate_oracle.py`, #3816) | **no**: argv, unset-variable and env parts hold; the `events.jsonl` part does not |
| 7, documented | `SessionProfileDocsTest` (`tests/test_session_profile_docs.py`); the section was also read | yes |

Clause 7: `SessionProfileDocsTest` checks seven terms in the "Unattended session permissions"
section of `docs/lifecycles.md`. Reading the section, it describes the profile, tuning from the
denied-calls list, the bypass opt-in, the merge-posture line, the dedicated OS user and the
#3647 redaction gap. No test asserts that wording beyond the seven terms.

### Clause 6, the part that fails

Probe: `loop.emit_attempt_outcome(wu, 1, "passed", {"cost_usd": 0.1, "permission_denials":
["Bash(curl)"]})`. The returned payload has no `permission_denials` key. `emit_attempt_outcome`
copies a fixed list of usage fields and no call site passes the denials through `extras`. A search
of `specfuse/` for `permission_denials` finds the two envelope parsers and nothing downstream.
`DenialsReachEventsTest` asserts `usage["permission_denials"]` on `dispatch()`'s return, which is
true, and never reaches an event. The work unit's criterion 3 was worded as "yields an attempt
usage containing `Bash(curl)`", shorter than the clause, and the test followed it.

### Mutation probe

One text substitution each in a copy of the tree, then the eight profile and merge-posture
modules (61 tests).

| Substitution | Result |
|---|---|
| `--permission-mode` value replaced | caught |
| `--setting-sources project` to `user` | caught |
| gate rule `Bash(<cmd>:*)` to `Bash(<cmd>)` | caught |
| `permissions.allow` entries may be `str` or `int` | **survives** (proof gap, clause 2) |
| environment not restored after a run | caught |
| bypass accepted without a rationale | caught |
| unknown `permission_mode` not reported by validation | caught |
| denial label uses the whole command, not its first word | caught |
| denied calls sorted by label instead of by count | survives; the clause asks for a count, not an order, so not a gap |
| a 404 on branch protection read as unreadable | caught |
| a failed read no longer yields "unknown" | caught |
| posture read when automerge is on | caught |
| `unsandboxed: true` keeps the profile's mode flag | caught |
| judge argv without the profile | caught |
| gate oracle rule replaced with another | caught |

## What the loop did NOT verify

- A real `claude` session honouring the flags. Every test asserts argv, or stubs the runner;
  none starts `claude`. `PLAN.md` decision 1 records the one live probe, on Claude Code 2.1.346 on
  2026-12-22: an explicit `dontAsk` overrode the user's `bypassPermissions`, denials were non-fatal
  and listed in `permission_denials`, and `--setting-sources project` kept authentication working.
  Nothing re-ran it, and a later Claude Code release could change any of the three.
- A real `gh api` read of a protected branch. `PostureReadTest` and `RunReportsPostureTest` feed
  stub runner output shaped like `gh api` responses. The real shapes of `branches/<b>/protection`
  and `rules/branches/<b>` for a ruleset, a classic rule, a bypass actor or an org-level rule were
  not observed, and neither was the 403 a token without admin read gets.
- The envelope's real `permission_denials` entry. The parsers were tested on entries shaped like
  the one in `PLAN.md`'s probe, not on a live envelope from a driver dispatch.
- The `PLAN.md` post-merge checklist, none of which can be observed before merge:
  - a real scheduled `specfuse-agent` run on a host whose user default is `bypassPermissions`
    shows `session profile: dontAsk` and lists a denied call;
  - an agent run that advances a feature shows the profile flags on the driver's sessions, and a
    hand-run `specfuse run` on the same checkout does not;
  - the merge-posture preflight against this repository and a consumer whose default branch has no
    pull-request rule.
- That the packaged allow list is enough for a real unattended run. It was not run against a bug,
  triage or findings session; a first run may deny a call the sessions need, which is what the
  denied-calls list is for.
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All changed or added; one changelog entry each, tracing to `FEAT-LOOP-2026-0259` and citing #3642
(#3643 for the merge posture).

1. Agent sessions run under `dontAsk` with `--setting-sources project` and a project profile: they
   no longer inherit personal permission settings (changed).
2. The packaged `agent-settings.json.example` and the optional `.specfuse/agent-settings.json`
   (added).
3. `rules.sessions.permission_mode` and `rules.sessions.bypass_rationale`, the `session_profile`
   event, and the two `validate_agent_policy` errors (added).
4. The `denied tool calls:` section of the run summary (added).
5. The `merge posture:` line of the run summary (added).
6. The feature driver an agent run launches applies the profile, with the gate's own
   `feature_oracle` allowed (changed).

**Upgrade effect to read before release.** Item 1 changes the default for every scheduled agent
run: a session that relied on a personal allow rule, a personal `bypassPermissions` default or a
tool the packaged list does not allow is denied and the run carries on. The first run on a host
may show a long denied-calls list. The operator chose this in `PLAN.md` (decision A). Item 6's
denial counts will not appear in `events.jsonl` until the follow-up lands.

No separate acknowledgment of this final list is recorded.

## Cost analysis

Actuals are `attempt_outcome.cost_usd` summed per unit from `events.jsonl`.

| Unit | Planned USD | Actual USD | Attempts |
|---|---|---|---|
| T01 | 5.00 | 0.27 | 1 |
| T02 | 4.00 | 0.31 | 1 |
| T03 | 4.00 | 0.38 | 1 |
| T04 | 4.00 | 0.34 | 1 |
| T05 | 4.00 | 0.31 | 1 |
| T06 | 5.00 | 0.51 | 3 events (0.24 and 0.14 refused `produces_not_in_diff`, 0.12 passed) |
| T07 | 2.50 | 0.22 | 1 |
| G1-CLOSE | 5.00 | not yet recorded | 1 |
| **Total** | **33.50** | **2.35 before the close and judge** | |

The unit plans add up to 33.50, not the 32.50 `PLAN.md` carries in `planned_cost_usd`; the
difference is 1.00 and was not explained anywhere in the feature folder. The implementation units
used 2.35 of 28.50 planned. The gate budget is 44.00. `events.jsonl` has nine `attempt_outcome`
events; each unit's frontmatter `cost_usd` matches its events except T06, whose frontmatter holds
only the passing attempt (0.12).

### Failure-class breakdown

| Class | Count | What happened |
|---|---|---|
| `produces_not_in_diff` | 2 | T06 attempts 1 and 2: the declared `specfuse/agent/driver_invoke.py` was not in the squash diff, a `deterministic_refusal_repeat` human escalation at 04:52. After a re-arm the unit passed on its next attempt (0.12) |
| broad-run `tests` and `coverage` and `sync-scaffold-bats` | 1 | 05:06 run: `tests` failed (`failures=6`), with `coverage` and `sync-scaffold-bats` also red. The 05:32 run was ok with no failing gate. The cause is not recorded in the events |

Halts that were not failures: the terminal judge-editing stop over the unit-produced judge paths
(05:32 and 06:11), cleared by the operator's `judge_edit_acknowledged`, and five
`driver_restart_required` staleness notices, none of which halted the run.
