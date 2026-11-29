---
id: FEAT-LOOP-2026-0254/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.00
produces:
  - .specfuse/verification.yml.example
  - specfuse/loop/data/verification.yml.example
  - plugins/specfuse/skills/verification/SKILL.md
  - .specfuse/skills/verification/SKILL.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - specfuse/loop/loop.py
produces_driver_helper:
  - PROMPT_PREAMBLE
duration_seconds: 1609.323
cost_usd: 0.587488
input_tokens: 26
output_tokens: 10910
re_arm_count: 1
re_arm_history:
  -
    timestamp: 2026-11-29T01:02:34+00:00
    prior_status: blocked_human
    prior_attempts: 0
    prior_cost_usd: 0.76635
    prior_duration_seconds: 777.072
    reason: "Operator picked option 1: hygiene unit T04H fixes the caller-ratchet and spawn-env failures first; T05 re-runs unchanged after it."
cumulative_cost_usd: 0.76635
cumulative_duration_seconds: 777.072
cumulative_input_tokens: 36
cumulative_output_tokens: 15544
cumulative_attempts: 0
folded_through_re_arm: 1
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-29T01:05:20.243232+00:00
---

# T05 — document `runs_tests:`, `changed_path_map`, `always` and `--show-narrow`

**Objective.** Turn Definition-of-done clause 8 green.

**Context.** `FEAT-LOOP-2026-0254/T05`; LEARNINGS `[FEAT-LOOP-2026-0110/G1]` and
`[FEAT-LOOP-2026-0224/G1-CLOSE]`.

- Canonical sources: `.specfuse/verification.yml.example` and `docs/methodology.md` (copied to
  `specfuse/loop/data/` by `scripts/sync-scaffold.sh`); `plugins/specfuse/skills/verification/`
  (copied to `.specfuse/skills/` by the same script). Edit the canonical file, then run the
  script.
- `verification.yml.example`: `changed_path_map` and `always` in the `narrow_selection` block,
  with a Maven example built from #3562's table and a `"docs/**": []` line.
- `docs/methodology.md` §2: one entry for `runs_tests:`, next to `produces:`.
- The verification skill and the dispatch prompt (`PROMPT_PREAMBLE` in `specfuse/loop/loop.py`, the text around
  "`produces:` list. Do NOT run the full test suite"): the selection is `produces:` ∪
  `runs_tests:` ∪ the gate's map ∪ `always`; run `specfuse run --show-narrow <WU-ID>` and
  execute what it prints.

**Acceptance criteria.**

1. Before editing, grep the obsolete rule across prose surfaces and record the command and hits
   in the RESULT's notes:
   `grep -rn "produces:\` list\|produces:\` entries under\|entries of your .produces" docs plugins .specfuse/rules .specfuse/templates .specfuse/*.example specfuse/loop/*.py`.
   Every hit outside `specfuse/loop/data/`, `.specfuse/skills/` and code comments is updated, or
   named in the RESULT with why it stays.
2. `grep -c "runs_tests" ` on each canonical file in `produces:` (the four non-mirror paths) is
   at least 1, and `grep -c "changed_path_map"` on the example and the skill is at least 1.
3. `scripts/sync-scaffold.sh` reports the mirrors synced, and
   `python3 -m unittest tests.test_scaffold_data_in_sync -b` passes.
4. Grep `tests/` for `verification.yml.example`, `methodology.md` and `verification/SKILL.md`;
   run every module that matches and list them in the RESULT's notes; all pass.

**Do not touch.** Selection code (T01–T04), apart from the dispatch prompt string. This
repository's own `.specfuse/verification.yml`.

**Verification.** The narrow tier for `implementation`, plus AC3 and AC4's modules.

**Escalation triggers.** A surface that states the old rule and is vendored from another repo
(a core-owned rule): name it in the RESULT and leave it, do not edit the vendored copy.
