---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_session_profile -v -b"
cost_budget_usd: 44.00
---

# Gate 1 — unattended sessions run under the project's permission profile

## Definition of done

Every clause has a test class that asserts it, in `tests/test_session_profile.py` unless the
clause names another module. No test runs a real `claude` session: sessions are stub runners that
record their argv and return a CLI JSON envelope.

1. **Agent sessions carry the profile.** During a `run_agent` call, every argv
   `build_claude_argv` returns contains `--permission-mode dontAsk`, `--setting-sources project`
   and `--settings` followed by a JSON string, whatever the invoking user's own settings say; a
   bug-lane, triage and findings session each show it. Outside a run (no profile in the
   environment) `build_claude_argv` returns exactly `claude -p --model <m> --effort <e>` as
   before, and the environment variables are gone once `run_agent` returns, raises included.
2. **The profile's content.** The `--settings` JSON is `.specfuse/agent-settings.json` when the
   project has one, else the packaged `agent-settings.json.example`, with one
   `Bash(<command>:*)` allow rule added per gate command in the project's `verification.yml`. The
   packaged default allows `Read`, `Glob`, `Grep`, `Edit`, `Write`, `git` and `gh`, and nothing
   that reaches the network beyond `gh` and `git`. A profile file that is not valid JSON, or
   whose `permissions.allow` is not a list of strings, stops the run before any item with an
   error naming the file. The canonical `.specfuse/agent-settings.json.example` and its packaged
   copy are byte-identical.
3. **Bypass needs a rationale.** With `rules.sessions.permission_mode: bypassPermissions` and a
   non-empty `rules.sessions.bypass_rationale`, sessions get `--permission-mode
   bypassPermissions`, the summary prints the mode and the rationale, and a `session_profile`
   event records both. Without the rationale the run stays on `dontAsk` and the summary says the
   opt-in was ignored. `validate_agent_policy` reports an `ERROR:` naming
   `rules.sessions.permission_mode` for a value other than the two, and one naming
   `rules.sessions.bypass_rationale` for a bypass without it; a policy without a `sessions` block
   validates as before. (`tests/test_session_profile_policy.py`.)
4. **Denied calls are listed.** A session envelope carrying `permission_denials` makes the run
   summary list each denied call as `Tool(<first word of the command, or the path>)` with a count
   across the run, followed by a pointer to `.specfuse/agent-settings.json`; a run with no
   denials prints no such section. Both envelope parsers keep every field they return today.
5. **Merge posture is reported.** With `rules.bugs.automerge: "off"`, a default branch whose
   protection and rulesets (as `gh api` returns them) require no pull request yields a summary
   warning that automerge off is not enforced; one that requires a pull request yields none; a
   403 or 404 yields "merge posture unknown" and never reads as enforced. With automerge on, no
   preflight call is made. The run is never refused for its posture.
   (`tests/test_merge_posture.py`.)
6. **The driver applies the profile only under an agent run.** With the profile's environment
   variables set, the driver's work-unit dispatch argv and `build_judge_cmd()` both carry the same
   flags `build_claude_argv` adds, and a dispatch's `permission_denials` reach its attempt's
   usage in `events.jsonl`; with them unset, both argvs are exactly as before. A work unit with
   `unsandboxed: true` still dispatches with `--dangerously-skip-permissions`.
   `driver_invoke`'s subprocess receives the variables. (`tests/test_session_profile_driver.py`.)
7. **Documented.** `docs/lifecycles.md` (and its packaged copy) describes the profile, how to
   tune it from the denied-calls list, the bypass opt-in, the merge-posture warning, running the
   agent as a dedicated OS user, and the redaction gap in diagnose and autofix queries (#3647).

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** The default flips from "the user's own
  mode" to `dontAsk` for every agent session. Probed on Claude Code 2.1.346 on 2026-12-22 (PLAN.md
  decision 1): `dontAsk` overrides a user `bypassPermissions` default, denials are non-fatal and
  reported in `permission_denials`, `--setting-sources project` keeps authentication working.
- **Flag-scope table (§3).** The profile applies to sessions started inside one `run_agent` call
  and to the driver processes it launches; never to a hand-run driver or an attended CLI.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).

## Reflection notes

<written by the human at review time>
