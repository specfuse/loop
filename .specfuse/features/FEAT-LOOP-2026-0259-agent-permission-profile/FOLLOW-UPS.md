<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0259

### A dispatch's `permission_denials` never reach `events.jsonl` (clause 6)

**Tracked as #3817.**

**Criterion (verbatim).** "a dispatch's `permission_denials` reach its attempt's usage in
`events.jsonl`"

**Evidence.** `dispatch()` returns a usage dict carrying `permission_denials` (labels), and the
driver's attempt loop merges it into `attempt_record` (`attempt_record.update(usage)`). The event
is then built by `emit_attempt_outcome`, which copies a fixed list of keys from that usage
(`cost_usd`, token counts, durations) and reads nothing else; `permission_denials` is not among
them and no caller passes it in `extras`. Probe: `emit_attempt_outcome(wu, 1, "passed",
{"cost_usd": 0.1, "permission_denials": ["Bash(curl)"]})` returns a payload whose keys are
`agent_blocked_reason`, `agent_seconds`, `agent_status`, `attempt`, the two cache token counts,
`cost_usd`, `duration_seconds`, `effort`, `failing_tests`, `failure_class`, `failure_excerpt`,
`failure_signature`, `files_touched`, `input_tokens`, `model`, `outcome`, `output_tokens`,
`re_arm_count`, `verify_seconds`; the string `permission_denials` is absent. Searching
`specfuse/` for `permission_denials` finds only the two envelope parsers. `DenialsReachEventsTest`
asserts `usage["permission_denials"]` on the value `dispatch()` returns and never builds an event,
so it passes while the clause fails. `WU-06` named this in its body ("the attempt's `events.jsonl`
payload").

**Re-run condition.** `emit_attempt_outcome` (or its callers) carries `permission_denials` into
the `attempt_outcome` payload when the usage has it, with no key added for a run without a
profile, and `DenialsReachEventsTest` reads the event the driver writes. The event schema
accepts the key.

### `DenialsReachEventsTest` stops at `dispatch()`'s return value (clause 6)

**Tracked as #3818.**

**Criterion (verbatim).** "a dispatch's `permission_denials` reach its attempt's usage in
`events.jsonl`"

**Evidence.** A proof gap, recorded apart from the code defect above because it explains why the
gate stayed green: the test never builds an event, so a driver that drops the field passes it.
Probe: the unmodified code drops the field and `tests.test_session_profile_driver` exits 0.

**Re-run condition.** The test asserts on an `attempt_outcome` event built from a dispatched
usage, and fails against the code as it stands today.

### No test fails when `permissions.allow` accepts a non-string entry (clause 2)

**Tracked as #3819.**

**Criterion (verbatim).** "A profile file that is not valid JSON, or whose `permissions.allow` is
not a list of strings, stops the run before any item with an error naming the file."

**Evidence.** In a copy of the tree, replacing `isinstance(x, str) for x in allow` with
`isinstance(x, (str, int)) for x in allow` in `session_profile._load_settings` leaves the eight
profile and merge-posture test modules passing (61 tests, exit 0). `MalformedProfileTest` only
feeds `"allow": "Read"` (a string, not a list). The unmodified code rejects a list holding a
number; this is a proof gap with correct code.

**Re-run condition.** A `MalformedProfileTest` case with `"allow": ["Read", 1]` expects the
`SessionProfileError` naming the file, and fails under that substitution.

## Resolution

All three entries above were fixed in commit `30dc2024` before the re-close of gate 1 and re-measured
there: `emit_attempt_outcome` carries `permission_denials` (#3817),
`DenialsReachEventsTest.test_denials_reach_the_attempt_outcome_event` builds the event (#3818), and
`MalformedProfileTest` feeds `"allow": ["Read", 1]` (#3819). The issues stay as the record.
