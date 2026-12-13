---
id: FEAT-LOOP-2026-0258/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - .specfuse/rules/design-for-diagnosis.md
  - specfuse/loop/data/rules/design-for-diagnosis.md
  - docs/concepts/monitoring-schema.md
  - specfuse/loop/data/docs/concepts/monitoring-schema.md
  - .specfuse/monitoring.yml.example
  - specfuse/loop/data/monitoring.yml.example
  - tests/test_heartbeat_emission_contract.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.36.0
started_at: 2026-12-13T14:40:25.827504+00:00
duration_seconds: 42.953
cost_usd: 0.257315
input_tokens: 14
output_tokens: 5027
---

# T04 — document the outcome values and hold the contract in step

**Objective.** Document the four outcome values as an optional extension of the heartbeat
emission contract, and the new target keys and finding classes, so a consumer knows what to emit
and what each finding means; and make the contract test fail if the adapter and the rule drift.

**Context.** `FEAT-LOOP-2026-0258/T04`; `GATE-01.md` clause 6. The heartbeat contract is the
"Scheduled work emits one heartbeat event per firing" section of
`.specfuse/rules/design-for-diagnosis.md`; `tests/test_heartbeat_emission_contract.py` already
holds the event and property names in step with the adapter's constants. Each edited file has a
packaged copy under `specfuse/loop/data/` that must stay identical (the scaffold-data sync test
checks it). The rules file is a judge-path surface: the terminal judge-editing stop halts the
close on it, by design (PLAN.md decision 4). This unit edits existing files.

**Acceptance criteria.**

1. Red first: a new test in `tests/test_heartbeat_emission_contract.py` asserting that each of the
   adapter's four outcome property constants appears in the rule's heartbeat section fails on
   HEAD.
2. The rule (both copies) says: the four values may be carried on `ScheduleHeartbeat`; each is
   the value from before the tick that logs the event, so outcome findings lag the job by one
   tick; empty means unknown, never zero; an event without them is judged as before.
3. `monitoring-schema.md` (both copies): the `heartbeat` target row lists `ingestion_lag`,
   `max_consecutive_failures` and `success_within` with their defaults, and the three finding
   classes with one line each (what fires it, that `no-recent-success` is off by default).
4. `monitoring.yml.example` (both copies) shows one heartbeat target using the new keys, and
   `specfuse.loop.lint_monitoring` reports it clean.
5. The contract test and the scaffold-data sync test pass:
   `python3 -m unittest tests.test_heartbeat_emission_contract tests.test_scaffold_data_in_sync -b`.

**Do not touch.** The adapter and the lint (T01–T03); any other rule section.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 5.

**Escalation triggers.** If the packaged copies differ from the scaffold copies before this unit
edits them, block: reconciling them is not this unit's work.
