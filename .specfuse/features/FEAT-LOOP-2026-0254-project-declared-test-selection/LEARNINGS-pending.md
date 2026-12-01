<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Lessons staged for promotion — FEAT-LOOP-2026-0254

`autonomy_default: auto`, so `FEAT-LOOP-2026-0254/G1-CLOSE` may not append to
`.specfuse/LEARNINGS.md` directly (`assert_learnings_staged_under_auto`).

## Entries

- [FEAT-LOOP-2026-0254/G1-CLOSE] **A new public function or a new `subprocess` call trips
  suite-wide registry checks, not only a new module.** T04H was needed because the walking
  skeleton's criteria named those checks only for a new module (`PLAN.md` decision 7 read the
  earlier lesson that way, and added none). T04 left `resolve_narrow_test_selection` with no
  caller outside `tests/` (`test_caller_check_ratchet`), and T03 added a `subprocess.run`
  with no `env=` (`test_pin_marker_spawn_sites`). No unit's narrow selection included either
  module, so only the full suite ran them, and T05 found both only because its empty
  selection fell back. A unit that adds or orphans a public function, or adds a spawn, names
  both modules in its Verification.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A new `verification.yml` key needs a test that loads it
  from a file.** The driver reads YAML with its own strict parser (`_miniyaml`), whose keys
  must be plain names. Every path-keyed map test passed `cfg` to `verify()` as a dict, so 35
  tests were green while the shipped example could not load. For a new config shape, the
  walking skeleton writes the documented example to a file and reads it through
  `load_verification()`.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A limit found in a unit's summary needs an owner before
  the next unit dispatches.** T04's summary said the shipped parser cannot express path-like
  keys. T04 passed, T05 then documented those keys, and the broad run was clean. Passing
  gates do not carry a sentence of prose forward. A unit that finds its feature cannot work
  as specified ends `blocked`.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **Every sentence of a follow-up's re-run condition needs a
  criterion in the repair units, or an explicit amendment.** #3652's condition said an unreadable
  key must end in a CONFIGURATION ERROR. Decision 2a changed the map's shape and amended other
  wording, but not that sentence, and no T06–T08 criterion carried it. T06 tested the old
  mapping shape with a plain-name key only, which the parser can read; the realistic path-keyed
  one still raised `MiniYAMLError`. All three units passed and the re-close recorded `not_met`.
  A negative case for a retired config shape uses the shape people would really write.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A follow-up's re-run condition carries the failed
  criterion's whole list, or says which part it drops.** The second close saw that a parse
  failure named neither the gate nor the entry, then wrote a re-run condition asking only for a
  CONFIGURATION ERROR naming the file. T09 met that condition, and the third close had to state
  which reading of clause 6 it used for the gate name.

- [FEAT-LOOP-2026-0254/G1-CLOSE] **A "no prose surface still states X" clause is repaired by a
  repo-wide search, not by the list of places a reviewer saw.** #3654 named two `verification.yml`
  comments, and T10's criteria grepped only those files. Two docstrings in `loop.py` still stated
  the old rule, one of them seen by an earlier sweep and not counted, so the fourth close recorded
  `not_met` again. The repair unit's search covers code comments and docstrings too, and the
  clause names the surfaces it means.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A "no surface anywhere" criterion has no finite check.
  Draft it as a named list of surfaces, with the search that proves it.** Clause 8 said no prose
  surface may still state the old rule. Three closes each widened where they looked: config
  comments, then `loop.py` docstrings, then `tests/` docstrings. Each repair unit searched only
  what the previous close had named. The last hit sits in an older test file, where another
  clause (existing tests unchanged) also applies. At drafting, name the directories and file
  types, say whether tests and dated records count, and have the first documentation unit run
  that search.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A criterion that proves "only comments or docstrings
  changed" with `git diff` or `git show HEAD:` cannot be re-run by a close.** Sessions may not
  run git, and after the squash `HEAD` already holds the edit, so the comparison would pass on
  any content. T10's check on `verification.yml` stayed `unverified` through the three closes after it; T11's
  and T12's needed stand-in baselines (a pinned build, a bytecode cache). Either the producing
  unit's driver-run gate performs the comparison, or the criterion names a baseline a later
  session can read.
- [FEAT-LOOP-2026-0254/G1-CLOSE] **A preview that promises "the exact command" calls the same
  function that builds the string for the shell.** `show_narrow` shared the selection resolver with
  `verify()` but printed the command before `_run_gate`'s last two rewrites (`{feature_dir}`,
  interpreter). Its tests compared printed and recorded commands, with gates that triggered neither
  rewrite, so six closes carried them as green and only the sixth close's judge found it (#3660).
  Share the last step before the spawn, and give the equality test an input that each rewrite
  between resolve and spawn changes.
