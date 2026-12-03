---
class: fixed
trace: #3686
---
specfuse run --prepare fetches the feature's base from origin before cutting the branch: a local base behind origin/<base> is replaced by origin's tip (the branch does not track it), a local base with unpushed commits is kept with a WARNING, and a failed fetch falls back to the local base with a WARNING, so a feature no longer runs on a stale local main.
