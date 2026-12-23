---
id: FEAT-LOOP-2026-0259/T05
type: implementation
status: done
attempts: 1
planned_cost_usd: 4.00
produces:
  - specfuse/agent/merge_posture.py
  - specfuse/agent/run.py
  - tests/test_merge_posture.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T04:49:29.271291+00:00
duration_seconds: 63.17
cost_usd: 0.31464
input_tokens: 28
output_tokens: 8476
---

# T05 — the run warns when "automerge off" is not enforced

**Objective.** At run start, when the bug lane's automerge is off, read whether the default
branch actually requires a pull request, and say plainly in the summary when it does not.

**Context.** `FEAT-LOOP-2026-0259/T05`; `GATE-01.md` clause 5; PLAN.md decision 6; issue #3643.
Surfaces:
- `specfuse/agent/merge_posture.py` (new): `read_merge_posture(runner, repo) -> MergePosture`
  with `state` one of `enforced`, `not_enforced`, `unknown` and a `detail` string. It reads the
  default branch name (`gh api repos/{repo}` → `default_branch`), then
  `gh api repos/{repo}/branches/{branch}/protection` (a `required_pull_request_reviews` object
  means a pull request is required) and `gh api repos/{repo}/rules/branches/{branch}` (any rule
  of type `pull_request` means the same). Either source requiring one is `enforced`; both
  readable and neither requiring one is `not_enforced`; a 404 on protection is "no protection",
  not an error; any other failure (403, network, unparsable JSON) on a source that could have
  decided it is `unknown`, with the reason in `detail`. Same injected-runner shape as
  `specfuse/agent/state.py`.
- `specfuse/agent/run.py`: when `rules.bugs.automerge` resolves to off, call it once before the
  first item and report `merge posture: not enforced — the default branch accepts direct pushes;
  automerge "off" stops only the lane's own merge` or `merge posture: unknown (<detail>)`;
  report nothing for `enforced`. With automerge on, make no call. Never refuse the run.

**Acceptance criteria.**

1. Red, then green: `tests/test_merge_posture.py` (new, classes `PostureReadTest`,
   `RunReportsPostureTest`) fails on HEAD before the code and passes after it, together with
   `tests.test_agent_run` and `tests.test_agent_snapshot_refresh`.
2. `PostureReadTest` (clause 5), with a stub runner: protection with
   `required_pull_request_reviews` → `enforced`; protection 404 and a ruleset with a
   `pull_request` rule → `enforced`; protection 404 and no rules → `not_enforced`; protection 403
   → `unknown` with `403` in `detail`; unparsable JSON → `unknown`.
3. `RunReportsPostureTest` (clause 5): automerge off with `not_enforced` puts the warning in the
   summary; with `enforced` there is no posture line; with `unknown` the line says unknown, never
   enforced; with automerge on, the stub runner records no `rules/branches` or `protection`
   call; in every case items still run.

**Do not touch.** The bug lane's merge logic; `agent_policy.py`; anything that changes the
repository's protection (this unit only reads).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1.

**Escalation triggers.** If `run_agent` already makes a `gh api repos/{repo}` call whose result
carries `default_branch`, reuse it instead of a second call and say so in the RESULT.
