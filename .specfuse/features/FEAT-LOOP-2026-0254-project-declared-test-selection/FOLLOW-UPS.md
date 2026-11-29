# Follow-ups — FEAT-LOOP-2026-0254

### Definition of done 3 and 4: a real `verification.yml` cannot declare a path-keyed `changed_path_map`

**Tracked as #3652.**

**Criterion 3, verbatim.**

> **`changed_path_map` and `always`.** The changed paths are the attempt's tracked changes
> against `HEAD` plus untracked, non-ignored files, minus everything under the feature's own
> folder. Each changed path under `test_roots` selects itself. A changed path matching one or
> more map keys selects every test those entries list (a pathspec entry expands to the
> tracked or untracked test files it matches). A path matched only by entries with an empty
> list selects nothing and forces no fallback. A changed path matching no key and lying
> outside `test_roots` makes the gate run its full command. `always` entries join every
> selection that narrows. Keys and pathspec entries are matched with `inputs:`'s pathspec
> semantics.

**Criterion 4, verbatim.**

> **Firing rate.** A replay fixture reproduces #3562's five failed attempts (paths and test
> names from that issue's table, under a Maven-shaped tree) plus a docs-only change. With the
> map from #3562 and `"docs/**": []`, all six narrow (none falls back), and each of the five
> selections includes the test that caught that attempt.

**Evidence.** The commented `changed_path_map` block of `.specfuse/verification.yml.example`,
uncommented into a temporary `verification.yml` and read with `loop.load_verification()`, exits
1: `MiniYAMLError: line 8: unsupported key '"src/main/resources/specfuse-generator/csharp/**"'
— keys must match [A-Za-z_][A-Za-z0-9_-]*`. `"docs/**": []`, `"*.md": []`, `pom.xml: []` and
`src/main: []` are refused the same way. A flow mapping is refused too. Only plain-name keys
such as `src` and `docs` load. The rule is `_VALID_KEY_RE` in `specfuse/loop/_miniyaml.py`.
The oracle passes (35 tests, exit 0) because the map and replay classes pass `cfg` as a dict.

**Re-run condition.** `load_verification()` accepts a quoted path or glob key under
`changed_path_map`, without loosening keys that must stay strict elsewhere, and keeps
`tests.test_miniyaml_equivalence` green. `TestFiringRateReplay` writes its map, including
`"docs/**": []`, to a real `verification.yml` that `verify()` loads itself, and all six rows
narrow. A test uncomments the shipped example's block and loads it. A key the parser still
cannot read ends in a `CONFIGURATION ERROR`, not a bare `MiniYAMLError`. Then drop the
"Known limit" sentence from the `changed_path_map` changelog fragment.

### Definition of done 6: a `runs_tests:` list with a non-string item passes the unit's parse

**Tracked as #3653.**

**Criterion, verbatim.**

> **Configuration errors.** A `runs_tests:` that is not a string or list of strings is a
> `specfuse lint` error and fails the unit's parse with the field named. At verify time, a
> `runs_tests:` path under `test_roots` that does not exist, a `changed_path_map` that is not
> a mapping of non-empty strings to lists of strings, an `always` that is not a list of
> strings, or a map or `always` pathspec entry matching no file, is refused as a
> CONFIGURATION ERROR naming `.specfuse/verification.yml` (or the unit file), the gate and
> the entry, before any gate runs.

**Evidence.** `loop.load_wu` on temporary unit files returns `['3']` for a list holding `3`,
`['True']` for a list holding `true`, and `["{'a': 'b'}"]` for a list holding a mapping. It
raises only when the whole value is a wrong type. `load_wu` applies `str()` to each item.
`specfuse lint` does reject all three, but its message ends `got 'list'`. T02's forward note
named this and its criteria tested only `runs_tests: 3`.

**Re-run condition.** `load_wu` raises, naming `runs_tests`, for each of the three lists above,
a test pins all three, and the lint message says that a list item is not a string.
