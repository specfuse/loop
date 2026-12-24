---
class: changed
trace: FEAT-LOOP-2026-0260
---
A component's run summary line now ends `, rolled up N (summary #M)` (`#M, #P` when the summary spans several pages) when findings were rolled up (N counts new and held entries), and `specfuse monitor run` exits 1 when a run newly rolled up a fingerprint, so a schedule sees the overflow. The environment watermark still advances for rolled-up findings; a run that only updates already-held entries exits as before, and a failed summary listing, create or edit is reported on the component line and holds the watermark. (#3593)
