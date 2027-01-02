---
class: fixed
trace: #3976
---
Monitoring: the error-logs check no longer files exceptions logged at Warning (such as expected 4xx business errors) as findings; it reads Error and Critical exceptions, and those with no level set.
