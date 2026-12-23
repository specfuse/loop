<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0261

Four proof gaps. The unmodified code behaves as each clause says, so under `GATE-01.md` none makes
the verdict `not_met`; each is recorded so a test can close it.

### No test covers the code that records the oracle run in `verify()` (clause 1)

**Tracked as #3821.**

**Criterion (verbatim).** "whose close attempt's `feature_oracle` gate passed, and whose
working-tree key is unchanged between that run and the judge dispatch, the judge's prompt contains
the oracle command, its exit code `0`, the environment and the tree key"

**Evidence.** In a copy of the tree, each of these in `loop.verify()`'s carrier block leaves the
four feature modules passing (29 tests, exit 0): `g["exit_code"] = returncodes["feature_oracle"]`
changed to `g["exit_code"] = 0`; `g["command"] = oracle_command` changed to a constant; the guard
`if g["name"] == "feature_oracle" and "feature_oracle" in returncodes:` changed to `if False:`;
`g["tree_key"] = _working_tree_key()` changed to a constant. Every `judge_close` test hands in a
pre-built `last_gate_results` entry (`_close` in `tests/test_judge_driver_oracle_conditions.py`), and
`LoweringTest` replaces `verify` with a stub. A live run of the unmodified `verify()` on a scratch
gate with `feature_oracle: "true"` gave `exit_code: 0`, the command, and a tree key, and
`_driver_oracle_record` trusted it; with `"exit 1"` it gave `exit_code: 1` and `oracle_failed`.

**Re-run condition.** A test calls `verify()` with a gate that declares a passing and a failing
`feature_oracle` and asserts the `feature_oracle` entry in `wu.last_gate_results` carries `command`,
`exit_code` and `tree_key`; each of the four substitutions above fails it.

### No test pins the untrusted prompt to `main`'s text (clause 2)

**Tracked as #3822.**

**Criterion (verbatim).** "the prompt is byte-identical to the one `render_judge_prompt` produces
on HEAD for the same bundle, and carries no driver record."

**Evidence.** `NoRecordPromptUnchangedTest` compares the no-record prompt with the record prompt
after removing the two inserted blocks, so any change to the shared prompt text passes it.
`PromptUnchangedWhenUntrustedTest` asserts three strings are absent and computes a `baseline` it
never compares. Reading directly, `render_judge_prompt` from `main`'s `judge.py` and this tree's
agree byte for byte on two bundles with no record.

**Re-run condition.** A test holds the HEAD prompt for a fixed bundle (a stored literal or hash)
and asserts equality for each untrusted reason; a one-word change to the shared prompt body fails it.

### Plan lint never runs `lint_gate_oracle_env` in a test (clause 5)

**Tracked as #3823.**

**Criterion (verbatim).** "`lint_plan` accepts a gate `oracle_env` that is a non-empty string and
reports an `ERROR:` for any other type"

**Evidence.** Replacing `errs.extend(lint_gate_oracle_env(feature_dir, fm))` in `_lint_impl` with
`pass` leaves the four modules passing; every test in `tests/test_gate_oracle_env_lint.py` calls
`lint_gate_oracle_env` directly. The unmodified code does call it.

**Re-run condition.** A test runs the whole plan lint on a feature whose gate has `oracle_env: 3`
and sees the `ERROR:`; removing the call fails it.

### The warn pattern's `127.0.0.1` and `docker` are untested (clause 5)

**Tracked as #3824.**

**Criterion (verbatim).** "it warns when a gate's `feature_oracle` names `localhost`, `127.0.0.1`,
`docker` or `curl` and the gate declares no `oracle_env`."

**Evidence.** `LiveOracleWarnTest` uses one oracle, `curl -s localhost:8080/health`. Removing
`127.0.0.1` from `_LIVE_ORACLE_RE`, and separately removing `docker`, leaves the four modules
passing. The unmodified pattern matches all four.

**Re-run condition.** A test warns once per token, each on an oracle that names only that token;
dropping any one fails it.
