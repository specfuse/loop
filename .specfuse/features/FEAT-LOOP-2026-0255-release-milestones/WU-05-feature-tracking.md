---
id: FEAT-LOOP-2026-0255/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.00
produces:
  - specfuse/loop/feature_tracking.py
  - tests/test_feature_tracking.py
  - plugins/specfuse/skills/pick-feature/SKILL.md
  - .specfuse/skills/pick-feature/SKILL.md
  - plugins/specfuse/skills/draft-feature/SKILL.md
  - .specfuse/skills/draft-feature/SKILL.md
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T13:51:21.491557+00:00
duration_seconds: 85.013
cost_usd: 0.389671
input_tokens: 16
output_tokens: 10603
---

# T05 — a picked feature gets a tracking issue on the open milestone

**Objective.** Turn Definition-of-done clause 6 green: a helper that gives a feature its
tracking issue on the next release's milestone, called by `/pick-feature`, with `/draft-feature`
copying it into PLAN.md.

**Context.** `FEAT-LOOP-2026-0255/T05`; PLAN.md decision 7; GATE-01.md clause 6. The roadmap
detail section is `## <FEAT-ID> — <title>` after an `<a id>` anchor, with `**Why.**`,
`**Goal.**`, `**Benefits.**` and `**Status: …**` lines (see `.specfuse/roadmap.md`). Issue
#3676 is this feature's own tracking issue, made by hand in the shape to automate: title
`<FEAT-ID>: <short title> (tracking)`, body quoting the Goal and Status. Skills are edited in
`plugins/specfuse/skills/` and copied byte-for-byte to `.specfuse/skills/`.

- `specfuse/loop/feature_tracking.py`, `main(argv=None, runner=None)`, one argument `<FEAT-ID>`,
  run from the repository root:
  1. Find the detail section; none: exit 2 naming the ID.
  2. A `**Tracking issue.** #N` line in it: reuse N. Otherwise create the issue with
     `gh issue create` through the runner.
  3. Milestones: `gh api repos/<repo>/milestones?state=open`; the lowest-versioned title
     matching `v\d+\.\d+\.\d+` gets the issue (`gh issue edit N --milestone <title>`). None
     open: leave it off and print one line saying so.
  4. Write `**Tracking issue.** #N` after the section's `**Status:` line (once), and
     `github_issue: N` into `.specfuse/features/<FEAT-ID>-*/PLAN.md` frontmatter when that file
     exists and lacks the key.
  5. A failing `gh` call: print the exact command for the operator, write nothing, exit 2.
- `/pick-feature` step 6: after the status flips, run
  `python3 -m specfuse.loop.feature_tracking <FEAT-ID>` and report its line; exit 2 is reported,
  never a reason to undo the pick. `/draft-feature` step 6: when the detail section names a
  tracking issue, write `github_issue: <N>` into the new PLAN.md frontmatter.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_feature_tracking -b` fails on HEAD (the module does not
   exist) and passes after.
2. `tests/test_feature_tracking.py` asserts, against a temporary roadmap, feature folder and a
   stub runner recording calls: an issue is created when the section names none and reused
   (no create call) when it does; it goes on `v0.36.0` when `v0.36.0` and `v0.37.0` are open;
   with none open, no edit call and one line printed; the section gains exactly one
   `**Tracking issue.**` line and PLAN.md one `github_issue:` key across two runs; a failing
   `gh issue create` exits 2, prints the command, and leaves both files byte-identical.
3. `diff plugins/specfuse/skills/pick-feature/SKILL.md .specfuse/skills/pick-feature/SKILL.md`
   and the same for `draft-feature` print nothing, and each `plugins/` copy names
   `specfuse.loop.feature_tracking` (pick-feature) or `github_issue:` (draft-feature) in its
   step 6.
4. `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` passes.

**Do not touch.** `specfuse/loop/release_milestone.py` (T01–T03), workflows (T04),
`.specfuse/roadmap.md` (only the close writes the roadmap), the driver, other skills.

**Verification.** The narrow tier for `implementation`, plus AC4's command.

**Escalation triggers.** If the roadmap's detail-section shape varies enough that the
`**Status:` anchor is missing in sections the helper must handle, block and list the IDs
rather than inventing a second anchor.
