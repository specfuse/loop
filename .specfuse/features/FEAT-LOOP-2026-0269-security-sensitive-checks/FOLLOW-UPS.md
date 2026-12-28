<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0269

Six proof gaps. The unmodified code behaves as each clause says, so under `GATE-01.md` none makes the
verdict `not_met`; each is recorded so a test can close it. Every row below is a substitution in a
copy of the tree under which the six gate-1 test modules (56 tests) stayed green (see
`RETROSPECTIVE.md` "Mutation probe"), or a half-clause no test asserts.

### The unchanged path is not compared byte for byte (clause 1)

**Tracked as #3929.**

**Criterion (verbatim).** "a finding from a check without the key renders a byte-identical title and
body (PLAN.md decision 1)."

**Evidence.** `grep` over the new test modules finds no comparison of a non-sensitive title or body
against a fixed expectation. The 45 existing render tests (`tests.test_agent_findings_seam`,
`test_monitor_finding_context_end_to_end`, `test_monitor_finding_meta`, `test_monitor_title_cap`) stay
green, and the diff leaves the non-sensitive lines of `_render_title` / `_render_body` unchanged.

**Re-run condition.** A test renders one non-sensitive artifact and asserts the exact title and body
string, so a change to either fails it.

### The sensitive body and title are pinned by what they omit, not by what they hold (clause 2)

**Tracked as #3930.**

**Criterion (verbatim).** "the target coordinates when the artifact has them … no `Instances` …
and the title uses no `Where`. With `report_fields` set, exactly the named context entries appear".

**Evidence.** Four substitutions survive: the `**Target:**` line dropped; `Instances` rendered in the
sensitive body; the `Where` entry added to the sensitive title; `report_fields` entries sorted instead
of kept in the named order. No test fixture sets `target_coordinates` or `instance`, and the
end-to-end fixture's `Where` value (`Acme.Vault.Leak (acme)`) is never asserted absent. Updated and
reopened sensitive bodies are rendered by `SecurityLabelTest._existing` but not read.

**Re-run condition.** A fixture with `target_coordinates`, an instance and a `Where` entry asserts the
`**Target:**` line, no `Instances`, no `Where` in the title, and the order of two `report_fields`; one
update and one reopen assert the body.

### Visibility: `INTERNAL` and one read per run are not pinned (clause 6)

**Tracked as #3931.**

**Criterion (verbatim).** "`gh repo view --json visibility` says `PUBLIC`, or cannot be read" is
refused; `PRIVATE` and `INTERNAL` are not public and visibility is read at most once per run
(PLAN.md decisions 6, 13).

**Evidence.** Treating `INTERNAL` as public, and reading visibility once per finding instead of once
per run, each leave the six modules green: the fixtures use `PRIVATE`, `PUBLIC`, and one sensitive
finding.

**Re-run condition.** One case with `INTERNAL` files the issue; one run with two sensitive findings
asserts exactly one `gh repo view` call.

### The edit-history limit is not asserted (clause 8)

**Tracked as #3932.**

**Criterion (verbatim).** "state the keys and the guarantees, including the edit-history limit".

**Evidence.** `SecuritySensitiveDocsTest` pins the key names and the sensitive variant. The edit-history
paragraph is in `docs/concepts/monitoring-to-fix.md` (read); deleting it leaves the test green.

**Re-run condition.** `test_finding_to_fix_doc` asserts the words "edit history" in `monitoring-to-fix.md`.

### The rollup entry title is not asserted (flag-scope table row)

**Tracked as #3933.**

**Criterion (verbatim).** Flag-scope row "`cli.run_cycle` filing, rollup entry title — yes: the rollup
reuses `_render_title`".

**Evidence.** Building the rollup entry title from an artifact with `sensitivity=None` leaves the six
modules green. No fixture throttles a sensitive finding into the component summary issue.

**Re-run condition.** A run over the issue cap with a sensitive finding asserts the summary page's
entry title is the minimal title and holds no row text.

### Dedupe is not asserted unchanged by the key (flag-scope table row)

**Tracked as #3934.**

**Criterion (verbatim).** Flag-scope row "`fingerprint.fingerprint_artifact` — no: dedupe must not
change when the key is set".

**Evidence.** `fingerprint_artifact` hashes `component`, `check_type`, `failure_class`,
`failure_signature` and `target_coordinates` only (read). No test sets `sensitivity` and compares
fingerprints; the end-to-end test computes the fingerprint from an artifact with no stamp.

**Re-run condition.** A test asserts `fingerprint_artifact(a) == fingerprint_artifact(replace(a,
sensitivity="security", check_index=3, report_fields=("x",), allow_public_repo=True))`.
