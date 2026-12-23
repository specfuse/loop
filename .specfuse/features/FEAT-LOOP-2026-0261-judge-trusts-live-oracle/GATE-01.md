---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_judge_driver_oracle -v -b"
cost_budget_usd: 25.00
broad_run:
  tree: 0bb25bb4bd75b7ab9be0a2d246572eadcc3899d9:0e76633d208e8be024b11dd4b77f79603c4f6137:12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:547815f94f8da0ea8c3e18a718e7b6e01722ed37:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:9ae8f193bf031ce17ae223475c236c66df08bb52:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:efa3f2f6967f59efd02492c4be89af63fc6c49b5:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-23T15:42:02.073463+00:00
  ok: false
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=25,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
---

# Gate 1 — the judge takes the driver's passing live `feature_oracle`

## Definition of done

Every clause has a test class that asserts it, in `tests/test_judge_driver_oracle.py` unless the
clause names another module. No test runs a real `claude` session: the judge session is a stub
runner that records its prompt and returns a result block.

1. **Trusted record reaches the judge.** For a terminal close whose gate declares
   `oracle_env: macos_local` (or `linux_docker`), whose close attempt's `feature_oracle` gate
   passed, and whose working-tree key is unchanged between that run and the judge dispatch, the
   judge's prompt contains the oracle command, its exit code `0`, the environment and the tree
   key, and an instruction to take that run as the evidence for criteria resting on it instead of
   re-running it, and to list them on a `settled_by_driver_record:` line.
2. **Anything else is today's prompt.** With no `oracle_env`, with an environment outside
   `{macos_local, linux_docker}` (e.g. `github_actions_ci`), with a failed driver run, or with a
   working-tree key that changed after the oracle ran, the prompt is byte-identical to the one
   `render_judge_prompt` produces on HEAD for the same bundle, and carries no driver record.
3. **Verdict handling unchanged.** A judge answering `not_met` still lowers a `met` close, and one
   answering `met` still agrees, whether or not a record was trusted; the judge's result parse
   accepts a `settled_by_driver_record:` line and ignores it when absent.
4. **The event records it.** The `judged` payload carries `driver_oracle` with `trusted: true`
   when the record was shown, or `trusted: false` and the first failing condition (`no_oracle_env`,
   `env_reachable`, `oracle_failed`, `tree_changed`, `no_oracle_run`) when not; and
   `settled_by_driver_record` with the criteria the judge listed (empty list when none).
5. **Declared and documented.** `lint_plan` accepts a gate `oracle_env` that is a non-empty string
   and reports an `ERROR:` for any other type; it warns when a gate's `feature_oracle` names
   `localhost`, `127.0.0.1`, `docker` or `curl` and the gate declares no `oracle_env`.
   `GATE.template.md` (canonical and packaged copy) carries a commented `oracle_env` line, and
   `docs/methodology.md` (and its packaged copy) describes the gate key and the judge rule.
   (`tests/test_gate_oracle_env_lint.py`.)

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: no existing gate declares
  `oracle_env`, so no existing close sees a different prompt (clause 2 pins it byte-identical).
- **Flag-scope table (§3).** `oracle_env` applies to the one gate that declares it, and only to
  its terminal judge.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
