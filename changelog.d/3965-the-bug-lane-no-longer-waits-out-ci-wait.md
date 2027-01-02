---
class: fixed
trace: #3965
---
The bug lane no longer waits out ci_wait_minutes on a PR that conflicts with its base: it declines it at once as pr_conflicting (label bug-lane:pr-conflicting) and the escalation says to rebase onto the base branch, push, then re-run the lane.
