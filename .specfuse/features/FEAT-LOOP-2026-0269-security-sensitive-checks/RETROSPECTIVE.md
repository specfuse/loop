<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Retrospective — FEAT-LOOP-2026-0269, a check marked security-sensitive files a minimal issue and is never fixed or merged automatically

## Gate 1

## Verdict

`met` (advisory; the judge settles it). All eight clauses hold on the current tree: each has a test
class that asserts it, no skip survives in the six test modules, and no probe or reading showed the
code contradicting a clause. The mutation probes found seven surviving substitutions (six follow-ups) with correct code (a
substitution that breaks the clause wording while every test stays green). `GATE-01.md` says a gap
like that is a follow-up and does not by itself make the verdict `not_met`, so they are in
`FOLLOW-UPS.md` and the verdict stays `met`.

## Measurements

Run in this close, fresh, unless a line says otherwise. The mutated copy of the tree and the probe
script lived under `$TMPDIR`; no source or test file in the checkout was edited, and this session ran
no git command that writes. The head commit `0d5afe9d` was read from `.git/`; the working tree
differs from it only by this close's own files (this folder's bookkeeping, `changelog.d/FEAT-LOOP-2026-0269-…md`).

carried forward: 0 criteria, re-measured: 20

`GATE-01-CRITERIA.md` carries twenty criteria (T01#1 to T05#3), all `unverified` when the close began
and none carried from an earlier attempt. The "red first" criteria ask that a test fail on the old
tree; this session did not run the old tree, so those stay `unverified`. The rest are covered by the
runs below.

### feature_oracle: PASS

`python3 -m unittest tests.test_security_sensitive_oracle -v -b`: exit 0, `Ran 3 tests`, `OK`, no
skips (`test_filed_issue_is_minimal_labelled_and_not_fixed`, `test_public_repository_is_refused`,
`test_dry_run_listing_prints_no_row_contents`).

### Other oracles

| Command | Result |
|---|---|
| `python3 -m unittest tests.test_security_sensitive_oracle tests.test_security_sensitive_fix_path tests.test_security_sensitive_diagnosis tests.test_security_sensitive_filing tests.test_security_sensitive_docs tests.test_lint_monitoring_sensitivity -v -b` | exit 0, `Ran 56 tests`, `OK` |
| `python3 -m unittest tests.test_monitor_cli tests.test_monitor_one_issue_per_fingerprint tests.test_agent_provider_bugs tests.test_agent_provider_findings_autofix tests.test_agent_provider_findings_diagnose tests.test_autofix_run tests.test_autofix_predicate tests.test_label_registry tests.test_label_registry_covers_consumers tests.test_lint_monitoring tests.test_rediagnose_on_reopen tests.test_fingerprint tests.test_bug_lane_skip_labels -b` (the neighbours T01 to T04 name) | exit 0, `Ran 208 tests`, `OK` |
| `python3 -m unittest tests.test_agent_findings_seam tests.test_monitor_finding_context_end_to_end tests.test_monitor_finding_meta tests.test_monitor_title_cap -b` (the existing tests of the unchanged title and body path) | exit 0, `Ran 45 tests`, `OK` |
| `grep -n "unittest.skip\|skipIf\|skipUnless\|self.skipTest\|@skip\|expectedFailure"` over `tests/test_security_sensitive_*.py` and `tests/test_lint_monitoring_sensitivity.py` | no match |
| `python3 .specfuse/scripts/lint_plan.py <feature dir>` (the `plannext` gate set's `plan-lint`) | exit 0, "structurally valid" |
| `python3 -m specfuse.loop.changelog_fragments check` after the entry below | exit 0 |

The full suite, coverage, the bats suites and the other `tier: broad` gates were not run by this
session. The driver's broad run (`GATE-01.md` `broad_run`, `events.jsonl` `broad_run_result`, 22:12
UTC) reports `ok: true` with no failing gate; it ran 1336.9 seconds.

### Per clause

| Clause | Test class that proves it | Held |
|---|---|---|
| 1, additive key | `SensitivityKeyTest` in `tests/test_lint_monitoring_sensitivity.py` (`test_security_lints_clean_on_invariant_and_dlq`, `test_unknown_value_names_allowed_set`, `test_non_string_names_allowed_set`, `test_absent_key_lints_clean`, `test_example_still_lints_clean`); the unchanged render path by the 45 existing tests above and `SecurityLabelTest.test_a_non_sensitive_update_adds_no_label` / `PublicRepoRefusedTest.test_non_sensitive_findings_make_no_visibility_read` | yes. `security` lints clean on an `invariant` and a `dlq` check; `secret` and `1` are one finding per check naming `['security']`; no key lints as before. The "byte-identical title and body" half has no test that compares before and after: the diff shows the sensitive branch guarded by `artifact.sensitivity == SECURITY` with the old lines untouched, and the existing render tests stay green. Gap (follow-up 1). |
| 2, minimal issue | `SensitiveFindingEndToEndTest` (`test_filed_issue_is_minimal_labelled_and_not_fixed`, `test_dry_run_listing_prints_no_row_contents`); `ReportFieldsTest` (`test_only_named_context_entries_appear_redacted`, `test_a_named_key_the_artifact_lacks_is_left_out`, `test_without_report_fields_no_context_entry_appears`) | yes. The filed title and body hold the component, `invariant`, `checks[0]`, the fingerprint and the marker, and none of the row text, signature, context value or failure class; only the named `report_fields` entries appear, redacted, and a missing name is left out; the dry-run listing prints no row contents. Gaps (follow-up 2): the target line, `Instances`, the absence of `Where` in the title and the order of `report_fields` are not pinned. |
| 3, never fixed or merged | `AutofixRefusedTest` (`decide(sensitive=True)` for both dials, marker alone, config alone, unreadable config with marker, check-type resolver); `ProviderRefusalReportedTest`; `BugLaneRefusedTest`; `SensitiveFindingEndToEndTest.test_filed_issue_is_minimal_labelled_and_not_fixed` (the invoker is never built) | yes. `DECLINE` / `security_sensitive` whether sensitivity comes from the marker or the config; the autofix provider advertises nothing and reports one line naming `#7`, `checks[1]` and the reason; the bug lane skips an issue labelled both `monitoring-finding` and `security` and reports it, while a `security` label alone still advertises. |
| 4, diagnosis gated | `AutoDiagnosisOffTest`; `RediagnoseRefusedTest` | yes. Under `auto`, first diagnosis and a reopen are not advertised unless `allow_diagnosis` is the boolean `true` on every matching sensitive check (`"true"` and one unpermitted check keep it off); `rediagnose` under `auto` or `manual` gives one comment naming `allow_diagnosis`, removes the label, starts no session; with permission `run_claude` is called once. |
| 5, label | `SecurityLabelTest` (`test_security_label_is_in_the_registry`, `test_label_failure_files_nothing_and_is_a_filing_error`, `test_component_label_failure_still_files`, `test_an_update_adds_the_label_in_the_body_edit`, `test_a_reopen_adds_the_label_in_the_body_edit`, `test_a_non_sensitive_update_adds_no_label`); `SensitiveFindingEndToEndTest` (`gh label create security` and `--label security`) | yes. Create, update and reopen carry `--add-label security` in the body edit; a `security` that cannot be created files nothing and the run reports `filing errored`, with the watermark held; a component label that cannot be created still files. |
| 6, public repository | `PublicRepoRefusedTest`; `SensitiveFindingEndToEndTest.test_public_repository_is_refused` | yes. `PUBLIC`, a failed read, unparseable output and a missing field each file nothing, exit 1, print one `not filed` line naming the component, `checks[0]` and the cause, and leave the watermark written; `allow_public_repo: true` files without a visibility read; a non-sensitive finding makes no read. Gaps (follow-up 3): `INTERNAL`, and one read per run for several findings, are not pinned. |
| 7, companion keys' lint | `CompanionKeysTest` | yes. Each key without `sensitivity: security` is one finding naming it; bad `report_fields` (not a list, empty or non-string items) and non-boolean flags are findings; an empty list is allowed; all four keys together lint clean. |
| 8, docs | `SecuritySensitiveDocsTest` in `tests/test_security_sensitive_docs.py` | yes. The schema, finding-to-fix and runners docs name the keys and guarantees, the example parses, lints and carries a sensitive check, and the packaged copies are byte-identical. The edit-history limit is in `monitoring-to-fix.md` (read; the test pins the key names and the sensitive variant, not that sentence). Gap (follow-up 4). |

No `unittest.skip`, `skipIf`, `skipUnless` or `expectedFailure` survives in `tests/test_security_sensitive_*.py`
or `tests/test_lint_monitoring_sensitivity.py`.

### Flag-scope table: the test that asserts each "yes" row

| Code path | Test that asserts it |
|---|---|
| `issues._render_title` / `_render_body` (create, update, reopen) | `SensitiveFindingEndToEndTest.test_filed_issue_is_minimal_labelled_and_not_fixed` (create); `SecurityLabelTest._existing` renders a sensitive body for the update and reopen cases, but asserts the label, not the body. The updated body's content is not asserted separately (follow-up 2) |
| `issues.record_finding` labels (create and edit) | `SecurityLabelTest.test_an_update_adds_the_label_in_the_body_edit`, `test_a_reopen_adds_the_label_in_the_body_edit`; create by the end-to-end test |
| `cli.run_cycle` filing, rollup entry title | filing: `PublicRepoRefusedTest`, `SecurityLabelTest.test_label_failure_files_nothing_and_is_a_filing_error`. **Rollup entry title: no test** (follow-up 5; the code passes the stamped artifact to `_render_title`, read at `cli.py` "title": `_render_title(artifact)`) |
| `cli._describe` (dry-run listing) | `SensitiveFindingEndToEndTest.test_dry_run_listing_prints_no_row_contents` |
| `autofix.decide` / `autofix_run.run_autofix` | `AutofixRefusedTest` |
| `findings_autofix.py` advertise | `ProviderRefusalReportedTest` |
| `bugs.py` advertise | `BugLaneRefusedTest` |
| `findings_diagnose.py` advertise / execute | `AutoDiagnosisOffTest`; `RediagnoseRefusedTest` |

The "no" rows: `fingerprint.fingerprint_artifact` builds its payload from four named fields and
`target_coordinates`, none of which the key adds to (read; no test sets the key and compares
fingerprints, follow-up 6), and the reopen comment, the quiet annotation, `/diagnose-issue` and the
adapters were not edited (`git diff` of the gate touches none of them).

### Mutation probe

One text substitution each in a copy of the tree (`specfuse/`, `tests/`, `docs/`, the example), then
the six modules (56 tests). The unmodified copy was green first (exit 0). Each run was capped at 90
seconds; none hung. Substitutions that did not match the source text were fixed and re-run.

| Substitution | Result |
|---|---|
| sensitive branch of `_render_title` disabled | caught |
| title fingerprint `[:12]` changed to `[:8]` | caught |
| body drops the `**Target:**` line | **survives (gap, follow-up 2)** |
| body drops the `**Check:**` position line | caught |
| body drops the sensitivity marker | caught |
| body renders every context entry, not `report_fields` | caught |
| `report_fields` entries sorted, not in the named order | **survives (gap, follow-up 2)** |
| body also renders `Instances` | **survives (gap, follow-up 2)** |
| title takes the `Where` entry | **survives (gap, follow-up 2)** |
| create path adds no `security` label | caught |
| edit path drops `--add-label` | caught |
| `_describe` takes the non-sensitive branch | caught |
| `INTERNAL` treated as public | **survives (gap, follow-up 3)** |
| `PRIVATE` treated as public | caught |
| empty visibility treated as private | caught |
| refusal does not set the exit code | caught |
| visibility read once per finding (cache off) | **survives (gap, follow-up 3)** |
| `allow_public_repo` ignored | caught |
| dry run reads visibility | caught |
| `decide` declines only when the dial is `off` | caught |
| `run_autofix` reads the marker only, or the config only | caught, caught |
| bug lane needs only the `security` label | caught |
| bug lane refusal not reported | caught |
| autofix provider refusal not reported | caught |
| `allow_diagnosis` accepts a truthy string | caught |
| `all()` replaced by `any()` over matching checks | caught |
| `rediagnose` label not removed | caught |
| diagnosis refusal not reported under `auto` | caught |
| diagnose provider never refuses | caught |
| refusal comment omits `allow_diagnosis` | caught |
| resolver ignores the marker, or ignores the config | caught, caught |
| lint accepts a companion key without `sensitivity` | caught |
| lint accepts an empty `report_fields` item | caught |
| lint accepts a non-boolean flag | caught |
| lint accepts any string for `sensitivity` | caught |
| `security` removed from `LABEL_REGISTRY` | caught |
| rollup entry title built from the non-sensitive artifact | **survives (gap, follow-up 5)** |

Thirty-nine substitutions, no control (the baseline run stood in for it): thirty-two caught, seven survive as
gaps. For every survivor the unmodified code is correct: each was read against `issues.py` / `cli.py`
and the clause wording. A seventh candidate, "fingerprint includes the sensitivity", was not run (the
fingerprint function names its fields; follow-up 6).

## What the loop did NOT verify

- **A real `gh repo view --json visibility` read** (`PLAN.md`'s post-merge checklist). Every test
  answers it from a fake `gh`. The real command's JSON (`{"visibility": "PUBLIC"|"PRIVATE"|"INTERNAL"}`)
  was taken from the plan's decision 6, not observed; the code upper-cases the value and treats an
  absent one as unreadable.
- **A real filed issue on a private repository, and on a public one.** The post-merge checklist asks
  for both: a `sensitivity: security` invariant check that fires files one issue with the `security`
  label and no row contents on a private consumer repository, and, on a public one without
  `allow_public_repo`, prints the refusal line and files nothing. No test reaches GitHub, so the real
  `gh label create`, `gh issue create --label security` and `gh issue edit --add-label` were not run,
  nor was the real `gh` exit code on a repository the token cannot see.
- **A real `specfuse agent run` over a sensitive finding.** The checklist expects no diagnosis or
  autofix from the next run. The providers were exercised with fake runners and a patched config
  loader; `agent/run.py` passing `report=reporter` was read, and no run reached `default_providers`.
  That the real reporter prints the refusal lines was not observed.
- A real telemetry adapter producing a sensitive artifact. Every test uses a fake invariant adapter;
  `dlq` and the other adapters are covered by the lint only (clause 1), not by a filed issue.
- The body of an issue that was filed before the key was set, after the key is set: the docs state
  the edit-history limit, and no test or run checked GitHub's edit history.
- A check made sensitive after its issue was filed, through the agent providers' config resolution on
  a real `monitoring.yml` (`test_resolver_matches_on_check_type_only` covers the resolver with a
  built config).
- The red half of each "red first" criterion (see Measurements).
- The full broad tier in this session (see Measurements).

## Consumer-visible contract changes

All added; one changelog entry, `changelog.d/FEAT-LOOP-2026-0269-a-monitoring-check-can-set-sensitivity-s.md`,
written with `python3 -m specfuse.loop.changelog_fragments add`, tracing to `FEAT-LOOP-2026-0269` and citing #3920.

1. Four optional per-check keys in `monitoring.yml`: `sensitivity` (only value `security`),
   `report_fields`, `allow_diagnosis` and `allow_public_repo` (added). The three companion keys are
   rejected without `sensitivity: security`. Written in `docs/concepts/monitoring-schema.md`.
2. A sensitive finding's issue (added): a minimal title
   `<component>: security-sensitive <check type> finding <fingerprint[:12]>`, a body without row
   contents, failure class, signature or instances, a hidden `specfuse:finding-sensitivity=security`
   marker, the `security` label (created on first use, required for filing) and a changed dry-run
   listing line. Written in `monitoring-to-fix.md` and `monitoring-runners.md`.
3. Refusals, each reported (added): autofix `security_sensitive`, the bug lane skipping a
   `monitoring-finding` + `security` issue, automatic diagnosis off unless `allow_diagnosis: true`,
   a `rediagnose` label answered with one comment, and a public or unreadable-visibility repository
   refused (exit 1) unless `allow_public_repo: true`.

**Upgrade effect to read before release.** A check without the keys behaves as before, and
`security` is a new label the monitor creates only when a sensitive finding is filed. An operator who
already labels bugs `security` is unaffected (the bug lane refuses only when `monitoring-finding` is
also present). GitHub's edit history keeps the earlier body of an issue filed before its check was
made sensitive.

The operator's acknowledgment of this list is the driver's, not recorded here.

## Cost analysis

The five producing units cost $2.4420 against $17.50 planned for them; the feature's plan total is
$22.50 (`planned_cost_usd` in `PLAN.md`: the five units' $17.50 plus this close's $5.00), and the
gate's `cost_budget_usd` is $28.00. All five units passed on attempt 1, so no re-dispatch spend.

| Unit | Planned | Spent (`attempt_outcome.cost_usd`) | Attempts |
|---|---|---|---|
| T01 | $5.50 | $0.7436 | 1 |
| T02 | $3.50 | $0.4749 | 1 |
| T03 | $3.00 | $0.2627 | 1 |
| T04 | $3.50 | $0.6355 | 1 |
| T05 | $2.00 | $0.3253 | 1 |
| G1-CLOSE | $5.00 | not yet in `events.jsonl` | 1 (this one) |
| Total of the five units | $17.50 | $2.4420 | |

- Spend is 14.0% of the five units' plan, 10.9% of the feature's plan, and 8.7% of the gate budget.
  The plan over-allocated. `task_completed` carries the same figure per unit as `attempt_outcome`,
  so the two sums agree.
- The close's own cost is written to `events.jsonl` after this session ends, so it cannot be
  reconciled here. Against its $5.00 plan, the work this session did (reading the rules, six test
  modules and the diff, thirty-nine probe runs of six modules, the changelog entry) is small; the
  figure is not measured.
- What `events.jsonl` does not price: the broad run (22:12 UTC, 1336.9 seconds, `ok: true`) and the
  judge session, which has not run. It has 63 `gate_result` events; none is priced.
- Off-plan signal: none that blocks. Two `driver_staleness_detected` events (reason
  `driver_restart_required`, after T01 and T04) record that the units edited driver modules
  (`lint_monitoring.py`, `labels.py`); neither halted and no unit failed because of them. There is no
  `replan`, blocked unit or escalation event.

### Failure-class breakdown

No attempt failed: `events.jsonl` has five `attempt_outcome` events, all `passed` on attempt 1. The
one broad run was clean.

## Reflection for the next feature

The close found every clause covered and seven surviving substitutions where a test pins one case or a word rather than
the clause: the sensitive body's target, instances and `report_fields` order, the title's `Where`,
the `INTERNAL` and once-per-run visibility rules, and the rollup title. Each is small and listed in
`FOLLOW-UPS.md`; none needs a production change. FEAT-LOOP-2026-0270 (the `vulnerability` check type)
makes its checks sensitive by default, so it inherits these gaps and should close the first three.
