---
id: FEAT-LOOP-2026-0265/T03
type: implementation
status: done
planned_cost_usd: 2.50
model: sonnet
effort: high
produces:
  - specfuse/loop/oracle_reach.py
  - tests/test_oracle_reach_source_scan.py
  - tests/test_oracle_reach_oracle.py
runs_tests:
  - tests/test_oracle_reach.py
  - tests/test_oracle_reach_order.py
  - tests/test_caller_check_ratchet.py
gate_set: code
driver_version: 0.38.0
started_at: 2026-12-30T01:15:07.716908+00:00
attempts: 1
duration_seconds: 163.476
cost_usd: 0.477424
input_tokens: 20
output_tokens: 18675
---

# T03 — an existing Python oracle file is read for what it imports, targets and names

**Objective.** When an oracle's Python test file already exists, the check also reports what it
needs from later units: modules it imports at module level, a class the command targets that a
later unit adds, and (as probable) paths it names in string literals.

**Context.** `FEAT-LOOP-2026-0265/T03`; `GATE-01.md` clause 3; PLAN.md decisions 6(c), 12, 17, 23.
The oracle's Python files are the existing `.py` files mapping (a) or (b) reaches, plus the module
file of every dotted command target that exists. Parse each with `ast` (a `SyntaxError` or
unreadable file skips that file). Module-level `Import` and `ImportFrom` nodes in the module body,
including inside a top-level `try` or `if`, but not inside a function or class: resolve
`a.b.c` to `a/b/c.py` or `a/b/c/__init__.py` under the repository root, relative imports against
the file's own package; an absent produced target is a definite finding reached as
`<file>:<line> imports <module>`. A dotted target `pkg.test_x.Name[.method]` whose module exists
but defines no top-level class or function `Name`, where `pkg/test_x.py` is produced by a unit not
yet landed for some red-after unit, is a definite finding attributed to that file. A string
`Constant` equal to an absent produced path is a finding with `definite=False`, rendered with
`(probable)`. Findings for one path merge across ways of reaching it, definite winning.

**Acceptance criteria.**

1. Red first: `tests/test_oracle_reach_source_scan.py::SourceScanTest::test_module_level_import_of_a_later_units_module_warns`
   (new) fails on HEAD.
2. `SourceScanTest` (clause 3): absolute and relative module-level imports of an absent produced
   module are definite with file and line; the same import inside a function, or in a test method
   decorated `unittest.skip`, is not reported; a missing top-level class on a dotted target is
   definite; a string literal path is `(probable)`; a file with a syntax error is skipped and the
   rest still reported; a third-party import (not produced, not on disk) is not reported.
3. `tests/test_oracle_reach_oracle.py` gains `ConsumerShapeEndToEndTest`: through the CLI, an
   existing oracle file holding `self.assertTrue(Path("docs/guide.md").exists())` and importing
   `app.flow` at module level, where T03 of the fixture produces both, prints one definite line for
   `app/flow.py` and one `(probable)` line for `docs/guide.md`, both red after T01 and T02. The
   module's earlier classes still pass.
4. The test in criterion 1 passes, and so do the `runs_tests:` modules.

**Do not touch.** `specfuse/loop/lint_plan.py` (T04 consumes `definite`); the dispatch order and
selection mapping T02 shipped, beyond calling them; `specfuse/loop/criteria_state.py`.

**Verification.** The narrow tier for `implementation`.

**Escalation triggers.** If honouring decision 17 (no function-level imports) would hide the
FEAT-LOOP-2026-0262 module-level case, block with the fixture. If `ast` cannot express a case the
gate's clause 3 names, block rather than falling back to regular expressions over source.
