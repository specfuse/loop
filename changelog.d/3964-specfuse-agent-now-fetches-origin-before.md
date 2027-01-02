---
class: fixed
trace: #3964
---
specfuse agent now fetches origin before cutting each item's worktree, so a checkout that lags origin no longer opens PRs on a stale base; the run report says when the local branch is behind or ahead of origin
