---
id: FEAT-LOOP-2026-0202/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/loop/agent_policy.py
  - specfuse/agent/providers/bugs.py
  - specfuse/agent/providers/triage.py
  - specfuse/agent/run.py
  - .specfuse/agent-policy.yml.example
  - docs/lifecycles.md
  - tests/test_bug_lane_skip_labels.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T15:18:43.992632+00:00
duration_seconds: 69.154
cost_usd: 0.330648
input_tokens: 26
output_tokens: 8397
---

# T02 — `rules.bugs.skip_labels`: issues marked fixed-awaiting-verification stay out of the lane

**Objective.** A repository names the labels that mean "fixed, awaiting verification"; the bug
lane, triage's intake and the run summary's re-run list all skip issues carrying one, and the
docs say which issues the lane skips.

**Context.** `FEAT-LOOP-2026-0202/T02`; `GATE-01.md` clauses 4–5; PLAN.md decision 3; issue #3447
point 3. Surfaces: `_check_rules_bugs` in `specfuse/loop/agent_policy.py` (validation: a list of
non-empty strings; absent is fine) and a `resolve_skip_labels(path) -> frozenset` beside
`resolve_min_severity`; `BugsProvider.advertise` (skip beside the severity floor, reported as
`bug #N skipped — labelled <label>`); `TriageProvider.advertise` in
`specfuse/agent/providers/triage.py` (rows carrying a skip label get no item; check what labels
`list_untriaged` rows carry); `run.py`'s `newly_triaged` computation (leave skip-labelled numbers
out). `.specfuse/agent-policy.yml.example`: a commented `skip_labels` example under
`rules.bugs`. `docs/lifecycles.md`, bug-lane section: one short paragraph listing what the lane
skips (human-owned labels, an open PR, below the severity floor, `skip_labels`, a merged fix since
triage — the last escalates once).

**Acceptance criteria.**

1. Red first: `tests/test_bug_lane_skip_labels.py` (new) fails on HEAD. Classes:
   `SkipLabelsValidationTest`, `BugsAdvertiseSkipTest`, `TriageIntakeSkipTest`,
   `SummarySkipTest`, `DocsTest`.
2. `SkipLabelsValidationTest`: `["status:resolved"]` and an absent key yield no finding; `"x"`,
   `[1]`, `[""]` each yield an `ERROR:` naming `rules.bugs.skip_labels`; this repository's policy
   and the example still validate clean. `BugsAdvertiseSkipTest`: a `bug` issue labelled
   `status:resolved` is not advertised and the reported line is exactly `bug #N skipped — labelled
   status:resolved`; without the key it is advertised.
3. `TriageIntakeSkipTest` and `SummarySkipTest`: an untriaged issue carrying a skip label gets no
   triage item; an issue newly triaged `bug` during the run and carrying a skip label is absent from
   `RunSummary.newly_triaged_bugs_undispatched`.
4. `DocsTest`: the example file mentions `skip_labels` and `docs/lifecycles.md` mentions
   `skip_labels` and a merged fix.
5. `python3 -m unittest tests.test_bug_lane_skip_labels tests.test_bug_lane_skip_fixed -b`
   passes, and so do, by name: `tests.test_agent_provider_bugs`, `tests.test_agent_provider_triage`,
   `tests.test_triage`, `tests.test_agent_run`, `tests.test_agent_policy_schema`,
   `tests.test_bug_lane_policy_contract`, `tests.test_bug_lane_min_severity`.

**Do not touch.** The merged-fix check (T01); triage classification itself.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If `list_untriaged` rows carry no labels, add them to the row (it reads
`gh issue list --json`) only if that is a field addition; if it changes the query, block and say so.
