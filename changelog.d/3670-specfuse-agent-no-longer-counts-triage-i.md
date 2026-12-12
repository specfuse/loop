---
class: fixed
trace: #3670
---
specfuse agent no longer counts triage items against max_items / max_items_per_day, so a run that meets a full inbox triages it and still dispatches the bugs it found, instead of spending the whole item cap on triage and stopping with nothing fixed. Triage stays bounded by the token and time caps, and the run summary reports it on its own line (items triaged).
