---
class: fixed
trace: #3865
---
An escalated work unit keeps its attempt count, and every event of a re-armed cycle carries its re_arm_count. The reset --hard before an escalation's bookkeeping erased the uncommitted attempts: N, so a unit that used 3 attempts was committed blocked_human with attempts: 0 and a re-arm recorded prior_attempts: 0; each blocked_human exit inside the attempt loop now writes the count its human_escalation reports. And attempt_outcome read re_arm_count from a WorkUnit attribute that did not exist, so it said 0 on a re-armed unit while task_started said 1; WorkUnit now loads re_arm_count from frontmatter.
