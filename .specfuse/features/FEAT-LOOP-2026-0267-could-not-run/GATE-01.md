---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_could_not_run -v -b"
cost_budget_usd: 36.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:175c94341209ddd4c0202c01a58986726d96b1b8:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:3eca9bcd7ae0fff1e93f7de034871f50c0399c8f:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:7d270e473b6cb6361591606410a137a447ead3f6:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:a8c221d90fe4a5262199f3bec9e7c391df549ab1:b02f72fa4a586eeffe0ca6016051f1b6469afd26:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-26T21:43:31.626701+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=2,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
---

# Gate 1 — a refused gate is "could not run", uncharged, and halts with the way out

## Definition of done

Every clause has a test class in `tests/test_could_not_run.py` (or, for clause 5, the modules named
there) that drives `loop.run()` against a fixture feature with stubbed dispatch and gate output.
Nothing in the tests needs a real sandbox.

1. **Outcome and class.** A failing gate whose output contains a marker ends the attempt with
   `attempt_outcome.outcome == "could_not_run"` and `failure_class` `sandbox` or `environment`; the
   same failing gate without a marker is still `failed` with its usual class; a passing gate whose
   output contains a marker is unaffected.
2. **Not charged, not retried.** After a `could_not_run` attempt the unit's `attempts` is what it was
   before that attempt, its status is `blocked_human`, no further attempt is dispatched in the run,
   and neither spinning detection, re-plan nor the baseline probe runs for it; the run returns 1
   with a `human_escalation` whose reason is `could_not_run`.
3. **The brief.** The halt message says "could not run: <gate>, <marker>", quotes the matching output
   line, and gives the command to re-run the driver outside the sandbox.
4. **Markers and evidence.** The built-in catalogue recognises, at minimum: `listen EPERM`,
   `bind`/`mkdir`/`mktemp` with "Operation not permitted" or `EACCES` (class `sandbox`); connection
   refused to `localhost`, `127.0.0.1` or `::1`, `ECONNREFUSED`, and "Cannot connect to the Docker
   daemon" (class `environment`). Project markers from `defaults.environment_markers` are applied
   with their declared class. The `could_not_run` event carries `gate`, `command`, `marker` and a
   one-line `output`.
5. **Broad run, contract and lint.** A failing broad run whose failing gate matches a marker halts
   with reason `could_not_run` and the same brief. `docs/methodology.md` (and its packaged copy)
   lists `could_not_run` in the outcome table and documents the two classes and
   `environment_markers`, and `tests/test_attempt_outcome_contract.py` passes with it. The
   verification-config validation reports an `environment_markers` entry with no `pattern`, a
   pattern that does not compile, or a `class` other than `sandbox` or `environment`. A
   `verification.yml` without the key behaves as before.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** A failing gate whose output happens to contain
  a built-in marker changes from `failed` to `could_not_run`. That is the intended change; the
  markers are narrow (permission or connection refusals), and clause 1's negative case pins that an
  ordinary failure is unchanged.
- **Flag-scope table (§3).** `defaults.environment_markers`: read by the gate-failure classifier only.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
