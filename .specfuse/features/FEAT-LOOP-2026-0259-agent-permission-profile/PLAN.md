---
feature_id: FEAT-LOOP-2026-0259
title: Unattended sessions run under a project-controlled permission profile, with a merge-posture preflight
slug: agent-permission-profile
branch: feat/FEAT-LOOP-2026-0259-agent-permission-profile
roadmap_goal: Every session an unattended `specfuse-agent` run starts, its own and the feature driver's, launches with an explicit permission mode and a settings profile the project controls, so a personal `bypassPermissions` default never reaches a headless session; a bypass needs a recorded policy rationale, denied calls are reported, and the run warns when "automerge off" is not enforced by the default branch.
autonomy_default: auto
status: active
github_issue: 3642
planned_cost_usd: 32.50
---

# Plan: Unattended sessions run under a project-controlled permission profile

Every session `specfuse-agent` starts goes through `build_claude_argv`
(`specfuse/agent/invoke.py`): `claude -p --model … --effort …`, nothing else. Its permission mode
therefore comes from the invoking user's own settings. An operator whose interactive default is
`bypassPermissions` (this repository's maintainer's is) gets that mode in every scheduled session,
and those sessions read issue and finding text that outsiders can influence, a prompt-injection
path to the operator's GitHub and cloud credentials (#3642). The feature driver an agent run
launches (`specfuse run --feature …`, `driver_invoke.py`) builds its own `CLAUDE_CMD` for every
work unit and for the judge, and inherits the same settings. Separately, `rules.bugs.automerge:
"off"` stops the lane's own merge but does not stop a token from pushing to a default branch that
has no pull-request rule (#3643).

## Decisions (2026-12-22)

The roadmap detail section, #3642 and #3643 answered the elicitation questions. The operator
decided the two load-bearing questions (2026-12-22): **A** (a safe profile by default, bypass only
with a recorded policy rationale, denied calls listed) and **Y** (the driver uses the profile only
when an agent run launched it). The rest are the drafter's recommendations, recorded for review.

1. **Mode `dontAsk`, setting source `project`, settings from the profile.** Every agent session
   gets `--permission-mode dontAsk --setting-sources project --settings <profile JSON>`. Probed
   live on Claude Code 2.1.346 (2026-12-22): with the user's own `defaultMode: bypassPermissions`
   loaded, an explicit `--permission-mode dontAsk` still denied a `Write` outside the allowlist;
   the session carried on and reported the call in the envelope's `permission_denials`;
   `--setting-sources project` dropped the user's 25 personal allow rules and the session still
   authenticated. Read-only commands Claude Code allows by itself (`date`, `uname`) still ran;
   that is accepted. Excluding `user` and `local` sources is what makes the profile the same on
   every host; anything a session needs from them goes in the profile or the environment.
2. **Where the profile comes from.** `<repo>/.specfuse/agent-settings.json` when present, else
   the packaged default `specfuse/loop/data/agent-settings.json.example` (canonical
   `.specfuse/agent-settings.json.example`, synced by `scripts/sync-scaffold.sh`). The default
   allows file reads and edits (`Read`, `Glob`, `Grep`, `Edit`, `Write`), `git`, `gh`, and the
   Python test runners; the run adds `Bash(<command>:*)` for each gate command in the project's
   `verification.yml`, so the project's own checks are always allowed. The effective profile is
   passed as a JSON string to `--settings`, so no file is written. A malformed profile file is a
   run that refuses to start, with the file and the parse error named.
3. **One mechanism, carried in the environment.** `specfuse/loop/session_profile.py` (loop-side,
   so the driver can use it without importing `specfuse.agent`) resolves the profile, renders
   the argv and owns two environment variables. `run_agent` sets them for the length of the run;
   `build_claude_argv` reads them; the `specfuse run` subprocess inherits them, which is decision
   Y's marker: the driver applies the same argv to work-unit and judge dispatch when they are set,
   and dispatches exactly as today when they are not (a hand-run driver). Attended CLIs that
   reuse `build_claude_argv` (`specfuse-backfill-severity`, scaffold drafting) are unchanged
   because they never set them.
4. **Bypass is an opt-in with a rationale.** `rules.sessions.permission_mode` takes `dontAsk`
   (the default when absent) or `bypassPermissions`; the latter counts only with a non-empty
   `rules.sessions.bypass_rationale`. Without one, the run stays on `dontAsk` and its summary says
   the opt-in was ignored and why. With one, sessions get `--permission-mode bypassPermissions`,
   the summary prints the mode and the rationale, and a `session_profile` event records both.
   `validate_agent_policy` reports an `ERROR:` for an unknown mode or a bypass without rationale.
   A work unit's own `unsandboxed: true` keeps its existing meaning under the profile.
5. **Denials are reported, not retried.** Both envelope parsers (`invoke._parse_envelope` and
   `loop.parse_claude_json_output`) read `permission_denials`; the run summary lists them grouped
   as `Tool(first word of the command or the path)` with a count, and points at
   `.specfuse/agent-settings.json`. In the driver, a dispatch's denials go into its attempt's
   usage payload so they reach `events.jsonl`.
6. **Merge-posture preflight, warn only.** At run start, when `rules.bugs.automerge` is `"off"`,
   the run reads the default branch's protection and rulesets with `gh api` and warns when
   neither requires a pull request ("automerge off is not enforced: the default branch accepts
   direct pushes"). A 403 or 404 (no admin read) is reported as "merge posture unknown", never as
   safe. It does not refuse the run: the operator chose the posture, the run makes it visible.
   Bypass-actor detection needs admin scopes most tokens lack; out of scope, documented.
7. **Out of scope:** a redacting query helper for diagnose and autofix (#3647; the docs name the
   gap); running the agent as a dedicated OS user (documented, not enforced); applying the
   profile to hand-run driver sessions (decision Y; a later feature once the allowlist has
   proven itself); interactive skills.
8. **Autonomy `auto`.** T03 edits `specfuse/loop/agent_policy.py`, a judge path, so the close
   will stop for the operator's acknowledgement; everything else is agent, driver-dispatch and
   docs code.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "permission-mode\|--settings\|setting-sources\|dangerously-skip\|build_claude_argv\|CLAUDE_CMD\|permission_denials" specfuse/`.
- **Verdict:** no session sets a permission mode or settings source today. The only control is
  the driver's per-unit `unsandboxed: true` + `unsandboxed_rationale` (`loop.py`, the
  `unsandboxed_dispatch` event), which decision 4 mirrors at policy level. Reused: the single argv
  builders (`build_claude_argv`, `CLAUDE_CMD`/`build_judge_cmd`), the envelope parsers, the
  driver subprocess (`driver_invoke.build_invocation`), the policy loader and validator, and the
  summary's report lines.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is assigned or flipped.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0259/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0259/T02
        file: WU-02-default-profile.md
        depends_on: [FEAT-LOOP-2026-0259/T01]
      - id: FEAT-LOOP-2026-0259/T03
        file: WU-03-bypass-opt-in.md
        depends_on: [FEAT-LOOP-2026-0259/T01]
      - id: FEAT-LOOP-2026-0259/T04
        file: WU-04-denials-reported.md
        depends_on: [FEAT-LOOP-2026-0259/T01]
      - id: FEAT-LOOP-2026-0259/T05
        file: WU-05-merge-posture.md
        depends_on: [FEAT-LOOP-2026-0259/T01]
      - id: FEAT-LOOP-2026-0259/T06
        file: WU-06-driver-under-agent.md
        depends_on: [FEAT-LOOP-2026-0259/T04]
      - id: FEAT-LOOP-2026-0259/T07
        file: WU-07-docs.md
        depends_on: [FEAT-LOOP-2026-0259/T02, FEAT-LOOP-2026-0259/T03, FEAT-LOOP-2026-0259/T05, FEAT-LOOP-2026-0259/T06]
      - id: FEAT-LOOP-2026-0259/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0259/T07]
```

## Post-merge checklist

- A real scheduled `specfuse-agent` run on a host whose user default is `bypassPermissions`
  shows `session profile: dontAsk` in its summary, and a session's attempt to run a command
  outside the profile appears under denied calls.
- An agent run that advances a feature: the driver's work-unit sessions carry the profile flags
  (visible in the driver log), and a hand-run `specfuse run` on the same checkout does not.
- Run the merge-posture preflight against this repository and one consumer whose default branch
  has no pull-request rule.

## Notes

- Ceremony: seven implementation units, so one gate and one terminal `close`
  (`docs/methodology.md` §6).
- T02–T05 all start from T01's `session_profile` module and touch different files; T06 needs
  T04's driver-side denial parse.
