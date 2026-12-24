---
class: added
trace: FEAT-LOOP-2026-0260
---
Findings past the cap go into one open `monitoring-finding-rollup` summary issue per component, listing each held fingerprint with its title, occurrence count, first-seen and last-seen times. Later runs update that summary in place (one edit, counts added) instead of opening another. While the summary is open, a fingerprint it lists is updated there and never filed on its own, even under the cap; closing the summary releases them, and the next overflow opens a new one. A fingerprint that already has its own issue is always handled by that issue, never rolled up. (#3593)
