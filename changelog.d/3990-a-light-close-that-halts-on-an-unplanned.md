---
class: fixed
trace: #3990
---
A light close that halts on an unplanned contract change now records an attempt_outcome (unplanned_contract_change) carrying the attempt cost, so the unit cost stays the sum of its outcomes; the attempt is still not charged.
