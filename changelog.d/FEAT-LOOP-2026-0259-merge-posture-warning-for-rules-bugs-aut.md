---
class: added
trace: FEAT-LOOP-2026-0259
---
Merge-posture warning for `rules.bugs.automerge: "off"` (#3643): the run reads the default branch's protection and rulesets with read-only `gh api` calls and prints a `merge posture:` line when neither requires a pull request ("not enforced: the default branch accepts direct pushes"), or "unknown" when the read returns 403 or 404 — never reported as enforced. With automerge on no call is made, and the run is never refused for its posture. (#3642)
