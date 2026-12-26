---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_unit_waits -v -b"
cost_budget_usd: 55.00
broad_run:
  tree: 0259cf12e14a218ece66638722eac8af091133f1:12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4672601c4e9ab7e141d37f8419bc460e6159c70d:4acc6dfc5e8cece358c167d876515eba4a39a500:7d270e473b6cb6361591606410a137a447ead3f6:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:9d7e69b59f5bbf3451538fb75a84631f89ec4dec:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:c732fb34fdb937d7335cc669b530a22ff43baafb:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-26T19:36:49.784687+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=3,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
---

# Gate 1 — a unit waits on a time or a check and the driver resumes it by itself

## Definition of done

Every clause has a test class in `tests/test_unit_waits.py` (or, for clauses 5–7, the test modules
named there) that drives `loop.run()` or the named module against a fixture feature, with an
injected clock, sleeper and command runner. No test sleeps for real or reaches the network.

1. **Parking and resuming on time.** A unit with `waits.not_before` in the future whose dependencies
   are done is set `waiting` (with `waiting_since`), is not dispatched, and its dependents do not run;
   once the clock passes `not_before` a run sets it `pending` and dispatches it in that run. Units
   not behind it keep running in the same run.
2. **Named checks.** `waits.check` names an entry of `verification.yml`'s `wait_checks:`; the driver
   runs that command (never one from the unit) from the repository root with its `timeout_seconds`
   (default 300), no more often than `every` minutes (default 15), starting at `not_before` when both
   are set. Exit 0 satisfies the wait; another exit or a timeout does not. An unknown name at run time
   blocks the unit with a message naming it.
3. **Sleep or exit.** When only `waiting` units block progress, a next tick within `--wait-limit`
   (default `60m`) makes the run sleep until that tick and re-evaluate; a tick beyond it, or
   `--wait-limit 0`, makes the run exit with return code 4. A run exits 4 only when nothing else can
   run.
4. **Giving up.** Past `give_up_after` (default `7d`) since `waiting_since`, the unit becomes
   `blocked_human` with a brief naming what it waited on, the last check's exit and time; that run
   halts as for a human unit (return code 1).
5. **Deciders.** `waiting` is neither done nor a human block: `stop_rules` (`ready_units`,
   `blocked_stop`, `next_stop`, a new stop kind `waiting`), the stranded-unit explanation, `gate_eval`
   (a wait is not a human escalation and does not disable auto-close), `arm_eval` and `lint_closing`
   each have a test with a `waiting` unit; no gate ends, arms or closes while a unit waits.
6. **Reporting.** STATUS.json reports a waiting unit's status `waiting` with `waits_on` and
   `resume_at`, `halt_at.kind` `waiting`, and `stop_reason` `waiting` after a return code 4;
   `unit_waiting`, `wait_check_ran` and `unit_wait_satisfied` are emitted, registered in
   `driver-event.schema.json`, and forwarded by the progress hook; `eta` and `herdr` handle the new
   kind without error; `docs/status-file.md` (and its packaged copy) documents all of it.
7. **Lint.** `lint_plan` accepts `waiting` and a well-formed `waits:` block, and reports, naming the
   key: neither `not_before` nor `check`; a `not_before` without an offset or not ISO-8601; a `check`
   not in `wait_checks:`; an `every` that is not an integer ≥ 1 or set without `check`; an invalid
   `give_up_after`; `waits:` on a `human`, `close`, `close-intermediate` or `plan-next` unit. A
   `wait_checks:` entry without `name` or `command`, or with a duplicate name, is reported. Unit
   authoring docs and the `unblock-wu`, `attention` and `gate-status` skills describe `waiting`.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: features without `waits:` behave as
  before; a regression test on an existing feature fixture shows it.
- **Flag-scope table (§3).** `--wait-limit`: read by the run loop's waiting branch only.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
