---
id: FEAT-LOOP-2026-0254/T10
type: implementation
status: done
attempts: 1
planned_cost_usd: 0.75
produces:
  - .specfuse/verification.yml
  - .specfuse/verification.yml.example
  - specfuse/loop/data/verification.yml.example
model: sonnet
effort: medium
gate_set: code
runs_tests:
  - tests/test_declared_test_selection.py
  - tests/test_scaffold_data_in_sync.py
driver_version: 0.34.0
started_at: 2026-11-29T23:24:02.674232+00:00
duration_seconds: 98.325
cost_usd: 0.163746
input_tokens: 12
output_tokens: 2836
---

# T10 — no comment still says the narrow selection is `produces:` only

**Objective.** Discharge #3654: turn Definition-of-done clause 8's last sentence ("no prose
surface still states that the selection is `produces:` only") green.

**Context.** `FEAT-LOOP-2026-0254/T10`; `FOLLOW-UPS.md` "Definition of done 8"; decision 9a in
`PLAN.md`. Two comments were left behind by T05 and T08:

- `.specfuse/verification.yml`, the `narrow_command` comment of the `tests` gate (around
  lines 48–54), says `{selected_test_modules}` is the unit's "declared test paths (its
  `produces:` entries under tests/ …)" and that "An empty selection (no `produces:` path under
  tests/) falls back to the full `command`". The second claim is now false: a unit with empty
  `produces:` and one `runs_tests:` path narrows to that path.
- `.specfuse/verification.yml.example` (mirrored to `specfuse/loop/data/` by
  `scripts/sync-scaffold.sh`), the `test_roots:` line of the `narrow_selection` shape keys
  (around lines 101–103), says "produces: entries under one of these roots are what gets
  selected; entries elsewhere are ignored", contradicting the paragraph just above it.

This unit edits comments in all three files (the examples were delivered by T05 and T08); it
does not create them.

**Acceptance criteria.**

1. The `.specfuse/verification.yml` comment says the selection is the union of the unit's
   `produces:` and `runs_tests:` paths under `test_roots`, plus the gate's `changed_path_map`
   and `always` when declared, and that the full `command` runs when that union is empty or a
   changed path is unmapped. It points at `specfuse run --show-narrow <WU-ID>`. No non-comment
   line of the file changes: `git diff -U0 HEAD -- .specfuse/verification.yml | grep '^[-+][^-+]' | grep -v '^[-+] *#'`
   prints nothing.
2. The example's `test_roots:` comment says paths under these roots (from `produces:` and
   `runs_tests:`, and changed paths that select themselves) are what gets selected, with no
   `produces:`-only wording. `scripts/sync-scaffold.sh` reports the mirror synced.
3. Each of these exits 1 (no match), recorded in the RESULT's notes:
   - `grep -n "declared test paths (its\|no \`produces:\` path under" .specfuse/verification.yml`
   - `grep -n "are what gets selected; entries elsewhere" .specfuse/verification.yml.example specfuse/loop/data/verification.yml.example`
4. `python3 -c "from specfuse.loop import loop; g=[x for x in loop.load_verification()['code'] if x['name']=='tests'][0]; print(g['narrow_command'])"`
   prints the unchanged `narrow_command`, and
   `python3 -m unittest tests.test_scaffold_data_in_sync tests.test_declared_test_selection -b` passes.

Red-test exemption (`/authoring-work-units` §12): comment-only change; AC3's greps are the
falsifiable check and match on HEAD.

**Do not touch.** Any non-comment line of the live gate config (AC1's diff check). Selection code
(T01–T09). The skill and `docs/methodology.md` (T05, T08).

**Verification.** The narrow tier for `implementation`, plus AC3's and AC4's commands. `runs_tests:`
narrows the `tests` gate to AC4's two modules; never run the full `command` or any `tier: broad`
gate yourself, and run every check in the foreground: a session that ends while waiting on a
background command reports nothing (attempt 1 did exactly this after its checks had passed).

**Escalation triggers.** If AC4's loader call fails, or the `code` gate list has no `tests` entry,
block and quote the error; do not restructure the file.
