---
id: FEAT-LOOP-2026-0105/T07
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/loop/loop.py
  - specfuse/loop/progress.py
  - tests/test_parallel_dispatch_oracle.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-12-01T06:57:19.328166+00:00
duration_seconds: 923.533
cost_usd: 0.736544
input_tokens: 6
output_tokens: 1305
---

# T07 — the progress status names every running session; a batch records its saving

**Objective.** Turn Definition-of-done clause 8 green.

**Context.** `FEAT-LOOP-2026-0105/T07`; decision 1 in `PLAN.md` (the success measure needs a
recorded number to check later). `progress.py` tracks one unit at a time
(`begin_attempt`, `agent_session_started`, `agent_session_finished`, `clear_unit`) and Herdr
reads it (`herdr.py`). With a batch, several sessions run while the serial walk judges one.

- Extend `progress.py` additively so the status can name every running batched session
  (its WU id and start time) alongside the unit being judged. A run with no batch writes the
  same status as today, byte for byte.
- In `specfuse/loop/loop.py`, after a batch's last member is judged, write one `parallel_batch_finished` event:
  `members`, `outcomes` (`{wu_id: outcome}`), `wall_seconds` (batch launch to last member
  judged) and `sum_session_seconds` (the members' `agent_seconds`).
- Remove the `unittest.skip` on `TestObservable`: the stub, mid-session, reads the status file
  and finds all three running members named; the event's `sum_session_seconds` is within 10%
  of the stub sleeps' sum and `wall_seconds` is less than it.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_parallel_dispatch_oracle.TestObservable -b` fails with the
   skip removed on HEAD and passes after.
2. A serial run's status file content equals today's for the same fixture (assert the bytes).

**Do not touch.** Herdr's OSC wire format; `attempt_outcome`'s existing fields.

**Verification.** The narrow tier for `implementation`. Then, once, the full suite:
`python3 -m unittest discover -s tests -b` (about 5,340 tests, 8–16 minutes; past 25 minutes
treat it as a hang and block naming the last module printed).

**Escalation triggers.** If Herdr's state model admits only one running unit and naming several
would change its wire format, block and say so rather than changing the format.
