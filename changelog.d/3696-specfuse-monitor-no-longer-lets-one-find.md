---
class: fixed
trace: #3696
---
specfuse monitor no longer lets one finding that cannot be filed hold its environment's watermark back forever: after 3 consecutive filing failures of the same fingerprint the window advances, the finding is still tried and named every run (which still exits non-zero), and a successful filing clears its count. Counts are kept beside the watermark in <environment>.filing-failures.json.
