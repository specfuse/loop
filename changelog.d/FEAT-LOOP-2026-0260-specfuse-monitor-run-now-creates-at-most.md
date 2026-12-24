---
class: changed
trace: FEAT-LOOP-2026-0260
---
`specfuse monitor run` now creates at most 10 new issues per component per run by default. Findings past the cap are not filed one by one: they are rolled up into one summary issue for the component (see below). The cap counts issues created for one component name across every environment the run covers; updates, throttled repeats and reopens of an existing issue never count, and one noisy component cannot use up another component's slots. A run that today files more than 10 new issues for one component will file 10 and a summary. Raise or lower it per component with `issue_cap`. (#3593)
