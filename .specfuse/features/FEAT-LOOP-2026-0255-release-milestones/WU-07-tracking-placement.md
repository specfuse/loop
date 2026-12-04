---
id: FEAT-LOOP-2026-0255/T07
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - specfuse/loop/feature_tracking.py
  - tests/test_feature_tracking.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T16:37:07.864718+00:00
duration_seconds: 26.67
cost_usd: 0.164839
input_tokens: 10
output_tokens: 2529
---

# T07 — tracking line after the whole status paragraph; the skill steps have a test

**Objective.** Discharge follow-up #3711 from the first close (`not_met`): clause 6's last
sentence gets a test class, and the tracking line no longer splits a wrapped status
paragraph.

**Context.** `FEAT-LOOP-2026-0255/T07`; GATE-01.md clause 6; issue #3711. In
`specfuse/loop/feature_tracking.py`, `STATUS = re.compile(r"^\*\*Status:.*$", re.M)` matches only
the first line of the `**Status:` paragraph, and `track` inserts
`\n\n**Tracking issue.** #N` right after it. Six of this repository's roadmap detail
sections wrap that paragraph over several lines, so the insertion cuts a sentence in two.
Extend the match to the end of the paragraph (up to the next blank line, the next `**`-led
line, an `<a ` anchor or a `## ` heading, as `GOAL` already does) and insert after that.

The skill steps exist already (T05): `pick-feature` step 6 runs
`python3 -m specfuse.loop.feature_tracking`, and `draft-feature` step 6 writes
`github_issue:` from the detail section's tracking line, in both
`plugins/specfuse/skills/` and `.specfuse/skills/`. Nothing tests that.

Both `produces` paths exist already (T01/T05); this unit edits them, it creates neither.

**Acceptance criteria.**

1. New test `FeatureTrackingTest.test_wrapped_status_paragraph_stays_whole` fails on HEAD and
   passes after: a detail section whose `**Status:` paragraph spans three lines gets
   `**Tracking issue.** #N` after the whole paragraph, separated by one blank line, and the
   paragraph's text is unchanged.
2. New class `SkillStepsTest` in `tests/test_feature_tracking.py` asserts, reading both copies
   of each skill: `pick-feature`'s SKILL.md names `specfuse.loop.feature_tracking`, and
   `draft-feature`'s SKILL.md tells the drafter to write `github_issue:` from the
   `**Tracking issue.**` line; and that the two copies of each skill are identical.
3. Every existing `FeatureTrackingTest` test still passes.
4. `python3 -m unittest tests.test_feature_tracking -b` passes.

**Do not touch.** The skills themselves (they are correct; this unit only tests them),
`release_milestone.py`, `GATE-01.md`, the driver.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If either skill copy does not carry the step the test asserts, block:
that is a T05 defect to be decided, not papered over by weakening the test.
