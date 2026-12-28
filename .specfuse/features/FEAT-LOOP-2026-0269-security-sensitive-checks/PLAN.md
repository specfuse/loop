---
feature_id: FEAT-LOOP-2026-0269
title: Monitoring — a check marked security-sensitive files a minimal issue and is never fixed or merged automatically
slug: security-sensitive-checks
branch: feat/FEAT-LOOP-2026-0269-security-sensitive-checks
roadmap_goal: A check marked `sensitivity: security` files an issue that names the check, the fingerprint and where to look but not the row contents, carries a `security` label, is never fixed or merged automatically, is diagnosed automatically only when the check allows it, and is not filed into a public repository unless the check allows it; a check without the key behaves exactly as today.
autonomy_default: auto
status: active
github_issue: 3920
planned_cost_usd: 22.50
---

# Plan: security-sensitive monitoring checks

Every finding takes one path today: an issue carrying the observed text, then optional diagnosis,
fix and merge (#3920). For a security finding that path is wrong twice. The issue can expose the
weakness: `InvariantAdapter` puts the whole row in `observed_text` and the `fingerprint_by` value in
`failure_signature`, both rendered into the body by `issues._render_body`, and `redaction.py` removes
secret-shaped text, not account names, resource names or the weakness itself. And an automatic fix
is risky: the text a diagnosis or fix session reads may be attacker-influenced, and a plausible fix
can weaken a control so the check passes. The `diagnose` and `autofix` dials are per component, so
one sensitive check cannot be held back alone. This feature adds a per-check key that does.

## Decisions (2026-12-28)

Decisions 1–7 were supplied by the operator with the drafting request (answers-supplied mode); they
are decided, not assumed. Decisions 8–15 are where the code left a question the supplied answers do
not settle: each is the drafter's recommendation, recorded here as an **assumption** for the gate-1
reviewer.

1. **Key (operator).** An optional per-check `sensitivity:` whose only value is `security`. Absent
   means today's behaviour, byte for byte. `monitor-lint` rejects any other value, and a non-string,
   with a finding naming the allowed set. Additive: an existing `monitoring.yml` still lints.
2. **Issue content (operator).** For a `sensitivity: security` finding the title and body carry the
   check, the component, the check type, the fingerprint and where to look (the target coordinates
   the artifact already has, never row contents). `observed_text` and `context` are left out. An
   optional per-check allowlist `report_fields: [<context key>, ...]` puts only those context
   entries in the body, still through `redaction.py`. Lint: `report_fields` only with
   `sensitivity: security`, a list of non-empty strings.
3. **Fix path (operator).** Autofix is refused for a sensitive check whatever the component's
   `autofix` dial says, and automatic merge is refused. The refusal is recorded (a line naming the
   check and the reason), not silent.
4. **Diagnosis (operator).** Automatic diagnosis is off for a sensitive check unless the check sets
   `allow_diagnosis: true` (lint: boolean, only with `sensitivity: security`). A `rediagnose` label
   on such a finding is refused too, unless `allow_diagnosis: true`, with a comment saying why.
5. **Label (operator).** A `security` label is added to the issue, besides the existing labels,
   created if missing the way the others are.
6. **Public repository (operator).** `specfuse monitor run` refuses to file a sensitive finding into
   a repository whose visibility is public, unless the check sets `allow_public_repo: true` (lint:
   boolean, only with `sensitivity: security`). Visibility is read with
   `gh repo view <repo> --json visibility` through the run's `gh_runner`; when it cannot be read the
   run refuses (fail closed). The refusal is a summary line naming the check; the finding is not
   filed.
7. **Out of scope (operator).** GitHub private security advisories as a destination; #3647 (the
   diagnosis session's own telemetry queries); changing redaction rules; the `vulnerability` check
   type (FEAT-LOOP-2026-0270, which depends on this).
8. **"The check" is its position (assumption).** A check has no `name` key in the schema
   (`lint_monitoring._check_checks`, `monitoring-schema.md`). The issue identifies the check as
   `checks[<i>]` of the component in `.specfuse/monitoring.yml`, beside the component and check
   type. Adding a `name` key was rejected as a schema change nobody asked for; the position is
   not part of the fingerprint, so reordering checks changes only the rendered text.
9. **Failure class and signature are row contents too (assumption).** `InvariantAdapter` sets
   `failure_signature` to the row's `fingerprint_by` value, and other adapters put payload text in
   `failure_class` (#3689). A sensitive finding's title and body leave both out, and the `Where`
   context entry is not used in its title. The title is
   `<component>: security-sensitive <check type> finding <fingerprint[:12]>`. `Instances` (host
   names from the rows) are left out as well. The fingerprint itself is unchanged
   (`fingerprint.fingerprint_artifact`), so dedupe and find-or-create are untouched.
10. **How downstream code knows (assumption).** `run_cycle` stamps each artifact from a sensitive
    check with the check's settings (new optional `FailureArtifact` fields, outside the
    fingerprint). The issue body carries a hidden marker,
    `<!-- specfuse:finding-sensitivity=security -->`, the authority the agent providers read, as the
    finding marker already is. They also resolve the check from the current config (component and
    check type from the body): if any check of that type on that component is sensitive, the finding
    is treated as sensitive, so an issue filed before the key was set is covered. Ambiguity resolves
    to sensitive; `allow_diagnosis` counts only when every matching sensitive check sets it. The
    value, the marker and these reads live in one new module, `specfuse/monitor/sensitivity.py`,
    which `issues.py`, `cli.py`, `autofix*.py` and the agent providers import.
11. **Where the refusals live (assumption).** The `diagnose` and `autofix` dials are read in
    `specfuse/agent/providers/findings_diagnose.py` and `findings_autofix.py`, not in
    `monitor/diagnosis.py` or `diagnose_cli.py` (rendering and parsing only). Autofix never merges
    (`autofix_run.py` has no merge step); the only automatic merge a finding issue can reach is the
    bug lane, if a person triages it as a bug (`BugsProvider` → `bug_lane_run`). So: `autofix.decide`
    declines with a new reason `security_sensitive` before reading the dial; `FindingsAutofixProvider`
    does not advertise a sensitive finding and reports one line naming it; `BugsProvider` skips an
    issue labelled both `monitoring-finding` and `security`, reported like a skip label. Both
    providers report through the agent run's existing `report` callback (`BugsProvider` already
    takes one; `FindingsAutofixProvider` and `FindingsDiagnoseProvider` gain it, wired in
    `agent/run.py`).
12. **The `security` label is required, not cosmetic (assumption).** Other labels are left off when
    they cannot be created (#3656). The bug lane's refusal reads the `security` label, so a
    sensitive finding whose label cannot be created is not filed: a filing error, held and retried by
    the existing rules (#3579, #3696). An existing issue updated for a sensitive finding gets the
    label in the same `gh issue edit` call (`--add-label security`). The label is registered in
    `specfuse/loop/labels.py` `LABEL_REGISTRY`.
13. **A refused filing (assumption).** Visibility is read at most once per run, only when a
    sensitive finding is about to be filed; `PRIVATE` and `INTERNAL` are not public. A refused
    finding is not filed and makes the run exit non-zero (the operator must act), but does not hold
    the watermark: the refusal repeats every run until the config or the visibility changes.
    A dry run reads no visibility.
14. **The run's own output (assumption).** `specfuse monitor run` prints each finding in a dry run
    (`cli._describe`, including `observed=`) and those lines land in CI logs. For a sensitive finding
    `_describe` prints the check, component, check type and fingerprint only.
15. **A `rediagnose` refusal is said once (assumption).** The diagnose provider advertises a
    sensitive finding carrying `rediagnose` (whatever the component's dial) as an item whose execute
    posts one comment saying why it was refused and how to allow it, removes the label, and starts
    no session.

**Known limit, stated in the docs:** a check made sensitive after its issue was filed gets a minimal
body on the next update, but GitHub's edit history keeps the earlier body.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rln "sensitiv\|report_fields\|allow_public\|allow_diagnosis\|visibility\|skip_labels" specfuse/monitor specfuse/agent specfuse/loop/lint_monitoring.py specfuse/loop/agent_policy.py docs/concepts/monitoring-*.md`
- **Verdict:** no per-check sensitivity, field allowlist or visibility check exists (the
  `sensitiv` hits are "case-insensitive" prose). Found `rules.bugs.skip_labels`
  (`agent_policy.resolve_skip_labels`: "The bug lane, triage intake and the run summary's re-run
  list skip issues carrying one"), opt-in and repository-wide, so it does not make a sensitive
  finding safe by default; the bug-lane refusal reuses its shape (skip, reported via `report`)
  rather than its configuration. Reused as-is: `redaction.redact_artifact` for `report_fields`, the
  run's `ensure_label` for the `security` label, `FINDING_LABEL` / `REDIAGNOSE_LABEL`, the finding
  body marker convention, and the `record_finding` filing-error isolation.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

n/a — no severity is raised and no zero-issues predicate is asserted. The new lint findings fire
only on a malformed key; a correct config reports zero.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0269/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0269/T02
        file: WU-02-fix-path-refused.md
        depends_on: [FEAT-LOOP-2026-0269/T01]
      - id: FEAT-LOOP-2026-0269/T03
        file: WU-03-diagnosis-gated.md
        depends_on: [FEAT-LOOP-2026-0269/T02]
      - id: FEAT-LOOP-2026-0269/T04
        file: WU-04-label-allowlist-public-repo.md
        depends_on: [FEAT-LOOP-2026-0269/T03]
      - id: FEAT-LOOP-2026-0269/T05
        file: WU-05-docs.md
        depends_on: [FEAT-LOOP-2026-0269/T04]
      - id: FEAT-LOOP-2026-0269/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0269/T05]
```

## Post-merge checklist

- On a private consumer repository, a `sensitivity: security` invariant check that fires files one
  issue with the `security` label, no row contents, and no diagnosis or autofix from the next
  `specfuse agent run`.
- On a public repository, the same check without `allow_public_repo` prints the refusal line and
  files nothing.

## Notes

- Ceremony: five implementation units, one gate, one terminal `close`.
- Every unit edits `specfuse/monitor/cli.py`, `issues.py` or the shared helper module, so they run
  in sequence.
- Autonomy `auto`: no judge path is edited. `lint_monitoring.py` and `labels.py` are in
  `arm_eval.NON_JUDGE_MODULES`; `specfuse/monitor/` and `specfuse/agent/` are outside
  `JUDGE_PATHS`; docs and the example are non-judge data.
- FEAT-LOOP-2026-0270 (`vulnerability` check type) makes its checks sensitive by default and needs
  this shipped first.
