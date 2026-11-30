# Follow-ups — FEAT-LOOP-2026-0254

One entry is open: the module docstring of `tests/test_tiered_verification_e2e.py` still states
the `produces:`-only rule (Definition of done 8). Every earlier entry, including #3658, is
discharged.

## Discharged

Each check was run again in the fifth close, on the current tree.

| Earlier entry | Check | Exit | Result |
|---|---|---|---|
| #3658, two `loop.py` docstrings | `grep -n "of its full one when the WU's \`produces:\` selects" specfuse/loop/loop.py` | 1 | gone |
| #3658 | `grep -n "whose \`produces:\` names no test path selects nothing here" specfuse/loop/loop.py` | 1 | gone |
| #3658 | read of both docstrings | n/a | `verify()` names the union and the fallback and points at `resolve_narrow_selection`; `select_narrow_test_modules` says it is the `produces:` half only |
| #3658 | sentence search of comments and docstrings in `specfuse/**/*.py` for `produces` near selection words | 0 | 6 hits, none says only `produces:` makes a gate narrow |
| #3658, no code line changed | AST comparison, docstrings removed, against the `loop.py` pinned before T11; text `diff` of the same pair | 0; 1 | `same`; the only differing lines are in the two docstrings. A copy with one constant flipped printed `DIFFERENT` |
| #3652, a rejected `verification.yml` is a CONFIGURATION ERROR | probe: six broken map shapes through `verify()` and `show_narrow()` on real files | 0 | all twelve calls report CONFIGURATION ERROR naming the file; no gate ran; no traceback |
| #3652 | `python3 -m specfuse.loop.loop --show-narrow FEAT-X-2026-0001/T01 --feature FEAT-X-2026-0001-x` on a path-keyed map in a temporary directory | 1 | the intended error on a refusal; no traceback |
| #3652 | `TestUnparsableMapIsAConfigError`, `TestConfigErrors`, inside the oracle run (real files; `grep -n "cfg="` over the module exits 1) | 0 | green |
| #3652 | `cmp` of `_miniyaml.py` against the pre-feature pinned build | 0 | identical |
| #3652 | `python3 -m unittest tests.test_miniyaml_equivalence -b` | 0 | 13 tests |
| #3652 | `grep -c "Known limit"` over this feature's fragments | count 0 in all 7 | sentence is gone |
| #3653, non-string `runs_tests:` item | `TestRunsTestsConfigErrors`, inside the oracle run (lint and parse) | 0 | green |
| #3653 | direct probe of `loop.load_wu` on six values | 0 | `[1]`, a block list holding `1`, a mapping or `true` are refused naming `runs_tests`; a string and a string list parse |
| #3654, stale `verification.yml` comments | `grep -n "declared test paths (its\|no \`produces:\` path under" .specfuse/verification.yml` | 1 | gone |
| #3654 | `grep -n "are what gets selected; entries elsewhere"` on both example files | 1 | gone |
| #3654 | `grep -n "are what gets selected"` on both example files | 0 | matches line 103, in the reworded sentence, which names `produces:`, `runs_tests:` and self-selecting changed paths |
| #3655, clause 9 and the edited call site | decision 9a in `PLAN.md` and clause 9 in `GATE-01.md` allow the edit; `RETROSPECTIVE.md` names it | n/a | satisfied |

This close did not touch any issue on GitHub.

## Recommended follow-ups, not filed

These are verification gaps or wording notes, not failed criteria, so they have no filed entry.
`PLAN.md`'s post-merge checklist does not cover the first two.

- Confirm that real Gradle accepts the rendered `--tests <class>` selection.
- After a release carries `--show-narrow`, check from session transcripts whether sessions run it.
- `verify()`'s docstring lists "changed paths under `test_roots`" as a source without saying that
  this applies only when the gate declares `changed_path_map`.
- The empty-selection fallback note lists what `produces:` offered, but not a `runs_tests:` path
  that lay outside `test_roots`.

## Open

### Definition of done 8: a test module docstring still states the `produces:`-only rule

**Tracked as #3659.**

**Criterion, verbatim.**

> **Documented.** `verification.yml.example`, the verification skill, `docs/methodology.md`
> §2 and the dispatch prompt describe `runs_tests:`, `changed_path_map`, `always` and
> `--show-narrow`, and no prose surface still states that the selection is `produces:` only.
> The example's `changed_path_map` block, uncommented, loads with `load_verification()`.

The first and last sentences' checks pass. The failure is "no prose surface still states".

**Evidence.** The module docstring of `tests/test_tiered_verification_e2e.py` says, in the
present tense, that a gate may declare `narrow_command` "to run a cheaper command scoped to the
dispatched unit's own declared test paths (its `produces:` entries under `tests/`) per attempt".
This is close to the wording #3654 reported in `.specfuse/verification.yml`.

- command: `grep -n "its \`produces:\` entries under" tests/test_tiered_verification_e2e.py`
- exit: 0 (line 14)
- command: probe calling `loop.verify()` for a unit with empty `produces:` and `runs_tests: [tests/test_a.py]`
- exit: 0 (runner args `['tests.test_a']`, so the sentence is false)

The docstring predates this feature. Earlier sweeps for this clause did not search `tests/`.

**Re-run condition.** One of these two, chosen by the operator.

1. **Amend clause 8** in `GATE-01.md`, with a dated decision in `PLAN.md`, to name the surfaces
   it covers: user-facing documents, shipped and live config comments, skills, rules, templates,
   the dispatch prompt, and comments and docstrings in `specfuse/`. Test files, changelog
   history and feature records are outside it. Under that wording this close's searches find no
   counterexample, and no file needs repair.
2. **Repair the docstring.** The `grep` above exits 1, and the docstring names the union or says
   nothing about which tests are selected. Only that docstring changes. A sentence search of
   comments and docstrings in `specfuse/`, `tests/`, `scripts/` and `.specfuse/scripts/`, plus
   the Markdown and YAML surfaces, finds no other present-tense statement of the rule. Because
   clause 9 says existing tests pass unchanged and its listed exceptions do not cover a
   docstring edit, clause 9 also needs a dated amendment allowing a docstring-only edit that
   changes no code line.
