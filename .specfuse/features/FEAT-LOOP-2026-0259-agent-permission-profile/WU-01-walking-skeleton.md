---
id: FEAT-LOOP-2026-0259/T01
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
produces:
  - specfuse/loop/session_profile.py
  - specfuse/agent/invoke.py
  - specfuse/agent/run.py
  - tests/test_session_profile.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:44:34.625386+00:00
duration_seconds: 55.567
cost_usd: 0.273343
input_tokens: 22
output_tokens: 7496
---

# T01 — walking skeleton: an agent run's sessions carry `dontAsk` and a profile

**Objective.** Wire the thinnest path end to end: `run_agent` resolves a session profile, puts it
in the environment for the length of the run, and `build_claude_argv` adds the profile's flags to
every session argv. This makes the gate's oracle, `tests/test_session_profile.py`, exist and
pass. This is the tracer bullet: the profile may be a hard-coded minimal allowlist here (T02
writes the real default and the `verification.yml` rules), with no bypass opt-in (T03), no denial
report (T04), no merge-posture check (T05) and no driver change (T06). Stubs are permitted in
this unit only.

**Context.** `FEAT-LOOP-2026-0259/T01`; `GATE-01.md` clause 1; PLAN.md decisions 1 and 3; issue
#3642. Surfaces:
- `specfuse/loop/session_profile.py` (new; loop-side so the driver can import it in T06 without
  importing `specfuse.agent`): constants `MODE_ENV = "SPECFUSE_SESSION_PERMISSION_MODE"` and
  `SETTINGS_ENV = "SPECFUSE_SESSION_SETTINGS"`; `SessionProfile(mode: str, settings: dict,
  source: str)`; `resolve_session_profile(specfuse_dir) -> SessionProfile` (minimal here);
  `activated(profile)`, a context manager that sets both variables (settings as compact JSON) and
  restores the previous values on exit, exceptions included; `session_argv(environ=None) ->
  list[str]` returning `["--permission-mode", mode, "--setting-sources", "project", "--settings",
  json]` when both variables are set and `[]` otherwise.
- `specfuse/agent/invoke.py`: `build_claude_argv` appends `session_argv()` after `--effort`.
  Keep `run_claude`'s own appends (`--output-format json`, the prompt) last.
- `specfuse/agent/run.py`: `run_agent` resolves the profile from `specfuse_dir` and runs its
  whole body inside `session_profile.activated(...)`; it reports one line
  `session profile: dontAsk (<source>)` beside the budgets line.

Follow the stub-runner pattern of `tests/test_agent_run.py` and `tests/test_agent_invoke_usage.py`.

**Acceptance criteria.**

1. Red, then green: `tests/test_session_profile.py` (new, classes `SessionArgvTest`,
   `RunCarriesProfileTest`, `OutsideRunUnchangedTest`) fails on HEAD before the code and passes
   after it, and so do the modules this change can break, run by name:
   `tests.test_agent_invoke_usage`, `tests.test_agent_invoke_timeout`, `tests.test_agent_run`,
   `tests.test_agent_run_progress`, `tests.test_drafting_invoke`, `tests.test_autofix_invoke`
   (the narrow tier selects only `produces:` modules).
2. `SessionArgvTest`: with both variables set, `session_argv` returns the six elements in order
   and the `--settings` value parses as JSON equal to the profile's settings; with either unset
   it returns `[]`; `activated` restores prior values (including "unset") after a normal exit and
   after an exception.
3. `RunCarriesProfileTest` and `OutsideRunUnchangedTest` (clause 1): a `run_agent` call whose
   provider builds its argv with `build_claude_argv` records an argv containing
   `--permission-mode dontAsk`, `--setting-sources project` and `--settings` (assert on argv;
   the stub ignores user settings); with the variables unset, `build_claude_argv("sonnet",
   "high")` is exactly `["claude", "-p", "--model", "sonnet", "--effort", "high"]`; after
   `run_agent` returns, and after it raises, neither variable is in `os.environ`.

**Do not touch.** `.specfuse/agent-settings.json.example` and the `verification.yml` rules (T02);
`agent_policy.py` (T03); the envelope parsers (T04); the driver module and `driver_invoke.py` (T06).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1, plus
`python3 -c "from specfuse.loop.session_profile import session_argv, activated, resolve_session_profile"`.

**Escalation triggers.** If an existing test asserts the exact argv `build_claude_argv` returns
while `run_agent` is active (so the new flags break it), extend that assertion's expected argv
and say so in the RESULT; if a caller parses the argv positionally beyond `--effort`, block and
name it.
