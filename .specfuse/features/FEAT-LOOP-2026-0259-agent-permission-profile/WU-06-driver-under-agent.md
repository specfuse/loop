---
id: FEAT-LOOP-2026-0259/T06
type: implementation
status: pending
attempts: 0
planned_cost_usd: 5.00
produces_driver_helper:
  - dispatch
  - build_judge_cmd
produces:
  - specfuse/loop/loop.py
  - tests/test_session_profile_driver.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:50:33.055642+00:00
escalation_reason: deterministic_refusal_repeat
duration_seconds: 107.696
cost_usd: 0.388475
input_tokens: 34
output_tokens: 6841
---

# T06 — the feature driver uses the profile when an agent run launched it

**Objective.** Close the second unattended path: when `specfuse run` runs under an agent run (the
profile's variables are in its environment), its work-unit and judge sessions get the same flags
as the agent's own; a hand-run driver dispatches exactly as today.

**Context.** `FEAT-LOOP-2026-0259/T06`; `GATE-01.md` clause 6; PLAN.md decision 3 (operator
decision Y). The driver builds work-unit argv from `CLAUDE_CMD` in `dispatch` (look for
`for p in CLAUDE_CMD` and the `wu.unsandboxed` insert after it) and judge argv in
`build_judge_cmd()`. `specfuse/agent/driver_invoke.py` launches the driver as a subprocess
through an injected runner and never imports the driver. Surfaces:
- `specfuse/loop/loop.py`: both builders append `session_profile.session_argv()` (empty when the
  variables are unset). A unit with `unsandboxed: true` keeps `--dangerously-skip-permissions`;
  when the profile is active, drop the profile's `--permission-mode` pair for that unit so the
  two do not conflict, and keep `--setting-sources` and `--settings`. The usage the driver
  records per attempt carries T04's `permission_denials` when present, so they reach the
  attempt's `events.jsonl` payload; if the event schema checks payload keys, register it.
- `specfuse/agent/driver_invoke.py` (not in `produces:`; change it only if needed): confirm the
  subprocess inherits the environment (the default for `subprocess.run`); if a runner path passes
  an explicit `env=`, include both variables in it and say so in the RESULT.

**Acceptance criteria.**

1. Red, then green: `tests/test_session_profile_driver.py` (new, classes `DispatchArgvTest`,
   `JudgeArgvTest`, `UnsandboxedUnitTest`, `DriverInvokeEnvTest`, `DenialsReachEventsTest`) fails
   on HEAD before the code and passes after it, together with `tests.test_agent_driver_invoke`,
   `tests.test_session_profile` and the driver modules that test dispatch argv and
   `build_judge_cmd` (`grep -l "build_judge_cmd\|dangerously-skip-permissions" tests/`).
2. `DispatchArgvTest`, `JudgeArgvTest` and `UnsandboxedUnitTest` (clause 6): with the variables
   set, the work-unit dispatch argv (captured through a stub `subprocess.run`) and
   `build_judge_cmd()` contain `--permission-mode dontAsk`, `--setting-sources project` and
   `--settings`; with them unset both are exactly what they are on HEAD; an `unsandboxed: true`
   unit under an active profile has `--dangerously-skip-permissions`, no `--permission-mode`, and
   still `--setting-sources project`.
3. `DriverInvokeEnvTest` and `DenialsReachEventsTest` (clause 6): the runner `driver_invoke`
   calls receives (or inherits) an environment containing both variables when the caller has
   them; a stub dispatch whose envelope carries a denied `Bash` `curl` yields an attempt usage
   containing `Bash(curl)`.

**Do not touch.** Judge prompt and verdict logic (`judge.py`); the gate runner; any driver
behaviour when the variables are unset.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** This unit edits the driver's importable surface, so the driver may halt
for a restart after it passes; that is expected. If the attempt payload's keys are pinned by a
schema whose change would alter `events.jsonl` for runs without a profile, block and name it.
