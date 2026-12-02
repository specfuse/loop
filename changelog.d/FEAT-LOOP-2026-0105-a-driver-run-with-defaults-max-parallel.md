---
class: added
trace: FEAT-LOOP-2026-0105
---
A driver run with defaults.max_parallel_sessions above 1 writes one parallel_batch event per batch, listing the member units and every ready unit left out with its reason (type, shared_produces, driver_surface or budget).
