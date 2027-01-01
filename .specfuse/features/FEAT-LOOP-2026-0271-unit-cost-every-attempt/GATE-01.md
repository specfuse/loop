---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_unit_cost_oracle -v -b"
cost_budget_usd: 21.50
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:7b6fc55cbf8ed660f007d6c02287b0d154e05bee:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:9ff0e2a490ec316a7078f8c91cdc43a4de15b74a:a38295352054790029faf407e7e6d033a875323c:b09aa19292347e9d17180fe6877dc2a6b4183d1b:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:d2be437aa4ed7006cbcca5cc06761ee5976ee262:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366:ff07d88afe4c14072878fbec16edeec37ac21089
  ran_at: 2027-01-01T17:16:39.807102+00:00
  ok: false
  gate_set: "19c1975a6a1f6df3dc5c60cac24905fe23f73d8a35295744b45c1e0387796428"
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(failures=2,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
  duration_seconds: 1211.39
---

# Gate 1 — a unit's recorded cost covers every attempt, and an under-read session is named

## Definition of done

Every clause has a test class that asserts it against fixture repositories built with
`tests/test_driver_integration.integration_workspace`. No test dispatches a real agent session: a
"dead driver process" is simulated by writing the events it would have flushed (`task_started`, then
`attempt_outcome`s with no outcome that records cost) into the fixture's `events.jsonl` before
`loop.run`. The oracle, `tests/test_unit_cost_oracle.py`, runs `loop.run` end to end and asserts on
`events.jsonl`, the unit's frontmatter and the close's prompt.

1. **A dead process's attempts are counted (T01).** The fixture has one dead attempt of $0.72 for
   `T01` with no `cost_settled_through`, and a dispatch that then passes at $1.03. `task_completed`
   carries `cost_usd` 1.75, `cumulative_cost_usd` 1.75, `last_attempt_cost_usd` 1.03,
   `recovered_cost_usd` 0.72 and one `recovered_attempts` entry. The frontmatter has `cost_usd` 1.75
   and a `cost_settled_through` timestamp. A unit with no dead attempts has `recovered_cost_usd` 0.0,
   an empty `recovered_attempts`, and `last_attempt_cost_usd` equal to its final attempt's cost
   (PLAN.md decisions 1, 2, 5).
2. **Nothing is counted twice (T02).** In every one of these cases, for an implementation unit that
   reaches `task_completed`, `cumulative_cost_usd` equals the sum of `cost_usd` over the unit's
   `attempt_outcome` events in `events.jsonl`: two dead processes then a pass; a block, a re-arm,
   then a pass; a re-arm whose cycle died, then a pass; two restarts with no attempt between them;
   the #3871 in-process retry. A unit whose `cost_settled_through` is absent but which has a
   `re_arm_dispatched` event recovers only the attempts after it. `write_cost_to_wu` stamps
   `cost_settled_through` even when it writes no cost (decision 1).
3. **An under-read session says so (T03).** With cost tracking on, a session whose output is not a
   JSON envelope yields an `attempt_outcome` with `usage_partial: true` and `usage_partial_reason:
   no_envelope`. An envelope without a numeric `total_cost_usd` yields `no_total_cost`. An envelope
   whose `modelUsage` `outputTokens` sum exceeds twice `usage.output_tokens` yields
   `tokens_not_running_total`. A complete envelope, and any run with cost tracking off, carry neither
   key. `parse_claude_json_output` still returns `None` usage for the inputs it does today.
   `events_stats.collect` leaves `no_envelope` and `no_total_cost` attempts out of passing costs and
   waste, and counts them as `cost_unread` (decisions 3, 8).
4. **The close counts and names them (T04).** A terminal `close` and a `close-intermediate` dispatched
   after a gate where one unit recovered a dead attempt and another has a `usage_partial` attempt get a
   `## Recorded cost` prompt section. It lists each substantive unit with its attempt count, the
   summed cost (the recovered attempt included) and `planned_cost_usd`, then names the partial
   attempt by unit, attempt number and reason, and says what that reason leaves untrusted. An
   implementation unit's prompt has no such section. `cost.unit_cost_rows` returns the same figures
   (decision 4).
5. **Docs and rules (T05).** `docs/methodology.md` §2.1 lists `cost_settled_through` as driver-owned.
   Its per-attempt outcome section names `usage_partial` and its three reasons. Its re-arm section
   names the new `task_completed` fields and the recovery. `close-discipline.md` tells a close to name
   partial attempts and not present an unread figure as the spend. `WU.template.md` documents
   `cost_settled_through`. Every packaged copy is byte-identical to its canonical file.

**How a mutation probe counts.** A substitution that breaks a clause's wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap. The close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class asserting
it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe (§4).** No default value or severity is flipped. One input changes: `gate_eval`'s
  per-unit cost ratio reads a frontmatter `cost_usd` that now includes recovered attempts (decision
  5). It reads the same value on any unit without dead-process attempts, so there is nothing to
  probe before the code exists.
- **Escalation-predicate satisfiability (§2).** Nothing new blocks (PLAN.md).
- **This gate's own oracle (§6).** It names one module, `tests/test_unit_cost_oracle.py`, produced by
  T01, the unit every other depends on. At module level it imports only modules that exist today
  (decision 11). T02–T04's classes are skipped, each naming its owner, until that unit un-skips them.
- **Flag-scope table (§3)** for the `usage_partial` marker and the recovery:

| Code path | Affected? | Why |
|---|---|---|
| `dispatch()`, cost tracking on, no usage parsed | yes: `usage_partial`, `no_envelope` | the one place that knows cost was asked for (decision 3) |
| `dispatch()`, cost tracking off | no | no usage was asked for; usage stays `None` |
| `parse_claude_json_output` | yes: `no_total_cost`, `tokens_not_running_total` inside the usage dict | returns `None` exactly where it does today |
| `emit_attempt_outcome` | yes, the keys only when the marker is set | like `permission_denials` |
| `is_zero_token_attempt` | no | reads `input_tokens`; the marker adds no token key |
| judge session usage (`run_judge_session`, `fold_judge_usage`) | no | out of scope; follow-up |
| `specfuse/agent/invoke.py` parser (agent sessions, dollar cap) | no | out of scope (S3); follow-up |
| `events_stats.collect` | yes: excludes cost-unread attempts, counts `cost_unread` | decision 8 |
| `cost.wu_lifetime_cost_usd`, gate budget brake, `arm_eval` | no | already sum every `attempt_outcome`; an unread cost is 0 either way |
| `run()` dispatch start | yes: seeds `cum_usage` with unsettled attempts | decision 1 |
| `write_cost_to_wu` | yes: stamps `cost_settled_through` | decision 1 |
| `fold_cumulative_on_rearm` | no | moves frontmatter `cost_usd`, which now includes recovered attempts, as today |
| `gate_eval` per-unit cost ratio | input only | reads the corrected frontmatter `cost_usd` (decision 5) |
| `prepare_unit_dispatch` for `close` / `close-intermediate` | yes: `## Recorded cost` | decision 4 |
| `prepare_unit_dispatch` for any other type | no | |

## Reflection notes

<written by the human at review time>
