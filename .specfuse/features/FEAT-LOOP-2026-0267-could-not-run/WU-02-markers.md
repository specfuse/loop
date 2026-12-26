---
id: FEAT-LOOP-2026-0267/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 6.00
effort: high
produces:
  - specfuse/loop/loop.py
  - tests/test_could_not_run.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T21:00:24.958618+00:00
duration_seconds: 96.413
cost_usd: 0.380161
input_tokens: 26
output_tokens: 10944
---

# T02 — the marker catalogue, project markers, and the evidence on the event

**Objective.** The classifier recognises the generic sandbox and environment refusals, applies a
project's own markers, and records on the event what a re-arm needs as evidence.

**Context.** `FEAT-LOOP-2026-0267/T02`; `GATE-01.md` clauses 1 and 4; PLAN.md decisions 2, 3 and 5.
Builds on T01's classifier in `specfuse/loop/loop.py`. Project markers live in
`.specfuse/verification.yml` under `defaults.environment_markers:` (a list of `{pattern, class}`);
read them the way `resolve_fail_fast_deliverables` reads `defaults`, and refuse a malformed entry
with a `ValueError` naming it, as `resolve_max_attempts` does. Markers are checked only on a gate
that failed, project markers before the built-in ones. The gate's command is the one the gate set
declares for the failing gate; the `output` is the first line that matched, trimmed to one line
(the front-matter parser that a re-arm entry goes through has no block scalars).

**Acceptance criteria.**

1. Red first: new classes in `tests/test_could_not_run.py` fail on HEAD: `CatalogueTest`,
   `ProjectMarkerTest`, `EvidenceTest`.
2. `CatalogueTest`: each built-in marker in `GATE-01.md` clause 4 yields `could_not_run` with its
   class; near-misses stay `failed` (a test named `test_bind`, "permission denied" in an assertion
   message about a user role, a refused connection to a non-local host).
3. `ProjectMarkerTest`: a declared `{pattern: "pool exhausted: could not reach db", class:
   environment}` classifies a failing gate as `environment`; a project marker wins over a built-in
   one on the same output; a malformed entry raises naming the entry; no key behaves as before.
4. `EvidenceTest`: the `could_not_run` event payload carries `gate`, `command`, `marker` and a
   one-line `output`.
5. `python3 -m unittest tests.test_could_not_run -b` passes, and so does
   `tests.test_attempt_outcome_contract`.

**Do not touch.** The broad run (T03); docs (T04).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** A built-in marker that also matches a common ordinary failure in this
repository's own suite output: narrow it and say which.
