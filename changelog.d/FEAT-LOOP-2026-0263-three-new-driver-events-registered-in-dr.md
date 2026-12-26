---
class: added
trace: FEAT-LOOP-2026-0263
---
Three new driver events, registered in `driver-event.schema.json` and forwarded by the progress hook: `unit_waiting` (a unit parked; `waits_on`, `resume_at`), `wait_check_ran` (a check ran; check name, `exit_code` null on a timeout, `timed_out`, `duration_seconds`, `output_tail`) and `unit_wait_satisfied` (a wait is over or its check passed; `waits_on`). The give-up halt emits the existing `human_escalation` event with reason `wait_gave_up`.
