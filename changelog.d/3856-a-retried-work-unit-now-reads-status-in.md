---
class: fixed
trace: #3856
---
A retried work unit now reads status: in_progress while it is dispatched and verified. The driver's uncommitted dispatch stamp (status, model, effort, gate_set, driver_version, started_at) was erased by the reset --hard that cleans up a failed attempt, so from attempt 2 on the unit read pending and a feature_oracle scoped to started units checked nothing. The stamp is now re-applied at the start of every attempt; started_at stays the unit's first dispatch.
