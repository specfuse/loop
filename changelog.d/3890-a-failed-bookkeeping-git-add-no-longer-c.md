---
class: fixed
trace: #3890
---
A failed bookkeeping git add no longer crashes the driver or strands a met close's terminal flips. A git add refused on an index lock is retried (twice, after 1 s and 3 s); one that keeps failing raises BookkeepingCommitError carrying git's stderr, so the run halts cleanly instead of with a traceback. And a later specfuse run that finds the terminal close done with a verdict that permits the flips, a judged event for it that is not unjudged, and PLAN.md not yet done, fires the terminal flips it never fired, instead of reporting the inconsistency.
