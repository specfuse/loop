---
class: fixed
trace: #3886
---
A malformed defaults.environment_markers entry in verification.yml (no pattern, a pattern that does not compile, or a class other than sandbox or environment) now stops specfuse run before any work unit is dispatched, printing the configuration error. It used to be read only after a gate failed, so the run paid for an attempt and then ended in a ValueError traceback.
