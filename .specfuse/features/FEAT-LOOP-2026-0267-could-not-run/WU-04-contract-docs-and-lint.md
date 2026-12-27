---
id: FEAT-LOOP-2026-0267/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
effort: medium
produces:
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - tests/test_could_not_run_docs.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-26T21:10:56.978277+00:00
duration_seconds: 78.957
cost_usd: 0.185512
input_tokens: 20
output_tokens: 3489
---

# T04 — document the outcome, the classes and the markers

**Objective.** The attempt-outcome contract and the verification docs say what `could_not_run`,
`sandbox`, `environment` and `defaults.environment_markers` mean, so consumers and the orchestrator
(#3869) read one definition.

**Context.** `FEAT-LOOP-2026-0267/T04`; `GATE-01.md` clause 5; PLAN.md decisions 1–4 and 7.
`docs/methodology.md` holds the outcome table bound to the emitter by
`tests/test_attempt_outcome_contract.py` ("Extending it … requires … an update here in the same
commit"); add the row if T01 did not, and a short paragraph defining the two classes as "not the
code's fault", the marker catalogue, `environment_markers`, and that a close lists a gate that could
not run under "What the loop did NOT verify" (no `met_locally`). Find where `verification.yml`'s
`defaults` keys are documented for consumers (for example `fail_fast_deliverables`) and document
`environment_markers` there too; add that file to `produces:`. The packaged copy under
`specfuse/loop/data/docs/` is synced by `scripts/sync-scaffold.sh`.

**Acceptance criteria.**

1. Red first: `tests/test_could_not_run_docs.py` (new) fails on HEAD; it asserts the methodology doc
   names `could_not_run`, `sandbox`, `environment` and `environment_markers`, and the defaults doc
   names `environment_markers`.
2. Canonical and packaged copies are identical after the sync script.
3. `python3 -m unittest tests.test_could_not_run_docs tests.test_attempt_outcome_contract
   tests.test_could_not_run -b` passes, and so do the scaffold-docs parity modules.

**Do not touch.** Code under `specfuse/loop/` other than packaged data copies.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 3.

**Escalation triggers.** None expected.
