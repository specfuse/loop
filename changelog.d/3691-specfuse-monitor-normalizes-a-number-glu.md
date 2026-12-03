---
class: fixed
trace: #3691
---
specfuse monitor normalizes a number glued to its unit (16s, 250ms, 1.5s, 10MB) to <num> plus the unit, so a message embedding an elapsed time no longer files one issue per occurrence. A message carrying such a number gets a new signature once, so its existing issue is followed by one fresh one after the upgrade.
