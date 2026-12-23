---
id: FEAT-LOOP-2026-0261/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 3.50
produces:
  - specfuse/loop/lint_plan.py
  - .specfuse/templates/GATE.template.md
  - specfuse/loop/data/templates/GATE.template.md
  - docs/methodology.md
  - specfuse/loop/data/docs/methodology.md
  - tests/test_gate_oracle_env_lint.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-23T14:32:24.423050+00:00
duration_seconds: 58.39
cost_usd: 0.251007
input_tokens: 24
output_tokens: 6677
---

# T04 — declare a gate's oracle environment, and document the judge rule

**Objective.** Make the new gate key discoverable and checked, and nudge a gate whose oracle
plainly needs a local stack to declare it.

**Context.** `FEAT-LOOP-2026-0261/T04`; `GATE-01.md` clause 5; PLAN.md decisions 1, 2 and 4.
Surfaces:
- `specfuse/loop/lint_plan.py`: beside `lint_feature_oracle_declared`, a check over each gate's
  frontmatter: an `oracle_env` that is present and not a non-empty string is an `ERROR:`; a
  `feature_oracle` whose command contains `localhost`, `127.0.0.1`, `docker` or `curl` with no
  `oracle_env` is a `WARN:` saying the terminal judge will try to re-run it from a sandboxed
  session, and naming `oracle_env: macos_local` / `linux_docker`.
- `.specfuse/templates/GATE.template.md` (canonical) and its packaged copy: a commented
  `# oracle_env: macos_local` line under `feature_oracle`, one sentence on what it changes.
- `docs/methodology.md` (canonical) and its packaged copy: in the `feature_oracle` entry, the
  gate-level `oracle_env`, and the judge rule (a passing driver run on the exact tree, in an
  environment the judge cannot enter, is taken as evidence and recorded in the `judged` event;
  everything else is re-run).

**Acceptance criteria.**

1. Red, then green: `tests/test_gate_oracle_env_lint.py` (new; classes `OracleEnvTypeTest`,
   `LiveOracleWarnTest`, `DocsTest`) fails on HEAD before the code and passes after it, together
   with `tests.test_package_docs_match_canonical` and the lint modules that test
   `lint_feature_oracle_declared` (`grep -l lint_feature_oracle_declared tests/`).
2. `OracleEnvTypeTest` and `LiveOracleWarnTest` (clause 5): `oracle_env: macos_local` and
   `oracle_env: github_actions_ci` give no finding; `oracle_env: 3` and `oracle_env: ""` give an
   `ERROR:` naming `oracle_env`; `feature_oracle: "curl -s localhost:8080/health"` with no
   `oracle_env` gives a `WARN:` naming `oracle_env`, and with `oracle_env: macos_local` none;
   this repository's feature folders lint with no new `ERROR:`.
3. `DocsTest` (clause 5): both template copies carry `oracle_env` and are byte-identical; both
   methodology copies mention `oracle_env` in the `feature_oracle` entry, `settled_by_driver_record`
   and the judge rule, and are byte-identical.

**Do not touch.** `judge.py` and the driver's close path (T01–T03).

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 1, and
`bash scripts/sync-scaffold.sh` leaves both copies `unchanged`.

**Escalation triggers.** If the new `WARN:` fires on this repository's own gates, list them in the
RESULT; do not edit those gates.
