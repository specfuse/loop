---
class: added
trace: FEAT-LOOP-2026-0105
---
defaults.max_parallel_sessions in .specfuse/verification.yml (default 1, off) runs the attempt-1 sessions of independent eligible units at once in separate worktrees while the driver still judges, guards and squashes them one at a time in plan order; it is separate from defaults.max_parallel (which runs one gate set's gates concurrently), and a value that is not an integer of at least 1 is a CONFIGURATION ERROR naming the file and the key.
