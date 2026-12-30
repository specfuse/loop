---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_oracle_reach_oracle -v -b"
cost_budget_usd: 22.50
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:37db553759b811ea184efcf83db87efa5c335d80:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:7b6fc55cbf8ed660f007d6c02287b0d154e05bee:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:958ab3d26096a4410f6a7f8381b798467626455b:96d553d4c432986fc79b9bbf5d20174c7eb1034d:96ea4543f0a23a4318201ee619cfea3db3f19f9a:a38295352054790029faf407e7e6d033a875323c:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:d2be437aa4ed7006cbcca5cc06761ee5976ee262:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-30T01:42:26.970293+00:00
  ok: false
  gate_set: "19c1975a6a1f6df3dc5c60cac24905fe23f73d8a35295744b45c1e0387796428"
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=1,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
  duration_seconds: 1281.05
---

# Gate 1 — `specfuse lint` names every oracle file a unit would face before it exists

## Definition of done

Every clause has a test class that asserts it against fixture repositories laid out as
`<tmp>/.specfuse/features/<folder>/`; no test dispatches an agent session. The oracle,
`tests/test_oracle_reach_oracle.py`, runs the user-visible path end to end: it writes a fixture
feature and runs `python3 -m specfuse.loop.lint_plan <folder>` in a subprocess, asserting on stdout
and the exit code.

1. **The finding.** On a fixture shaped like FEAT-LOOP-2026-0262 gate 2 (chain T04 → T05 → T06, all
   `draft`; `feature_oracle: "python3 -m unittest tests.test_halt_decisions_pinned
   tests.test_status_plan_contract tests.test_status_contract"`; T04 produces
   `tests/test_halt_decisions_pinned.py`, T06 produces `tests/test_status_plan_contract.py`, both
   absent; `tests/test_status_contract.py` present), `specfuse lint` prints exactly one oracle-reach
   WARN naming the gate, `tests/test_status_plan_contract.py`, `tests.test_status_plan_contract`,
   the producer T06, the red-after units T04 and T05, and the fix (T04 creates it as a skipped
   skeleton and lists it in `produces:`), and exits 0 (the fixture is otherwise structurally valid,
   with its terminal `close` unit). With the fix applied (T04
   also produces it) it prints none. A path-form oracle (`python3 -m pytest
   tests/functional/test_flow.py::test_a`) naming a file T03 of a three-unit chain produces is
   reported red after T01 and T02. A passed gate, a `done` or `abandoned` feature, a gate with no
   oracle and a needed file that exists on disk report nothing (PLAN.md decisions 6(a)(b), 9, 15,
   16, 18).
2. **Dispatch order.** Landed sets follow the driver's order: waves of `stop_rules.ready_units`,
   plan order within a wave, every unit passing, `draft` as armed, `done` as landed,
   `blocked_human` and `abandoned` never landing. Two independent first units A, B in plan order:
   a file B produces is red after A; a file A produces is not reported. A file only an `abandoned`
   unit produces is red after every substantive unit. `human` and closing units are never listed
   as red-after. A glob `produces:` entry matches a named path by `fnmatch`. A `code` gate declaring
   `narrow_selection.format: class_name` maps `src/test/java/FooTest.java` to `-Dtest=FooTest`, and
   `format: path` maps a produced test file to its literal path (decisions 6(b), 7, 14, 15).
3. **Python source scan.** For a Python oracle file that exists: a module-level `import` or
   `from … import` resolving to an absent produced module (absolute, and relative to the file) is a
   definite finding naming the file and line; the same import inside a function or under a skipped
   test is not reported; a dotted oracle target `tests.test_x.NewCase` whose existing module defines
   no top-level `NewCase`, where a not-yet-landed unit produces `tests/test_x.py`, is definite; a
   string literal equal to an absent produced path is reported as `(probable)`. A file that does
   not parse is skipped without an exception (decisions 6(c), 12, 17).
4. **Refusal and the auto-arm veto.** `specfuse lint --arming` reports each definite finding as an
   `ERROR:` line and exits 1, and probable findings as WARN; without the flag the same findings are
   WARN and the exit code is unchanged. `lint()` called without `arming` (from `rearm.py`, `ids.py`
   and `evaluate_fix_unit_insertion`) returns the same list as on HEAD. `lint_plan_next_draft(feature,
   N)` returns gate N+1's definite findings, so `evaluate_arm_predicate` reports `plan_next_lint`
   fired and `would_arm` False; a clean draft still arms (decisions 10–12).
5. **Docs and rules.** `planning-discipline.md` has a §6 naming the rule, the check and the fix;
   the GATE template's `Arming discipline` names `specfuse lint --arming`; `/arm-gate` step 3 runs
   it; `/draft-feature` names the skipped-skeleton rule and the check; `/authoring-work-units` §14
   and `docs/methodology.md`'s `feature_oracle` entry say the oracle must pass after every unit.
   Every packaged and vendored copy is byte-identical to its canonical file (decision 25).

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class asserting
it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe (§4).** Clause 4 makes a new finding veto an `auto` arm, which is a change of
  default behaviour. The code does not exist before arming, so there is nothing to apply locally:
  T04's criteria run the new lint over every folder under `.specfuse/features/` and record each
  oracle-reach line, and the close re-runs it in `## Measurements`. Expected: none outside this
  feature's own test fixtures.
- **Escalation-predicate satisfiability (§2).** Zero on a correct plan; probable findings never
  escalate (PLAN.md).
- **This gate's own oracle.** It names one module, `tests/test_oracle_reach_oracle.py`, produced by
  T01, the unit every other depends on, and that module imports nothing a later unit creates
  (decision 24). The check this gate builds would report nothing on this folder.
- **Flag-scope table (§3)** for `--arming` and the auto-arm veto:

| Code path | Oracle-reach findings? | Severity / effect | Why |
|---|---|---|---|
| `specfuse lint <dir>` (`lint_plan.main`) | yes | WARN, exit code unchanged | decision 9 |
| `specfuse lint --arming <dir>` | yes | definite → `ERROR:`, exit 1; probable → WARN | decision 10 |
| `lint_plan.lint(dir)` in `rearm.py` (resume command) | printed only | returned list unchanged: resume not withheld | default `arming=False` |
| `lint_plan.lint(dir)` in `ids.py` (repository lint) | printed only | not an error | default `arming=False` |
| `_lint_impl` in `evaluate_fix_unit_insertion` | printed only | no `lint` refusal | default `arming=False` |
| `lint_plan_next_draft(dir, N)` → `arm_eval` class `plan_next_lint` | definite, gate N+1 only | vetoes the `auto` arm | decision 11 |
| driver plan-next hook (`plan_next_draft_lint` event) | definite, gate N+1 only | printed, event `blocking: false` as today | decision 19 |
| `specfuse lint --closing` | no | skips the structural lint | unchanged |
| `verify()` per-attempt oracle run | not reached | unchanged | decision 3 |

## Reflection notes

<written by the human at review time>
