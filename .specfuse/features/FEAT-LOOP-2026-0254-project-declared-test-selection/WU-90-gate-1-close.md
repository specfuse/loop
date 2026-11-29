---
id: FEAT-LOOP-2026-0254/G1-CLOSE
type: close
status: pending
attempts: 0
planned_cost_usd: 5.00
auto_close_disabled: true
verdict: not_met
judge_edit_acknowledged:
  paths:
    - .specfuse/verification.yml.example
    - produces_driver_helper
    - specfuse/loop/data/verification.yml.example
    - specfuse/loop/lint_plan.py
    - specfuse/loop/loop.py
    - .specfuse/rules/result-contract.md
    - specfuse/loop/data/rules/result-contract.md
    - .specfuse/templates/WU.template.md
    - specfuse/loop/data/templates/WU.template.md
  reason: "Willing to try it with the next feature run"
re_arm_count: 3
re_arm_history:
  -
    timestamp: 2026-11-29T01:45:50+00:00
    prior_status: blocked_human
    prior_attempts: 0
    prior_cost_usd: 0.0
    prior_duration_seconds: 0.0
    reason: "Willing to try it with the next feature run"
  -
    timestamp: 2026-11-29T02:40:19+00:00
    prior_status: done
    prior_attempts: 1
    prior_cost_usd: 1.566663
    prior_duration_seconds: 417.358
    reason: "Operator chose option 1 (changed_path_map becomes a list of paths/tests entries): T06-T08 discharge #3652 and #3653, then the close runs again."
  -
    timestamp: 2026-11-29T05:35:25+00:00
    prior_status: done
    prior_attempts: 1
    prior_cost_usd: 1.455778
    prior_duration_seconds: 461.36
    reason: "Second close not_met on one sentence of #3652; T09 fixes it under the operator's 'keep going', then the close runs again. This attempt's judge cost was never written: the driver crashed on a full disk while folding it."
cumulative_cost_usd: 1.566663
cumulative_duration_seconds: 417.358
cumulative_input_tokens: 50
cumulative_output_tokens: 38440
cumulative_attempts: 1
cost_usd: 1.455778
duration_seconds: 461.36
input_tokens: 46
output_tokens: 40888
folded_through_re_arm: 2
model: sonnet
effort: high
gate_set: plannext
driver_version: 0.34.0
started_at: 2026-11-29T03:09:04.240689+00:00
---

# G1-CLOSE — terminal close

**Context.** The feature's only gate: a unit's `runs_tests:` and a gate's `changed_path_map` and
`always` join the per-attempt selection, an unmapped changed path still runs the full command,
and each attempt records which selection it ran.

**Acceptance criteria.**

1. `RETROSPECTIVE.md` records, per Definition-of-done clause in `GATE-01.md`, what was proven and
   by which test, and that no `unittest.skip` survives in
   `tests/test_declared_test_selection.py`. It lists every pre-existing test that was changed
   (clause 9), with why.
2. Using T04's counting command over this feature's own `events.jsonl`, it reports how many of
   the gate's attempts narrowed and how many fell back, and why (this repository declares no
   map, so fallbacks are expected; the number is the baseline the post-merge checklist
   compares against).
3. Each consumer-visible change (`runs_tests:`, `changed_path_map`, `always`, `selection` on
   `gate_result`, the fallback note naming unmapped paths, `--show-narrow`) is written with
   `python3 -m specfuse.loop.changelog_fragments add`, tracing to `FEAT-LOOP-2026-0254`.
4. A `## Cost analysis` reconciles every unit against `planned_cost_usd` and `events.jsonl`.
5. "What the loop did NOT verify" names, at minimum: wall-clock savings and fallback rate on a
   real non-Python project (fixtures and stub runners only), real `mvn`/`gradle`/`dotnet`
   acceptance of the rendered selection, and whether sessions actually run `--show-narrow`.
   Each points at `PLAN.md`'s post-merge checklist or a follow-up.
6. `LEARNINGS-pending.md` records why T04H was needed: the walking skeleton's criteria named
   the suite-wide registry checks only for a new module, but a new public function
   (`test_caller_check_ratchet`) or a new `subprocess` call (`test_pin_marker_spawn_sites`)
   trips them too, and only the full suite runs them.
7. `specfuse lint --closing` exits 0 before this unit reports `complete`.

**Re-close (attempt after `not_met`).** T06–T08 were added to discharge `FOLLOW-UPS.md`'s two
entries under decision 2a. For each entry, run its re-run condition as amended by decision 2a
(the entry shape replaces "a quoted path or glob key"; `_miniyaml.py` stays unchanged) and
record the exit code; drop the changelog fragment's "Known limit" sentence once #3652's passes.

**Do not touch.** Source files under `specfuse/` and `scripts/`. Permitted closing surfaces:
`RETROSPECTIVE.md`, `LEARNINGS-pending.md`, `changelog.d/`, `.specfuse/roadmap.md`.

**Verification.** `specfuse lint --closing`, plus the gate set in `.specfuse/verification.yml`.

**Escalation triggers.** A surviving skip, an absent-key run whose resolved command differs from
before, or a replay row that falls back with its map key present: record `not_met` with a
follow-up.
