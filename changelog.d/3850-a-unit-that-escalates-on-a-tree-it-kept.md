---
class: fixed
trace: #3850
---
A unit that escalates on a tree it kept no longer leaks it into the next unit. A guard refusal keeps the attempt's working tree for the next attempt to repair; when the unit then escalated instead (deterministic_refusal_repeat, spinning_detected after a refused last attempt, or convergence_plateau), nothing reset that tree, and the next unit the run dispatched committed the stuck unit's edits under its own message. Those escalations now save the edits under refs/specfuse/attempts/<id>/<n>, name the ref in the human_escalation (saved_ref and the message, as an agent-reported block does), and reset to the unit's dispatch commit.
