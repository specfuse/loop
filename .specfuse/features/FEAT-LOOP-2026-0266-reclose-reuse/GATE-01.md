---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_close_suite_oracle -v -b"
cost_budget_usd: 32.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4aa02e51c7cf52c79ad1f31d5a37247ba608cbac:4acc6dfc5e8cece358c167d876515eba4a39a500:64d660a3ecb66296267dc13491e19dd01eb71cae:77c1658aeb1de7e417611433365e9acde3550bc8:7b6fc55cbf8ed660f007d6c02287b0d154e05bee:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:a38295352054790029faf407e7e6d033a875323c:a8015e1fd00a16725e9f262f1075e31bd8c3c16e:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-29T15:19:21.487489+00:00
  ok: false
  gate_set: "19c1975a6a1f6df3dc5c60cac24905fe23f73d8a35295744b45c1e0387796428"
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "#207: surefire failures name Class.method, not 'FAIL: test_*' — ... ok"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
  duration_seconds: 2763.195
---

# Gate 1 — a driver-run close suite, reused with the broad run across bookkeeping-only re-closes

## Definition of done

Every clause has a test class that asserts it against fixture repositories built with
`tests/_workspace.integration_workspace`; no test dispatches a real agent session. The oracle,
`tests/test_close_suite_oracle.py`, runs the user-visible path end to end on a fixture whose one
`tier: close` gate appends a line to a counter file outside the repository each time it runs: the
first terminal close runs it once (`close_suite_result`, a `close_suite:` record), and it ran in
no per-attempt verification and no broad run; a re-close after a `.specfuse/`-only change and a
changelog-only change reuses it (`close_suite_reused`, counter unchanged); a re-close after a code
change re-runs it (counter + 1).

1. **Where a `tier: close` gate runs.** `resolve_gate_tiers(gate_set, "close")` returns exactly
   the `tier: close` gates; the `"narrow"` and `"broad"` tiers and `probe_baseline` never run one.
   A `tier` outside `narrow`, `broad`, `close` is a CONFIGURATION ERROR naming the gate and the
   allowed values; a `verification.yml` declaring only `tier: broad` (the previous scaffold's
   example included) resolves every tier as on HEAD (PLAN.md decisions 1, 7–10).
2. **Once per tree, before the terminal close.** For a gate whose `code` set declares a
   `tier: close` gate, the driver runs the close set after the broad run and before the terminal
   `close` is auto-closed or dispatched, writes `close_suite:` (`tree`, `gate_set`, `ran_at`,
   `ok`, `failing`, `duration_seconds`) without reflowing other frontmatter, and emits one
   `close_suite_result`. It does not run before a `close-intermediate`. With no `tier: close` gate,
   no `close_suite:` block is written and no close-suite event is emitted (decisions 1, 16, 17).
3. **Reuse key.** Broad-run and close-suite records are reused only when green and when both
   `_reuse_tree_key()` and the record's `gate_set` match; a red record is never reused. The key
   ignores `.specfuse/` and every path `changelog_fragments.written_paths` returns for the
   project's mode (`CHANGELOG.md` in `single`, `changelog.d` in `fragments`); any other change to a
   tracked top-level entry, or to the gate set's names or commands, moves it. The baseline record,
   the changed-file test map and the driver-oracle trust check keep their current keys
   (decisions 2, 11–15).
4. **Reuse events.** A skip emits `broad_run_reused` or `close_suite_reused` carrying the gate,
   the record's `tree`, `gate_set` and `ran_at`, and `reused_event` naming the matching green
   result event's type and timestamp, or `null` when none is found. A real run emits only the
   result event. All three new types are in the driver-event registry (decisions 3, 18).
5. **A red close suite halts.** A failing `tier: close` gate sets the gate `awaiting_review`
   before the terminal close is dispatched or auto-closed, charges no unit an attempt, emits
   `human_escalation` with `reason: close_suite_gate_failure`, and prints a message carrying the six
   headings of `escalation._PART_HEADINGS`. A gate the environment refused takes the
   `could_not_run` path. The next entry after a fix re-runs the close set (decision 19).
6. **The close and the judge are told.** A terminal `close` unit's prompt carries
   `## Driver verification at this tree`, naming for the broad run and the close suite whether the
   record is fresh or reused, its `ran_at`, `ok`, its gate names, and the instruction to cite, not
   re-run, it; under `full` and under `light` alike. A `close-intermediate` and an implementation
   unit get no such section. The judge's bundle carries the same facts under
   `## The driver's verification runs`; with no records the judge prompt is byte-identical to
   HEAD's (decisions 4, 21, 22).
7. **Docs, rules and the session's tier.** The dispatch preamble, `result-contract.md`,
   `WU.template.md`, the `verification` and `derive-verification` skills,
   `verification-discipline.md` and both copies of `verification.yml.example` name `tier: close`
   where they name `tier: broad`, and say a session never runs a `tier: close` gate.
   `close-discipline.md` §5 lets a `broad` criterion cite a driver record at the current key.
   `docs/status-file.md` names the `close_suite` activity. Every packaged or vendored copy is
   byte-identical to its canonical file (decisions 5, 23, 24).

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class asserting
it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a severity flip (§4).** Decision 8 makes an unknown `tier` a configuration
  error. Before arming, run
  `grep -n "tier:" .specfuse/verification.yml .specfuse/verification.yml.example specfuse/loop/data/verification.yml.example`
  and paste the result here (expected: only `tier: broad`).
- **Escalation-predicate satisfiability (§2).** Zero on correct inputs (PLAN.md).
- **Flag-scope table (§3)** for `tier: close`:

| Code path | Runs a `tier: close` gate? | Why |
|---|---|---|
| `verify()` per-attempt (`resolve_gate_tiers(..., "narrow")`), `show_narrow` | no | decision 1 |
| `run_gate_broad_set` (`resolve_gate_tiers(..., "broad")`) | no | decision 1 |
| `probe_baseline` | no | decision 9 |
| close set before the terminal `close` (`pre_close_verification`) | yes, once per key | decisions 1, 16, 20 |
| seat before a `close-intermediate` | no | decision 6 |
| `gate_commands.iter_code_gates` (CI, `scripts/smoke-test.sh`) | yes, unchanged | decision 27 |
| `gate_cache_key` per-gate PASS cache | not reached | per-attempt only |

## Reflection notes

<written by the human at review time>
