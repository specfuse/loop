---
id: FEAT-LOOP-2026-0259/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/loop/session_profile.py
  - .specfuse/agent-settings.json.example
  - specfuse/loop/data/agent-settings.json.example
  - scripts/sync-scaffold.sh
  - tests/test_session_profile_content.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:45:30.600057+00:00
duration_seconds: 78.845
cost_usd: 0.307244
input_tokens: 22
output_tokens: 8093
---

# T02 — the default profile and the project's own checks

**Objective.** Replace T01's minimal profile with the real one: the project's
`.specfuse/agent-settings.json` when present, else the packaged default, plus one allow rule per
`verification.yml` gate command; refuse a malformed profile before any item runs.

**Context.** `FEAT-LOOP-2026-0259/T02`; `GATE-01.md` clause 2; PLAN.md decision 2. Surfaces:
- `.specfuse/agent-settings.json.example` (new, canonical) and its packaged copy
  `specfuse/loop/data/agent-settings.json.example`: a Claude Code settings document whose
  `permissions.allow` lists `Read`, `Glob`, `Grep`, `Edit`, `Write`, `Bash(git:*)`,
  `Bash(gh:*)`, `Bash(python3 -m unittest:*)` and `Bash(python3 -m pytest:*)`, and whose
  `permissions.deny` lists `Read(~/.ssh/**)`, `Read(~/.aws/**)`, `Read(~/.azure/**)` and
  `Read(~/.config/gcloud/**)`. No `WebFetch`, no `curl`, no `wget`. JSON has no comments: put
  the explanation in a top-level `"$comment"` string key.
- `scripts/sync-scaffold.sh`: add `agent-settings.json.example` to `FILES` so the copy stays in
  sync.
- `specfuse/loop/session_profile.py`: `resolve_session_profile(specfuse_dir)` reads
  `specfuse_dir / "agent-settings.json"` if it exists (`source="project"`), else the packaged
  example (`source="default"`, located with `importlib.resources` the way the other packaged data
  files are); appends `Bash(<command>:*)` for each gate's `command` in every gate list of
  `specfuse_dir / "verification.yml"` (and, for a `narrow_command`, the text before its first
  `{`, stripped), skipping duplicates; raises `SessionProfileError(path, reason)` for invalid
  JSON or a `permissions.allow` that is not a list of strings. `run_agent` turns that error into
  a refused start (no item runs) whose message names the file.

**Acceptance criteria.**

1. Red, then green: `tests/test_session_profile_content.py` (new, classes `DefaultProfileTest`,
   `ProjectProfileTest`, `VerificationRulesTest`, `MalformedProfileTest`, `PackagedCopyTest`)
   fails on HEAD before the code and passes after it, together with `tests.test_session_profile`,
   `tests.test_package_docs_match_canonical` and the sync-scaffold bats gate.
2. `DefaultProfileTest` and `ProjectProfileTest` (clause 2): with no project file the allow list
   holds the nine default entries, none naming `curl`, `wget` or `WebFetch`, and
   `source == "default"`; a project file's list replaces it (`source == "project"`) with the
   verification rules still appended. `VerificationRulesTest`: `command: "ruff check specfuse"`
   and `narrow_command: "python3 -m unittest {selected_test_modules} -v"` yield
   `Bash(ruff check specfuse:*)` and `Bash(python3 -m unittest:*)` once each; no
   `verification.yml` yields no extra rule.
3. `MalformedProfileTest` and `PackagedCopyTest` (clause 2): invalid JSON, and `"allow": "Read"`,
   each make `run_agent` start no item and report a message naming `agent-settings.json`; the
   canonical example and its packaged copy are byte-identical and parse as JSON.

**Do not touch.** `agent_policy.py` (T03); the envelope parsers (T04); the driver module (T06); this
repository's own `.claude/settings*.json`.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1, plus
`bash scripts/sync-scaffold.sh` reporting `agent-settings.json.example` as `unchanged` after the
copy.

**Escalation triggers.** If a packaged data file cannot be located with `importlib.resources`
from an installed wheel the way the other examples are, block and name the loader you found.
