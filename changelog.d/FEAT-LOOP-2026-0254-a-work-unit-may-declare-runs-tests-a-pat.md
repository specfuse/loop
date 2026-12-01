---
class: added
trace: FEAT-LOOP-2026-0254
---
A work unit may declare `runs_tests:` (a path or list of paths). Paths under a narrowing gate's `narrow_selection.test_roots` join the per-attempt test selection and are not deliverables; a missing one is a CONFIGURATION ERROR.
