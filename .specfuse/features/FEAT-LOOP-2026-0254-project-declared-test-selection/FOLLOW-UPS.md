# Follow-ups — FEAT-LOOP-2026-0254

No entry is open. Every earlier entry, including #3659, is discharged.

## Discharged

Rows below the first were measured in the fifth close. The sixth close re-ran the #3658 and #3654
greps, the fragment check and the "Known limit" count; `RETROSPECTIVE.md` has its measurements.

| Earlier entry | Check | Exit | Result |
|---|---|---|---|
| #3659, test module docstring (sixth close) | `grep -n "its \`produces:\` entries under" tests/test_tiered_verification_e2e.py` | 1 | gone; the docstring names the union |
| #3659, no code line changed (sixth close) | bytecode of the current source against the pre-T12 pytest cache | n/a | only the docstring and one class line number differ |
| #3659, clauses amended (sixth close) | read of decision 9b in `PLAN.md` and clauses 8 and 9 in `GATE-01.md` | n/a | present; no counterexample found on the named surfaces |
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
- `verify()`'s docstring and the tiered-verification test's docstring list "changed paths under
  `test_roots`" without saying that this applies only when the gate declares `changed_path_map`.
  The dispatch prompt, methodology sentence and example summary omit that source.
- The empty-selection fallback note lists what `produces:` offered, but not a `runs_tests:` path
  that lay outside `test_roots`.

## Open

None.

### T04#2

**Tracked as #3660.**

Definition-of-done clause 7 is not met: `specfuse run --show-narrow <WU-ID>` does not always print the exact command `verify()` would run. `show_narrow` prints the resolved `gate["command"]`, but `_run_gate` (specfuse/loop/loop.py:7247) also substitutes `{feature_dir}` before running it. `verification.yml.example` documents that placeholder.

Reproduction: the probe subclasses `TestShowNarrow`, so it uses the same temporary repo, a real `.specfuse/verification.yml` and the stub runner. The only change is `narrow_command: "<runner> --report {feature_dir}/r {selected_test_modules}"`. It calls `loop.main()` with `--show-narrow`, then `verify()` on the same tree, which returned ok=True.
- Preview printed: `... runner.py --report {feature_dir}/r tests.test_own`
- Runner recorded: `['--report', '<tmp repo>/.specfuse/features/FEAT-ACME-2026-0001-x/r', 'tests.test_own']`

The assertion that the printed command equals the recorded one failed. The existing `TestShowNarrow` cases pass only because their gates do not use the placeholder.

- command: `python3 $TMPDIR/probe_fd.py`
- exit: 1
