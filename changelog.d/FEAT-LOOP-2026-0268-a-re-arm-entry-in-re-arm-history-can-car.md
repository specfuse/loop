---
class: added
trace: FEAT-LOOP-2026-0268
---
A re-arm entry in `re_arm_history` can carry `failure_evidence` with `gate`, `command` and `output`, copied from the unit's last `could_not_run` event. The `unblock-wu` skill now tells the re-arming session to copy it and to record `answer_ref` when the reply came from the orchestrator. A standing reference authorizes a re-arm only with a non-empty `failure_evidence.command` and `failure_evidence.output`. (#3869)
