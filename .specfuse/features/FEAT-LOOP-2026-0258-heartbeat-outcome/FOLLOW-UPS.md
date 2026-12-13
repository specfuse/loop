<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0258

Proof gaps with correct code (`GATE-01.md`, "How a mutation probe counts").

### No test fails when a tick that finished at its start instant counts as unfinished (clause 3)

**Tracked as #3759.**

**Criterion (verbatim).** "it fires when `lastFinishedAt` is earlier than `lastStartedAt` (or empty
while `lastStartedAt` is set)"

**Evidence.** In a copy of the tree, replacing `finished >= started` with `finished > started` in
`_is_stuck` leaves `tests.test_heartbeat_outcome` and `tests.test_lint_monitoring_heartbeat_keys`
passing (exit 0). The unmodified code treats equal times as finished.

**Re-run condition.** A `StuckTickTest` case with `lastFinishedAt` equal to `lastStartedAt` and a
later firing due asserts no finding, and fails under that substitution.

### No test fails when a success exactly `success_within` old files a finding (clause 4)

**Tracked as #3760.**

**Criterion (verbatim).** "fires when `lastSucceededAt` is older than `success_within` before the
event's time"

**Evidence.** In a copy of the tree, replacing `event_time - succeeded > timedelta` with
`event_time - succeeded >= timedelta` leaves the same two modules passing (exit 0). The unmodified
code uses the strict comparison.

**Re-run condition.** A `NoRecentSuccessTest` case with `lastSucceededAt` exactly `success_within`
before the event asserts no finding, and fails under that substitution.
