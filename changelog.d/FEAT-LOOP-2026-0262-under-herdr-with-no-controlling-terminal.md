---
class: added
trace: FEAT-LOOP-2026-0262
---
Under Herdr with no controlling terminal (an agent tab with `HC_TERMINAL_ID` set), the driver now prints one line on stderr saying Herdr cannot show the run's state and pointing to `hc run`, instead of reporting nothing silently; with a terminal it writes the same bytes as before. `docs/concepts/running-under-herdr.md` documents `hc run --bg --name <feature-id> -- specfuse run --feature <feature-id> --hold`, its flags and how a caller reads the outcome. The driver does not relaunch itself. Whether the parent tab rolls the blocked state up (checks H1, H2 in that doc) is not yet verified.
