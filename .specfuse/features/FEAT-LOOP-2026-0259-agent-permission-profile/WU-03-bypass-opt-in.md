---
id: FEAT-LOOP-2026-0259/T03
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/loop/agent_policy.py
  - specfuse/loop/session_profile.py
  - specfuse/agent/run.py
  - .specfuse/agent-policy.yml.example
  - tests/test_session_profile_policy.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:46:49.756143+00:00
duration_seconds: 72.855
cost_usd: 0.379002
input_tokens: 32
output_tokens: 11219
---

# T03 — bypass is a policy opt-in with a recorded rationale

**Objective.** Let a project choose `bypassPermissions` for its unattended sessions only by
saying why, in `.specfuse/agent-policy.yml`; otherwise the run stays on `dontAsk` and says so.

**Context.** `FEAT-LOOP-2026-0259/T03`; `GATE-01.md` clause 3; PLAN.md decision 4. Mirrors the
driver's per-unit `unsandboxed: true` + `unsandboxed_rationale` rule (the driver module, the
`unsandboxed_dispatch` event). Surfaces:
- `specfuse/loop/agent_policy.py`: `resolve_session_permission(path) -> tuple[str, str | None,
  str | None]` returning `(mode, rationale, ignored_reason)`: `("dontAsk", None, None)` when
  `rules.sessions` is absent; `("bypassPermissions", rationale, None)` for a bypass with a
  non-empty `bypass_rationale`; `("dontAsk", None, "<why>")` for a bypass without one or an
  unknown mode. `_check_rules_sessions` adds `ERROR:` findings for an unknown
  `permission_mode` and for a bypass without `bypass_rationale`. Additive only: no existing key,
  default or finding changes.
- `specfuse/loop/session_profile.py`: `resolve_session_profile` takes the mode from
  `resolve_session_permission`.
- `specfuse/agent/run.py`: the `session profile:` line prints the mode and, for a bypass, the
  rationale; an ignored opt-in prints `session profile: dontAsk — bypassPermissions ignored:
  <why>`; a bypass emits a `session_profile` event with `mode` and `rationale` (register the
  event type wherever the event-type gate requires).
- `.specfuse/agent-policy.yml.example`: a commented-out `sessions:` block under `rules:` showing
  both keys, saying bypass needs a rationale and what the default is.

**Acceptance criteria.**

1. Red, then green: `tests/test_session_profile_policy.py` (new, classes `ResolvePermissionTest`,
   `ValidationTest`, `RunReportsModeTest`) fails on HEAD before the code and passes after it,
   together with `tests.test_session_profile`, `tests.test_agent_policy_schema` and
   `tests.test_cost_cap_validation`.
2. `ResolvePermissionTest` and `ValidationTest` (clause 3): absent block, bypass with rationale,
   bypass with `""`, bypass with no key, and `permission_mode: auto` return the tuples described
   above; `auto` gives an `ERROR:` naming `rules.sessions.permission_mode`, a bypass without
   rationale one naming `rules.sessions.bypass_rationale`; a valid bypass and an absent block
   give no `sessions` finding; this repository's policy and the example validate with the same
   findings as before.
3. `RunReportsModeTest` (clause 3): with a valid bypass, session argvs carry `--permission-mode
   bypassPermissions`, the summary prints the rationale, and one `session_profile` event carries
   mode and rationale; with a bypass lacking rationale, argvs carry `dontAsk` and the summary
   line says the opt-in was ignored.

**Do not touch.** The envelope parsers (T04); the driver module (T06); every existing policy key's
meaning.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1, plus
`python3 .specfuse/scripts/lint_agent_policy_example.py` if the `agent-policy-example-lint` gate
names it (run that gate's own command from `verification.yml`).

**Escalation triggers.** If the event-type gate needs the new event registered in a file not
listed in `produces:`, add it and say so in the RESULT.
