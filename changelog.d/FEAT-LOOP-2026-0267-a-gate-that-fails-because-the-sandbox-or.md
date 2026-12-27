---
class: changed
trace: FEAT-LOOP-2026-0267
---
A gate that fails because the sandbox or environment refused it is no longer a failed attempt: the attempt is given back (not charged), the unit becomes `blocked_human`, nothing retries it (no spinning detection, re-plan or baseline probe), and the run halts with return code 1 and a `human_escalation` of reason `could_not_run` that says "could not run: <gate>, <marker>", quotes the matching output line and gives the command to re-run outside the sandbox. A failing once-per-gate broad run whose failing gate matches a marker halts the same way instead of as `broad_run_gate_failure`. (#3870)
