---
class: fixed
trace: #3851
---
The terminal judge no longer re-runs a suite the driver already passed at the judged tree when that run took longer than half the judge's 30-minute budget; it takes the driver's run as the evidence and lists the criteria it settles on its settled_by_driver_record line.
