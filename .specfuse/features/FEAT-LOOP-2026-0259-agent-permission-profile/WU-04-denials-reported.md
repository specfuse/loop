---
id: FEAT-LOOP-2026-0259/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces_driver_helper:
  - parse_claude_json_output
produces:
  - specfuse/loop/session_profile.py
  - specfuse/agent/invoke.py
  - specfuse/loop/loop.py
  - specfuse/agent/run.py
  - tests/test_session_profile_denials.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:48:02.926879+00:00
duration_seconds: 85.806
cost_usd: 0.344355
input_tokens: 30
output_tokens: 8695
---

# T04 — denied calls are listed in the run summary

**Objective.** Make every call the profile denied visible, so the operator can grow the allowlist
from evidence instead of guessing.

**Context.** `FEAT-LOOP-2026-0259/T04`; `GATE-01.md` clause 4; PLAN.md decision 5. The CLI
envelope carries `permission_denials`: a list of `{"tool_name", "tool_use_id", "tool_input"}`
(probed 2026-12-22: a denied `Write` showed `tool_input.file_path`; a denied `Bash` shows
`tool_input.command`). Two parsers read envelopes: `invoke._parse_envelope` (agent providers)
and `loop.parse_claude_json_output` (the bug lane via `bug_lane_run`, and the driver). Surfaces:
- `specfuse/loop/session_profile.py`: `denial_labels(envelope_denials) -> list[str]`, each
  `Tool(<first word of command>)` for `Bash`, `Tool(<file_path or path>)` for file tools,
  `Tool` alone otherwise; a process-level collector `note_denials(labels)` /
  `drain_denials() -> Counter`, active only inside `activated(...)`.
- Both parsers: put `permission_denials` (the labels) into the usage dict they already return
  when the envelope has a non-empty list, and call `note_denials`. Every field they return today
  stays.
- `specfuse/agent/run.py`: when the drained counter is non-empty, the summary adds
  `denied tool calls:` with one `  <label> ×<n>` line each (most frequent first) and a line
  pointing at `.specfuse/agent-settings.json`.

**Acceptance criteria.**

1. Red, then green: `tests/test_session_profile_denials.py` (new, classes `DenialLabelTest`,
   `ParsersCarryDenialsTest`, `SummaryListsDenialsTest`) fails on HEAD before the code and passes
   after it, together with `tests.test_session_profile`, `tests.test_agent_invoke_usage` and the
   modules that test `parse_claude_json_output` (`grep -l parse_claude_json_output tests/`).
2. `DenialLabelTest` and `ParsersCarryDenialsTest` (clause 4): `Bash` with `curl -s https://x`
   gives `Bash(curl)`, `Write` with a `file_path` gives `Write(<that path>)`, an unknown tool with
   no input gives its name; both parsers return the labels under `usage["permission_denials"]`
   for an envelope with denials, and exactly the usage they return on HEAD for one without.
3. `SummaryListsDenialsTest` (clause 4): a run whose stub sessions deny `curl` twice and one
   `Write` once prints `Bash(curl) ×2` before `Write(...) ×1` and the pointer line; a run with no
   denials has no `denied tool calls:` line; the collector is empty after the run.

**Do not touch.** How spend or cost is counted; `agent_policy.py`; driver dispatch argv (T06).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If an existing test asserts a parser's usage dict by equality and the
new key breaks it only for envelopes that carry denials, extend that test; if it breaks for
envelopes without denials, the change is wrong: fix it, do not edit the test.
