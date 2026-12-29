---
feature_id: FEAT-LOOP-2026-0266
title: A driver-run `tier: close` suite, and re-closes that reuse it and the broad run when the code is unchanged
slug: reclose-reuse
branch: feat/FEAT-LOOP-2026-0266-reclose-reuse
roadmap_goal: A `code` gate may declare `tier: close`, which the driver runs once per tree immediately before a gate's terminal close and records in the gate file, reusing only a green record at the same key; the key for broad-run and close-suite reuse ignores `.specfuse/` and the changelog paths the project's changelog mode writes; additive events name each run and each reuse; the close and the judge are told what ran at the current tree; with no `tier: close` gate, behaviour is unchanged.
autonomy_default: auto
status: active
github_issue: 3840
planned_cost_usd: 26.50
---

# Plan: a driver-run close suite, and re-closes that reuse it

Every re-close on a consumer re-ran its suites (#3840). The broad run already has reuse
(`gate_broad_run_check`, a green `broad_run:` record keyed by `_current_tree_hash`, the top-level
tree minus `.specfuse/`), but on that consumer the key moved on every re-close: sometimes a real
code fix, otherwise the close's own changelog entry, which `changelog_fragments.add` writes to
`CHANGELOG.md` or `changelog.d/`, outside `.specfuse/` (once also a stray suite-output file). In
this repository no green broad run was ever repeated at an identical key, so the reuse has never
saved a run. The larger cost is not in the broad set at all: the consumer's 56 to 80 minute
functional suite is run by the close agent in its session, because the close unit's own criteria
ask for "the full functional suite" (3756 s and 2263 s of close time on two closes). The driver
neither knows that run happened nor can reuse it. This feature gives such a suite a driver-owned
home, `tier: close`, run once per tree before the terminal close, and stops the close's own
bookkeeping from moving the reuse key.

## Decisions (2026-12-29)

Decisions 1–6 were supplied by the operator with the drafting request (answers-supplied mode); they
are decided, not assumed. Decisions 7–27 are where the supplied answers leave a question open: each
is the drafter's recommendation, recorded here as an **assumption** for the gate-1 reviewer.

1. **A driver-run close suite (operator).** `code` gates in `.specfuse/verification.yml` gain the
   additive value `tier: close`. A `tier: close` gate runs in neither the per-attempt narrow tier
   nor the broad run. The driver runs the `tier: close` gates once per tree immediately before
   dispatching a gate's terminal `close`, after the broad run at the same seat, and records the
   result in the gate file's `close_suite:` block, written by `write_frontmatter_block`. Reuse is
   green-only at the same key, exactly as `gate_broad_run_check` (its comment on why a red record
   is never reused applies unchanged). A red close suite halts the gate like a red broad run, with
   reason `close_suite_gate_failure` and a six-part escalation. No `tier: close` gate declared means
   today's behaviour exactly: no block, no event. `close` is a legal tier value wherever tiers are
   resolved; a consumer on the previous scaffold still lints.
2. **The key stops counting the close's bookkeeping (operator).** The key used for broad-run and
   close-suite reuse excludes, besides `.specfuse/`, the changelog paths the project's changelog
   mode writes, resolved through `changelog_fragments`, not hard-coded. Arbitrary stray files are
   not excluded.
3. **Events, additive only (operator).** `close_suite_result` on a real run, mirroring
   `broad_run_result`'s payload; `broad_run_reused` and `close_suite_reused` on a skip, each
   naming the reused record (its key and `ran_at`) and the event it reuses when resolvable. Each
   new type is registered in `specfuse/loop/data/schemas/driver-event.schema.json`
   (`tests/test_driver_event_registry_covers_emitters.py` enforces it).
4. **The close and the judge are told (operator).** The close unit's prompt gets a section naming
   the broad run and the close suite for the current tree (fresh or reused, when, ok, which gates)
   and telling it not to re-run a suite the driver already ran at this tree but to cite the record.
   The judge's evidence bundle carries the same facts. The judge keeps its right to reproduce.
   `full` and `light` close profiles (FEAT-LOOP-2026-0272) are unaffected.
5. **Docs and skills (operator).** `tier: close` is documented wherever `tier: broad` is. Skills
   are canonical under `plugins/specfuse/skills/` and copied to `.specfuse/skills/`; rules and
   templates are canonical under `.specfuse/` and copied to `specfuse/loop/data/`. One changelog
   entry, at the close.
6. **Out of scope (operator).** Moving any consumer's suite (post-merge checklist); excluding stray
   files from the key; changing the judge's reproduction rights; a close suite before
   `close-intermediate`.
7. **Where tiers are resolved (assumption).** `resolve_gate_tiers(gate_set, tier)` gains the
   `"close"` tier, which returns only the `tier: close` gates; `"narrow"` and `"broad"` both drop
   them. `probe_baseline` today runs the whole `code` set unfiltered: it drops `tier: close` gates
   too (decision 9). A module constant `GATE_TIERS = ("narrow", "broad", "close")` is the one list;
   `narrow` stays legal because it is the implicit default `resolve_gate_tiers` already reads.
8. **Tier values are validated (assumption).** No validator for `tier` exists today: an unknown
   value runs in both tiers. `order_gate_set`, which already validates `timeout_seconds` and
   `inputs`, raises for a `tier` outside `GATE_TIERS`, so the caller's existing CONFIGURATION ERROR
   path reports it. Reason: a mistyped `tier: closed` would otherwise put an hour-long suite on
   every attempt without a word. The previous scaffold documented only `broad`, so a consumer on it
   still passes (escalation-predicate section below).
9. **Baseline probe excludes the close suite (assumption).** `probe_baseline` runs at gate entry
   and on attribution; running an hour-long suite there defeats decision 1. A failure in a
   `tier: close` gate is therefore found only before the terminal close, by design.
10. **`needs:` in the close set (assumption).** The close set is filtered to `tier: close` before
    `order_gate_set`, so a `tier: close` gate whose `needs:` names a gate outside the close set is
    the existing "declares `needs: [x]` but no 'x' gate is configured in this set" configuration
    error, reported as a red close suite. Reason: `needs:` promises the dependency ran in the same
    invocation, and in the close set it would not have.
11. **A separate reuse key, not a changed `_current_tree_hash` (assumption).** A new
    `_reuse_tree_key()` keys the `broad_run:` and `close_suite:` records only. `_current_tree_hash`
    stays as it is for the gate-entry baseline and the changed-file test map, and
    `_working_tree_key` stays as it is for the driver-oracle trust check (FEAT-LOOP-2026-0261).
    Reason: those records answer "which code did this probe see", where excluding the changelog
    buys nothing, and several tests pin `_current_tree_hash` for them
    (`tests/test_baseline_persistence.py`, `tests/test_red_baseline_never_reused.py`). The reuse
    records are the only ones whose skip saves a suite. Both functions share one `git ls-tree`
    helper, so they cannot drift on the `.specfuse/` rule.
12. **Which changelog paths (assumption).** New `changelog_fragments.written_paths(repo_root)`
    returns the paths `add` writes in the resolved `changelog.mode`: `("CHANGELOG.md",)` for
    `single`, `("changelog.d",)` for `fragments`. A release's `collate`, which writes `CHANGELOG.md`
    in fragments mode, is not a close and is not excluded. Both paths are top-level, so the key drops
    top-level entries by name; a test asserts every returned path is top-level, so a nested path
    added later fails a test instead of being silently counted.
13. **The gate set is part of the key (assumption).** Each record carries `gate_set:`, a SHA-256
    over the `(name, command)` pairs of the gates it ran, in run order, and reuse requires both the
    tree and the gate set to match. Reason: the roadmap entry required that a change to the gate set
    invalidate the key, and because `.specfuse/` is excluded, an edit to `verification.yml` never
    moves the tree. A record written before this feature has no `gate_set` and is not reused: one
    extra run after upgrade, in the safe direction.
14. **The trade-off of excluding the changelog (assumption, recorded).** A green record survives a
    changelog-only change. A gate that checks the changelog (this repository's
    `changelog-fragments`, in the broad set) is then not re-run for that change. Accepted because
    the close's own entry goes through the validating writer (`changelog_fragments.add` rejects a
    bad class, trace or summary) and close-k and `lint --closing` read it; a hand-edited malformed
    changelog after a green record escapes the reused run until CI or the next code change.
15. **Stray files (assumption).** Not excluded: a close that commits a suite-output file still moves
    the key and the next close re-runs. Recorded as a known limit, not designed around.
16. **Terminal close only, dispatched or auto-closed (assumption).** The close suite runs for a
    `close` unit at the existing seat, which precedes both the auto-close branch and session
    dispatch, so an auto-closed terminal gate also has its close suite run. It never runs for
    `close-intermediate` (decision 6).
17. **Record shapes (assumption).** `close_suite:` holds `tree`, `gate_set`, `ran_at`, `ok`,
    `failing` and `duration_seconds`. `broad_run:` gains `gate_set` and `duration_seconds`; readers
    treat both as optional. Same writer, same degrade-to-None reader as `read_gate_broad_run`.
18. **Event payloads (assumption).** `close_suite_result`: `gate`, `tree`, `gate_set`, `ok`,
    `failing`, `duration_seconds`, as `broad_run_result`. `broad_run_result.tree` now carries the
    record's key (`_reuse_tree_key`), so a reuse can be matched to it, and gains `gate_set`.
    `broad_run_reused` / `close_suite_reused`: `gate`, `tree`, `gate_set`, `ran_at`,
    `reused_event` — `{event_type, timestamp}` of the latest green result event in this feature's
    `events.jsonl` with the same gate, tree and gate set, or `null` when none is found. A reuse event
    is flushed and committed as bookkeeping, as a clean run is today.
19. **The halt (assumption).** `format_close_suite_failure` renders the six parts under
    `escalation._PART_HEADINGS`, as `format_human_unit_brief` does: what ran, which gates failed
    on which tree, why no unit is charged, the options (fix on this branch and re-run; move the gate
    out of `tier: close`; abandon) and a recommendation. A gate the environment refused takes the
    existing `could_not_run` path, as in the broad run.
20. **One seat function (assumption).** The seat's body in `run()` (criteria repair, broad run,
    now the close suite) moves into `pre_close_verification(...)`, called at the same place and
    returning either "proceed" or the exit code. The oracle's re-close cases call it directly; its
    first-close case runs `loop.run`.
21. **The close's prompt section (assumption).** `format_verification_record_section(wu,
    feature_dir)`, appended by `prepare_unit_dispatch` after `## Close profile`, for `close` units
    only. `## Driver verification at this tree` names, per record: fresh or reused (from the latest
    result-or-reuse event for the gate), `ran_at`, `ok`, and the gate names (from the current
    `verification.yml` for that tier, which the `gate_set` match guarantees are the ones that ran).
    It tells the close not to re-run those suites and to cite the record in `## Measurements`. A
    record at a different key is reported as not covering this tree; no `tier: close` gate is
    reported as "none declared". Under both close profiles the section is the same and neither
    profile's requirements change.
22. **The judge's bundle (assumption).** `JudgeBundle` gains `verification_runs`, default `None`
    (the prompt is byte-identical when `None`), rendered as `## The driver's verification runs` with
    the same facts. It adds no rule: the judge's step 2 ("re-run every oracle a criterion names")
    stands, unlike FEAT-LOOP-2026-0261's rule 7 for an oracle the judge cannot run.
23. **Close-discipline §5 (assumption).** It says a `broad` oracle re-runs on every close attempt.
    A driver record at the current key is a fresh measurement of this exact tree, not a green carried
    from an earlier attempt, so §5 gains: a `broad` criterion may cite the driver's broad-run or
    close-suite record at the current key, recorded for the current attempt, instead of re-running.
    `lint_closing` needs no change.
24. **Run activity and phase (assumption).** `progress.ACTIVITIES` gains `close_suite`, documented
    in `docs/status-file.md`; `SCHEMA_VERSION` is unchanged, since no existing key changes meaning.
    The close suite's per-gate `gate_result` events carry `phase: close`.
25. **No new module (assumption).** All code lands in `loop.py`, `judge.py`,
    `changelog_fragments.py` and `progress.py`, so `arm_eval.JUDGE_MODULES` is unchanged. Every new
    public function has a caller in `run()` or another driver function; the caller ratchet's
    `BASELINE` gains nothing unless a function ends up referenced only as a default value.
26. **Close profile and autonomy (assumption).** Six substantive units, so no `close_profile:` key
    (`full`). Autonomy `auto`; the judge-surface edits halt the terminal close for the operator's
    `judge_edit_acknowledged`.
27. **This feature's own close cannot show the saving (assumption).** This repository declares no
    `tier: close` gate, and its close runs once. The gate measures the wiring on fixtures, and the
    close records a falsifiable prediction for the first consumer re-close
    (`[FEAT-LOOP-2026-0056/G2-CLOSE/a-cache-cannot-prove-itself-on-attempt-one]`). CI
    (`scripts/smoke-test.sh` through `gate_commands.iter_code_gates`) runs every `code` gate
    regardless of tier, unchanged.

**Judge surfaces.** This feature edits `loop.py`, `judge.py` and `changelog_fragments.py`
(`arm_eval.JUDGE_MODULES`), `.specfuse/rules/` and their packaged copies, the packaged templates,
`verification.yml.example` and `specfuse/loop/data/schemas/driver-event.schema.json`. The terminal
close is therefore expected to halt before the close for the operator's `judge_edit_acknowledged`
on `WU-90-gate-1-close.md` and `/unblock-wu`. No unit writes that field.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep commands run:**
  - `grep -n "def gate_broad_run_check\|def read_gate_broad_run\|def write_gate_broad_run\|def _current_tree_hash\|_current_tree_hash(\|broad_run_result\|broad_run_gate_failure\|def write_frontmatter_block\|def resolve_gate_tiers" specfuse/loop/*.py`
  - `grep -n "\"tier\"\|'tier'\|tier: broad\|\"broad\"" specfuse/loop/*.py`
  - `grep -rn -i "close_suite\|close suite\|tier: close\|broad_run_reused" specfuse/loop/*.py .specfuse/rules plugins/specfuse/skills docs`
  - `grep -n "_reuse\|reuse" specfuse/loop/loop.py`
  - `grep -n "def probe_baseline\|def order_gate_set\|def load_verification" specfuse/loop/loop.py`
  - `grep -n "^def \|FRAGMENT_DIR\|CHANGELOG_FILE" specfuse/loop/changelog_fragments.py`
  - `grep -n "DriverOracleRecord\|driver_oracle\|def build_judge_bundle\|def render_judge_prompt" specfuse/loop/judge.py`
  - `grep -n "def format_close_profile_section\|def prepare_unit_dispatch\|def format_human_unit_brief" specfuse/loop/loop.py`
- **Verdict:** found and extended, not rebuilt. `gate_broad_run_check` with
  `read_gate_broad_run`/`write_gate_broad_run` is the reuse mechanism this feature copies for the
  close suite (decision 1); "Tree-keyed the same way `gate_baseline_check` is … A tree with no prior
  record, or one that has moved, always re-runs" is the property, and its "Reuse only a GREEN
  record" comment is the rule decision 1 keeps. `resolve_gate_tiers` is the one place a tier's
  meaning is defined ("the meaning of the annotation is defined in one place") and gains `close`.
  `_current_tree_hash` is the key; decision 11 keeps it and adds a sibling for reuse records.
  Second hit, not reused: the per-gate PASS cache (`gate_cache_key`, FEAT-LOOP-2026-0253/T03),
  which serves only the per-attempt run and needs `inputs:` declared ("This is the only run that may
  reuse a gate's earlier PASS"); the close suite follows the record shape of the broad run instead,
  so both reuse records read the same way. Also reused: `changelog_fragments`'s mode routing
  (`layout.load(root).changelog.mode`) for decision 12; `format_close_profile_section` and its
  `prepare_unit_dispatch` append for decision 21; `DriverOracleRecord`'s optional-bundle-field shape
  for decision 22; `format_human_unit_brief`'s use of `escalation._PART_HEADINGS` for decision 19.
  No `tier: close`, close suite or reuse event exists (the third grep has no hit).

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

- **What does each new check report on an input already in its intended final state?** Zero. The
  new configuration error (decision 8) fires only on a `tier` outside `narrow`, `broad`, `close`;
  this repository's `verification.yml` and both copies of `verification.yml.example` declare only
  `tier: broad`, and the previous scaffold documented no other value. The `close_suite_gate_failure`
  halt fires only when a declared `tier: close` gate fails; with none declared the close set is
  empty, nothing runs and nothing halts. The `needs:` error (decision 10) fires only on a
  `tier: close` gate depending on a gate outside the close set, a configuration that cannot have
  existed before this feature.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0266/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0266/T02
        file: WU-02-reuse-key.md
        depends_on: [FEAT-LOOP-2026-0266/T01]
      - id: FEAT-LOOP-2026-0266/T03
        file: WU-03-reuse-events-and-halt.md
        depends_on: [FEAT-LOOP-2026-0266/T02]
      - id: FEAT-LOOP-2026-0266/T04
        file: WU-04-close-and-judge-told.md
        depends_on: [FEAT-LOOP-2026-0266/T03]
      - id: FEAT-LOOP-2026-0266/T05
        file: WU-05-tier-validation-and-preamble.md
        depends_on: [FEAT-LOOP-2026-0266/T04]
      - id: FEAT-LOOP-2026-0266/T06
        file: WU-06-docs-rules-skills.md
        depends_on: [FEAT-LOOP-2026-0266/T05]
      - id: FEAT-LOOP-2026-0266/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0266/T06]
```

## Post-merge checklist

- On a consumer repository, move the functional suite into a `tier: close` gate in its
  `.specfuse/verification.yml` and drop "run the full functional suite" from its close unit's
  acceptance criteria.
- On that consumer, confirm a re-close after a bookkeeping-only change (`.specfuse/` and changelog
  only) reuses the suite: one `close_suite_reused` event, no `close_suite_result`, no suite time in
  the close; and that a re-close after a code change re-runs it (`close_suite_result`).
- On that consumer, confirm a red `tier: close` gate halts the gate before the close with
  `close_suite_gate_failure`, and that the next run after a fix re-runs it.

## Notes

- Ceremony: six implementation units, one gate, one terminal `close` (planned substantive count 6,
  under the ≤ 12 single-gate line in `docs/methodology.md` §6). No human decision sits between the
  parts, so a second gate would only add a `plan-next`, a `close-intermediate` and a wait.
- Every unit except T06 edits `loop.py`, and T06 documents what they shipped, so they run in
  sequence.
- The oracle grows: T01 creates `tests/test_close_suite_oracle.py` with the first end-to-end
  cases, and T02 and T03 each add a class to it; T04 keeps its prompt and judge cases in its own
  module and lists the oracle in `runs_tests:`. The driver runs the oracle on every attempt of
  every unit, so no unit may add a case the code it ships does not already satisfy.
- The feature ID was reserved by its own roadmap row (PR #3848); `ids confirm` lists only that
  reservation.
