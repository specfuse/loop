---
class: added
trace: FEAT-LOOP-2026-0263
---
New work unit status `waiting`: a unit parked on a time or a check, with `waiting_since` written once. It is neither done (dependents do not run and the gate does not end) nor a human block (`blocked_stop` does not report it, `gate_eval` does not count it as an escalation, `arm_eval` and `lint --closing` do not treat it as done). Past `give_up_after` the unit becomes `blocked_human` with a brief naming what it waited on and the last check's exit and time, and the run halts with return code 1. Plan lint accepts `status: waiting`.
