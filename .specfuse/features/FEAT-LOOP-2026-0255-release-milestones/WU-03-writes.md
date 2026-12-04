---
id: FEAT-LOOP-2026-0255/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/release_milestone.py
  - tests/test_release_milestone.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T13:52:46.739780+00:00
duration_seconds: 256.122
cost_usd: 0.492019
input_tokens: 16
output_tokens: 17039
---

# T03 — comment, milestone, slipped issues, next milestone; per-repository wording

**Objective.** Turn Definition-of-done clauses 3 and 4 green: the writes without `--dry-run`,
idempotent, with the product name and release link from `.specfuse/release.yml`.

**Context.** `FEAT-LOOP-2026-0255/T03`; PLAN.md decisions 1, 4, 5; GATE-01.md clauses 3–4. Extends
`specfuse/loop/release_milestone.py` (T01–T02). Port
`run()`, `comment_body()` and the milestone calls from the generator's
`scripts/tag-release-issues.py`, keeping its ordering (comment before milestone, so an
interrupted run neither skips nor repeats one) and its `retry=False` rule for non-idempotent
writes (a comment, a new milestone): never retry those.

- Writes through the runner as `gh api -X POST|PATCH …` with `-f`/`-F` fields.
- Wording: read `release_name` and `release_url` from `.specfuse/release.yml` with
  `specfuse.loop._miniyaml` (as `scripts/bump_version.py` does); defaults the repository name
  and `https://github.com/<repo>/releases/tag/{tag}`. Comment:
  `Shipped in <release_name> [<tag>](<url>).` plus the moved-from sentence and the marker.
- After closing `vX.Y.Z`: if no open milestone's title matches `v\d+\.\d+\.\d+`, create
  `vX.(Y+1).0` with description `<release_name> release after X.Y.Z.`
- Remove the `TestWrites` and `TestWording` skips.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_release_milestone.TestWrites tests.test_release_milestone.TestWording -b`
   fails on HEAD and passes after.
2. `TestWrites` asserts, from the recorded calls, in order: milestone created when absent; for
   each shipped issue a comment POST before its milestone PATCH; an issue on `v0.1.0` moved to
   `v0.2.0` with `Moved from milestone v0.1.0` in its comment; a second run against the
   resulting stub state records no write; an open issue on the milestone printed as `slipped`;
   the milestone closed; `v0.3.0` created when no `vX.Y.Z` milestone is open, and not when one
   is.
3. `TestWrites` asserts exit 1 with each failure named when the stub fails one issue's comment
   POST, and that the other issues are still tagged.
4. `TestWording` asserts the comment names `release_name` and links `release_url` with
   `{version}` and `{tag}` filled when `.specfuse/release.yml` sets them, the defaults when it
   does not, and that `scripts/bump_version.py`'s `load_release_config` still returns the same
   `tag_prefix` and `version_sources` for a file carrying the two new keys.
5. `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b` passes.

**Do not touch.** `.specfuse/release.yml` itself and the workflow (T04). The driver, skills.

**Verification.** The narrow tier for `implementation`, plus AC5's command.

**Escalation triggers.** If a second run cannot be shown write-free from the stub's state alone
(the marker read back from comments), block: idempotency is the property the release job's
re-run depends on.
