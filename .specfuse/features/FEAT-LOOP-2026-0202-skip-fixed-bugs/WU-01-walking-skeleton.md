---
id: FEAT-LOOP-2026-0202/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.50
produces:
  - specfuse/agent/providers/bugs.py
  - tests/test_bug_lane_skip_fixed.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-22T15:17:19.665359+00:00
duration_seconds: 83.792
cost_usd: 0.280567
input_tokens: 18
output_tokens: 7153
---

# T01 — walking skeleton: a bug whose fix merged starts no session and escalates once

**Objective.** Before `BugsProvider.execute` starts a `/fix-bug` session, read the issue's timeline;
when a merged PR in the same repository cross-references it after its latest `triage:bug`
labelling, start no session and return an escalation naming the PR. This makes the gate's oracle,
`tests/test_bug_lane_skip_fixed.py`, exist and pass. Tracer bullet: `skip_labels` (T02) may be
absent.

**Context.** `FEAT-LOOP-2026-0202/T01`; `GATE-01.md` clauses 1–3; PLAN.md decisions 1–2; issue
#3772. Surfaces in `specfuse/agent/providers/bugs.py`: `BugsProvider.execute` (before
`run_bug_lane`), `_has_open_pr`, the `EscalationPayload`/`ActionOutcome` construction used by
existing escalated outcomes (`target_issue=issue_number`). Timeline: `gh api
repos/{repo}/issues/{n}/timeline --paginate` through `self._runner` (the same runner shape the
provider uses for other `gh` calls); events of interest: `event == "cross-referenced"` with
`source.issue.pull_request.merged_at` set and `source.issue.repository.full_name == repo`, and
`event == "labeled"` with `label.name == BUG_LABEL` (`specfuse.loop.triage`) and `created_at`.
Cache the parsed result per issue number on the provider instance. Use the provider's `_report`
for the "could not check" line.

**Acceptance criteria.**

1. Red first: `tests/test_bug_lane_skip_fixed.py` (new) fails on HEAD. Classes:
   `MergedFixEscalatesTest`, `NotAFixTest`, `TimelineUnreadableTest`, `TimelineCachedTest`.
2. `MergedFixEscalatesTest`: a timeline with `triage:bug` labelled on 2026-11-01 and a merged
   same-repo PR #77 merged 2026-11-05 yields `STATUS_ESCALATED`, `target_issue` the issue, a reason
   containing `#77` and `2026-11-05`, zero spend, and the stub records no `claude` invocation; the
   same with no `labeled` event at all also escalates.
3. `NotAFixTest`: each of — an open PR, a closed-unmerged PR, an issue (no `pull_request`), a PR
   from another repository, a PR merged 2026-10-30 (before the labelling) — dispatches the session
   as today.
4. `TimelineUnreadableTest` and `TimelineCachedTest`: a failing timeline call dispatches the session
   and reports one line containing `could not`; two `execute` calls (or `advertise` then
   `execute`) for one issue make one timeline call.
5. `python3 -m unittest tests.test_bug_lane_skip_fixed -b` passes, and so do, by name:
   `tests.test_agent_provider_bugs`, `tests.test_bug_lane_run`, `tests.test_bug_lane_superseded`,
   `tests.test_bug_lane_guardrails`, `tests.test_bug_lane_spend`, `tests.test_bug_lane_min_severity`,
   `tests.test_agent_run`.

**Do not touch.** `agent_policy.py`, the triage provider and `run.py` (T02); `run_bug_lane`'s own
superseded-PR handling (#3447).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If existing bug-provider tests use a stub runner that fails on an
unexpected `gh api …/timeline` call, make the new call tolerate it as "could not check" (clause 2)
rather than editing those tests; if that changes what they assert, block and name the test.
