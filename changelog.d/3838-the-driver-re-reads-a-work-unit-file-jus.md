---
class: fixed
trace: #3838
---
The driver re-reads a work unit file just before dispatching it, so a unit edited and committed while the run was on an earlier unit is dispatched with its current text (body, title, `produces:`, `runs_tests:`), and says so.
