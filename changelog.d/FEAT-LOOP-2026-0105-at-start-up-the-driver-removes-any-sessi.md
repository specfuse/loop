---
class: added
trace: FEAT-LOOP-2026-0105
---
At start-up the driver removes any session worktree a killed run left under the git common dir's specfuse-sessions/ directory and prints one line per worktree removed; an interrupted batch saves each session's work under refs/specfuse/attempts/<WU-ID>/<N>.
