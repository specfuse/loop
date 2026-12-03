---
class: fixed
trace: #3690
---
specfuse monitor's heartbeat check judges a schedule's firing only once HEARTBEAT_INGESTION_LAG (5 minutes) has passed since it, checking the firing before until then, so a run landing seconds after a timer's boundary no longer files silent-schedule for healthy jobs whose heartbeat is not ingested yet. A genuinely missed firing is reported up to 5 minutes later.
