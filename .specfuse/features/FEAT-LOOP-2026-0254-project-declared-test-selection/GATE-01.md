---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_declared_test_selection -v -b"
cost_budget_usd: 26.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:2e29b2f7e073a0cbe290f01d3b397e1cdd10c81c:3d60ef96fb667d2524acf7a606d205fec42b1100:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:48ace0ac1d837e01410aab6eeabf97147ce20d1d:4acc6dfc5e8cece358c167d876515eba4a39a500:52742f5b7afa805e08b788f48dc65c1da370a924:826f057519956f39badfc1ac656468bc1e15783e:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:93fcfb63521a02b780b7962e3794e641dec64513:9461026ecf90885c05f201114f71b00c653e8909:acf4aa0e3f1bbf003566ea65b43b9c42eb054508:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f1cfc38b1da61a718b98c09303f6c674f432304f:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-11-30T13:11:04.343965+00:00
  ok: true
  failing: []
---

# Gate 1 — a project declares the tests a unit runs and the tests its changed paths break

## Definition of done

**Stated as an outcome.** In temporary repositories with a `verification.yml` whose `tests`
gate declares a `narrow_command` and a stub runner that records its arguments, where every gate under test is written to the
repository's `.specfuse/verification.yml` and read by `verify()` through `load_verification()`
(never handed over as a Python dict):

1. **Defaults unchanged.** With no `runs_tests:` on the unit and no `changed_path_map` or
   `always` on the gate, the resolved per-attempt command and the fallback note are
   byte-identical to before this feature, for the default (Python) selection and for the
   Maven (`format: class_name`, `separator: ","`) and Gradle
   (`item_template: "--tests {module}"`) shapes, including the fallback to the full command
   on an empty selection.
2. **`runs_tests:`.** A unit's `runs_tests:` paths under the gate's `test_roots` join its
   `produces:` selection, rendered and joined by the gate's `narrow_selection`, each item once,
   in sorted order. Paths outside `test_roots` select nothing on that gate. A `runs_tests:`
   path that the attempt did not change raises none of `produces_not_in_diff`,
   `deliverable_missing` or `no_deliverable_files`.
3. **`changed_path_map` and `always`.** The changed paths are the attempt's tracked changes
   against `HEAD` plus untracked, non-ignored files, minus everything under the feature's own
   folder. Each changed path under `test_roots` selects itself. A changed path matching one or
   the `paths` of one or more map entries (`changed_path_map` is a list of
   `{paths: [...], tests: [...]}` entries, decision 2a) selects every test those entries list (a pathspec entry expands to the
   tracked or untracked test files it matches). A path matched only by entries with an empty
   list selects nothing and forces no fallback. A changed path matching no key and lying
   outside `test_roots` and matching no entry makes the gate run its full command. `always`
   entries join every selection that narrows. `paths` and test pathspec entries are matched with `inputs:`'s pathspec
   semantics.
4. **Firing rate.** A replay fixture reproduces #3562's five failed attempts (paths and test
   names from that issue's table, under a Maven-shaped tree) plus a docs-only change. With the
   map from #3562 and an entry with `paths: ["docs/**"]` and `tests: []`, all six narrow (none falls back), and each of the five
   selections includes the test that caught that attempt.
5. **Recorded.** For a gate declaring `narrow_command`, the attempt's `gate_result` event
   carries `selection`: `narrowed` (bool), `produces`, `runs_tests`, `changed_path_map`,
   `always` (the items each contributed) and `unmapped` (changed paths that forced the
   fallback, sorted). The fallback note names the unmapped paths, at most 10, plus a count of
   the rest.
6. **Configuration errors.** A `runs_tests:` that is not a string or list of strings is a
   `specfuse lint` error and fails the unit's parse with the field named, and so is a list
   holding an item that is not a string. At verify time, a
   `runs_tests:` path under `test_roots` that does not exist, a `changed_path_map` that is not
   a list of entries each holding exactly a non-empty `paths` list of non-empty strings and a
   `tests` list of non-empty strings, an `always` that is not a list of
   strings, or a map or `always` pathspec entry matching no file, is refused as a
   CONFIGURATION ERROR naming `.specfuse/verification.yml` (or the unit file), the gate and
   the entry, before any gate runs.
7. **Preview.** `specfuse run --show-narrow <WU-ID>` prints, for each gate in that unit's
   narrow tier that declares `narrow_command`, the gate name and the exact command `verify()`
   would run on the current working tree, then exits 0 without writing to the feature folder,
   `STATUS.json` or git.
8. **Documented.** `verification.yml.example`, the verification skill, `docs/methodology.md`
   §2 and the dispatch prompt describe `runs_tests:`, `changed_path_map`, `always` and
   `--show-narrow`, and no prose surface still states that the selection is `produces:` only.
   The example's `changed_path_map` block, uncommented, loads with `load_verification()`.
   "Prose surface" means (decision 9b): user-facing documents, shipped and live config
   comments, skills, rules, templates, the dispatch prompt, and comments and docstrings under
   `specfuse/`. Test files, changelog history and feature records are outside it.
9. **Nothing else changes.** Every existing test passes unchanged, apart from edits forced by
   new report text a text-matching assertion picks up, or by a unit of this feature removing a
   duplicate function (decision 9a), or a docstring-only edit that changes no code line
   (decision 9b); no such edit removes or weakens an assertion, and each is named in the close.

The `feature_oracle` proves 1–7. It is red on the current tree; `FEAT-LOOP-2026-0254/T01` is the
walking skeleton that creates `tests/test_declared_test_selection.py` and turns clauses 1 and 2
green (apart from the deliverable-check part of 2), with every other class `unittest.skip`
naming its owner (T02–T04). A skip surviving to the close is a hollow oracle.

### Absent-key defaults (the contract clause 1 asserts)

| Key | Absent means | Reproduces |
|---|---|---|
| `runs_tests:` (unit) | `[]` | selection from `produces:` only, as `select_narrow_test_modules` today |
| `narrow_selection.changed_path_map` | no entries | no changed-path source; `CHANGED_FILE_SELECTION_ENABLED` alone decides the coverage half, as today |
| `narrow_selection.always` | `[]` | nothing added |

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Selection is read from the runner, not the report.** Clauses 2–4 assert on the arguments
  the stub runner recorded.
- **Positive controls.** Clause 3 pairs each narrowing case with the one-path change that makes
  it fall back; clause 4's replay is paired with the same replay minus one map key, which must
  fall back.
- **Firing rate, not only correctness.** Clause 4 is the guard against a fallback that fires on
  every attempt.
- **No reading chosen silently.** A unit that finds a clause ambiguous blocks and names it.
- **Expected self-halt.** `loop.py` and the `verification.yml` examples are judge surfaces;
  acknowledge the stop with your own reason and `/unblock-wu`.

## Reflection notes

<Written by the human at review time.>
