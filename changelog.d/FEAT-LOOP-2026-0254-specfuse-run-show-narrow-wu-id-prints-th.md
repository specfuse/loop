---
class: added
trace: FEAT-LOOP-2026-0254
---
`specfuse run --show-narrow <WU-ID>` prints the command each narrow-tier gate declaring `narrow_command` would run on the current working tree, takes no run lock and writes nothing. The verification skill and dispatch prompt tell sessions to run what it prints.
