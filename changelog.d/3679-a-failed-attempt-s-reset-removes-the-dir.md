---
class: fixed
trace: #3679
---
A failed attempt's reset removes the directories its deleted files leave empty, so a gate that refuses an unexpected folder no longer fails the baseline probe on the attempt's leftovers and halts the feature as a preexisting_gate_failure.
