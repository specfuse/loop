---
class: added
trace: FEAT-LOOP-2026-0263
---
New return code 4 from `specfuse run` (`EXIT_WAITING`): the run stopped because every unit that could still run is `waiting`; nothing is wrong and nobody is needed, and a later run resumes the unit by itself. New flag `--wait-limit <integer><s|m|h|d>` (default `60m`): when only waiting units block progress and the next tick is within the limit, the run sleeps until it and looks again; a tick beyond it, or `--wait-limit 0`, exits with return code 4.
