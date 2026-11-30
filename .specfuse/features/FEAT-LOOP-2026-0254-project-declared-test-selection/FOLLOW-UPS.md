# Follow-ups — FEAT-LOOP-2026-0254

One entry is open: two docstrings in `specfuse/loop/loop.py` still state the `produces:`-only
rule (Definition of done 8). Every earlier entry is discharged.

## Discharged

Each re-run condition was run again in the fourth close, on the current tree.

| Earlier entry | Check | Exit | Result |
|---|---|---|---|
| #3652, a rejected `verification.yml` is a CONFIGURATION ERROR | probe: six broken map shapes through `verify()` and `show_narrow()` on real files | 0 | all twelve calls report CONFIGURATION ERROR naming the file; no gate ran; no traceback |
| #3652 | `python3 -m specfuse.loop.loop --show-narrow` on a path-keyed map in a temporary directory | 1 | the intended error on a refusal; no traceback |
| #3652 | `TestUnparsableMapIsAConfigError`, inside the oracle run | 0 | green |
| #3652 | `cmp` of `_miniyaml.py` against the pre-feature pinned build | 0 | identical |
| #3652 | `python3 -m unittest tests.test_miniyaml_equivalence -b` | 0 | 13 tests |
| #3652 | `grep -c "Known limit"` over this feature's fragments | count 0 in all 7 | sentence is gone |
| #3653, non-string `runs_tests:` item | `TestRunsTestsConfigErrors`, inside the oracle run | 0 | green. The direct probe of the second close was not repeated |
| #3654, the two stale `verification.yml` comments | `grep -n "declared test paths (its\|no \`produces:\` path under" .specfuse/verification.yml` | 1 | gone |
| #3654 | `grep -n "are what gets selected; entries elsewhere"` on both example files | 1 | gone |
| #3654 | `grep -n "are what gets selected"` on both example files, as first recorded | 0 | still matches line 103, in the reworded sentence, which now names `produces:`, `runs_tests:` and self-selecting changed paths |
| #3654 | probe: empty `produces:`, one `runs_tests:` path | 0 | runner received `["tests.test_a"]`, as the new comments say |
| #3655, clause 9 and the edited call site | decision 9a in `PLAN.md` and clause 9 in `GATE-01.md` allow the edit; `RETROSPECTIVE.md` names it | n/a | satisfied; see "Pre-existing tests changed" |

#3654 named two comments, and both are fixed. The entry below is the same clause on a different
file, which #3654 did not list. This close did not touch any issue on GitHub.

## Recommended follow-ups, not filed

These are verification gaps, not failed criteria, so they have no filed entry. `PLAN.md`'s
post-merge checklist does not cover either one.

- Confirm that real Gradle accepts the rendered `--tests <class>` selection.
- After a release carries `--show-narrow`, check from session transcripts whether sessions run it.

## Open

### Definition of done 8: two `loop.py` docstrings still state the `produces:`-only rule

**Tracked as #3658.**

**Criterion, verbatim.**

> **Documented.** `verification.yml.example`, the verification skill, `docs/methodology.md`
> §2 and the dispatch prompt describe `runs_tests:`, `changed_path_map`, `always` and
> `--show-narrow`, and no prose surface still states that the selection is `produces:` only.
> The example's `changed_path_map` block, uncommented, loads with `load_verification()`.

The first and last sentences' checks pass. The failure is "no prose surface still states".

**Evidence.**

1. `verify()`'s docstring says a gate runs its narrow command instead of its full one "when the
   WU's `produces:` selects at least one test path."
2. `select_narrow_test_modules`'s docstring says that "a unit whose `produces:` names no test
   path selects nothing here, which `resolve_narrow_command` falls back to the gate's full
   command for". Its first paragraph, about that function's own `produces:` half, is accurate.
   The sentence about `resolve_narrow_command` is not. It is the same claim #3654 reported in
   `.specfuse/verification.yml`.

- command: `grep -n "of its full one when the WU's \`produces:\` selects" specfuse/loop/loop.py`
- exit: 0
- command: `grep -n "whose \`produces:\` names no test path selects nothing here" specfuse/loop/loop.py`
- exit: 0
- command: probe calling `loop.verify()` for a unit with empty `produces:` and `runs_tests: [tests/test_a.py]`
- exit: 0 (`verify ok=True runner args=["tests.test_a"]`, so the narrow command ran)

T10's own live attempt shows the same: its `selection` has `produces: []`, two `runs_tests`
items and `narrowed: true`.

**Re-run condition.** Both greps above exit 1. The two docstrings describe the union
(`produces:`, `runs_tests:`, `changed_path_map`, `always`) and the unmapped-path fallback, or
say nothing about when `verify()` narrows. A search of `specfuse/loop/*.py` comments and
docstrings finds no other sentence saying that only `produces:` makes a gate narrow. No
non-comment, non-docstring line of `loop.py` changes. `loop.py` is a judge surface, so expect
the judge-editing stop. An operator who holds that code docstrings are not "prose surfaces" can
instead amend clause 8 to say which surfaces it covers. That changes the definition of done,
which this close cannot do.
