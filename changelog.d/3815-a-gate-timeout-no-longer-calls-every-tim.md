---
class: fixed
trace: #3815
---
A gate timeout no longer calls every timeout a hang: the report says how long the gate had printed nothing before the kill, and reads it as a likely hang or as a run slower than its `timeout_seconds`.
