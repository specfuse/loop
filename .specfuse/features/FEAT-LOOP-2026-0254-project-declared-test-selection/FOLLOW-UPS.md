# Follow-ups — FEAT-LOOP-2026-0254

One entry is still open after the re-close: #3652, now narrowed to one sentence of its re-run
condition. #3653 is discharged.

## Discharged on the re-close: #3653 (`runs_tests:` list with a non-string item)

**Re-run condition.** `load_wu` raises, naming `runs_tests`, for each of the three lists, a test
pins all three, and the lint message says that a list item is not a string.

**Result: satisfied.** A direct probe showed `load_wu` raising for `[3]`, `[true]` and the
block-style list holding `a: b`, each message ending `list item <item> is not a string`, and
`lint_plan.wu_frontmatter_errors` returning the same text (probe script exit 0).
`test_non_string_runs_tests_item_fails_lint_and_parse` passes in the oracle run (38 tests,
exit 0). On the pre-T07 pinned build it fails (`FAILED (failures=3)`, `ValueError not raised`).

## Recommended follow-ups, not filed

These are verification gaps, not failed criteria, so they have no filed entry. `PLAN.md`'s
post-merge checklist does not cover either one.

- Confirm that real Gradle accepts the rendered `--tests <class>` selection.
- After a release carries `--show-narrow`, check from session transcripts whether sessions run it.

## Open

### Definition of done 6: a path-keyed `changed_path_map` mapping is not a CONFIGURATION ERROR

**Tracked as #3652.**

**Criterion, verbatim (as amended by decision 2a).**

> **Configuration errors.** A `runs_tests:` that is not a string or list of strings is a
> `specfuse lint` error and fails the unit's parse with the field named, and so is a list
> holding an item that is not a string. At verify time, a
> `runs_tests:` path under `test_roots` that does not exist, a `changed_path_map` that is not
> a list of entries each holding exactly a non-empty `paths` list of non-empty strings and a
> `tests` list of non-empty strings, an `always` that is not a list of
> strings, or a map or `always` pathspec entry matching no file, is refused as a
> CONFIGURATION ERROR naming `.specfuse/verification.yml` (or the unit file), the gate and
> the entry, before any gate runs.

**Original re-run condition, last-but-one sentence, which decision 2a does not amend.**

> A key the parser still cannot read ends in a `CONFIGURATION ERROR`, not a bare
> `MiniYAMLError`.

**Evidence.** A temporary `.specfuse/verification.yml` declaring `changed_path_map:` followed by
`"docs/**": []`, probed on this tree (probe script exit 0):

| Entry point | Result |
|---|---|
| `loop.verify()` | raises `MiniYAMLError: line 7: unsupported key '"docs/**"' …` |
| `loop.show_narrow()` | raises the same bare `MiniYAMLError` |
| `loop.run()` | returns 1, prints `.specfuse/verification.yml is malformed — line 7: …` and `No WUs were touched.` |

No gate runs, and `specfuse run` names the file and line. It does not say CONFIGURATION ERROR,
does not name the gate or entry, and does not show the list shape. A mapping with a plain-name
key (`docs: []`) does get the intended error. T06's criterion 3 and
`TestConfigErrors` use only that plain-name case, and no T06–T08 criterion carried the sentence
quoted above.

**The rest of #3652's re-run condition, as amended, is satisfied.** The entry shape loads through
`load_verification()`; `_miniyaml.py` is identical to the pre-feature build (`cmp` exit 0);
`tests.test_miniyaml_equivalence` is green (13 tests, exit 0); `TestFiringRateReplay` writes its
map to a real file and all six rows narrow; `TestShippedExampleLoads` loads the uncommented
example.

**Re-run condition.** On a real file holding a path-keyed `changed_path_map` mapping, `verify()`
and `--show-narrow` report a CONFIGURATION ERROR naming `.specfuse/verification.yml` instead of
raising `MiniYAMLError`, a test pins it, `_miniyaml.py` stays unchanged and
`tests.test_miniyaml_equivalence` stays green. Then drop the "Known limit" sentence from the
`changed_path_map` changelog fragment. An operator who judges the existing `is malformed`
refusal sufficient can instead amend this sentence and clause 6. That is a change to the
definition of done, which this close cannot make.

### Definition of done 8 (no prose surface still states that the selection is `produces:` only)

**Tracked as #3654.**

This is not true on this tree. `.specfuse/verification.yml` lines 49-54, the repository's live gate config, was not updated. It still says `{selected_test_modules}` is replaced with the unit's declared test paths, meaning "its `produces:` entries under tests/". It also says that "An empty selection (no `produces:` path under tests/) falls back to the full `command`".

The second statement is now false. I probed a unit with empty `produces:` and one `runs_tests:` path, on a gate with no `narrow_selection`. It narrowed to `echo tests.test_a` and did not fall back.

The shipped example has a leftover of the same rule at line 101-103, in both `.specfuse/verification.yml.example` and `specfuse/loop/data/verification.yml.example`: "produces: entries under one of these roots are what gets selected; entries elsewhere are ignored". A paragraph just above it describes the union, so the file now contradicts itself.

The fix is to reword both comments to cover `runs_tests:` and the gate's other sources, then re-sync the mirror.

- command: `grep -n -A1 "declared test paths (its\|no \`produces:\` path under" .specfuse/verification.yml`
- exit: 0
- command: `grep -n "are what gets selected" .specfuse/verification.yml.example specfuse/loop/data/verification.yml.example`
- exit: 0
- command: `python3 -I $TMPDIR/probe.py` (empty `produces:`, `runs_tests: [tests/test_a.py]`; printed `['tests.test_a'] echo tests.test_a`)
- exit: 0

### Definition of done 9 (every existing test passes unchanged, apart from edits forced by new report text)

**Tracked as #3655.**

The literal wording is not met. The existing test in `tests/test_changed_file_test_selection.py` was edited to call `loop.resolve_narrow_selection(...).modules`. The reason was that T04H removed the pre-existing function `resolve_narrow_test_selection`, as WU-04H criterion 3 directed and as PLAN.md's mechanism search shows the function already existed. New report text did not force this edit, and that is the only exception clause 9 allows.

The assertion I read still expects the same values, so I saw no weakening, and the module passes. To resolve this, either amend clause 9 to allow this edit and name it in the close, or restore the old call path. I did not open RETROSPECTIVE.md, so I make no claim about whether the close names the edit there.

- command: `grep -n "loop.resolve_narrow_selection(" tests/test_changed_file_test_selection.py`
- exit: 0
