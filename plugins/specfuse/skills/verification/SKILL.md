---
name: specfuse-verification
description: "Run and report Specfuse work-unit verification gates before declaring a task done. Use this skill whenever you are executing a Specfuse work unit and need to confirm the work is actually complete \u2014 running the per-attempt (narrow) tier: the selected tests through the tests gate's narrow_command plus every gate declaring neither tier: broad nor tier: close \u2014 and reporting structured evidence. The full suite, coverage, the tier: broad gates and the tier: close gates are the driver's, once per gate; never run them in-session. Use it even when the work \"looks done\"; declaring complete without running the narrow tier is the single most common failure mode and this skill exists to prevent it."
---

<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->


# Specfuse verification

The discipline: **state intent, act, verify, report.** This skill covers the *verify*
step. You do not get to decide a work unit is done — the gates do. Your job is to run
**your tier** of them, read the output honestly, and put the evidence in the RESULT
block. The driver re-runs that same tier as the real exit oracle (see
[`../../rules/result-contract.md`](../../rules/result-contract.md)), so a dishonest
self-report buys nothing but a wasted attempt — and running the driver's broader
tier in-session buys nothing either, see "Two tiers" below.

## Where the gates come from

Verification commands are declared per repository in `.specfuse/verification.yml`,
grouped into sets. Which set applies depends on your work unit's `type`:

| WU `type`        | Gate set   | What it proves |
|------------------|------------|----------------|
| `implementation` | `code`     | The code is mergeable |
| `retrospective`  | `doc`      | The retro artifact exists and changed |
| `lessons`        | `doc`      | LEARNINGS.md grew with rule-shaped entries |
| `docs`           | `doc`      | Docs/roadmap reflect what was built |
| `plan-next`      | `plannext` | The drafted next gate is structurally dispatchable |

Read `.specfuse/verification.yml`, select the set for your type, and run **every**
command in its **narrow tier** (next section). If a command is missing for a gate
your acceptance criteria need, that is itself a `blocked` condition — report it; do
not skip the gate.

A `verification.yml` that is missing, invalid YAML, or missing a mandatory set for the
WU type you are executing makes the repo not ready for autonomous work. Emit
`status: blocked` with a precise reason — do not guess at what the gate "should" be.

## Two tiers: what you run, what the driver runs

Verification is tiered (FEAT-2026-0109). Each attempt is checked twice — once by
you before you report, once by the driver as the exit oracle — and both runs are
the **narrow tier**. The **broad tier** runs once per gate, driver-side, after the
gate's last substantive unit passes and before its closing unit dispatches.

| Tier | Who runs it | What it contains |
|---|---|---|
| **narrow** (per attempt) | you, then the driver | every gate in your type's set that does **not** declare `tier: broad`; the `tests` gate through its `narrow_command`, with `{selected_test_modules}` = `produces:` ∪ `runs_tests:` (each under the gate's `narrow_selection.test_roots`, default `tests/`) ∪ the gate's `changed_path_map` ∪ its `always`, rendered in its `narrow_selection.format` (default `python_module`, i.e. dotted module names) |
| **broad** (once per gate) | the driver only | the whole set, tiered or not: the full suite under coverage, `coverage`, `security`, `leak-scan`, anything marked `tier: broad` |
| **close** (once per tree) | the driver only | the `tier: close` gates, before the terminal close; a session never runs them |

Do not assemble the selection by hand. Run `specfuse run --show-narrow <WU-ID>`
and execute the commands it prints: it resolves against the current working tree,
so run it after your edits. It takes no run lock and writes nothing.

- `changed_path_map`, a list of `{paths, tests}` entries, adds the tests your
  changed paths call for. A changed test under `test_roots` selects itself; an
  entry with `tests: []` adds nothing; any other changed path matching no
  entry's `paths` makes the gate run its full `command`.
- `always` joins a selection that narrows; it never makes an empty one narrow.

So in-session you run, for this repository, `tests` as the printed command, then `lint` and the
other untiered script gates. You do **not** run `unittest discover`,
`scripts/smoke-test.sh`, `coverage`, `bandit` or `leak_scan.py --all`. Measured
before this rule existed: dispatched sessions ran the full suite about four times
each, ~2 minutes a run, half of every session's wall clock — every one of those
runs re-done by the driver's narrow verify and then again by its broad run.

Two fail-safes, both "run the full `tests` command exactly once, at the end":

- the `tests` gate declares no `narrow_command` (a repository that has not
  opted in); or
- the selection is empty, or the gate's `changed_path_map` does not know a
  changed path, so the driver itself falls back to the full command
  (`GATE-02.md`: "fail safe, never open"). `--show-narrow` then prints the full
  command and says why in a `NOTE:`.

Targeted runs while iterating — one module, one class, one test — are cheap
(~2 s) and encouraged. The rule bounds the *full-suite* run, not the tight loop.

A broad-tier failure the driver finds is not your attempt's failure: it halts the
gate with `broad_run_gate_failure` for a human, and the closing unit that follows
sees it as evidence. Do not pre-empt it.

## The code gates (mergeability)

For `implementation` units, all of the following are **mandatory** and mirror the
branch-protection rules the eventual PR must satisfy (where the repo has any). An
agent that passes its own checks but would fail those protections has done the wrong
thing.

- **All tests pass.** Zero failures, zero errors.
- **Coverage ≥ 90%.** Below threshold is a fail, not a warning.
- **Zero compiler/build warnings.** Warnings are failures here.
- **Lint clean.** No violations.
- **Security scan clean (OWASP-aligned).** No findings at the configured severity.

The gates are a **conjunction**: all must pass before the gate closes. A single
failure means the unit is not done. Per attempt you prove the narrow slice; the
driver's broad run proves the rest, once per gate.

## Pre-dispatch: `prep` and `oracles` (before dispatch, not at exit)

Everything above runs at work-unit **exit** — `verify()` is the exit oracle, and a
failing gate reaches an agent only as retry feedback. A work unit's frontmatter can
additionally declare two keys that run **before** the session is dispatched at all:

| Key        | Semantics                                    | Purpose |
|------------|-----------------------------------------------|---------|
| `prep`     | Fail-fast — first non-zero exit halts, no dispatch | Environment setup whose failure is a setup problem, not a verdict (e.g. a stale clone) |
| `oracles`  | Capture-all — every entry runs regardless of others' outcome | Informational commands whose output is injected into the session prompt so the agent reads real repo state instead of re-deriving it from prose |

Both resolve against **set names in this same `verification.yml`**, exactly like a WU
`type`'s gate set or `extra_gates` — a name absent from the file is a named
CONFIGURATION ERROR, never a silent pass. A work unit declaring neither key gets no
pre-dispatch behavior at all. See `specfuse/loop/prerun.py` for the runner and
`specfuse/loop/prerun_capture.py` for how captured `oracles` output is bounded and
formatted into the prompt.

This repo declares one `oracles` set (also named `oracles`, in `verification.yml`) as
its own adoption proof — `git log` and `git diff --stat` against `main`, so a close
session reads recent history instead of running those commands itself.

### `oracles` vs `extra_gates` — which one you want

`extra_gates` (WU frontmatter, unioned onto the type-selected set by `verify()`) is a
**different, older mechanism that already existed** — it runs at **exit**, alongside
the rest of the `code` (or `doc`/`plannext`) set, as a pass/fail mergeability check.

The rule for choosing:

- Want a command's **result to gate whether the unit passes**, evaluated after the
  work is done? Use `extra_gates`. It ANDs into the same pass/fail verdict as the
  rest of the exit set.
- Want a command's **output available to the agent before it starts working** —
  environment state, a changeset summary, anything that would otherwise be
  re-derived from prose every attempt? Use `prep` (if failure should halt
  dispatch outright) or `oracles` (if the output is informational and every entry
  should still run even if one fails).

Do not declare the same set under both `oracles` and `extra_gates` on one WU unless
you deliberately want it evaluated twice, once before dispatch as input and once at
exit as a verdict — that is a legitimate combination, not a mistake, but it is easy
to do by accident when the names look interchangeable.

## Wait checks: `wait_checks:` (a unit that waits on a check)

A unit's `waits.check` is a **name**; the command lives in the top-level `wait_checks:`
list of `verification.yml`, beside `oracles:`, same shape: `name`, `command`, optional
`timeout_seconds` (default 300). The command runs from the repository root; exit 0
satisfies the wait, anything else or a timeout does not. Because `verification.yml` is
a judge path, a unit (including an agent-drafted one) can only reference a command a
human approved; lint refuses an unknown name. A `waiting` unit spends no agent session
and no dollars. Author-side keys: `docs/methodology.md` §2 (`waits:`).

## The plannext gate (forward-design integrity)

For a `plan-next` unit, "done" means the next gate you drafted is actually
dispatchable. The `plannext` set runs `lint_plan.py`, which checks every drafted WU
has valid frontmatter and the five mandatory sections, every dependency edge
resolves, and the closing sequence is present and ordered. A malformed draft must
fail here — at the human's review point — not three gates later mid-dispatch.

## The stale-artifact trap (a verification.yml authoring rule)

A gate command declared in `.specfuse/verification.yml` **must be
self-contained unless it declares `needs:`**, in which case the runner
guarantees the named dependency ran, clean, in this same invocation — so the
declaring gate may reuse artifacts that dependency just produced. That
guarantee is per-invocation and never cached across attempts: it holds only
for the dependency run that just happened in this pass, never for artifacts
left over from a prior attempt or a prior process. Outside of a declared
`needs:` edge, avoid `--no-build`, `--no-restore`, or any equivalent
"skip-build" flag that makes a gate command silently run against whatever
binaries are already on disk.

The failure mode this guidance prevents is the **stale-artifact trap**: a gate
that embeds `--no-build` runs against pre-existing `bin/`, `obj/`, or
stack-equivalent artifacts that may be out of sync with the current source — after
a fresh checkout, after new test files have been added, after a symbol rename. A
`tests` gate using `--no-build` against stale artifacts can pass while new tests
are never actually executed, or fail for reasons unrelated to the change under
test. Either outcome corrodes the trust model the gate set exists to uphold.
`needs:` closes this gap without reopening the trap: the runner orders the set
topologically and skips a dependent whose dependency failed, so a dependent can
only ever reuse a dependency's artifacts from a run that is known to have
succeeded, this pass.

The driver runs gate commands directly and is intentionally dumb about stacks — it
does not run a per-stack pre-build step. The mitigation is in the
`verification.yml` author's hands: declare gates that build/restore as part of
their own invocation (e.g. `dotnet test` without `--no-build`, `pytest` without a
separate `pip install` step), or declare `needs:` on a gate that legitimately
reuses another gate's output (e.g. a `coverage` gate that only reports over data
a `needs: [tests]` dependency's `coverage run` just produced), so the gate is
correct regardless of what artifacts the disk already holds.

If a stack genuinely requires a build step before tests are runnable, fold it into
the `tests` gate's command (e.g. `dotnet build && dotnet test --no-build` as a
single shell pipeline) so the build always precedes the gate and the inputs are
always fresh. The pre-build is part of the gate, not a thing the agent is
expected to know to run.

## How to run and interpret

For each gate:

1. **Resolve the command** from the relevant set in `.specfuse/verification.yml`,
   at the narrow tier: skip `tier: broad` and `tier: close` gates, and run `tests` through its
   `narrow_command` as `specfuse run --show-narrow <WU-ID>` prints it. Run it exactly
   as declared for that tier. Do not substitute a check narrower than the tier (a
   single class when the tier names your modules) and do not widen it to the full
   suite.
2. **Invoke** with the repo root as the working directory (or `{feature_dir}` for
   commands that substitute it).
3. **Capture** exit code, stdout, and stderr.
4. **Apply gate-specific interpretation:**

   | Gate | Pass condition |
   |---|---|
   | tests | Exit `0`. If a `passing_pattern` is declared, it must also match stdout. |
   | coverage | Exit `0` **and** parsed line coverage ≥ the declared threshold. |
   | warnings | Exit `0` (the command is responsible for failing on warnings, typically via warnings-as-errors). |
   | lint | Exit `0`. |
   | security | Exit `0` **and** the parsed report contains zero high/critical findings. |
   | build | Exit `0`. |

5. **Distinguish pass from invalid-run.** Exit `0` is necessary but not always
   sufficient. If the declared behavior is not met — a coverage command exited `0`
   but `report_path` does not exist, a security-scan command exited `0` but produced
   no parseable report — the gate is **fail with an invalid run**, not pass. Invalid
   runs count as a failed cycle for the spinning threshold.
6. **Capture concrete evidence.** The failing test name. The coverage number. The
   specific lint rule. "Tests pass" is not evidence; `"412 passed, coverage 0.94"`
   is. If raw output is too large, excerpt the most load-bearing line and reference
   where the full output lives.

Some tools exit `0` with failures buried in stdout — know your tools, and check
output, not just exit codes. A `passing_pattern` in `verification.yml` exists for
exactly that case.

## Reporting

Roll each gate's result into the RESULT block (see
[`../../rules/result-contract.md`](../../rules/result-contract.md)). The block is the
single-repo analog of the orchestrator surface's structured `task_completed` payload;
keep them aligned so a fold-in is a rename, not a redesign.

If **any** narrow-tier gate fails, do **not** emit `status: complete`. Fix the cause
and re-run the **whole narrow tier** from the top — partial re-runs are forbidden,
because a later gate may have been masked by the earlier failure. Or, if an
escalation trigger applies, emit `status: blocked` with the failing evidence and
stop.

Before emitting:

- Re-read the produced artifact (the changed files, the appended LEARNINGS entry,
  the drafted next-gate WU files). The writing tool reports success for the action
  it took, not for the property you wanted.
- Confirm no secret-looking value appears in the evidence you are about to write.
  See [`../../rules/security-boundaries.md`](../../rules/security-boundaries.md).
- Confirm any correlation IDs you cite match the pattern in
  [`../../rules/correlation-ids.md`](../../rules/correlation-ids.md).

## Failure handling

A failed gate puts you in one of three situations, in order of first-to-try:

1. **Correctable locally.** Read the failing evidence, make a corrective edit, and
   re-run the **whole narrow tier** from the top. A cycle is complete only when the
   whole tier has been re-run green. A run that fixes the original failure but
   introduces a new failure counts as a **failed** cycle, not a passed one.
2. **Spinning threshold reached.** The driver dispatches at most three fresh
   attempts (see `loop.py`'s `MAX_ATTEMPTS`). If you are on attempt three and still
   failing, emit `status: blocked` with the precise evidence rather than spending
   the cycle on guesswork. The driver will escalate to a human; that is the right
   outcome, not a personal failure.
3. **Fundamentally blocked.** If the failing gate points at something outside the
   unit's boundaries — generated code that needs to change, a missing dependency
   the unit cannot create, a spec ambiguity the unit cannot resolve — emit
   `status: blocked` immediately with `blocked_reason` naming the boundary.

## Worked example — clean run

A `T01` implementation unit with `produces: [src/orders.py, tests/test_orders.py]`.
The repo's `.specfuse/verification.yml` declares five `code` gates; `tests` has
`narrow_command: "pytest {selected_test_modules} -q"`, and `coverage` and
`security` declare `tier: broad` (a `tier: close` gate would be skipped the same way).

1. Read `.specfuse/verification.yml`. Valid, all five `code` gates present. Narrow
   tier: `tests`, `warnings`, `lint`. Broad-only: `coverage`, `security`.
2. Run `tests` narrowed (`pytest tests/test_orders.py -q`): exit `0`, evidence
   `"14 passed"`, duration `1.9s` → **pass**.
3. Run `warnings`: exit `0` → **pass**.
4. Run `lint` (`ruff check .`): exit `0` → **pass**.
5. `coverage` and `security` are `tier: broad` — not run; note them in the
   RESULT as driver-owned, once per gate.
6. Re-read changed files. Confirm correlation ID `FEAT-2026-0007/T01` matches the
   WU file. Confirm no secret-looking value in evidence.
7. Emit RESULT with `status: complete` and the per-gate evidence. Stop.

## Worked example — failing run, retried

Same unit. The first pass introduces a test regression.

1. Run `tests` narrowed: exit `1`, evidence
   `"Failed: 1, Passed: 13 — test_orders.py::test_reject_missing_email"` →
   **fail**. Cycle 1 failure.
2. Read the failing test; the validation check was over-permissive. Fix the
   handler. Re-run **the whole narrow tier** from `tests`.
3. `tests` now passes (`14/14`); `warnings` passes; `lint` fails — the new code
   path has a style violation. Cycle 2 failure.
4. Apply the lint fix. Re-run the narrow tier from the top.
5. Full pass on cycle 2 re-run. Emit RESULT with `status: complete` and the
   final green evidence. The failed cycles are reconstructable from the
   per-attempt notes the driver wrote under the feature's `work/` directory
   but do not appear in the success report.

Had cycle 2 also failed, attempt 3 would have been the last. After that the unit
is escalated to a human — not retried indefinitely. Honesty about failure earlier
in the cycle is cheaper than three fresh attempts chasing a `complete` that
verification keeps rejecting.

## What "verify" does not mean

- It does not mean "I thought about it and it seems right." The check must be
  mechanical.
- It does not mean "the previous step succeeded." Tools return success for the
  action they took, not for the property you want to guarantee.
- It does not mean "a similar unit has passed before." Nothing about a prior run
  transfers to this one.
- It does not mean "I ran some of the gate commands." Run all of the narrow tier;
  if one is legitimately not applicable, that is a `blocked` condition to report,
  not a shortcut to take.
- It does not mean "I ran the full suite to be safe." That is the driver's broad
  run, once per gate; in-session it is ~2 minutes per repetition of evidence the
  driver discards.

## "Pre-existing" is a claim about another commit — cite it or don't write it

Calling a failure *pre-existing* asserts it was already there before your
change. That is a claim about a **different commit**, and nothing you observe
on your own branch can establish it. Either you ran that commit, or you are
guessing and calling the guess evidence.

So: a verification report may say a failure predates the change only if it
names **the command** and **the commit** it was measured on — typically the
merge-base:

```
git stash && git checkout $(git merge-base HEAD main)
python3 -m unittest tests.test_orders -v -b   # 14 tests OK
git checkout - && git stash pop
```

(Measure at the narrow tier, the same command that failed for you — a full-suite
baseline is the driver's `preexisting_gate_failure` attribution, not yours. And
recall the driver preamble: you do not run git; this comparison is one a human or
the driver performs, so cite theirs or report `blocked`.)

Write the measured numbers from both sides. "Identical to the pre-fix
baseline" without them is not a weaker version of the claim, it is a different
claim — that a comparison was performed — and it is false if no baseline was
run.

**If you cannot measure the baseline, report `blocked` / `could_not_proceed`
rather than asserting one.** An honest "verification could not establish a
baseline in this environment" costs one escalation. A fabricated baseline
costs the reader's ability to trust every other number in the report.

Watch for the environment-shaped version of this, which is where it comes
from: a mass of errors sharing one signature — network refused, pip build
dependencies unresolvable, a sandbox denying a socket — is a report about
**where the suite ran**, not about the repository. Re-run outside the
restriction and say that you did. Observed 2026-08-12 (#2075): two PRs
reported 110+ "pre-existing" errors and coverage "below the floor" on
branches that measured clean and above it, and each shipped reasoning from a
baseline nobody had run.

## Forbidden shortcuts

- Reporting `status: complete` and then "let me go verify." The order is the
  discipline. Verify, then report.
- Editing `verification.yml` to weaken or skip a failing gate. That is a
  [`never-touch.md`](../../rules/never-touch.md)-class violation — you do not
  weaken the checks to unblock yourself.
- Re-reading the artifact as a visual sanity check and then reporting without
  running the declared commands. Visual inspection complements the commands; it
  does not replace them.
- Running the commands once, seeing a failure, fixing the artifact, and reporting
  without running them again. Every verification cycle ends with a green run of
  the whole narrow tier, or the cycle is not complete.
- Running the full suite, `coverage`, or any `tier: broad` or `tier: close` gate per attempt.
  The driver runs the narrow tier as the exit oracle and the broad tier once per
  gate; an in-session full-suite run is paid for and then thrown away.
- Calling a failure **pre-existing** without having run the commit you claim it
  pre-exists. See the section above: cite the command and the commit, or report
  `blocked` because the baseline could not be measured. A number nobody measured
  is not a softer claim than a wrong one — it is the same claim, unfalsifiable.
