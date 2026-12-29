---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_close_profile_oracle -v -b"
cost_budget_usd: 38.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:27b70f4e58d6357249928cc330d280d134d44a98:36ccb9c48ee7d2571ce9d7cfd25aa7791db0f992:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:57e6b335c6c871ceaa9deb856914a05fd4ee899d:7b6fc55cbf8ed660f007d6c02287b0d154e05bee:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:8498ea2de0bbd72218596b6dc1acb2a755f544d2:96d553d4c432986fc79b9bbf5d20174c7eb1034d:9788a9c9aceb6491f51b53cd857d019c83c14ccc:a38295352054790029faf407e7e6d033a875323c:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-29T04:14:23.975276+00:00
  ok: true
  failing: []
---

# Gate 1 — a light close for adopted and small features, full when the gate went off plan

## Definition of done

Every clause has a test class that asserts it against fixture feature folders in a temporary git
repository; no test dispatches a real agent session. The oracle,
`tests/test_close_profile_oracle.py`, runs the user-visible path end to end: an adopted feature at
its terminal close, with a close that writes the verdict, `## Measurements`, `FOLLOW-UPS.md` and the
changelog entry but no narrative retrospective and no `LEARNINGS-pending.md`, passes
`lint --closing` and the driver's closing guards; the same close on a standalone feature fails as on
HEAD; the same close on an adopted feature whose gate went off plan is held to `full` and fails.

1. **Key and resolution.** `close_profile: full` and `close_profile: light` lint clean; any other
   value, or a non-string, is one `lint_plan` error naming the allowed set. With no key, a PLAN with
   a non-empty `initiative:` resolves to `light` and any other PLAN to `full`; an explicit key wins
   over either default. A declared `light` resolves to `full` when `loop.reflection_required` is true
   for the gate, and the reason names the off-plan signal (PLAN.md decisions 1, 2, 6, 16).
2. **`full` unchanged.** For every closing type, `requirements_for(t)` and
   `requirements_for(t, "full")` return the requirement ids `requirements_for(t)` returns on HEAD, in
   the same order; a fixture with no key produces the same `lint --closing` findings and the same
   guard results as on HEAD (decisions 3, 17).
3. **`light` requirements.** Under an effective `light`, close-b and close-intermediate-b are
   required neither by `lint --closing` nor by `assert_closing_deliverables`; close-a, close-c,
   close-d, close-k, close-m, close-n, close-o and close-i still are. No new `RETROSPECTIVE.md` section
   is required beyond `## Measurements` and `## Consumer-visible contract changes` (decisions 4,
   11–15).
4. **One resolver, every reader.** `lint --closing`, the closing guards, `precreate_dispatch_skeleton`
   and the close's prompt section each get the profile from `effective_close_profile`. Under
   `light`, the skeleton pre-creates `## Measurements` and `## Consumer-visible contract changes` and
   no failure-class breakdown, and the prompt section names the profile, its reason and the optional
   sections; under `full` both behave as on HEAD (decisions 6, 20, 22).
5. **Planned versus shipped.** Under `light`, close-p fails an absent
   `## Consumer-visible contract changes` section, an untagged bullet, and a `planned:` quote the
   feature's `PLAN.md`, `GATE-NN.md` and substantive unit files do not contain; the `n/a` line
   passes. An `unplanned` bullet without `contract_changes_acknowledged` on the close unit halts the
   close `blocked_human` before the judge with an escalation naming the change, and with the field
   naming it does not; under `full`, close-p does not run (decisions 5, 18).
6. **Adopted `plan-next` auto-closes on plan.** For an adopted feature under an effective `light`,
   an on-plan gate whose next gate already lists a drafted unit besides its close auto-closes its
   `plan-next`: `GATE-(N+1)-REVIEW.md` stub, unit `done` with `auto_close: true`, one
   `auto_close_decision` with `gate_type: plan-next`. It is dispatched when the gate is off plan,
   when the next gate has nothing drafted, for a standalone feature, and for an adopted feature with
   `close_profile: full` (decisions 7, 19).
7. **Authoring, arming and the rule.** `python3 -m specfuse.loop.close_profile <dir> [--gate N]`
   prints the effective profile and reason. `/draft-feature` (canonical and vendored copies) states
   the decision-21 threshold and writes the key; `/arm-gate` runs that CLI. `close-discipline.md`
   and its packaged copy name both profiles, what each requires, the off-plan fallback and why.
   `adopt_feature` scaffolds a light-shaped close body for a candidate with an initiative (decisions
   9, 20, 21).

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class asserting
it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** No existing default changes: a PLAN without
  the key and without `initiative:` resolves to `full` (clause 2). Adopted features in flight change
  default to `light`; before arming, run
  `grep -l "^initiative:" .specfuse/features/*/PLAN.md` and paste the result here (expected: none in
  this repository).
- **Escalation-predicate satisfiability (§2).** Zero on correct inputs (PLAN.md).
- **Cross-repo value (authoring-work-units §8).** Where the orchestrator's merge watcher reads a
  close's verdict (PLAN.md decision 12): verify against specfuse/orchestrator#229 before arming.
- **Flag-scope table (§3)** for the effective profile:

| Code path | Reads the profile? | Why |
|---|---|---|
| `closing_requirements.requirements_for` | yes | decision 17: the registry filter |
| `lint_closing.lint_closing` | yes | decision 6 |
| `loop.assert_closing_deliverables` | yes | decision 6: guards and lint agree by `enforced_by` |
| `loop.verify_post_pass_invariants` (close-h, close-i) | no | decision 15: both stay under every profile |
| `loop.precreate_dispatch_skeleton` | yes | decision 20 |
| `loop.prepare_unit_dispatch` prompt section | yes | decision 20 |
| close-p halt before the judge | yes | decision 18 |
| `plan-next` dispatch branch in `loop.run` | yes | decision 19 (adopted only) |
| `maybe_auto_close_intermediate`, `maybe_auto_close_terminal` | no | decision 19: today's predicate and flags |
| `judge.build_judge_bundle`, the judge session | no | decision 8 |
| `adopt_feature._close_wu` | initiative only | decision 20: the scaffold, not the resolver |

## Reflection notes

<written by the human at review time>
