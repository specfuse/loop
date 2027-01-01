---
class: fixed
trace: #3966
---
A run now halts with a restore command when an agent session or gate removes most tracked files or the work-unit file, instead of carrying on and crashing with WorkUnitFileMissingError.
