---
feature_id: FEAT-LOOP-2026-0254
title: Project-declared test selection for the per-attempt tier
slug: project-declared-test-selection
branch: feat/FEAT-LOOP-2026-0254-project-declared-test-selection
roadmap_goal: A project whose tests are not Python modules can narrow its per-attempt `tests` gate to the unit's own tests plus the tests its changed paths are known to break, without letting more failures through, by declaring both in its own files.
autonomy_default: auto
status: active
planned_cost_usd: 26.75
---

# Plan: Project-declared test selection for the per-attempt tier

The per-attempt narrow tier takes a unit's tests only from its `produces:` entries under the
gate's `narrow_selection.test_roots`, and the only changed-path selection is Python-coverage
based, hardcoded to `specfuse/`, and switched off (`CHANGED_FILE_SELECTION_ENABLED = False`).
Measured in the generator (Maven, 7,330 tests): 53% of 413 units select no test and fall back
to the full suite (#3304), and one gate spent 5.2 h on verification against 4.3 h of agent
work (#3562). Narrowing to declared tests alone is not safe: all five failed attempts in that
gate were caught by a test outside the unit's declared set, each predictable from the changed
path (#3304's comment, #3562's table).

This feature adds the two missing selection sources, each optional, each unioned with today's
`produces:` selection, and keeps every fallback to the gate's full command.

## Decisions (2026-11-28)

Decisions 1 and 2 were chosen by the operator in the drafting interview. For the rest the
operator said "go with your recommendations"; each is the drafter's recommendation, recorded
here as an assumption for review.

1. **A unit-level `runs_tests:` field of test file paths** (operator: option A). A list of
   paths, rendered exactly as `produces:` entries are (the gate's `test_roots`, `format`,
   `item_template`, `separator`). No globs, no runner selectors: a typo'd path is detectable,
   a typo'd selector is not (`dotnet test --filter` passes on no match). Not subject to any
   deliverable check (`produces_not_in_diff`, `deliverable_missing`, `no_deliverable_files`):
   it names tests the unit runs, not files it changes. Named `runs_tests` over `tests:`, which
   reads as "the tests this unit writes" (those stay in `produces:`).
2. **A per-gate `changed_path_map` where an unmapped changed path forces the full command**
   (operator: option A, no switch). Under the gate's `narrow_selection`:
   `changed_path_map: {<pathspec>: [<test path or pathspec>, ...]}` and `always: [<test path>]`.
   Three refinements keep the fallback from firing on every attempt (LEARNINGS
   `[FEAT-LOOP-2026-0109/G2-CLOSE-INTERMEDIATE]`): a changed path under `test_roots` selects
   itself; paths inside the feature's own folder are never "changed" for selection; a map entry
   with an empty list means "known, adds no tests". The definition of done carries a
   firing-rate clause, not only a correctness one.
3. *(assumed)* **Pathspec semantics are `inputs:`'s.** Map keys and map values are git
   pathspecs, matched the way FEAT-LOOP-2026-0253's `inputs:` are (`git ls-files ... -- <spec>`
   semantics), so one glob dialect exists in `verification.yml`. A map *value* that is a
   pathspec is expanded against the working tree to the test files it matches, then rendered;
   this is how a family (`**/CSharp*ExecutionTest.java`) is declared without runner syntax. A
   value matching no file is a CONFIGURATION ERROR naming the gate and the entry.
4. *(assumed)* **The coverage-derived half is untouched.** `select_tests_for_changed_files`,
   `CHANGED_FILE_SELECTION_ENABLED` and the coverage map stay as they are (off). The declared
   map is a separate source consulted whenever a gate declares it. Retiring the coverage half
   is a later decision, with evidence from projects that adopt the declared map.
5. *(assumed)* **The attempt records the branch it took** (LEARNINGS
   `[FEAT-LOOP-2026-0109/G3]`). Each `gate_result` event, for a gate declaring
   `narrow_command`, carries a `selection` object: `narrowed` (bool), the items each source
   contributed (`produces`, `runs_tests`, `changed_path_map`, `always`), and `unmapped` (the
   changed paths that forced the fallback). The payload is open in
   `driver-event.schema.json`, which needs no change. The close counts narrowed vs fallback
   attempts with one command over `events.jsonl`.
6. *(assumed)* **The session can run exactly the driver's selection.** `specfuse run
   --show-narrow <WU-ID>` prints, for each gate in the unit's narrow tier, the command the
   driver would run on the current working tree, and writes nothing. The verification skill
   and the dispatch prompt tell sessions to run what it prints, so "you, then the driver" run
   the same tests.
7. *(assumed)* **One gate**: five substantive units and a terminal `close`
   (`docs/methodology.md` §6). No new module: everything lands in `specfuse/loop/loop.py` and
   `specfuse/loop/lint_plan.py`, so no judge-path registry entry is needed.
8. *(assumed)* **Autonomy `auto`.** A fresh judge writes the terminal verdict from evidence
   only. `loop.py` and the `verification.yml` examples are judge surfaces, so the terminal
   judge-editing stop fires before the close: acknowledge it with your own reason and
   `/unblock-wu`.

**2a. Amendment (2026-11-29, after the first close recorded `not_met`; operator chose this
shape).** `changed_path_map` is a **list of entries**, each `{paths: [<pathspec>, ...], tests:
[<test path or pathspec>, ...]}`, not a mapping keyed by pathspec. The loop's YAML loader
(`specfuse/loop/_miniyaml.py`) accepts only plain-name keys, so a path-keyed map could not be
written in a real `verification.yml` (#3652). The entry shape loads with the parser unchanged,
keeps key rules strict everywhere else, and lets one entry name several patterns. Every rule of
decisions 2 and 3 holds per entry. T06–T08 implement it, and T07 closes #3653.

**9a. Amendment (2026-11-29, after the third close recorded `not_met`; operator chose this).**
Definition-of-done clause 9 also allows an edit to an existing test forced by a unit of this
feature removing a duplicate function, provided the edit keeps every assertion's expected values
and the close names it. The one such edit: T04H removed `resolve_narrow_test_selection`, so
`tests/test_changed_file_test_selection.py` now calls `loop.resolve_narrow_selection(...).modules`
(#3655). Restoring the wrapper would put back the duplicate T04H removed on purpose. T10 rewords
the prose surfaces clause 8 still found stating the `produces:`-only rule (#3654).

**9b. Amendment (2026-11-30, after the fifth close recorded `not_met`; operator chose this).**
Clause 8's "prose surface" gets an edge: user-facing documents, shipped and live config
comments, skills, rules, templates, the dispatch prompt, and comments and docstrings under
`specfuse/`; test files, changelog history and feature records are outside it. Three closes in
a row found the same stale sentence one surface further out (#3654, #3658, #3659), because the
clause named no boundary. Clause 9 also allows a docstring-only edit to an existing test that
changes no code line, so T12 can still correct the stale module docstring of
`tests/test_tiered_verification_e2e.py` (#3659).

**Out of scope:** retiring or enabling the coverage-derived half; reusing the narrow selection
in `baseline_attribution` (#3562's last bullet); a per-unit build scope (building one test
project, not the solution); an `unmapped_path: ignore` switch; adding a map to this
repository's own `.specfuse/verification.yml`; any change to the broad tier, the baseline
probe or the gate cache.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -n "select_narrow_test_modules\|resolve_narrow_test_selection\|CHANGED_FILE_SELECTION_ENABLED\|narrow_fallback_note\|resolve_narrow_selection_config\|gate_cache_key" specfuse/loop/loop.py`;
  `grep -n "oracles\|extra_gates\|prep" specfuse/loop/lint_plan.py`.
- **Verdict:** extend. `resolve_narrow_test_selection` already unions a declared half with a
  changed-file half and falls back to the full command on an unresolvable one; this feature
  adds two sources to the same union. `resolve_narrow_selection_config` and its
  CONFIGURATION ERROR path validate the new keys. `narrow_fallback_note` (#3292) carries the
  unmapped paths. `gate_cache_key`'s `git ls-files` pathspec listing is the glob dialect
  reused. `oracles:` (FEAT-2026-0057) is a pre-dispatch capture set, not a test selection;
  the new field must not be confused with it.
- **If reusing:** the absent-key defaults reproduce today's resolved command byte for byte
  (LEARNINGS `[FEAT-LOOP-2026-0110/G1]`), stated as a table in `GATE-01.md`.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no check changes severity.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0254/T01
        file: WU-01-runs-tests-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0254/T02
        file: WU-02-runs-tests-checks.md
        depends_on: [FEAT-LOOP-2026-0254/T01]
      - id: FEAT-LOOP-2026-0254/T03
        file: WU-03-changed-path-map.md
        depends_on: [FEAT-LOOP-2026-0254/T01]
      - id: FEAT-LOOP-2026-0254/T04
        file: WU-04-selection-record-and-preview.md
        depends_on: [FEAT-LOOP-2026-0254/T02, FEAT-LOOP-2026-0254/T03]
      # T04H: inserted after T05 blocked on two suite-wide registry checks T03/T04 broke.
      - id: FEAT-LOOP-2026-0254/T04H
        file: WU-04H-registry-checks.md
        depends_on: [FEAT-LOOP-2026-0254/T04]
      - id: FEAT-LOOP-2026-0254/T05
        file: WU-05-docs.md
        depends_on: [FEAT-LOOP-2026-0254/T04H]
      # T06-T08: inserted after the first close recorded not_met (#3652, #3653).
      - id: FEAT-LOOP-2026-0254/T06
        file: WU-06-map-entry-shape.md
        depends_on: [FEAT-LOOP-2026-0254/T05]
      - id: FEAT-LOOP-2026-0254/T07
        file: WU-07-runs-tests-items.md
        depends_on: [FEAT-LOOP-2026-0254/T06]
      - id: FEAT-LOOP-2026-0254/T08
        file: WU-08-docs-entry-shape.md
        depends_on: [FEAT-LOOP-2026-0254/T07]
      # T09: inserted after the second close recorded not_met (one sentence of #3652).
      - id: FEAT-LOOP-2026-0254/T09
        file: WU-09-unparsable-map-error.md
        depends_on: [FEAT-LOOP-2026-0254/T08]
      # T10: inserted after the third close recorded not_met (#3654).
      - id: FEAT-LOOP-2026-0254/T10
        file: WU-10-produces-only-prose.md
        depends_on: [FEAT-LOOP-2026-0254/T09]
      # T11: inserted after the fourth close recorded not_met (#3658).
      - id: FEAT-LOOP-2026-0254/T11
        file: WU-11-produces-only-docstrings.md
        depends_on: [FEAT-LOOP-2026-0254/T10]
      # T12: inserted after the fifth close recorded not_met (#3659).
      - id: FEAT-LOOP-2026-0254/T12
        file: WU-12-test-docstring.md
        depends_on: [FEAT-LOOP-2026-0254/T11]
      # T13: inserted after the sixth close recorded not_met (#3660).
      - id: FEAT-LOOP-2026-0254/T13
        file: WU-13-show-narrow-feature-dir.md
        depends_on: [FEAT-LOOP-2026-0254/T12]
      # --- closing sequence: single terminal close (single-gate feature) ---
      - id: FEAT-LOOP-2026-0254/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0254/T01, FEAT-LOOP-2026-0254/T02, FEAT-LOOP-2026-0254/T03, FEAT-LOOP-2026-0254/T04, FEAT-LOOP-2026-0254/T04H, FEAT-LOOP-2026-0254/T05, FEAT-LOOP-2026-0254/T06, FEAT-LOOP-2026-0254/T07, FEAT-LOOP-2026-0254/T08, FEAT-LOOP-2026-0254/T09, FEAT-LOOP-2026-0254/T10, FEAT-LOOP-2026-0254/T11, FEAT-LOOP-2026-0254/T12, FEAT-LOOP-2026-0254/T13]
```

## Post-merge checklist

- In the generator (the Maven project behind #3304 and #3562; its maintainers offered to test a
  branch), declare `runs_tests:` on the units of one feature and a `changed_path_map` built
  from #3562's table. Over that feature, record the share of attempts whose `gate_result`
  `selection.narrowed` is true, the per-attempt `verify_seconds` against the 11–29 min full
  runs, and whether any broad run went red on work the narrow tier passed. Count only the
  narrowed attempts when reading a zero (LEARNINGS `[FEAT-LOOP-2026-0109/G2-CLOSE-INTERMEDIATE]`).
- In a C# project following internal-ideas' `loop-lean-verification-compiled-projects.md`,
  confirm `dotnet test --filter` accepts the rendered selection and that `--show-narrow`
  prints the command the driver ran.

## Notes

- LEARNINGS `[FEAT-LOOP-2026-0110/G1]`: grep the sentence being made obsolete ("the entries of
  your `produces:` list under ..."), not the new key, to list doc surfaces; `plugins/` is
  canonical for skills, `.specfuse/` for templates and examples (`scripts/sync-scaffold.sh`).
- LEARNINGS `[FEAT-LOOP-2026-0104/G1]`: T01–T04 edit `verify()`'s selection path, which every
  `loop.run()` test reaches; each names the extra test modules for its own Verification rather
  than "the full suite" (LEARNINGS `[FEAT-LOOP-2026-0111/G1-CLOSE]`).
- LEARNINGS `[FEAT-LOOP-2026-0224/G1-CLOSE]`: a unit editing a seeded artifact greps `tests/`
  for its filename and lists every test asserting its bytes.
- `produces:` lists only `.py` files under `tests/` (#3539).
- T04H was inserted after the first run: T05 blocked because `test_caller_check_ratchet`
  and `test_pin_marker_spawn_sites` failed on T03/T04 code. Decision 7 read LEARNINGS
  `[FEAT-LOOP-2026-0247/G1-CLOSE]` as "new modules only"; a new public function or a new
  `subprocess` call trips the same suite-wide checks.
- The definition of done is stated as checkable facts. A unit that finds a clause ambiguous
  blocks and names it.
