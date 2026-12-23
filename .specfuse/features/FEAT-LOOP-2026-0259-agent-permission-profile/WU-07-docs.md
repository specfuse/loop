---
id: FEAT-LOOP-2026-0259/T07
type: implementation
status: done
attempts: 1
planned_cost_usd: 2.50
produces:
  - docs/lifecycles.md
  - specfuse/loop/data/docs/lifecycles.md
  - tests/test_session_profile_docs.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:53:27.543302+00:00
duration_seconds: 34.613
cost_usd: 0.215987
input_tokens: 20
output_tokens: 4220
---

# T07 — document the profile, its tuning, and what it does not cover

**Objective.** Tell an operator what an unattended session may do, how to change it, and which
gaps remain.

**Context.** `FEAT-LOOP-2026-0259/T07`; `GATE-01.md` clause 7; PLAN.md decisions 1–7; issues
#3642, #3643, #3647. `docs/lifecycles.md` is canonical; `specfuse/loop/data/docs/lifecycles.md`
is its byte-identical packaged copy (`tests.test_package_docs_match_canonical`). Add one section,
"Unattended session permissions", near the existing `specfuse-agent` material, covering:
- every agent session runs `dontAsk` with `--setting-sources project` and the profile; personal
  `~/.claude` settings (including a `bypassPermissions` default) do not apply; read-only commands
  Claude Code allows by itself still run;
- where the profile comes from (`.specfuse/agent-settings.json`, else the packaged default), the
  rules added from `verification.yml`, and copying the example to start a project profile;
- tuning from the run summary's `denied tool calls:` list;
- the bypass opt-in and its rationale;
- the driver: profile applied when an agent run launched it, not when run by hand;
- the merge-posture warning and what "automerge off" does and does not stop;
- running the agent as a dedicated OS user whose home holds only the credentials it needs;
- the redaction gap: diagnose and autofix sessions that query Log Analytics themselves see
  unredacted rows (#3647) until a redacting query helper exists.

**Acceptance criteria.**

1. Red, then green: `tests/test_session_profile_docs.py` (new) fails on HEAD before the docs and
   passes after; it asserts the section heading and `agent-settings.json`, `dontAsk`,
   `bypass_rationale`, `denied tool calls`, `merge posture`, `dedicated OS user` and `#3647` in
   the section; `tests.test_package_docs_match_canonical` passes (the packaged copy is
   byte-identical).

**Do not touch.** Code; other docs.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1, and
`bash scripts/sync-scaffold.sh` leaves the copy `unchanged`.

**Escalation triggers.** If the shipped behaviour differs from this list (read the code T01–T06
left), document the behaviour, not the list, and say so in the RESULT.
