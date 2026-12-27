<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0267

Three proof gaps. The unmodified code behaves as each clause says, so under `GATE-01.md` none makes
the verdict `not_met`; each is recorded so a test or a check can close it.

### A malformed `environment_markers` entry is reported late, as an uncaught `ValueError` (clause 5)

**Tracked as #3886.**

**Criterion (verbatim).** "The verification-config validation reports an `environment_markers`
entry with no `pattern`, a pattern that does not compile, or a `class` other than `sandbox` or
`environment`."

**Evidence.** `resolve_environment_markers` raises a `ValueError` naming the entry, and
`ProjectMarkerTest.test_malformed_entry_raises_naming_it` covers five malformed shapes, so the clause
holds as `resolve_max_attempts` holds for its own key. But the resolver runs only inside
`detect_could_not_run`, which runs only after a gate has failed and an attempt was dispatched. A
live probe (`loop.run()` on the fixture feature, `defaults.environment_markers` set to
`[{pattern: "(unclosed", class: sandbox}]`, a `listen EPERM` gate failure) ended with
`ValueError: verification.yml defaults.environment_markers[0] pattern '(unclosed' does not compile:
missing ), unterminated subpattern at position 0` raised out of `loop.run()`. No test drives that
path, and no lint reads the key before a run.

**Re-run condition.** A test that runs `loop.run()` with a malformed entry and asserts the outcome
the project wants (the configuration error printed before dispatch, or at least not a traceback
after it), and a check that reads `defaults.environment_markers` without needing a failing gate.

### Project markers are not tested on the broad-run path (clauses 4 and 5)

**Tracked as #3887.**

**Criterion (verbatim).** "Project markers from `defaults.environment_markers` are applied with
their declared class." and "A failing broad run whose failing gate matches a marker halts with
reason `could_not_run` and the same brief."

**Evidence.** In a copy of the tree, `detect_could_not_run(g["report"], cfg)` in
`run_gate_broad_set` changed to `detect_could_not_run(g["report"], None)` leaves the five modules
passing (`tests.test_could_not_run`, `tests.test_could_not_run_docs`,
`tests.test_attempt_outcome_contract`, `tests.test_brief_covers_every_unit_escalation`,
`tests.test_guard_refusal_failure_class`: exit 0). `BroadRunTest` uses only the built-in
`listen EPERM`. The unmodified code passes `cfg`.

**Re-run condition.** A `BroadRunTest` case whose failing broad gate prints a line that only a
declared project marker matches, asserting reason `could_not_run` and the declared class.

### `tests/test_could_not_run.py` runs 14 of its 18 tests as a script (proof surface)

**Tracked as #3888.**

**Criterion (verbatim).** "Every clause has a test class in `tests/test_could_not_run.py` (or, for
clause 5, the modules named there) that drives `loop.run()` against a fixture feature".

**Evidence.** `python3 -m tests.test_could_not_run` prints `Ran 14 tests`: the
`if __name__ == "__main__": unittest.main()` block sits before `NoRetryMachineryTest` and
`BroadRunTest`, so a direct run skips both. `python3 -m unittest tests.test_could_not_run` runs all
18 and is what the gate's oracle uses, so no clause is unproved.

**Re-run condition.** The `__main__` block moved to the end of the file.
