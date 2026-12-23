---
class: changed
trace: FEAT-LOOP-2026-0202
---
The bug lane no longer starts a `/fix-bug` session for an issue whose fix already merged: when a merged pull request in the same repository cross-references the issue after its latest `triage:bug` labelling (or at any time when it has none), `BugsProvider.execute` starts no session and escalates once, naming the PR and its merge date, using no tokens. The check reads the issue timeline once per issue per run; if the timeline cannot be read, the session is dispatched as before and one line says the check could not run. To dispatch such an issue anyway, answer the escalation and remove its label. (#3772)
