---
class: added
trace: FEAT-LOOP-2026-0260
---
Findings past the cap go into an open `monitoring-finding-rollup` summary issue per component, listing each held fingerprint with its title, occurrence count, first-seen and last-seen times. Later runs update that summary in place (one edit per issue, counts added) instead of opening another. When one issue body would pass GitHub's 65,536-character limit the summary continues on further pages: more `monitoring-finding-rollup` issues for the same component, each fingerprint held by exactly one page and each page written at most once per run. While a page is open, a fingerprint it lists is updated there and never filed on its own, even under the cap; closing a page releases only that page's fingerprints, and the next overflow opens a new page. A fingerprint that already has its own issue is always handled by that issue, never rolled up. (#3593, #3827)
