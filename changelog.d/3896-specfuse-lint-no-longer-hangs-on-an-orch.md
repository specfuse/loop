---
class: fixed
trace: #3896
---
specfuse lint no longer hangs on an orchestrated feature when specfuse pm answer show hangs. Resolving an answer reference now waits at most 30 s; past that, the resolution checks are skipped with the same NOTE line as an unreachable orchestrator, never reported as an unresolved reference.
