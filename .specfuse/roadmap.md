---
project: specfuse-loop
---

# Roadmap

The master plan for this repository's own work. Each feature lives in its
own folder under `.specfuse/features/` once started, with a `PLAN.md` (task
graph), `GATE-NN.md` files, and `WU-*.md` files. This roadmap owns *feature*
definitions and *feature* status; the PLAN owns the *graph*; GATE files own
*gate* status; WU files own *work-unit* status. One fact, one home — the
same split the Specfuse Orchestrator uses.

`FEAT-LOOP-2026-0001` is reserved as the **bundled worked-example fixture** under
`.specfuse/features/FEAT-LOOP-2026-0001-health-endpoint/`. It is not on this
repo's planned work; it ships as the self-demonstrating reference
installation a target project copies via `init.sh`.

| Feature ID     | Title                                       | Status   | Folder | Detail |
|----------------|---------------------------------------------|----------|--------|--------|
| FEAT-LOOP-2026-0002 | Driver run-loop test coverage               | done     | `.specfuse/features/FEAT-LOOP-2026-0002-driver-test-coverage/` | [→ archive](roadmap-archive.md#feat-loop-2026-0002) |
| FEAT-LOOP-2026-0003 | GitHub feature-pick for the loop            | done     | `.specfuse/features/FEAT-LOOP-2026-0003-github-feature-pick/` | [→ archive](roadmap-archive.md#feat-loop-2026-0003) |
| FEAT-LOOP-2026-0004 | Single-driver working-tree lock             | done     | `.specfuse/features/FEAT-LOOP-2026-0004-driver-lock/` | [→ archive](roadmap-archive.md#feat-loop-2026-0004) |
| FEAT-LOOP-2026-0005 | Combined close for single-gate features     | done     | `.specfuse/features/FEAT-LOOP-2026-0005-combined-close/` | [→ archive](roadmap-archive.md#feat-loop-2026-0005) |
| FEAT-LOOP-2026-0006 | WU execution-time tracking                  | done     | `.specfuse/features/FEAT-LOOP-2026-0006-wu-duration/` | [→ archive](roadmap-archive.md#feat-loop-2026-0006) |
| FEAT-LOOP-2026-0007 | Dispatch cost controls                      | done     | `.specfuse/features/FEAT-LOOP-2026-0007-dispatch-cost-controls/` | [→ archive](roadmap-archive.md#feat-loop-2026-0007) |
| FEAT-LOOP-2026-0008 | Driver completeness-guard                   | done     | `.specfuse/features/FEAT-LOOP-2026-0008-driver-completeness-guard/` | [→ archive](roadmap-archive.md#feat-loop-2026-0008) |
| FEAT-LOOP-2026-0010 | Roadmap restructure: add + archive          | done     | `.specfuse/features/FEAT-LOOP-2026-0010-roadmap-restructure/` | [→ archive](roadmap-archive.md#feat-loop-2026-0010) |
| FEAT-LOOP-2026-0011 | Scoring framework for roadmap features (moved to authoring) | abandoned | `.specfuse/features/FEAT-LOOP-2026-0011-scoring-framework/` | [→ archive](roadmap-archive.md#feat-loop-2026-0011) |
| FEAT-LOOP-2026-0012 | Closing-WU deliverable guard (folded into 0015) | abandoned | — | [→ archive](roadmap-archive.md#feat-loop-2026-0012) |
| FEAT-LOOP-2026-0013 | CI integration_workspace cleanup race fix   | done     | `.specfuse/features/FEAT-LOOP-2026-0013-ci-workspace-race-fix/` | [→ archive](roadmap-archive.md#feat-loop-2026-0013) |
| FEAT-LOOP-2026-0014 | GitHub Actions Node.js 20 deprecation bump  | done     | `.specfuse/features/FEAT-LOOP-2026-0014-gha-node20-bump/` | [→ archive](roadmap-archive.md#feat-loop-2026-0014) |
| FEAT-LOOP-2026-0015 | Closing-ceremony restructure + hollow-pass guard | done     | `.specfuse/features/FEAT-LOOP-2026-0015-closing-ceremony-restructure/` | [→ archive](roadmap-archive.md#feat-loop-2026-0015) |
| FEAT-LOOP-2026-0016 | Per-attempt outcome events + re-arm contract + audit trail | done     | `.specfuse/features/FEAT-LOOP-2026-0016-attempt-outcome-rearm-contract/` | [→ archive](roadmap-archive.md#feat-loop-2026-0016) |
| FEAT-LOOP-2026-0017 | Close-WU wiring-race guard                  | done     | `.specfuse/features/FEAT-LOOP-2026-0017-wiring-race-guard/` | [→ archive](roadmap-archive.md#feat-loop-2026-0017) |
| FEAT-LOOP-2026-0018 | Deterministic gate-close predicate + auto-close path | done     | `.specfuse/features/FEAT-LOOP-2026-0018-auto-close-predicate/` | — |
| FEAT-LOOP-2026-0019 | Distribution: PyPi-installable driver + Claude Code plugin marketplace | done | — | [→ detail](#feat-loop-2026-0019) |
| FEAT-LOOP-2026-0020 | Public-readiness prep: secrets audit + OSS hygiene before visibility flip | done | `.specfuse/features/FEAT-LOOP-2026-0020-public-readiness-prep/` | [→ detail](#feat-loop-2026-0020) |
| FEAT-LOOP-2026-0021 | Ceremony proportionality + slim WU template | done | `.specfuse/features/FEAT-LOOP-2026-0021-ceremony-proportionality/` | [→ archive](roadmap-archive.md#feat-loop-2026-0021) |
| FEAT-LOOP-2026-0022 | Deliverable-presence gate: machine-enforce per-WU `produces:` + empty-files escalation | done | `.specfuse/features/FEAT-LOOP-2026-0022-deliverable-presence-gate/` | [→ archive](roadmap-archive.md#feat-loop-2026-0022) |
| FEAT-LOOP-2026-0023 | Lifecycle integration test + consolidate terminal-state ownership | done | `.specfuse/features/FEAT-LOOP-2026-0023-lifecycle-integration-test/` | [→ archive](roadmap-archive.md#feat-loop-2026-0023) |
| FEAT-LOOP-2026-0024 | Hashed denylist + issue/PR-body leak guard | done | `.specfuse/features/FEAT-LOOP-2026-0024-hashed-denylist-leak-guard/` | [→ archive](roadmap-archive.md#feat-loop-2026-0024) |
| FEAT-LOOP-2026-0025 | LEARNINGS curation + archival (bound planning-context growth) | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0025) |
| FEAT-LOOP-2026-0026 | Scaffold-data in the pip package: `specfuse init` replaces init.sh | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0026) |
| FEAT-LOOP-2026-0027 | Self-provisioning driver: auto-sync `.specfuse/` + plugin config on run | done | — | [→ detail](#feat-loop-2026-0027) |
| FEAT-LOOP-2026-0028 | Umbrella CLI → scaffold-API wiring + docs in the pip seed | done | — | [→ detail](#feat-loop-2026-0028) |
| FEAT-LOOP-2026-0029 | One-command Specfuse scaffold upgrade skill | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0029) |
| FEAT-LOOP-2026-0030 | Driver-side sanitization of agent-authored text before events.jsonl staging | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0030) |
| FEAT-LOOP-2026-0031 | Configurable integration branch | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0031) |
| FEAT-LOOP-2026-0032 | Non-WSL Windows execution (native driver + Git-Bash) | done | `.specfuse/features/FEAT-LOOP-2026-0032-windows-native/` | [→ archive](roadmap-archive.md#feat-loop-2026-0032) |
| FEAT-LOOP-2026-0033 | Sub-repo component scoping: multiple components in one repo | deferred | — | [→ detail](#feat-loop-2026-0033) |
| FEAT-LOOP-2026-0034 | Roadmap link-integrity lint: resolvable Blocked-by links, anchor adjacency, cross-file ID uniqueness | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0034) |
| FEAT-LOOP-2026-0035 | Guided draft-feature interview: one decision at a time, pros/cons + recommendation | done | — | [→ detail](#feat-loop-2026-0035) |
| FEAT-LOOP-2026-0036 | Pin ruff's lint ruleset explicitly; lift the <0.16 version pin | done | `.specfuse/features/FEAT-LOOP-2026-0036-adopt-ruff-016/` | [→ detail](#feat-loop-2026-0036) |
| FEAT-LOOP-2026-0037 | Evaluate adopting ruff 0.16's expanded default ruleset (opt-in the valuable families) | done | `.specfuse/features/FEAT-LOOP-2026-0037-ruff-correctness-rules/` | [→ archive](roadmap-archive.md#feat-loop-2026-0037) |
| FEAT-LOOP-2026-0038 | DLQ quarantine harvest mode (per-component) | planned | — | [→ detail](#feat-loop-2026-0038) |
| FEAT-LOOP-2026-0039 | Monitoring schema + derive-monitoring skill (discovery, diagnosability audit, bootstrap) | done | `.specfuse/features/FEAT-LOOP-2026-0039-monitoring-schema/` | [→ detail](#feat-loop-2026-0039) |
| FEAT-LOOP-2026-0040 | Failure-artifact harvester CLI (detect + report; local and gh-actions runners) | done | `.specfuse/features/FEAT-LOOP-2026-0040-failure-artifact-harvester/` | [→ archive](roadmap-archive.md#feat-loop-2026-0040) |
| FEAT-LOOP-2026-0041 | diagnose-issue skill: root-cause diagnosis of harvester findings (manual + headless) | done | `.specfuse/features/FEAT-LOOP-2026-0041-diagnose-issue-skill/` | [→ archive](roadmap-archive.md#feat-loop-2026-0041) |
| FEAT-LOOP-2026-0042 | Autofix wiring: headless fix-bug from diagnosed findings behind per-component dial | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0042) |
| FEAT-LOOP-2026-0043 | In-cluster monitor runner: AKS CronJob surface for the harvester | planned | — | [→ detail](#feat-loop-2026-0043) |
| FEAT-LOOP-2026-0044 | agent-policy.yml schema + groom-backlog skill (priority queue, rules, dials) | done | `.specfuse/features/FEAT-LOOP-2026-0044-agent-policy-schema/` | [→ archive](roadmap-archive.md#feat-loop-2026-0044) |
| FEAT-LOOP-2026-0045 | issue-triage skill: categorize and route incoming GH issues (manual → auto dial) | done | `.specfuse/features/FEAT-LOOP-2026-0045-issue-triage/` | [→ archive](roadmap-archive.md#feat-loop-2026-0045) |
| FEAT-LOOP-2026-0046 | Escalation contract: needs-human issues (assigned, structured) + /attention inbox skill | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0046) |
| FEAT-LOOP-2026-0047 | Notify webhook (pluggable provider) + heartbeat-silence self-alert | done | `.specfuse/features/FEAT-LOOP-2026-0047-notify-webhook/` | [→ archive](roadmap-archive.md#feat-loop-2026-0047) |
| FEAT-LOOP-2026-0048 | Autonomous bug pipeline: triage → fix → PR with auto-merge dial + hardcoded guardrails | done | `.specfuse/features/FEAT-LOOP-2026-0048-autonomous-bug-pipeline/` | [→ archive](roadmap-archive.md#feat-loop-2026-0048) |
| FEAT-LOOP-2026-0049 | specfuse-agent runner: run-to-drain queue execution with lock, caps, pause-and-switch | done | `.specfuse/features/FEAT-LOOP-2026-0049-specfuse-agent-runner/` | [→ archive](roadmap-archive.md#feat-loop-2026-0049) |
| FEAT-LOOP-2026-0050 | Async feature-drafting interview via question issues | done | `.specfuse/features/FEAT-LOOP-2026-0050-async-drafting-interview/` | [→ archive](roadmap-archive.md#feat-loop-2026-0050) |
| FEAT-LOOP-2026-0051 | Pre-flight baseline gate probe + preexisting_gate_failure halt | done | `.specfuse/features/FEAT-LOOP-2026-0051-preflight-baseline-gate-probe/` | [→ archive](roadmap-archive.md#feat-loop-2026-0051) |
| FEAT-LOOP-2026-0052 | Baseline-delta ratchet, waiver, and tracking-issue emission | planned | `.specfuse/features/FEAT-LOOP-2026-0052-baseline-delta-ratchet/` | [→ detail](#feat-loop-2026-0052) |
| FEAT-LOOP-2026-0053 | Autonomous feature mode (auto gate-arming with mechanical stop conditions) | done | `.specfuse/features/FEAT-LOOP-2026-0053-auto-mode/` | [→ archive](roadmap-archive.md#feat-loop-2026-0053) |
| FEAT-LOOP-2026-0054 | Close-ceremony skeleton + in-session closing lint | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0054) |
| FEAT-LOOP-2026-0055 | Arm-time WU contract lint: produces satisfiability + boundary consistency | done | `.specfuse/features/FEAT-LOOP-2026-0055-arm-time-wu-contract-lint/` | [→ archive](roadmap-archive.md#feat-loop-2026-0055) |
| FEAT-LOOP-2026-0056 | Per-criterion DoD state + incremental re-close | done | `.specfuse/features/FEAT-LOOP-2026-0056-per-criterion-dod-state/` | [→ archive](roadmap-archive.md#feat-loop-2026-0056) |
| FEAT-LOOP-2026-0057 | Executable oracle contract for gates: scripted verification + environment prep | done | `.specfuse/features/FEAT-LOOP-2026-0057-executable-oracle-contract/` | [→ archive](roadmap-archive.md#feat-loop-2026-0057) |
| FEAT-LOOP-2026-0058 | Feature decision registry + override lint | done  | `.specfuse/features/FEAT-LOOP-2026-0058-decision-registry/` | [→ archive](roadmap-archive.md#feat-loop-2026-0058) |
| FEAT-LOOP-2026-0059 | Hedged-close ergonomics: classified follow-ups, verdict-ceiling headline, routed-finding tracking | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0059) |
| FEAT-LOOP-2026-0060 | Driver-local event schema registry: sanction the three unsanctioned event types | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0060) |
| FEAT-LOOP-2026-0061 | Dependency-manifest coverage for non-Python ecosystems in `decision_class_paths` | done | `.specfuse/features/FEAT-LOOP-2026-0061-dependency-manifest-coverage/` | [→ archive](roadmap-archive.md#feat-loop-2026-0061) |
| FEAT-LOOP-2026-0062 | Lifetime-cost reads for `budget_projection` and the per-gate brake | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0062) |
| FEAT-LOOP-2026-0063 | Branch-observation sweep for the arm predicate | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0063) |
| FEAT-LOOP-2026-0064 | Release-notes document maintained as work lands, tied to versions and tags | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0064) |
| FEAT-LOOP-2026-0067 | Re-arm fold divergence: one cost-fold path, or a frontmatter contract that admits two | done | `.specfuse/features/FEAT-LOOP-2026-0067-rearm-fold-divergence/` | [→ archive](roadmap-archive.md#feat-loop-2026-0067) |
| FEAT-LOOP-2026-0068 | Gate failure reports must contain the failure: verdict-aware output tail | done | — | [→ detail](#feat-loop-2026-0068) |
| FEAT-LOOP-2026-0069 | monitoring.yml check targets + queue-stalled check type | done | `.specfuse/features/FEAT-LOOP-2026-0069-monitoring-check-targets/` | [→ detail](#feat-loop-2026-0069) |
| FEAT-LOOP-2026-0070 | Terminal-flip contract — hedged-verdict acceptance, row-status breadth, auto-close debt | done | `.specfuse/features/FEAT-LOOP-2026-0070-terminal-flip-contract/` | [→ archive](roadmap-archive.md#feat-loop-2026-0070) |
| FEAT-LOOP-2026-0071 | Label registry + provisioning on init/upgrade (best-effort, never fatal) | done | `.specfuse/features/FEAT-LOOP-2026-0071-label-provisioning/` | [→ archive](roadmap-archive.md#feat-loop-2026-0071) |
| FEAT-LOOP-2026-0072 | Structural-invariant guards: declared surfaces that nothing asserts on | done | `.specfuse/features/FEAT-LOOP-2026-0072-structural-invariant-guards/` | [→ archive](roadmap-archive.md#feat-loop-2026-0072) |
| FEAT-LOOP-2026-0073 | Envelope `correlation_id` pattern rejects closing-sequence and hygiene work-unit IDs | done | `.specfuse/features/FEAT-LOOP-2026-0073-correlation-id-envelope/` | [→ archive](roadmap-archive.md#feat-loop-2026-0073) |
| FEAT-LOOP-2026-0074 | Diagnosis auto-trigger: per-component `diagnose: auto` dial, harvester firing on new fingerprints, per-fingerprint dedupe | abandoned | — | [→ archive](roadmap-archive.md#feat-loop-2026-0074) |
| FEAT-LOOP-2026-0075 | Driver-editing work units cannot take effect in the process that dispatches them | done | `.specfuse/features/FEAT-LOOP-2026-0075-driver-edit-staleness/` | [→ archive](roadmap-archive.md#feat-loop-2026-0075) |
| FEAT-LOOP-2026-0076 | Policy-interview skill: derive-agent-policy | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0076) |
| FEAT-LOOP-2026-0077 | Provenance-recorded policy values: know who chose a value, not just what it is | planned | — | [→ detail](#feat-loop-2026-0077) |
| FEAT-LOOP-2026-0078 | Declarable in-place produces overlap: `produces_incremental` field, documented and validated | planned | — | [→ detail](#feat-loop-2026-0078) |
| FEAT-LOOP-2026-0079 | One owner for the roadmap-archive algorithm (skill/driver de-duplication) | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0079) |
| FEAT-LOOP-2026-0080 | Operator-answered escalations: guidance that survives into the next agent run | done | `.specfuse/features/FEAT-LOOP-2026-0080-answer-escalation/` | [→ archive](roadmap-archive.md#feat-loop-2026-0080) |
| FEAT-LOOP-2026-0081 | Feature-ID collision prevention and cheap renumbering | planned | `.specfuse/features/FEAT-LOOP-2026-0081-feature-id-collision-prevention/` | [→ detail](#feat-loop-2026-0081) |
| FEAT-LOOP-2026-0082 | Wire the async drafting interview end to end | planned | `.specfuse/features/FEAT-LOOP-2026-0082-async-drafting-wiring/` | [→ detail](#feat-loop-2026-0082) |
| FEAT-LOOP-2026-0084 | Methodology diet, week 1: prune rules, shrink work units, lint unobservable criteria, single gate to 8 | done | `.specfuse/features/FEAT-LOOP-2026-0084-methodology-diet-week-1/` | [→ archive](roadmap-archive.md#feat-loop-2026-0084) |
| FEAT-LOOP-2026-0085 | Binary verdict: met or not_met, follow-ups become tracked issues, human steps become units | done | `.specfuse/features/FEAT-LOOP-2026-0085-binary-verdict/` | [→ archive](roadmap-archive.md#feat-loop-2026-0085) |
| FEAT-LOOP-2026-0100 | Separate judge session: a fresh evaluator decides the close verdict | done | `.specfuse/features/FEAT-LOOP-2026-0100-separate-judge-session/` | [→ archive](roadmap-archive.md#feat-loop-2026-0100) |
| FEAT-LOOP-2026-0101 | Feature oracle and walking skeleton: the gate's definition of done is one end-to-end check | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0101) |
| FEAT-LOOP-2026-0102 | Gate dependencies: a gate declares `needs:` so shared work runs once per pass | done | `.specfuse/features/FEAT-LOOP-2026-0102-gate-needs-dependencies/` | [→ archive](roadmap-archive.md#feat-loop-2026-0102) |
| FEAT-LOOP-2026-0103 | Keep the diff on guard failures: repair, do not restart | done | `.specfuse/features/FEAT-LOOP-2026-0103-keep-diff-on-guard-refusal/` | [→ archive](roadmap-archive.md#feat-loop-2026-0103) |
| FEAT-LOOP-2026-0104 | Re-plan after two failures instead of a third identical attempt | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0104) |
| FEAT-LOOP-2026-0105 | Parallel dispatch of the ready frontier | done | `.specfuse/features/FEAT-LOOP-2026-0105-parallel-dispatch/` | [→ archive](roadmap-archive.md#feat-loop-2026-0105) |
| FEAT-LOOP-2026-0106 | Progress lines and a bounded LEARNINGS: retrospectives become optional | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0106) |
| FEAT-LOOP-2026-0107 | Single-session mode for small features | planned | — | [→ detail](#feat-loop-2026-0107) |
| FEAT-LOOP-2026-0108 | Agent lane run hygiene: one worktree per item, foreground gates, honest CI and PR state, real cost accounting | done | `.specfuse/features/FEAT-LOOP-2026-0108-agent-lane-run-hygiene/` | [→ archive](roadmap-archive.md#feat-loop-2026-0108) |
| FEAT-LOOP-2026-0109 | Tiered verification and a cached baseline probe | done | `.specfuse/features/FEAT-LOOP-2026-0109-tiered-verification/` | [→ archive](roadmap-archive.md#feat-loop-2026-0109) |
| FEAT-LOOP-2026-0110 | Language-aware narrow test selection | done | `.specfuse/features/FEAT-LOOP-2026-0110-language-aware-narrow-selection/` | [→ archive](roadmap-archive.md#feat-loop-2026-0110) |
| FEAT-LOOP-2026-0111 | Bounded LEARNINGS: separate rule from evidence, weight by reach and cost, put the distilled set on the dispatch path | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0111) |
| FEAT-LOOP-2026-0112 | The binding-block word cap: decide what a dispatched session's 2,500 words are spent on | planned | — | [→ detail](#feat-loop-2026-0112) |
| FEAT-LOOP-2026-0113 | Triage assigns a severity, so `min_severity` routes instead of stranding | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0113) |
| FEAT-LOOP-2026-0114 | Amend `produces:` at the guard: a verified attempt renegotiates its declaration instead of spinning | done | `.specfuse/features/FEAT-LOOP-2026-0114-produces-amendable-at-the-guard/` | [→ archive](roadmap-archive.md#feat-loop-2026-0114) |
| FEAT-LOOP-2026-0115 | A block that names its fix unit continues the gate: the driver inserts the draft instead of waiting for a human | done | `.specfuse/features/FEAT-LOOP-2026-0115-blocked-with-a-fix-unit-continues/` | [→ archive](roadmap-archive.md#feat-loop-2026-0115) |
| FEAT-LOOP-2026-0116 | The failure signature names the failing test, so a fixed-then-different failure is progress, not a spin | done | `.specfuse/features/FEAT-LOOP-2026-0116-failure-signature-names-the-test/` | [→ archive](roadmap-archive.md#feat-loop-2026-0116) |
| FEAT-LOOP-2026-0117 | A re-close measures only what failed: narrow greens survive a re-arm unless the tree they proved changed | done | `.specfuse/features/FEAT-LOOP-2026-0117-re-close-measures-only-what-failed/` | [→ archive](roadmap-archive.md#feat-loop-2026-0117) |
| FEAT-LOOP-2026-0200 | Bug lane: detect merge conflicts and branch items from current main | planned | — | [→ detail](#feat-loop-2026-0200) |
| FEAT-LOOP-2026-0201 | Every shipped feature leaves a CHANGELOG trace | planned | — | [→ detail](#feat-loop-2026-0201) |
| FEAT-LOOP-2026-0202 | Bug lane: skip issues that are fixed and awaiting verification | planned | — | [→ detail](#feat-loop-2026-0202) |
| FEAT-LOOP-2026-0203 | Monitoring: deploy-correlated HTTP status regression check | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0203) |
| FEAT-LOOP-2026-0204 | Monitoring: findings a diagnosis can start from (reopen, not refile; heartbeat grace; per-check diagnostic context) | done | `.specfuse/features/FEAT-LOOP-2026-0204-actionable-findings/` | [→ archive](roadmap-archive.md#feat-loop-2026-0204) |
| FEAT-LOOP-2026-0205 | Monitoring: severity on the diagnosis, so findings can be prioritised | done | `.specfuse/features/FEAT-LOOP-2026-0205-diagnosis-severity/` | [→ archive](roadmap-archive.md#feat-loop-2026-0205) |
| FEAT-LOOP-2026-0223 | Dollar-denominated run spend cap | active | `.specfuse/features/FEAT-LOOP-2026-0223-dollar-spend-cap/` | [→ detail](#feat-loop-2026-0223) |
| FEAT-LOOP-2026-0224 | Project-configurable layout (`.specfuse/layout.yml`) | done | `.specfuse/features/FEAT-LOOP-2026-0224-project-configurable-layout/` | [→ archive](roadmap-archive.md#feat-loop-2026-0224) |
| FEAT-LOOP-2026-0246 | `judge_editing` covers the terminal gate | done | `.specfuse/features/FEAT-LOOP-2026-0246-judge-editing-terminal-gate/` | [→ archive](roadmap-archive.md#feat-loop-2026-0246) |
| FEAT-LOOP-2026-0247 | Project-keyed feature IDs (`FEAT-<KEY>-YYYY-NNNN`) | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0247) |
| FEAT-LOOP-2026-0248 | Make `ids migrate --all` safe on a real repository | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0248) |
| FEAT-LOOP-2026-0249 | Changelog fragments: stop concurrent PRs conflicting on CHANGELOG.md | done | — | [→ archive](roadmap-archive.md#feat-loop-2026-0249) |
| FEAT-LOOP-2026-0250 | Record verification gate results and durations | done | `.specfuse/features/FEAT-LOOP-2026-0250-gate-timings/` | [→ archive](roadmap-archive.md#feat-loop-2026-0250) |
| FEAT-LOOP-2026-0251 | Refuse a missing deliverable before the verification gates run | done | `.specfuse/features/FEAT-LOOP-2026-0251-fail-fast-deliverables/` | [→ archive](roadmap-archive.md#feat-loop-2026-0251) |
| FEAT-LOOP-2026-0252 | Show a running unit's progress, and notify when the driver stops | done | `.specfuse/features/FEAT-LOOP-2026-0252-run-progress/` | [→ archive](roadmap-archive.md#feat-loop-2026-0252) |
| FEAT-LOOP-2026-0253 | Run independent verification gates in parallel, and reuse a passing gate whose inputs are unchanged | done | `.specfuse/features/FEAT-LOOP-2026-0253-gate-parallel-cache/` | [→ archive](roadmap-archive.md#feat-loop-2026-0253) |
| FEAT-LOOP-2026-0254 | Project-declared test selection for the per-attempt tier | done | `.specfuse/features/FEAT-LOOP-2026-0254-project-declared-test-selection/` | [→ archive](roadmap-archive.md#feat-loop-2026-0254) |
| FEAT-LOOP-2026-0255 | Release milestones: every shipped issue on its vX.Y.Z milestone, features planned onto the next | done | `.specfuse/features/FEAT-LOOP-2026-0255-release-milestones/` | [→ archive](roadmap-archive.md#feat-loop-2026-0255) |
| FEAT-LOOP-2026-0256 | Monitoring: resource-pressure check type (OOM kills, memory near limit, restart loops) and a runtime-metrics emission rule | planned | — | [→ detail](#feat-loop-2026-0256) |
| FEAT-LOOP-2026-0257 | Monitoring: memory-regression check type (a release's working set against the previous release's at the same pod age) | planned | — | [→ detail](#feat-loop-2026-0257) |
| FEAT-LOOP-2026-0258 | Monitoring: heartbeat outcome findings (failing, stuck and long-unsuccessful schedules) and a per-target ingestion allowance | done | `.specfuse/features/FEAT-LOOP-2026-0258-heartbeat-outcome/` | [→ archive](roadmap-archive.md#feat-loop-2026-0258) |
| FEAT-LOOP-2026-0259 | Unattended sessions run under a project-controlled permission profile, with a merge-posture preflight | planned | — | [→ detail](#feat-loop-2026-0259) |
| FEAT-LOOP-2026-0260 | Monitor: cap new issues per component per run and roll the overflow into one summary issue | planned | — | [→ detail](#feat-loop-2026-0260) |
| FEAT-LOOP-2026-0261 | Terminal judge takes the driver's passing `feature_oracle` result when the oracle needs an environment the judge session lacks | planned | — | [→ detail](#feat-loop-2026-0261) |
| FEAT-LOOP-2026-0262 | A run's progress is a documented contract coordinators can read: versioned STATUS.json with identity, a run-wide heartbeat, plan, stop point and ETA, event durations, a progress hook and `--watch --json` | planned | — | [→ detail](#feat-loop-2026-0262) |
| FEAT-LOOP-2026-0263 | A unit can wait on a time or a check instead of a person: `waits:` front matter and a `waiting` status the driver resumes on its own | planned | — | [→ detail](#feat-loop-2026-0263) |

Status: `planned` → `active` → `done` (or `abandoned`). `deferred` = parked
by choice pending an external decision/dependency; resumable (a human flips it
back to `active` when the blocker clears), distinct from `abandoned` (dead).
`blocked` = cannot proceed because a *named* dependency is unmet — an ADR
awaiting approval, or an upstream feature that must complete first. Resumable
like `deferred`, but where `deferred` is a voluntary park with no named blocker,
`blocked` always names its blocker so the roadmap shows what it waits on and
links to it.

A `blocked` feature's detail section carries a `**Blocked by.**` block — blank
line above it, one linked blocker per clause:

**Blocked by.** [ADR-0007: event-schema versioning](../docs/adr/0007-event-schema-versioning.md) — awaiting approval; [FEAT-LOOP-2026-0223](#feat-loop-2026-0223) — the spend cap must land first.

Each blocker is a Markdown link: an ADR points at its `.md` file (kept under
`docs/adr/` by convention, so from `.specfuse/roadmap.md` the link is
`../docs/adr/…`); a feature dependency points at the blocking
feature's roadmap anchor (`#feat-yyyy-nnnn`). When every blocker clears, a human
flips `blocked` → `active` (or `planned`) and removes the `**Blocked by.**` block.

## Verdict-state ↔ PLAN.md coupling

Today the close ceremony flips PLAN.md `done` regardless of verdict
hedging. FEAT-LOOP-2026-0013 v1 close emitted **"Met locally;
field-confirmation pending operator action"** AND flipped PLAN.md to
done — then CI failed and the operator had to reverse-flip 4 surfaces
to re-arm.

New rule (driver-enforced):

- Verdict **"Met"** → close MAY flip PLAN.md `done`, gate `passed`,
  roadmap row `done`.
- Verdict **"Met locally / field-pending"**, **"Partially met"**, or
  any qualified form → close MAY NOT flip PLAN.md done. PLAN.md
  stays `active`. Gate stays `awaiting_review`. RETROSPECTIVE
  records the hedge + the operator-side oracle that must run before
  the verdict can upgrade.
- Verdict **"Not met"** → close emits `status: blocked` per
  result-contract; no flips.

Implementation:

- Close WU spec requires a frontmatter field `verdict: met |
  met_locally | partially_met | not_met` written before the
  PLAN.md-flip step.
- Driver reads the field; only `verdict: met` permits the terminal
  flips. Other values keep state in close-pending limbo until
  operator confirms field-side oracle (typically via `/wrap-feature`
  step 4 or a dedicated `/confirm-verdict` skill, future).
- The recursive close audit (FEAT-LOOP-2026-0008 pattern) runs on the
  guard itself: this feature's own close MUST exercise the verdict-
  coupling check.

## Oracle environment-parity declaration

LEARNINGS `[FEAT-LOOP-2026-0013/G1-CLOSE/oracle-environment]` already
states the durable rule but does not enforce it. New WU contract:

- Every Acceptance Criterion that uses a verifying oracle (test loop,
  audit, lint, recursive-50× pattern, etc.) MUST declare the
  environment the oracle runs in: `oracle_env: macos_local |
  linux_docker | github_actions_ci | <named>`.
- Close ceremony refuses `verdict: met` if any load-bearing AC's
  declared `oracle_env` does not match the goal's target
  environment. FEAT-LOOP-2026-0013's `roadmap_goal` named "Python 3.12 CI
  runners"; a macOS-local oracle would have been rejected at close
  time, forcing the Linux Docker probe before the verdict could
  upgrade.
- Lint check: `lint_plan.py` warns if a WU's ACs name an oracle
  without `oracle_env`. Failing lint blocks dispatch.

## Planned-cost capture + actual-vs-planned comparison

Today there is no convention for capturing a feature-level cost
estimate up front. `/wrap-feature` §2 plan-adherence read
acknowledges the gap ("Cost spent vs initial estimate if one was
recorded"). The backlog scoring model (specfuse/authoring, formerly FEAT-LOOP-2026-0011) has a coarse cost bucket,
but that's a prioritization input, not a close-time delta baseline.

Capture planned cost at TWO levels — WU and feature:

- **WU frontmatter** `planned_cost_usd: <float>` — per-WU operator
  estimate. THIS is the unit of learning: per-type/per-effort
  variance across features lets us calibrate the heuristic.
- **PLAN.md frontmatter** `planned_cost_usd: <float>` — feature-
  level estimate; SHOULD equal Σ of per-WU planned costs at
  activation time (lint warns on mismatch >10%). Operator
  declares the headline number explicitly so the feature-arc
  verdict can quote it.

Both fields are optional today (warn-only for new features),
mandatory once /draft-feature emits them by default.

Close-WU spec change (folds into the new `close` and
`close-intermediate` types):

- Required `## Cost analysis` section in RETROSPECTIVE.md (or its
  gate-section equivalent). For each WU in scope, quote
  `planned_cost_usd`, compute actual from events.jsonl (sum
  cost_usd across all this WU's attempts including re-arms via
  cumulative fields per FEAT-LOOP-2026-0016), report delta %. Then
  aggregate to gate total. Then aggregate to feature total
  (terminal close only). Variance > 50% on any unit requires a
  one-paragraph rationale citing the cause (oracle env mismatch,
  scope discovery miss, re-arm cycle, etc.).
- Lint warnings when WU files or PLAN.md are missing
  `planned_cost_usd` for new features (grandfathered for in-flight).
  Same shape as the oracle-env-parity warning above.

**Future analysis path** (out of scope for 0015 — file as 0017
or fold into 0011 scoring):

- Aggregate per-WU `planned_cost_usd` vs actual across ALL
  features. Group by `(type, effort)` pair. Compute mean delta
  per group. Use as a self-calibrating heuristic in /draft-feature
  to seed future estimates. Closes the methodology learning loop.

Recursive dogfood: this feature's PLAN.md AND every WU file MUST
carry `planned_cost_usd` at activation/draft time; close ceremony
exercises the cost-analysis AC against itself.

## State-flip ownership consolidation

Today the closing surfaces are split between close ceremony and
`/wrap-feature`:

| Surface | Owner today | Owner after 0015 |
|---|---|---|
| PLAN.md status | close | close (per verdict-coupling above) |
| Terminal gate status | wrap-feature (cosmetic) | close |
| Roadmap row status | wrap-feature (manual flip) | close |
| Auto-archive call | wrap-feature (manual) OR driver's gate-is-None hook (chicken-and-egg) | close |

Live evidence: FEAT-LOOP-2026-0010, 0013, 0014 all had `roadmap row = active`
after PLAN.md `done`. /wrap-feature step 1 surfaced the drift every
time. FEAT-LOOP-2026-0010's auto-archive hook (T05) didn't fire on itself
because gate-is-None requires the gate cosmetic flip, which happens at
wrap. Move ALL terminal flips into close → drift becomes impossible
+ auto-archive fires cleanly on every feature including its own.

/wrap-feature shrinks to: read RETRO recap, push branch, open PR,
merge advisory, next pick. No state flips.

## Subsumed scope (from FEAT-LOOP-2026-0012)

Hollow-pass guard against the NEW closing-WU taxonomy:

- **`close` (terminal-gate combined)** → guard asserts ALL of:
  RETROSPECTIVE.md exists + non-empty; LEARNINGS.md shows ≥1 added
  line (or explicit "nothing generalizes" note); some doc/roadmap
  file diff; PLAN.md flipped `done`; roadmap row flipped `done`.
- **`close-intermediate` (multi-gate non-terminal)** → guard asserts:
  RETROSPECTIVE.md section for this gate appended; LEARNINGS.md
  appended OR explicit-no-op acknowledged; doc surface diff if
  declared in spec.
- **`plan-next` (intermediate-gate, unchanged)** → guard asserts:
  GATE-(N+1)-REVIEW.md exists + non-empty; next gate's `work_units`
  drafted in PLAN.md OR PLAN.md `done` OR roadmap row `done`.
- **`implementation`** → unchanged; FEAT-LOOP-2026-0008's three guards
  already cover.

Driver-side: in `loop.py::run()`, between successful verify+squash
and the status-flip-to-done, fire the type-keyed assertion. Failure
rolls back via `git reset --hard head_before`, records an
`attempt_outcome` event with `outcome: "closing_deliverable_missing"`
naming the failed assertion, counts as a verification failure in the
attempt loop (3-in-a-row → `blocked_human`).

Recursive close audit (per LEARNINGS `[FEAT-LOOP-2026-0008/G1-CLOSE]`):
this feature's own close ceremony MUST run the new guard against
itself.

**Status: planned.** Single feature replacing 0012 and (originally
proposed) 0015. Detail the first gate's WUs when ready to start.
Likely shape: one substantive WU to ship the new WU types +
templates + lint, one substantive WU to ship the type-keyed guard
table + tests, then closing ceremony (using the new contract for
recursive dogfood).

<a id="feat-loop-2026-0019"></a>
## FEAT-LOOP-2026-0019 — Distribution: PyPi-installable driver + Claude Code plugin marketplace

**Why.** Two distribution gaps, one feature.

1. **Driver + scaffold today** ship via `init.sh` copying
   `.specfuse/scripts/*.py` (`loop.py`, `lint_plan.py`, `_miniyaml.py`,
   `gate_eval.py`) into the consumer repo. Upgrade is `init.sh --upgrade`
   over HTTPS to GitHub. Versioning is "whatever was on `main` at copy
   time" — no `--version`, no compat check between the scaffold copy and
   any related tooling, no way for a consumer to pin to a known-good
   release. Bug fixes (e.g. specfuse/loop#35, the `_miniyaml` crash that
   left two WUs corrupted) require the operator to re-run the bash
   installer in each repo. CI environments can't `pip install specfuse`;
   they shell out to a curl-bash. Drift between the scaffold-copied driver
   and any package-published one is invisible.
2. **Claude assets** (skills, hooks, cavecrew subagents) currently
   distribute via a `.specfuse/skills/` symlink-into-`.claude/skills/`
   trick that the same `init.sh` performs. That doesn't scale to a second
   product (orchestrator), bypasses Claude Code's native plugin precedence
   and hot-reload, and forces every consumer through the bash installer.
   Plugin schema spike confirmed the native path supports hooks,
   subagents, hot reload, project-local override, and headless install —
   green light to migrate.

Both gaps share root cause: bash-installer ownership of state Claude Code
and Python already have first-class delivery channels for. Fix them in
one feature so the migration story is coherent.

**Goal — Part A: PyPi-installable driver.**

- Package name `specfuse` on PyPi. `pyproject.toml` at the repo root with
  `[project.scripts]` entries: `specfuse-loop = specfuse.loop:main` and
  `specfuse-lint = specfuse.lint_plan:main`. (A top-level `specfuse`
  console script gates `init` / `upgrade` / `plugin sync` per Part C.)
- Package layout: `specfuse/` (new top-level dir) ships `loop.py`,
  `lint_plan.py`, `_miniyaml.py`, `gate_eval.py`, plus a `templates/`
  data directory (PLAN / GATE / WU templates currently in
  `.specfuse/templates/`) and a `rules/` data dir (binding rules
  currently in `.specfuse/rules/`) loaded via `importlib.resources`.
  Imports inside the package switch from bare `import _miniyaml` to
  package-relative `from . import _miniyaml`.
- Driver path resolution: `loop.py` keeps its `SPECFUSE_DIR = Path(".specfuse")`
  convention for the per-repo state (features, LEARNINGS, verification.yml,
  roadmap.md) — only the script + template surfaces move into the
  pip package. State stays in the consumer repo; code stops being
  copied into it.
- `.specfuse/scripts/` becomes optional. Two supported configurations:
  - **Pip mode** (recommended): `pip install specfuse` puts
    `specfuse-loop` on PATH; consumer's `.specfuse/scripts/` is empty or
    absent. `specfuse-loop` is invoked directly.
  - **Vendored mode** (current shape, for environments without pip):
    `init.sh` continues copying scripts into `.specfuse/scripts/` for
    repos that need offline / sandboxed execution. The pip path is the
    default; vendored is the carve-out.
- Version compat. The driver carries a `DRIVER_VERSION` constant (already
  present, currently `0.2.0`). A new `MIN_SCAFFOLD_VERSION` field is added
  to the scaffold's `.specfuse/VERSION` (new file shipped by init).
  On startup, the driver compares; mismatch → fail-loud with the fix
  command (`specfuse upgrade <repo>`) in the error.
- CI publish path. GitHub Actions builds the wheel + sdist, runs the full
  test suite, then publishes to PyPi on a tag matching `v[0-9]+.*`.
  Trusted publishing (OIDC) preferred over API tokens.

**Goal — Part B: Claude Code plugin via marketplace.**

Package Specfuse Claude assets as a Claude Code plugin named `specfuse`,
published via marketplace at the `specfuse/specfuse` common repo. Skills
migrate to the `/specfuse:` namespace; caveman hooks move from user
`settings.json` into the plugin's `hooks.json`. `init.sh` ships a
deprecation banner in v1.0 and is deleted in v1.1. Core plugin
extraction (assets shared with orchestrator) deferred until orchestrator
lands.

**Goal — Part C: bridge command.**

Single `specfuse upgrade` CLI command on the pip-installed driver syncs
both surfaces: pulls the latest pip release of `specfuse`, runs the
scaffold's `init.sh --upgrade` equivalent in-process, and tells Claude
Code to `/plugin update specfuse@specfuse`. The bash `init.sh` is
retained for first-time bootstrap (it has to live somewhere before pip
is installed) but its body shrinks to "install pip package, hand off to
`specfuse init`".

**Benefits.**

- **Driver side.** Standard `pip install specfuse` / `pip install -U
  specfuse` upgrade story. Pinable in `requirements.txt` /
  `pyproject.toml` of the consumer repo. CI environments install via
  pip natively (no curl-bash). One source of truth for driver code —
  no drift between scaffold-copied and package-published versions.
  Version skew is detected at startup with a clear fix command, not
  silently masked.
- **Claude side.** Native marketplace install/update (`/plugin install
  specfuse@specfuse` + `/plugin update`), versioned plugin releases with
  hot reload (no session restart), preserved project-local skill
  overrides, offline install via vendored tree, single `specfuse upgrade`
  command bridges pip → plugin, foundation for multi-product
  distribution (orchestrator + future products reuse marketplace),
  elimination of symlink-tree maintenance.

**Risks tracked.**

- Wheel size growth from vendored plugin tree (mitigation: ship the
  plugin as a separate optional dep `specfuse[claude]`; default install
  is driver-only).
- CI dual-publish race (pypi tag + marketplace PR open simultaneously);
  publish sequencing in the release workflow.
- Migration of existing symlink installs — `specfuse init --migrate`
  detects the legacy layout, removes the symlink + scripts-copy, runs
  `pip install`, and posts a one-line summary of what changed.
- Namespace break for current `/arm-gate`-style invocations once skills
  move to `/specfuse:arm-gate`. Provide one release of aliases before
  removing.
- Bootstrap chicken-and-egg: `init.sh` cannot assume pip is present on
  the operator's machine. v1.0's `init.sh` either uses `python3 -m pip`
  with a fallback to "ask operator to install pip and re-run", or
  ships a self-contained `pipx`-style installer.
- Sandboxed / CI environments that can't reach PyPi: vendored mode
  (Part A) is the supported carve-out, not the default.

**Status: done.** Likely 3–4 gates: (1) repackage driver as pip
package + green test suite via `pip install -e .`; (2) GitHub Actions
publish path + first tagged release; (3) Claude Code plugin + marketplace
PR; (4) bridge command + deprecation of `init.sh` v1.0. Each gate
independently shippable.
<a id="feat-loop-2026-0020"></a>
## FEAT-LOOP-2026-0020 — Public-readiness prep: secrets audit + OSS hygiene before visibility flip

**Why.** The `specfuse/loop` GitHub repo is currently private. The
FEAT-LOOP-2026-0019 distribution plan ships a public PyPi wheel whose
contents are public source; that's coherent only if the GitHub repo
also goes public (no privacy is preserved by keeping it private once
the wheel is on PyPi, and Claude Code marketplace Part B of 0019 likely
requires public source anyway). The repo carries an Apache-2.0 license
already, so the legal posture is consistent — but the **hygiene posture
isn't.** A repo whose `main` history was written under a "this is
private" assumption can carry artifacts that shouldn't go public:
accidentally-committed credentials, personal email addresses + machine
paths embedded in commits, in-flight comments not meant for an external
audience, cross-pollinated content from other private repos, missing
contributor-onboarding files. Public-flip + first PyPi tag without
this audit ships a wheel with embarrassing or sensitive content into a
non-takedown-friendly channel.

This feature is the one-shot cleanup that makes `main` publishable, so
0019's first release lands on a public repo whose history is fit for
the audience.

**Goal.** Two gates. Gate 1 produces a green audit; gate 2 lands the
public-facing hygiene files + the visibility-flip checklist.

**Gate 1 — Audit.**

- **Secret scan across full git history** — `gitleaks` or `trufflehog`
  run against every commit on every reachable ref. Every match
  triaged: ignore (false positive), redact (rewrite history with
  `git-filter-repo` / BFG), or rotate (real credential leaked → rotate
  + redact). Acceptance: scan exits clean OR every match has a logged
  triage decision.
- **PR + issue content sweep** — read closed PRs and issues for
  references to internal hostnames, customer names, personal data,
  private-repo paths, or anything else only-makes-sense-internally.
  Triage same way. Recent IaC-agent issues (#23-#28, #35) reviewed
  separately because they're the freshest and most likely to mention
  consumer-side specifics.
- **In-repo personal references** — grep `main` for `/Users/`,
  `@gmail.com` / `@<personal-domain>`, credential filenames, internal
  Slack channel names, internal product code names. Anything found:
  redact in-place if on `main`, or rewrite history if older. Includes
  `.specfuse/LEARNINGS.md`, `CLAUDE.md`, and every commit message on
  `main` (commit-message rewrites require `git-filter-repo`).
- **Cross-pollination check** —
  `.specfuse/features/INIT-2026-0001-F06-conform-exampleEndpoint-to-validated-spec/`
  is filed under specfuse-loop's feature dir but looks like it leaked
  in from `example-org`. Confirm with `git log -- <path>`; if
  it doesn't belong, remove + commit + ensure no in-history secrets.
- **License-header sweep** — every `*.py` / `*.sh` / `*.md` source
  file under `.specfuse/scripts/`, `.specfuse/skills/`,
  `.specfuse/rules/`, `.specfuse/templates/` carries the Apache-2.0
  header. Spot checks already show most do; this is the mechanical
  confirm.
- **Audit report** — `.specfuse/features/FEAT-LOOP-2026-0020-public-readiness-prep/AUDIT.md`
  enumerates every finding + triage decision + the fix commit hash
  (or "no action — false positive"). This file becomes the gate-1
  RETRO evidence + ships with the repo so the public-facing audit
  trail is honest.

**Gate 2 — Public hygiene + flip-readiness ceremony.**

- `README.md` polish — first-impression rewrite. 60-second pitch
  ("Specfuse Loop is a Specfuse-methodology dogfood: a Python
  driver + Claude Code skills that run features through gates with
  cost-bounded retries"). Quickstart: `pip install specfuse` (once
  0019 lands) or current `init.sh`. Link to the worked-example
  fixture in `.specfuse/features/FEAT-LOOP-2026-0001-health-endpoint/`.
- `CONTRIBUTING.md` — how external contributors file issues, propose
  PRs, run tests (`python3 -m unittest discover -s tests -t .`), and
  the methodology-dogfood expectation: bug fixes via `/fix-bug`,
  features via `/draft-feature`.
- `SECURITY.md` — vulnerability reporting channel (GitHub Security
  Advisories preferred; email fallback).
- `CODE_OF_CONDUCT.md` — Contributor Covenant 2.1, no modifications.
- `.github/ISSUE_TEMPLATE/` — three templates: bug report,
  feature request, methodology question. Match the shape of the
  IaC-agent issues (#23-#28) — they're a good worked example of
  what a good bug report looks like.
- `.github/pull_request_template.md` — summary + test-plan checklist,
  matching the shape of PRs #30 / #31 / #32 / #33 / #34 / #36 / #37
  (already converging on this form).
- `.github/dependabot.yml` — actions + pip ecosystems, weekly
  cadence.
- Branch-protection capture — document the current rules in
  `CONTRIBUTING.md`'s "How releases happen" section so a public
  forker can read what's expected.
- Release-tagging convention — `v0.x.0` semver for the loop driver;
  couples to 0019's PyPi tag scheme. Document in `CONTRIBUTING.md`.
- **Flip checklist** — `FLIP-CHECKLIST.md` in the feature folder
  enumerates every step + the owner + the rollback. Final WU is
  "operator runs the checklist" — the visibility flip itself happens
  outside the loop (it's a human decision on a GitHub UI), the loop
  just confirms readiness.

**Sequencing — must precede 0019's first PyPi tag.**

The PyPi wheel exposes source; if the source repo's history has
secrets, the wheel may reference them. Sequence:

1. 0020 ships → `main` is publishable.
2. Operator flips visibility to public (outside the loop).
3. 0019 ships → first PyPi tag + Claude Code marketplace publish.

A botched 0019 before 0020 means a tagged release with embarrassing
or sensitive content in a non-takedown-friendly channel. Don't.

**Scope OUT.**

- Marketing pages / website / docs site — separate work, not a
  flip-blocker.
- Renaming or rebranding — if the name needs a change, do it
  before 0020 starts.
- Anything from FEAT-LOOP-2026-0019 (distribution surfaces) — that's its
  own feature.
- Closed-source private-index path (devpi / CodeArtifact). Out of
  scope because we're going public; if the public path is wrong,
  re-evaluate before 0020 starts, not inside it.

**Status: done.** Two-gate feature, must precede 0019's first
public release. Likely shape: gate 1 = one substantive WU per audit
class (secret scan, PR sweep, personal-refs grep, cross-pollination,
license headers) + closing ceremony; gate 2 = one substantive WU per
hygiene-file class + the flip-checklist WU + closing ceremony.

<a id="feat-loop-2026-0027"></a>
## FEAT-LOOP-2026-0027 — Self-provisioning driver: auto-sync `.specfuse/` + plugin config on run

**Why.** Even with FEAT-LOOP-2026-0026, adopting/upgrading a project is still manual:
the user runs `specfuse init`/`upgrade` and separately installs the Claude plugin.
The leverage is to make a plain `specfuse-loop` run self-provision the project to the
installed driver's version — create the scaffold if absent, upgrade it if older
(never downgrade), and write the Claude plugin auto-provision config — so adoption is
"install specfuse globally, run it in any repo, done."

**Goal.** A version-gated auto-sync on driver run, plus diagnosis and onboarding.

- **Auto-sync decision tree** (on `specfuse-loop` run, comparing the installed
  scaffold version to `.specfuse/VERSION`): missing → auto-**create**; older with no
  local edits to versioned files → auto-**overlay** + stamp; older WITH local edits →
  **prompt / defer** to `specfuse upgrade` (never silently revert edits); equal →
  no-op (no diff noise); newer → **warn + refuse** (never downgrade; suggest
  `pipx upgrade specfuse-loop`). Never auto-commit — working-tree only, "review with
  git diff".
- **Local-edit detection** via a shipped-file hash manifest (new artifact) so the
  overlay can tell pristine versioned files from user-customized ones.
- **`.claude/settings.json` plugin config** — write/refresh `extraKnownMarketplaces`
  + `enabledPlugins` (merge-safe, preserving other keys) so Claude Code auto-installs
  `specfuse@specfuse` on trust. The driver writes config; Claude Code performs the
  install (it cannot run `/plugin` itself). Warn on plugin/driver version drift.
- **`specfuse doctor`** — read-only: driver version, scaffold version, plugin
  install/enable state, drift, recommended action. Diagnosis without mutation.
- **First-run prompt** — `specfuse-loop` in a bare repo offers to scaffold at the
  installed version. `--no-autosync` flag + `.specfuse/` config toggle for manual
  control; `specfuse upgrade` remains the explicit can-clobber path.

**Gate sketch.** G1 auto-sync engine (decision tree + hash-manifest detection +
toggles). G2 `.claude` plugin-config writing + version-drift warning. G3
`specfuse doctor` + first-run prompt.

**Legacy migration (added from FEAT-LOOP-2026-0026's gate-3 review).** A repo scaffolded by
the old `init.sh` carries `.specfuse/scripts/` (vendored driver) and `.specfuse/skills/`
(relative symlinks) that the pip-native model replaces with the package + plugin.
FEAT-LOOP-2026-0026's `specfuse upgrade` deliberately **leaves these intact** (deleting
user-adjacent dirs is a migration-semantics call). This feature owns the migration:
`specfuse init --migrate` (or an upgrade flag) that detects the legacy layout and prunes
the vendored `scripts/` + skill symlinks once the plugin is wired — opt-in, never silent.

**Benefits.** "Install once globally, run anywhere" adoption; projects converge to the
installed version automatically and safely; the never-downgrade rule protects projects
configured by a newer specfuse; the plugin provisions without manual `/plugin`
commands; legacy init.sh repos migrate cleanly to pip-native.

**Status: done.** Depends on FEAT-LOOP-2026-0026 (needs package scaffold data +
in-process init/upgrade) and FEAT-LOOP-2026-0028 (the umbrella CLI must call the scaffold
API before auto-sync can drive it). Also packaging/harness-coupled — expect interactive.

<a id="feat-loop-2026-0028"></a>
## FEAT-LOOP-2026-0028 — Umbrella CLI → scaffold-API wiring + docs in the pip seed

**Why.** FEAT-LOOP-2026-0026 shipped `specfuse.loop.scaffold` (`init_specfuse`,
`upgrade_specfuse`, `wire_claude`, `init`) and made `init.sh` a thin shim delegating to
`specfuse init`/`upgrade`. But the umbrella `specfuse` CLI's `init`/`upgrade` subcommands
still print curl-bash / pip-only guidance (FEAT-LOOP-2026-0019's stubs) — they do **not** call
the new scaffold API. So `specfuse init`/`upgrade` and the init.sh shim do not actually
scaffold end-to-end yet. Surfaced as the required follow-up in FEAT-LOOP-2026-0026's gate-3
review (the terminal gate auto-closed, so it was captured in PR #68, not the stub
retrospective). This **gates real adoption** — including the first external IaC project test.

Also: FEAT-LOOP-2026-0026's package seed ships `templates/`, `rules/`, examples, `VERSION` —
but **no `docs/`**, whereas `init.sh` ships the methodology docs via `deploy_docs`. A
pip-scaffolded repo is missing `.specfuse/docs/`. Close the parity gap in the same feature.

**Goal.**
- Rewire `specfuse/specfuse` `cli.py`: `cmd_init` → `specfuse.loop.scaffold.init(target,
  ci_check=...)`; `cmd_upgrade` → `upgrade_specfuse(target)` then the pip-upgrade + plugin
  hint. Wire `--dry-run`. Verify against the real (no longer stub) API.
- Add `docs/` (methodology + concepts, the `deploy_docs` set) to the pip seed so
  `specfuse init`/`upgrade` lay down `.specfuse/docs/`; extend the drift guard.
- Release coordination: depends on a published `specfuse-loop` carrying `scaffold.py`
  (FEAT-LOOP-2026-0026 merged → released), then a `specfuse` umbrella release.

**Benefits.** `specfuse init`/`upgrade` and the init.sh shim actually scaffold from pip
end-to-end — the last gap before `init.sh` can be deleted (v1.1) and before
FEAT-LOOP-2026-0027's auto-sync has a working CLI to lean on. Unblocks the IaC adoption test.

**Status: done.** Depends on FEAT-LOOP-2026-0026 (the scaffold API) being released to PyPI.
Cross-repo (loop seed/docs + umbrella `cli.py`) — expect interactive.

<a id="feat-loop-2026-0033"></a>
## FEAT-LOOP-2026-0033 — Sub-repo component scoping: multiple components in one repo

**Why.** The loop assumes component == repo: `.specfuse/` is resolved as `Path(".specfuse")` relative to cwd (`specfuse/loop/loop.py:61-64`), gate commands run with no `cwd=` (`loop.py:1764`), there is one tree lock, one roadmap, and one verification surface per repo. Real projects put multiple shippable deliverables in one repo — a phone app and a kiosk/tablet app sharing generated Flutter libraries, delivered as separate store apps from the same git tree. Today the only way to model that is to flatten every deliverable into a single repo-root-scoped component, so a kiosk-only feature also runs the phone app's gates. Slow, not wrong — but it degrades as deliverables and gate runtimes grow, and it gives ownership/release-cadence-diverged deliverables no independent surface.

**Goal.** Let one repo host N components without splitting the git tree, keeping `.specfuse/` at repo root (one lock, one roadmap). Introduce an optional `component:` selector so a feature runs only the gates tagged to its component; unset selector = all gates, so existing single-component projects are unchanged.

**Sketch (subject to design gate).**
- `verification.yml`: optional per-gate `cwd:` (run command from a subdir) and optional `component:` tag on gate entries.
- Feature frontmatter: optional `component:` field; driver filters gates to matching `component:` (unset ⇒ run all — backward compatible).
- Widen the event `source` regex `component:<name>` (`shared/schemas/event.schema.json:65`) to admit `component:<repo>/<sub>` addressing, so sub-repo components are legible in the audit trail. Flag now so nothing hard-codes against the current bare-repo-name shape.
- Explicitly **rejected** approach: multiple `.specfuse/` dirs per repo — fights the single lock, the single roadmap, and `git rev-parse --show-toplevel` path math (`loop.py:904-935`) for little gain.

**Benefits.** Backward-compatible (new fields optional, selector defaults to all) ⇒ ships as an `init.sh --upgrade` propagation, not a migration. Removes the flatten tax for multi-deliverable repos. Orchestrator side gains an optional `components:` list per repo inventory + a `component:` narrower alongside `assigned_repo`, so the orchestrator can dispatch to a sub-repo component without breaking the existing `assigned_repo` contract.

**Trigger to promote (deferred → active).** One of: gate runtime on a multi-deliverable repo hurts enough to matter, or two deliverables in one repo genuinely diverge on owner / release cadence / CI. First live case in a downstream project: a kiosk/tablet app sharing one repo with its phone app, both consuming the same generated libraries. Until a trigger fires, the flatten approach is the sanctioned workaround.

**Status: deferred.** Parked pending a real trigger (above). Resumable — flip to `active` when a trigger fires; design gate first (the sketch is not yet a committed contract).

<a id="feat-loop-2026-0035"></a>
## FEAT-LOOP-2026-0035 — Guided draft-feature interview: one decision at a time, pros/cons + recommendation

**Why.** `draft-feature` Step 3 asks a **single batched round** of hat questions — a wall of questions that suits an expert who already knows every answer but overwhelms the newcomers the methodology most needs to onboard, and it hands the driver weakly-validated answers (a batch is skimmed, not deliberated). Onboarding friction and driver alignment both suffer. The improvement: walk the user through the framing decisions **one at a time**, and for each *decision* question present the options with prose pros/cons and a recommendation so they choose well — the shape `/pick-feature` already uses, extended per-question.

**Goal.** Rewrite Step 3 into an **adaptive guided interview**, no mode toggle:
- Ask one question per turn; the count is **evidence-gated** (the existing "infer first, ask last" rule already auto-scales it — a well-evidenced feature yields few questions, a vague one many), so experts aren't forced through filler and novices aren't dumped a wall.
- Distinguish two question kinds: **elicitation** (only the user knows — roadmap_goal, who's the user, scope-out) asked open; **decision** (skill can enumerate — autonomy level, additive-vs-replacement, gate count, single-vs-multi-gate, red-test strategy) presented as options + **prose** pros/cons + a recommendation + the user's pick. **Never a table.**
- Mid-interview escape hatch: the user can say "take your recommendations for the rest" to fast-forward — an in-flow expert exit, not an up-front choice.

**Benefits.** Lowers onboarding friction and teaches the methodology as it asks; every answer is validated before the next builds on it, so the resulting PLAN aligns the driver better; auto-scaling keeps it cheap for experts on well-understood features. Reuses the proven `/pick-feature` decision-presentation shape, so the craft is consistent across skills.

**Status: done.** Shipped in draft-feature v0.2 (#228).

<a id="feat-loop-2026-0036"></a>
## FEAT-LOOP-2026-0036 — Pin ruff's lint ruleset explicitly; lift the <0.16 version pin

**Why.** CI's lint gate broke on ruff 0.16 with ~300 findings on code clean for months. Investigation (this feature) reframed the original premise: they were **not** 300 real errors, and not import-ordering. ruff 0.16 **changed its implicit default `select`** from the classic `E4,E7,E9,F` to a large opinionated set (B/SIM/PLW/RUF/I/…). The repo's `[tool.ruff]` config selected nothing, so it inherited 0.16's new default overnight — the gate expanded purely from a version bump, no code involved. The emergency `ruff>=0.6,<0.16` pin froze the version to dodge it.

**What was done.** Pin the ruleset **explicitly** and version-independently — `[tool.ruff.lint] select = ["E4","E7","E9","F"]`, the classic default the repo was always clean under — then lift the version pin (`ruff>=0.6`). Under ruff 0.16 with the explicit select the gate is clean (`All checks passed!`) and the full suite is unchanged (1295 OK). **No source code changed** — the original "fix ~300 errors across the test files" plan was based on a false premise and was abandoned; the real fix is two lines of config. Executed directly after a loop run on the flawed plan blocked (see LEARNINGS: the run surfaced a hollow-pass and a gate/tool-version-skew lesson).

**Benefits.** The gate is now immune to ruff redefining its defaults again — the intent is written down, not inherited. The version pin is gone, so ruff tracks current. Deliberately adopting 0.16's broader rule families (many are genuinely good) is decoupled into its own opt-in decision (see FEAT-LOOP-2026-0037) rather than being forced by a bump.

**Status: done.** Config-only fix (`pyproject.toml` explicit select + version unpin); no code change.

<a id="feat-loop-2026-0038"></a>
## FEAT-LOOP-2026-0038 — DLQ quarantine harvest mode (per-component)

**Why.** Peek-only DLQ harvesting (monitoring v1) leaves messages in the DLQ: TTL can expire evidence, DLQ depth loses signal value, and replay-after-fix stays manual. Quarantine mode (receive + archive to blob storage) preserves evidence durably and makes replay mechanical, enabling autonomy level 4 (replay-verify-close).

**Goal.** Add a per-component `harvest_mode: peek|quarantine` flag to monitoring.yml; quarantine mode receives DLQ messages, archives full message (body + properties) to a per-env blob container with crash-safe receive-archive ordering, and links the artifact from the GH finding issue. Fingerprint and finding schema unchanged from peek mode.

**Benefits.** DLQ depth becomes a true live signal; failure evidence survives TTL; replay-after-fix becomes mechanical, unlocking self-healing level 4.

**Status: planned.**

<a id="feat-loop-2026-0039"></a>
## FEAT-LOOP-2026-0039 — Monitoring schema + derive-monitoring skill (discovery, diagnosability audit, bootstrap)

**Why.** Specfuse-configured repos should be self-healing: every deployable component (web API, message worker, timer worker) proactively watched for functional failures — DLQ messages, error logs, 5xx, missed timer runs, broken business invariants — with findings reported as GitHub issues that feed the existing triage loop (fix-bug or roadmap). The foundation is a declarative `.specfuse/monitoring.yml` (the post-deploy counterpart of `verification.yml`) and a skill that derives it from repo evidence, because hand-authoring per-component checks and auditing diagnosability is mechanical work the repo itself can mostly answer.

**Goal.** Ship (a) the monitoring.yml schema + example: `environments`, `components` with per-component trust dials (`runner: local|gh-actions|in-cluster`, `diagnose: manual|auto`, `autofix: off|on`), check types `dlq` (harvest_mode peek|quarantine), `error-logs`, `http-5xx`, `heartbeat`, and custom `invariant` (user KQL + `fingerprint_by`); (b) a design-for-diagnosis rule (correlation IDs, structured logging, cloud_RoleName per component, DLQ error-context capture); (c) the `derive-monitoring` skill mirroring derive-verification's posture (evidence first, ask only what code cannot answer, draft never auto-write) that discovers components, interviews for invariants and environment coordinates, audits each component against the design-for-diagnosis rule with gap findings, and drafts monitoring.yml + runner bootstrap files (GH Actions workflow, gitignored `monitoring.local.yml` example, read-only secrets checklist) with staged per-file accepts. Provider-agnostic by design, exactly as verification.yml is language-agnostic: check types are neutral concepts, environments carry typed provider bindings (`telemetry.provider`, `broker.provider`), and adapters normalize into a neutral artifact model (OTel semantic conventions; `trace_id` as the correlation spine). Azure adapters ship first: Service Bus + App Insights (operation_Id maps to the spine).

**Benefits.** Turnkey bootstrap: interview ends, user reviews drafted files, first local `--dry-run` is minutes away. The diagnosability audit ensures components are born diagnosable — the property that lets a repo-resident agent outperform external monitoring at root-cause. Schema decided up front keeps the harvester (FEAT-LOOP-2026-0040) and later autonomy stages purely additive.

**Scope narrowed at drafting (see the feature's `PLAN.md`).** Deliverable (c)'s
GitHub Actions runner workflow moved to [FEAT-LOOP-2026-0040](roadmap-archive.md#feat-loop-2026-0040): that
workflow invokes the harvester CLI, which does not exist until 0040, and shipping a
template whose entry point is a nonexistent binary is the `[FEAT-LOOP-2026-0029/G1-CLOSE]`
failure verbatim. The local-runner bootstrap artifacts still ship here. Added at
drafting: a committed structural validator for the schema, so 0040 inherits a
machine-checkable contract rather than prose.

**Status: done.**

<a id="feat-loop-2026-0043"></a>
## FEAT-LOOP-2026-0043 — In-cluster monitor runner: AKS CronJob surface for the harvester

**Why.** The harvester CLI is host-agnostic by design (FEAT-LOOP-2026-0040 ships local + gh-actions surfaces), but orgs whose policy forbids external runners touching environments — or who want workload identity instead of exported secrets and tighter schedules than GH Actions cron honors — need an in-cluster surface.

**Goal.** Container image build for the harvester CLI, a CronJob manifest template, Azure workload-identity setup docs (read-only Service Bus Listen + App Insights access, GH token for issue writes), and derive-monitoring drafting support for `runner: in-cluster` components. Same CLI, same monitoring.yml, same issue contract — only the launch surface differs.

**Benefits.** Completes the per-component runner matrix (local for tuning, gh-actions for turnkey, in-cluster for perimeter-bound orgs); schedules honored tightly; credentials never leave Azure.

**Status: planned.**

<a id="feat-loop-2026-0052"></a>
## FEAT-LOOP-2026-0052 — Baseline-delta ratchet, waiver, and tracking-issue emission

**Why.** [FEAT-LOOP-2026-0051](roadmap-archive.md#feat-loop-2026-0051) stops the bleeding — a gate already red on the base tree halts before any work unit is dispatched — but leaves the operator only two exits: fix the repo-wide debt first, or defer the feature. Neither is right when the debt is real, externally-caused, and slow to resolve (an unpatched transitive advisory with no upstream fix yet), because the feature is then held hostage by a failure it did not cause and cannot repair. The missing third exit is "proceed, with everything the baseline already had held constant and everything new still enforced."

**Goal.** Three additions on top of 0051's recorded baseline. First, the **baseline-delta ratchet**: during a gate, a WU fails only on failures beyond the recorded baseline set, so pre-existing debt stops blocking while anything a WU newly introduces still fails normally — the same shape as the coverage floor, and deliberately chosen over a per-gate mute, which would also hide a genuine vulnerability a WU legitimately introduces. Second, the **waiver**: an operator-set flag that activates the ratchet for a gate, survives driver resume, and is visible in the gate review — turning 0051's halt into a decision point rather than a dead end. Third, **tracking-issue emission**: the escalation carries a fully-formed issue body plus the `gh issue create` command, auto-creating the issue only when `gh auth status` passes and printing the command for the operator otherwise, so a waived baseline is always tracked rather than silently accepted.

**Benefits.** A feature blocked on externally-caused debt can proceed without anyone weakening a gate: the debt is held constant, tracked in an issue, and visible in the gate review, while every newly-introduced failure still fails. Designed against real baseline records produced by 0051 rather than speculatively, and sequenced after it so the oracle-semantics change lands behind a shipped, proven brake.

**Shape — drafted, single gate, four substantive work units.** The ratchet subtracts at the outcome layer (`execute_unit_attempt`), leaving `verify()`'s `(ok, report)` contract — every WU's exit oracle in every downstream project — byte-identical, which is the constraint FEAT-LOOP-2026-0051/T01 was told to block on rather than breach. The waiver is set by a `--waive-baseline` flag but *stored* as a `waiver:` block in the gate's frontmatter, so it survives driver resume, and it is **pinned to the baseline sha and the exact failing set it covers**: a failure appearing later is not waived and the gate halts again. Tracking-issue emission reuses the shipped find-then-create seam in `specfuse/loop/escalation.py` rather than rebuilding it, but files under a new `waived-baseline` label rather than `needs-human` — a waived baseline parks nothing, and filing it as an escalation would misreport a running feature as blocked in the `/attention` inbox.

**Scope boundary — recorded decisions, deliberately not built.** A per-gate mute (issue #234 rejected it, and subtracting a recorded set is the answer to why). Project-wide or cross-feature waivers, which need expiry, ownership, and a review cadence and are a much larger shape. Waiver expiry, since the sha-and-set pinning already forces a re-decision whenever the failing set changes. The `doc` and `plannext` gate sets, inheriting 0051's `code`-only boundary. And FEAT-LOOP-2026-0051's own `no_gate_marker` message follow-up, which is a real defect but would hide inside an unrelated diff here.

**Status: planned.**

<a id="feat-loop-2026-0069"></a>
## FEAT-LOOP-2026-0069 — monitoring.yml check targets + queue-stalled check type

**Why.** The first real-repo run of `/derive-monitoring` ([FEAT-LOOP-2026-0039](#feat-loop-2026-0039) gate 2's FU-1, against a downstream .NET backend with one HTTP API plus one functions host carrying 20 queue-topic subscriptions and 10 timer triggers) found that `monitoring.yml` conflates two axes. `component` is asked to be both the unit of deployment and attribution (role name, trust dials, redeploy boundary) *and* the unit of failure-artifact enumeration (what findings are counted per). Those coincide only when a deployable carries exactly one trigger. On the observed host they diverge 30-to-2: one `dlq` check covers 20 unrelated subscriptions with no per-subscription attribution, and one `heartbeat` covers 10 timers, so a single silent timer among ten is invisible to any config the schema can express. Making each trigger its own component does not fix it — `cloud_RoleName` is per-process, so 30 components would each carry the same `error-logs`/`heartbeat` query (30 duplicate findings per exception) and the design-for-diagnosis property "per-component role name matches `monitoring.yml` `name`" becomes unsatisfiable by construction. This is exactly the class of gap 0039 shipped a schema early in order to surface, and it must be settled before [FEAT-LOOP-2026-0040](roadmap-archive.md#feat-loop-2026-0040) builds adapters against the contract.

**Goal.** Separate the axes. Component stays the deployment and attribution unit; checks gain a `targets` list that is the enumeration unit — `dlq` targets carry `subscription` (what the harvester queries) plus `function` (what a human diagnoses by), `heartbeat` targets carry a name plus optional cron and IANA timezone, and `error-logs`/`http-5xx` reject targets because they are role-name keyed and genuinely component-scoped. Gate 1 lands the schema, the structural validation, the migration of every shipped YAML surface, the contract flip that makes `targets` required on `dlq`, and the `queue-stalled` check type (issue #247 — a wedged consumer produces no dead-lettered message, no missed heartbeat, and no error log, and `invariant` cannot see it because queue depth is a broker coordinate a telemetry query cannot reach). Gate 2 re-keys component discovery onto *deployment* evidence (Helm chart, compose service, Dockerfile) with trigger registrations demoted to evidence of a component's type, adds the fixture whose single deployable carries N triggers, and generates target lists mechanically.

**Benefits.** Per-subscription DLQ attribution and per-schedule heartbeat become expressible, so a dead-lettered message on one of 20 subscriptions is a distinct finding rather than one undifferentiated bucket. FEAT-LOOP-2026-0040's adapter interface gets a machine-checkable answer to "do I enumerate per component or per target" before any adapter exists. And the sequencing keeps its promise from 0039: the schema absorbs the correction, so the harvester stays purely additive.

**Ordering.** Issue #246 (`_ENV_VAR_NAME_RE` rejects the `Section__Key` env-var spelling) lands **first**, as a standalone bug fix — it touches the same validator this feature rewrites, and the reverse order would rebase a bug branch onto a substantially changed file.

**Scope boundary — recorded decisions, deliberately not built.** Per-target dials (multiplies the trust surface; nothing observed motivates it — dials stay per-component). The `environments` × `components` cross-product, where the schema asserts every component exists in every environment (acknowledged limitation; a different axis, and bundling it would double the blast radius of a breaking change). Issue #248, deployment-regression detection on 4xx codes (verdict: the no-metrics boundary holds; `invariant` is not the sanctioned route to rate-based detection). And fingerprinting stays 0040's — but **0040's fingerprint model must include the target key**, or 20 DLQ targets collapse into one issue and the attribution this feature pays for is lost at the last step.

**Gate 1 — shipped.** Five work units `done` (one, `T03H`, inserted mid-gate). Checks carry a `targets[]` list; the validator enforces the axis per check type — **required** on `dlq` and `queue-stalled`, optional on `heartbeat` and `invariant`, **rejected** on `error-logs` and `http-5xx`. `queue-stalled` joined the check-type enum (issue #247), taking `CHECK_TYPES` from five to six. Every shipped YAML surface was migrated (both `monitoring.yml.example` copies, both `monitoring.overrides.yml.example` copies, both `derive-monitoring/SKILL.md` copies) before the contract flipped, so each intermediate state stayed green — expand → migrate → contract, ordered that way because a flip-first ordering is unsatisfiable under the preflight baseline probe. Substantive spend **$11.94** against $11.00 as drafted (+8.6%); the whole overrun is one WU's three wasted attempts, traced to a migrate criterion scoped to a sample rather than a sweep. **The `targets`-required flip on `dlq` is a breaking schema change** — no live consumer needs migrating (the only config drafted against this schema is uncommitted), and the validator's finding message names the fix inline. Full enumeration and the deferred-verification list are in the feature's `RETROSPECTIVE.md`.

**Gate 1 deliberately did not prove** that `/derive-monitoring` emits 1 component with N targets for a deployable carrying N triggers. The schema can now express the right answer; discovery still cannot produce it — `discover_components` keys on trigger attributes and returns one component per trigger. That is gate 2, along with the fixture whose single deployable carries N triggers and the claim (confirmed only against a repo outside this tree) that every target coordinate is mechanically extractable.

**Gate 2 — shipped.** Four work units `done`, each on its first attempt, no escalations, **$4.43 against $12.00 planned**. `discover_components` is re-keyed onto *deployment* evidence: a component exists because a deployment artifact names it within a `scope_prefix`, and a trigger registration is evidence of that deployable's type and the source of its target list — never a component in its own right. `http_serving` and `message_consuming` are now derived from matched triggers instead of hand-declared, and the emitted record carries `subscriptions` and `schedules`. `suggest_checks` fans `schedules` into per-schedule `heartbeat` targets, closing the last half of the motivating defect — a single silent timer among several is now expressible. A third fixture stack (one deployable, **3** subscriptions and **2** schedules) makes the definition of done a test: `TestOneDeployableManyTriggers` asserts one component, 3 `dlq` targets, 2 `heartbeat` targets, and zero validator findings on the rendered YAML. The `derive-monitoring` skill's Step 1, Seams table, and `PROMPT.md` were rewritten to match, canonical copy first and propagated by `scripts/sync-scaffold.sh`. `invariant`'s accidental permissive `targets` fall-through became a decision — **rejected**, because `fingerprint_by` is already that check type's enumeration key and permitting both would hand FEAT-LOOP-2026-0040's fingerprint model two competing keys.

**Outcome: the defect is fixed.** `/derive-monitoring` run against a repo whose single deployable carries N triggers now emits **1 component with N targets**, not N components — the 30-to-2 divergence that motivated the feature. Per-subscription DLQ attribution and per-schedule heartbeat are expressible in the schema, enforced by the validator, and produced by discovery.

**Issue #245 — resolved by this feature.** *"`monitoring.yml`: component is the wrong axis for per-subscription DLQ and per-schedule heartbeat — checks need targets."* Both axes are now separate: `component` stays the unit of deployment and attribution, `targets` is the unit of failure-artifact enumeration. Close #245 on merge, with one carry-over noted below.

**Issue #247 — resolved by this feature** (gate 1, `T04`). *"add a `queue-stalled` check type — a wedged consumer is invisible to `dlq`, `heartbeat`, and `invariant` alike."* `queue-stalled` is in `CHECK_TYPES`, carries `targets` **required from birth**, and is exercised by the shipped example and the docs table. Close #247 on merge.

**Carry-over from #245, and it is the one thing that can silently undo this feature.** The issue's claim that every target coordinate is *mechanically extractable from real code* is confirmed only against a repo outside this tree; a fixture authored inside gate 2 is evidence the algorithm fans a trigger table into a target list, not evidence that real repositories are shaped that way. Verifying it needs **one post-merge operator run of `/derive-monitoring` against a real repo whose single deployable carries ≥3 subscriptions and ≥2 schedules** — the same operator step FEAT-LOOP-2026-0039 recorded for its own skill. That one run also discharges the second deferral (that the *skill*, executed end-to-end by an agent, reproduces what the reference implementation is tested to do). Both are enumerated with exact re-run conditions in the feature's `RETROSPECTIVE.md` § *Hedged follow-up record*.

**Costs, honestly.** Feature actual **$42.82** against `PLAN.md`'s as-drafted **$34.00** (+25.9%), excluding the terminal close. The plan was never re-baselined, deliberately. The variance does not blend: all nine implementation WUs came in **$16.37 against $25.00 (−34.5%)**, while the two gate-1 closing WUs came in **$26.45 against $10.00 (+164.5%)** — a floor `planning-discipline.md` §5 supplied, not a judgement any author made. Third feature to pay for it; tracked as **issue #260** with the two concrete file targets (§5 itself and `WU.template.md`'s comment quoting it) named in the retrospective's `## Planning-floor revision`. Gate 1's one real defect — a migrate criterion scoped to a sample rather than a sweep — cost $5.26.

**Note for [FEAT-LOOP-2026-0040](roadmap-archive.md#feat-loop-2026-0040), restated.** **Fingerprints must include the target key.** Enumeration runs over `check["targets"]` when present and over the component otherwise, and a finding derived from a target must fingerprint on that target's coordinates (`subscription` + `function` for `dlq`, `name` for `heartbeat`) — not only the component name. `invariant` is the deliberate exception: `targets` is rejected there, so 0040 reads `fingerprint_by` for `invariant` and `targets` for everything else. Without this, 20 DLQ targets collapse into one issue with every gate green, and the attribution this feature paid two gates for is lost at the last step.

**Status: done.** Terminal close ran with verdict `met_locally`; the consumer-visible contract-change list (15 items across both gates; items 1, 3, and 11 breaking, including the `patterns` table contract) was acknowledged by the operator at the terminal review checkpoint, and FU-1 and FU-3 were then discharged post-close by running `/derive-monitoring` against the downstream .NET backend that originated the feature — **33 trigger registrations resolved to 2 components**, every target coordinate extracted mechanically, drafted config validating clean. Verdict upgraded to `met`. FU-2 stays open by design: it asserts about FEAT-LOOP-2026-0040's adapter interface and is 0040's acceptance criterion, not this feature's.

<a id="feat-loop-2026-0068"></a>
## FEAT-LOOP-2026-0068 — Gate failure reports must contain the failure: verdict-aware output tail

**Why.** When a verification gate fails, the driver shows the agent the last 15 lines of the command's output (`_run_gate_set`, `loop.py:2707`). For this repository's `tests` and `coverage` gates that window reliably contains no verdict and no failure — it contains the tail of an unrelated fixture feature's driver run.

The cause is buffering, not stream selection. `stderr` is already merged into `stdout` (`stderr=subprocess.STDOUT`), and pass/fail is taken from the exit code (`ok = proc.returncode == 0`), so detection is correct. But `unittest` writes its summary to unbuffered `stderr` while the integration suites' driver output goes to block-buffered `stdout`, which flushes afterwards. The verdict is pushed out of the window by output that arrives later.

Reproduced on a **passing** run: `python3 -m unittest discover -s tests -v` merged to one stream exits 0, and `tail -15 | grep -cE '^(OK|FAILED)'` returns **0**. The window instead ends on `Gate 1 complete (retro, lessons, docs, plan-next); terminal gate but PLAN.md not yet 'done'` — output from `FEAT-2026-9301`, a test fixture, which appears 14 times in a single run. The same holds on a failing run, which is what makes it expensive.

Measured cost, [FEAT-LOOP-2026-0060](roadmap-archive.md#feat-loop-2026-0060)/T01: two attempts, 1350 seconds, **$5.31**, escalated `spinning_signature_repeat` — with **no artifact and no diagnosis**. Both attempts genuinely failed, and both were shown the identical uninformative tail, which is also precisely why their failure signatures matched and the spinning guard fired. The `git reset --hard` between attempts then destroyed the evidence, so what actually broke is now unrecoverable. A failure report that does not contain the failure converts a one-attempt fix into a spin, and the spinning guard cannot tell the difference.

**Goal.** Guarantee that a gate's FAIL report contains the evidence a reader needs to act. Decide the mechanism as part of the feature; two shapes are viable and they compose. **Verdict-aware selection** — scan the captured output for a recognisable verdict or failure marker (`^FAILED`, `^OK`, `^ERROR:`, `^FAIL:`, a non-zero-exit summary line) and pin those lines into the report regardless of where they fall, rather than taking a positional tail. **Window escalation** — when the tail contains no recognisable verdict, widen it or state plainly that the verdict was not found, so "no diagnosis available" is visible rather than disguised as fifteen lines of unrelated text. Whichever is chosen, the timeout path at `loop.py:2729` takes the same treatment; it has the identical positional-tail shape with a 10-line window.

Consider also whether test suites that emit driver output on stdout should be quieted under the gate, since the noise is what displaces the signal — but prefer fixing the reporting, because a report that depends on every test staying quiet is one noisy test away from breaking again.

**Benefits.** An agent that fails a gate is told why, so the common case becomes a corrected second attempt rather than an identical one. Removes a systematic driver of `spinning_signature_repeat`: two attempts shown the same uninformative tail produce the same signature by construction, so the guard fires on a reporting defect and reads as a work-unit defect. And an operator reading a blocked WU's attempt notes sees the failure instead of a fixture feature's gate ceremony.

**Status: done.** Executed directly as a bug fix rather than dispatched through the loop — one function, test-first, one branch, one PR, on the same footing as FEAT-LOOP-2026-0036. Dispatching it would have meant running a work unit whose own gate report carried the defect being fixed.

Shipped `select_gate_report_lines` (`loop.py`), wired into both tail sites: the normal path (15-line window) and the timeout path (10-line window), which carried the identical positional-tail shape. Both mechanisms the row left open were taken, since they compose — verdict lines found before the tail are pinned above it with an explicit `... (N line(s) elided) ...` marker, and output with no recognisable verdict anywhere gets an explicit `NO VERDICT FOUND` note rather than presenting unrelated trailing output as the failure. Twelve tests in `tests/test_gate_report_verdict.py`, red before the change. Verified against the real captured output that motivated the row: the report now opens `Ran 2007 tests in 84.286s` / `OK (skipped=3)` / `... (4564 line(s) elided) ...` where it previously opened on a fixture feature's gate ceremony.

<a id="feat-loop-2026-0078"></a>
## FEAT-LOOP-2026-0078 — Declarable in-place produces overlap: `produces_incremental` field, documented and validated

**Why.** `check_produces_satisfiability` WARNs when a dispatchable WU declares a `produces:` path an earlier `done` WU already delivered, and tells the author to "state the incremental edit this WU makes to it in the body". **The check reads only WU frontmatter and never opens the body**, so that resolution can never fire — the WARN is permanent on a correctly-authored WU, and the only action that silences it is dropping the `produces:` path. Dropping it is usually the *wrong* fix: `produces:` feeds the driver's presence and in-diff guards, so understating it weakens a real contract to silence advisory noise. Reported as [#1041](https://github.com/specfuse/loop/issues/1041) and observed repeatedly in FEAT-LOOP-2026-0049, where T05 legitimately edited a file T04 created and carried the WARN through four gates.

**Goal.** An optional `produces_incremental:` frontmatter list naming paths this WU deliberately edits in place, which `check_produces_satisfiability` reads and exempts — a resolution the check can actually observe. Shipped as one coherent change with the three things a new frontmatter field needs and a bug fix would skip: the field's entry in `WU.template.md`'s frontmatter notes, its mention in `/authoring-work-units` beside §13's `produces:` guidance, and schema validation so a typo is a lint error rather than a silently-ignored key. The WARN message names the field as a resolution alongside dropping the path.

**Benefits.** An author who declares a real in-place edit gets a clean lint without weakening the driver's guards, and the linter stops advising an action it cannot detect. Every consumer that reads WU frontmatter learns the field from the template rather than from the linter's source.

**Provenance — worth reading before this is drafted.** A working implementation of the exemption already existed and was reverted (`25e6bc5`), not because it was wrong but because of how it arrived. Headless `/fix-bug` produced it while closing #1041, even though `/fix-bug`'s own Step 2 lists "frontmatter-field addition" among the feature indicators that require refusing and escalating. It then reached `main` inside an unrelated PR because a branch was cut from the agent's branch instead of `main`, so it merged without review. The reverted diff is a sound starting point for the implementation half — the parts it was missing are exactly the template, skill and validation work above.

**Status: planned.**

<a id="feat-loop-2026-0077"></a>
## FEAT-LOOP-2026-0077 — Provenance-recorded policy values: know who chose a value, not just what it is

**Why.** [FEAT-LOOP-2026-0076](roadmap-archive.md#feat-loop-2026-0076)'s review mode has to answer "did anyone actually
choose this value, or is it the shipped default nobody looked at?" It answers by **comparing
against the shipped baseline**, which is cheap, needs no schema change, and is deliberately
lossy in one direction: an operator who *deliberately* chooses a value equal to the shipped
one is indistinguishable from one who never chose. That was the right trade at the time and
the reason is recorded honestly in that feature's `GATE-02-REVIEW.md` — but the reasoning
carries its own expiry, stated there as the strongest argument against itself: gate 1 found
this repository's file had *no operator intent in it to protect yet*, so comparison was
chosen partly because the hard case did not exist in the sample rather than because it
handles it. On a repository where someone has genuinely tuned their budgets, the lossy
direction stops being harmless.

**Goal.** Record provenance when a policy value is written, so review can distinguish
"operator chose this" from "this is the shipped default" without inference. The shape is a
schema change to `.specfuse/agent-policy.yml` — deliberately out of FEAT-LOOP-2026-0076's scope
boundary, which is why this is a separate feature rather than a widening of that one. It
must also answer what happens to files written before provenance existed, since every
consumer project's file is one: an absent provenance record has to degrade to the
comparison heuristic rather than to a wrong answer.

**Benefits.** Review stops hedging on the one question it exists to answer. The caveat
FEAT-LOOP-2026-0076 attaches to every baseline-match ("this may never have been decided") becomes
unnecessary where a provenance record exists. And the ordering is deliberate — a cheap
mechanism shipped first and replaced by the accurate one costs a migration; the reverse
ordering costs a schema migration before anyone knows whether the precision is worth it.

**Status: planned.** Filed at FEAT-LOOP-2026-0076's gate-2 arming review by operator decision
(open question 2). Not urgent: it becomes worth building when a real repository's policy file
carries tuned values, which is the case FEAT-LOOP-2026-0076's sample did not contain.

<a id="feat-loop-2026-0081"></a>
## FEAT-LOOP-2026-0081 — Feature-ID collision prevention and cheap renumbering

**Why.** Two features were drafted three minutes apart in different worktrees of the same repo and both took `FEAT-2026-0093`. One merged; the other was renumbered *after its gate had closed* — folder, `PLAN.md` frontmatter, every WU `id`, retrospective, staged lessons, criteria file, generated docs, two roadmap rows, the archive anchor, the branch, and a closed-and-reopened PR, by hand, where getting it wrong is silent. The next-ID scan is a point-in-time read and cannot close that window: the colliding PR was created *after* the draft ran, so no query shape would have caught it. #1644 investigated the scan's GitHub query and found it sound (`FEAT-<YYYY>-` matches; the reported zero-result prefix is a query the skill never issues), and the contamination defect it surfaced instead was fixed separately as #1872 — leaving the race itself, and the cost of recovering from it, unaddressed. Filing this feature is what #1644 was closed in favour of. The ambiguity is live, not historical: picking this very ID required an operator ruling on `FEAT-2026-0098`, which appears only in merged PR #1843's title with no roadmap row and no folder, its work having actually landed as `FEAT-LOOP-2026-0078`.

**Goal.** Make an ID collision cheap to prevent and cheap to recover from, along three independent lines, each shippable alone: narrow the race window by re-running the next-ID scan immediately before `/draft-feature` writes the feature folder, rather than only at step 1; catch a collision at the next lint rather than at merge, by making a `feature_id` claimed by a *different* slug anywhere in `roadmap.md` an error — which also resolves the title-only-claim ambiguity above mechanically; and make renumbering a command (`specfuse renumber <old> <new>`) instead of a careful manual sweep. **`events.jsonl` and `PLAN.baseline.json` must keep the old ID** under any renumbering: they are the driver's record of what actually ran, and the run really did execute under the old correlation ID. Rewriting a log to match a later rename falsifies history to tidy a name; the retrospective should carry a note so a future reader correlating events knows what to expect.

**Benefits.** The expensive moment moves from merge — where the ID is already embedded in a dozen files across a closed gate — to lint, or is avoided entirely. Renumbering stops being a silent-failure operation performed by hand under time pressure. And the rule about which files keep the old ID is written down once, rather than being rediscovered by whoever pays for the next collision.

**Shape — drafted, two gates.** Gate 1 is prevention: the four-source next-ID scan extracted from skill prose into a tested function (it exists only as markdown today, so every caller re-derives it), a new ERROR in `lint_roadmap.py` when one `feature_id` is claimed by two different slugs across `roadmap.md`, `roadmap-archive.md`, folder names, or `PLAN.md` frontmatter, and `/draft-feature` calling the scan a second time immediately before it writes the folder. Gate 2 is recovery — the renumbering command — and is deliberately left for gate 1's `plan-next` to draft, because the list of ID-bearing surfaces the sweep must rewrite is an *output* of gate 1's collision check rather than something to guess in advance.

**Correction to the "Why" above, found while drafting.** The claim that the lint check "also resolves the title-only-claim ambiguity mechanically" does not hold. The `FEAT-2026-0098` case cited exists only in merged PR #1843's title, with no roadmap row and no folder, and no in-tree check reaches it — that case belongs to the scan, which reads GitHub, not to the linter. Recorded rather than inherited, per `[FEAT-LOOP-2026-0034/G1-CLOSE/re-verify-the-producer-not-the-audit]`.

**Scope boundary — recorded decisions, deliberately not built.** `specfuse renumber` as an umbrella subcommand: `DELEGATED_COMMANDS` is a hardcoded dict in the umbrella package, so this repo ships `specfuse-renumber` as a flat console script that works standalone, and the one-line delegation entry is a cross-repo follow-up. GitHub as a source for the *lint* check, since a network call inside a `code`-set gate makes the gate flaky and FEAT-LOOP-2026-0034's lesson is that a gate red for dismissible reasons gets ignored. And repairing existing violations — a draft-time probe found none: 78 roadmap rows with no duplicate ID, 68 IDs across all four sources with zero slug disagreement, so the ERROR is armable with no cleanup work unit.

**Status: planned.** Carried forward from #1644, which was closed as not-reproducing on its own headline claim; this row preserves the follow-up work that report identified and its author explicitly deferred.

<a id="feat-loop-2026-0082"></a>
## FEAT-LOOP-2026-0082 — Wire the async drafting interview end to end

**Why.** FEAT-LOOP-2026-0050 built the async drafting interview — question-set builder, issue renderer, reply parser, D1 answer gate, headless drafting invocation, provider dispatch branch — and closed `partially_met` because none of it is reachable. Two seams were never assigned to any work unit: no production code calls `render_question_issue`, so no question issue is ever posted; and `default_providers` constructs `FeatureProvider` without an `answer_gate`, so `_dispatch_drafting` takes the fallback branch on every real run and `needs_drafting` escalates exactly as it did before. Neither gate's Definition of Done named either seam, so every unit passed first try and the bottleneck the feature was filed for is untouched. The operator accepted the hedge on 2026-08-17 with the reason "This will have to be tested with a real feature"; this row is the work that makes that test possible.

**Goal.** A `specfuse-agent` run over a `queue:` holding one undrafted `planned` feature posts a real `drafting-needed` question issue, and a later run reads the operator's reply from that issue's comments and produces a drafted feature folder — with the run's `events.jsonl` showing `needs_drafting` resolving to a completed drafting dispatch rather than an escalation. At least one gate's Definition of Done asserts that end-to-end outcome, so the plan cannot pass green while the pieces stay disconnected. Gate-1 review of the drafted folder stays human; the drafted folder still lands `status: planned` and unarmed.

**Benefits.** Discharges both carried-forward follow-ups on FEAT-LOOP-2026-0050 and upgrades its verdict from `partially_met` to `met`. Removes the escalate-and-wait bottleneck the earlier feature was funded for — measured 2026-08-15, four `planned` queue entries produced four `drafting-needed` escalations and zero units of work. And it produces the evidence `GATE-01.md`'s arming discipline asked for and never got: one real operator reply, whose verbatim text validates (or corrects) a parser every reply shape in FEAT-LOOP-2026-0050 was designed against without a human ever touching it.

**Shape — drafted, single gate, four substantive work units.** T01 adds `escalation.emit_issue_with_body`, an idempotent emitter taking a body the caller already rendered — the shape both seams need and the one `emit_escalation` cannot provide, since it renders its own. T02 gives `render_question_issue` its missing production caller and makes the posted question issue *replace* the `drafting-needed` escalation rather than accompany it, since it already composes over `render_escalation_body` and is the strictly more useful inbox item. T03 supplies the `answer_gate` argument `default_providers` never passed — the parameter already exists at `feature.py:79`, so this is an argument, not a restructure. T04 runs the whole path live against real `gh` and records it, because 0050 shipped seven units green in isolation and this feature's oracle has to be the outcome.

**The gate's definition of done is the outcome, not the units** — a `specfuse-agent` run over a queue holding one undrafted `planned` feature posts a real question issue, a later run reads a reply and produces a drafted folder, and `events.jsonl` shows `needs_drafting` resolving to a completed drafting dispatch rather than an escalation. That is FEAT-LOOP-2026-0050's own re-run condition, verbatim. 0050's gates defined done in terms of their work units, which is how seven green units delivered something its retrospective calls "connected to nothing."

**Scope boundary — recorded decisions, deliberately not built.** 0050's *second* carried-forward follow-up ("one real operator reply, verbatim, fed to `parse_reply_answers`") stays open: it needs a human to type something, and an agent replying to its own question issue and recording that as an operator reply would manufacture evidence that reads as verified rather than as absent. T04's reply is scripted and the close is forbidden to claim otherwise. Also out: the question set, D1's semantics and `parse_reply_answers`' grammar, all of which ship unchanged — this feature connects them rather than redesigning them; human gate-1 review of any folder it drafts; and the `blocked`/`unreadable` dispositions, which keep escalating as they do today.

**Status: planned.** Successor to FEAT-LOOP-2026-0050; the seams and the exact re-run condition are enumerated in that feature's `RETROSPECTIVE.md` § Hedged-verdict follow-up record.

<a id="feat-loop-2026-0107"></a>
## FEAT-LOOP-2026-0107 — Single-session mode for small features

**Why.** Small single-gate features already cost about 35 minutes and $9, most of it fixed per-unit overhead: a cold `claude -p` start, the full gate suite, a squash, and a driver restart per unit. Interactive prompting wins for a three-unit feature and will keep winning while every unit pays that tax.

**Goal.** For features of up to three units, one session works the PLAN as a checklist (one unit per iteration, Ralph style); the driver verifies once with the feature oracle and the full gate set at the end; the only human touchpoints are the plan and the PR. Correlation ids, the squash commit, and the event log are kept.

**Benefits.** Small features finish in the time of one prompt; the full loop is reserved for features that need decomposition.

**Status: planned.**

<a id="feat-loop-2026-0112"></a>
## FEAT-LOOP-2026-0112 — The binding-block word cap: decide what a dispatched session's 2,500 words are spent on

**Why.** FEAT-LOOP-2026-0111 built the machinery to put distilled rules on the dispatch path and then measured that there is no room for them. With the three binding rules trimmed as far as that feature took them, the **effective room for anything new is 96 words** against the 2,500-word cap; `propose_distilled_learnings(word_cap=96)` proposes **0 of 244** entries, and at 500 it proposes 3. The 500-word sub-budget stated in `LEARNINGS_DISTILLED_WORD_CAP`, `docs/methodology.md` and `.specfuse/rules-local/README.md` is unreachable — every distillate from 97 to 500 words fails the total cap first (#3316).

So the question is no longer "how do we distil lessons" — that is built and loop-local. It is **what a dispatched session's 2,500 words should be spent on**, and nothing has ever answered it deliberately: the current allocation is three rules that happen to fill the budget, two of which are core-owned.

**Goal.** Decide and record the allocation. That means answering, with evidence rather than preference: whether 2,500 is still the right number (it was set because a 7,213-word block was measured being read past — FEAT-LOOP-2026-0084/T01); whether all of `result-contract`, `never-touch` and `security-boundaries` earn their current share; and what share, if any, a distilled-lessons file should hold. Whatever is decided becomes a stated allocation the lint enforces per file, not a single total that whoever edits last gets to fill.

**Benefits.** The dispatch path stops being allocated by accident. FEAT-LOOP-2026-0111's weights, accept step and lint become usable the moment a share exists for them; today they are correct and idle.

**Shape — not drafted.** Two pieces of prior art to start from, not re-derive: #3316 carries the measurement, and FEAT-LOOP-2026-0111's `PLAN.md` records why the trim stopped where it did. Note that 137 of the 170 words FEAT-LOOP-2026-0111 trimmed came from `never-touch.md` and `security-boundaries.md`, which are **vendored from `specfuse/methodology/`** — the loop repo cannot decide their content alone, and the #581 baseline guard will halt a future core sync on them by design.

**Scope boundary — deliberately out.** Distillation mechanics: the weights, the accept step and the lint all shipped in FEAT-LOOP-2026-0111 and are not to be rebuilt. `LEARNINGS.md`'s own append contract.

**Status: planned.**

<a id="feat-loop-2026-0200"></a>
## FEAT-LOOP-2026-0200 — Bug lane: detect merge conflicts and branch items from current main

**Why.** A bug-lane PR that conflicts with `main` gets no CI at all, and the lane can only call that pending; every item branches from the run-start SHA, so after the first merge each PR touching an append-only file (`CHANGELOG.md`) conflicts (#3445).

**Goal.** Branch each item from the current `origin/main`, decline a conflicted PR with a distinct `merge_conflict` reason and label naming the conflicting paths, and optionally re-apply a branch's added lines for configured append-only files.

**Benefits.** Escalations say what is actually wrong; most conflicts never happen; operators stop hand-rebasing `CHANGELOG.md`.

**Status: planned.**

<a id="feat-loop-2026-0201"></a>
## FEAT-LOOP-2026-0201 — Every shipped feature leaves a CHANGELOG trace

**Why.** A terminal gate that auto-closes never ran close-k, so generator FEAT-2026-0199 shipped in 0.14.0 with no CHANGELOG entry (#3448). The bug fix (#3454) stops a terminal gate auto-closing without an Unreleased entry, but that costs every feature with no consumer-visible change a close dispatch, close-k still passes when the consumer-visible section is absent, and nothing checks at release time.

**Goal.** Add a `consumer_visible: none` PLAN field that lets a feature with no consumer-visible change auto-close its terminal gate again; make close-k fail when the consumer-visible section is absent rather than pass; and add a release-time backstop that refuses to stamp a release when a FEAT merged since the previous tag has no trace in the new section, unless it declared `consumer_visible: none`.

**Benefits.** No feature ships without a changelog trace, whatever path it closed through; features with nothing to announce keep a cheap auto-close; a wrong `n/a` or a manual close is caught before release, not by a downstream consumer.

**Status: planned.**

<a id="feat-loop-2026-0202"></a>
## FEAT-LOOP-2026-0202 — Bug lane: skip issues that are fixed and awaiting verification

**Why.** Issues are selected with `--state open` and only `needs-human` and `blocked-wu` are excluded, so an issue a merged PR moved to the repository's own resolved/QA status (`status:resolved` on clabonte/generator) is triaged as a bug again and listed as "newly triaged as bug and not dispatched — re-run to fix them"; a re-run would dispatch an already-fixed issue. Selection also checks only *open* PRs, so an issue fixed by a merged `refs #N` PR that left it open is dispatched again (#3447 point 3; the superseded-PR half shipped as a bug fix). Related: #1583, which has no triage category for "already delivered".

**Goal.** A `rules.bugs.skip_labels` policy key naming the labels that mean "fixed, awaiting verification"; `BugsProvider.advertise`, triage's bug intake and the run summary's not-dispatched list all skip issues carrying one; selection also skips an issue with a merged PR that closes or references it since its last triage, reported rather than silent. Decide alongside #1583 whether a `resolved` triage category replaces or complements the labels.

**Benefits.** No bug-lane spend re-fixing work already in `main`; the run summary stops telling the operator to re-run for issues that need no work; a repository's own verification workflow is respected without renaming its labels.

**Status: planned.**

<a id="feat-loop-2026-0223"></a>
## FEAT-LOOP-2026-0223 — Dollar-denominated run spend cap

**Why.** `budgets.max_tokens_per_run` is the agent run's only spend cap, and operators derive its value from a dollar figure at an assumed tokens-per-dollar rate (clabonte/generator: p90 $9.45 at 200k tokens/$ = 2,835,000). Tokens are a poor proxy for dollars: cache reads cost roughly a tenth of uncached input, so the same token count can mean very different spend depending on the cache mix. #3522's interim fix (PR #3524) counts all four usage token fields so the cap binds at all, but it now binds stricter than the dollar figure it came from and needs recalibrating whenever the cache mix shifts.

**Goal.** Add a cost-denominated cap (e.g. `budgets.max_cost_usd_per_run`) budgeted on the `total_cost_usd` that `specfuse/agent/invoke.py` already parses from each session's envelope. The run summary reports the same dollar figure the cap is compared against. Existing `max_tokens_per_run` policies keep working, with a documented migration path; `derive-agent-policy`, `policy_proposals` and `policy_review` propose and review the new field.

**Benefits.** The cap is expressed in the unit operators reason about, the summary and the cap agree on one number, and no recalibration is needed when caching behaviour changes. Related: #3522, PR #3524, #3730 (a consumer's run capped after two items).

**Status: active.**

**Tracking issue.** #3730

<a id="feat-loop-2026-0256"></a>
## FEAT-LOOP-2026-0256 — Monitoring: resource-pressure check type (OOM kills, memory near limit, restart loops) and a runtime-metrics emission rule

**Why.** `monitoring.yml` cannot see a component running out of memory (#3729). An OOM-killed pod often logs nothing for its in-flight requests, so every declared check stays quiet: a consumer on AKS saw its API OOM-killed 48 times in 31 days at a 1Gi limit, both replicas sometimes within two seconds, with no finding filed. The stop-gap is a hand-written `invariant` query over Container Insights that every consumer must copy and maintain, and its findings carry no structured coordinates. A leak, an unbounded cache or an undersized limit is fixed by a pull request on the component, so this is in the schema's scope; node pressure and cluster capacity are not.

**Goal.** A `resource-pressure` check type for components on a container platform, with a required `workloads` list of `{namespace, name}` controllers and three signals, one finding per (component, workload, signal): `oom-killed` (a container was OOM-killed since the last run), `memory-near-limit` (every sample over `sustain`, default 30m, at or above `memory_ratio`, default 0.85, of the limit) and `restart-loop` (restarts in the window at or above `max_restarts`, default 3, or CrashLoopBackOff). The Azure adapter reads Container Insights (`KubePodInventory`, `Perf` working set and limit) in the component's existing workspace, with no new credential; each finding names the pods, the peak working set against the limit, the last kill's time and a query that reproduces it. `monitor-lint` validates the fields. `design-for-diagnosis.md` gains a rule that a component exports its runtime's memory metrics (for example .NET's `System.Runtime` meter), without which a finding shows that a pod grew but not what grew. Out of scope: CPU throttling, node pressure, latency regressions (#3577's deferral stands).

**Benefits.** OOM kills and memory creep become findings with coordinates instead of silence; consumers drop their copied stop-gap invariant; the diagnosis that follows has runtime metrics to work from.

**Status: planned.**

**Tracking issue.** #3729

<a id="feat-loop-2026-0257"></a>
## FEAT-LOOP-2026-0257 — Monitoring: memory-regression check type (a release's working set against the previous release's at the same pod age)

**Why.** A leak-like climb (a pod growing from about 300Mi at start to 700Mi in two hours, then creeping toward its limit over days) is introduced by some release, and nothing ties it back to that release (#3729). `resource-pressure` (FEAT-LOOP-2026-0256) reports the symptom once it reaches the limit; it does not say which deploy caused it.

**Goal.** A deploy-aware `memory-regression` check type with the same `deploy_signal` and `window_after_deploy` block as `http-status-regression` and `dependency-regression`: it measures the median working set of the new version's pods at a fixed age (`at_age`, e.g. 2h), compares it with the previous version's pods at the same age, and fires when the new median is at least `ratio` (default 1.3) times the previous and at least `min_delta` (default 64Mi) more. One finding per component, updated per regressing release. Comparing at equal age is what separates "this release uses more" from "pods grow during warm-up"; a release whose pods start higher but converge stays quiet. It needs the version stamped on the pod, which the deploy signal already requires.

**Benefits.** A memory regression is attributed to the release that introduced it, while that release is still fresh, instead of surfacing days later as an OOM kill with no cause.

Sequenced after FEAT-LOOP-2026-0256, whose Container Insights queries it reuses.

**Status: planned.**

**Tracking issue.** #3729

<a id="feat-loop-2026-0259"></a>
## FEAT-LOOP-2026-0259 — Unattended sessions run under a project-controlled permission profile, with a merge-posture preflight

**Why.** `specfuse-agent`, autofix, diagnose and triage start their sessions as a plain `claude -p --model … --effort …` (`specfuse/agent/invoke.py`, `build_claude_argv`), so the permission mode comes from the invoking user's own Claude Code settings, outside the project. An operator whose interactive default is `bypassPermissions` gets that mode in every scheduled, unattended session. Those sessions read finding and issue bodies that carry attacker-influenceable telemetry text, which is a prompt-injection path to the operator's cloud and GitHub credentials (#3642). Two neighbouring gaps widen it. `rules.bugs.automerge: "off"` stops the lane's own merge but does not bound a `contents: write` token on a default branch with no pull-request rule (#3643). Diagnose and autofix sessions that query Log Analytics themselves bypass the monitor's redaction (#3647). The loop driver already treats skipping permissions as an explicit, audited choice (`unsandboxed: true` plus a rationale); the agent lanes have no equivalent.

**Goal.** Every unattended session launches with an explicit settings profile that the project controls (for example `.specfuse/agent-settings.json`, shipped with a conservative default allowlist) and an explicit permission mode. A run refuses to start, or warns loudly in its summary, when the effective mode is `bypassPermissions` and the policy has not opted in with a recorded rationale. An `agent doctor`/preflight check reads the default branch's merge posture (does it require a PR? can the token edit `.github/workflows`? is the identity a ruleset bypass actor?) and warns when automerge is off but merges are not actually gated. `lifecycles.md` documents running the agent as a dedicated OS user, and the redaction gap until a redacting query helper exists.

**Benefits.** What an unattended session may do is decided in the repository, reviewed like code, and the same on every host, instead of depending on one operator's personal settings file. "Automerge off" means what operators assume it means, or the run says plainly that it does not. Closes the one part of the pipeline the privacy documentation cannot currently describe.

**Status: planned.**

<a id="feat-loop-2026-0260"></a>
## FEAT-LOOP-2026-0260 — Monitor: cap new issues per component per run and roll the overflow into one summary issue

**Why.** `specfuse monitor run` files one issue per new fingerprint with no upper bound. When something splits one failure into many fingerprints, the run files all of them: #3592 filed 339 issues in one hour against one repository, 336 for one component. #3592 fixed that cause (per-message tokens left in the signature), but the next normalisation gap, a new provider or a real incident across many endpoints will do the same (#3593). Past about 100 issues an hour GitHub's secondary rate limit fails `gh issue create`, the filing error holds the watermark, and the next run re-scans a wider window and tries again, so the flood feeds itself. The run summary's `throttled` counter counts comment throttling on existing issues and reported 0 during that run.

**Goal.** A per-component cap on issues created in one run, with a default (for example 10) and an override in `monitoring.yml`. Findings past the cap roll into one deduplicated summary issue per component that later runs update, listing each fingerprint with its title, occurrence count and first-seen time. The run summary reports the overflow (`created 10, rolled up 326`) and the run marks the component degraded or exits non-zero. Rolled-up findings count as recorded, so the watermark advances; a filing error still holds it. Settle #3593's open questions in drafting: the cap's scope, whether a rolled-up fingerprint later gets its own issue, and whether hitting the cap also backs off before GitHub rate-limits the run.

**Benefits.** One normalisation bug costs one summary issue instead of hundreds, and a noisy component cannot bury findings from the others. The run stops feeding GitHub's rate limiter and its own widening re-scan window. Operators see the overflow as a number instead of discovering it in their issue list.

**Status: planned.**

<a id="feat-loop-2026-0261"></a>
## FEAT-LOOP-2026-0261 — Terminal judge takes the driver's passing `feature_oracle` result when the oracle needs an environment the judge session lacks

**Why.** The terminal judge's prompt (`render_judge_prompt` in `specfuse/loop/judge.py`) tells it to re-run every oracle a criterion names and to treat a criterion it could not verify as `not_met`. That is right for oracles the judge can run, but a live `feature_oracle` with `oracle_env: macos_local` or `linux_docker` needs a local host, containers or listeners that the judge's sandboxed session cannot see. The judge then reads a connection failure as a failed criterion and lowers a met close, even though the driver's own `feature_oracle` gate passed on the same tree minutes earlier (#3768: driver `feature_oracle PASS`, judge `not_met` on `curl` returning 000, the operator's hand re-run 10 passed). A feature with a live local oracle cannot pass a judged close; the only way out is `judge_disabled`, which removes the judge for every criterion. #3684 is another case of the judge failing criteria it has no access to.

**Goal.** The judge bundle carries the driver's own gate results for the judged tree: command, exit code and the tree SHA they ran on. When a criterion's oracle is the gate's `feature_oracle`, that oracle declares an `oracle_env` the judge session does not have, and the driver's run passed on the same tree the judge is grading, the prompt tells the judge to take that recorded pass as the oracle's evidence instead of re-running it, and to say so in its answer. Everything else is unchanged: oracles the judge can run are still re-run, a recorded pass from a different tree is still only a claim, and a `feature_oracle` the driver ran and failed is still `not_met`. The judged event records which criteria were settled by the driver's record, so a later review can tell them apart. Settle in drafting: how the judge learns which environments its session has, and whether the same rule should cover the other driver gates.

**Benefits.** A feature whose acceptance test needs a live local stack can pass a judged close without `judge_disabled`, so the judge stays on for the criteria it can check. The judge stops filing follow-ups for work that is already done. The trust it gives up is narrow and recorded: one oracle, one environment the judge cannot enter, a pass on the exact tree, and a trace in the event log.

**Tracking issue.** #3768

**Status: planned.**

<a id="feat-loop-2026-0262"></a>
## FEAT-LOOP-2026-0262 — A run's progress is a documented contract coordinators can read: versioned STATUS.json with identity, a run-wide heartbeat, plan, stop point and ETA, event durations, a progress hook and `--watch --json`

**Why.** Coordinators now read a live loop run without anyone asking: the Herdr service line shows a repo's ETA and units done, the gate board shows the current unit and check, and a notification fires when a run stops, goes silent, retries or slips. They read only what the loop already writes (`work/STATUS.json` from `progress.py`, FEAT-LOOP-2026-0252, plus `events.jsonl` and the PLAN/GATE/WU front matter), and building that reader showed what every coordinator has to guess. STATUS.json is refreshed only while an attempt runs, so a broad run, a gate close, a judge or a batch wait looks the same as a killed driver, and the file carries no pid or host to tell them apart. It names only the current unit, so a reader re-parses the plan graph and repeats the driver's own rules for where the run will next stop. No event carries a unit's wall time or a broad run's duration, so the ETA is inferred from `task_completed` timestamps (the hub's backtest over about 9,000 points: mean interval × units left is unbiased, median actual/estimate 1.01, and ×0.66–×1.44 holds half the outcomes). `escalation.notify_command` fires only at the stop. And `herdr.py` writes its state to `/dev/tty`, which an agent running `specfuse run` from its shell tool does not have, so that tab never shows the run as blocked or done. Hub handoff 2026-12-19, "loop run progress contract", items 1–8.

**Goal.** Everything here is a report: no gate, arm, close or merge verdict reads any of it, and existing STATUS.json fields and event payloads keep their meaning; only fields are added. Gate 1, contract and liveness: `docs/status-file.md` documents every field, when it is written and what a reader may rely on, with a test that fails when `write_status` adds or renames a field without the doc; `schema_version: 1`; identity fields `pid`, `host`, `heartbeat_seconds`, `branch`, `repo_root` and `run_id` (the run's correlation per the shared correlation-ID rules); a heartbeat for the whole run, broad runs, gate close, judge and batch waits included, so a reader can call a driver dead when `updated_at` is older than 3 × `heartbeat_seconds` and `pid` is gone; `wall_seconds` on `task_completed` (first dispatch to done, retries included) and `duration_seconds` on `broad_run_result` and `judged`. Gate 2, plan, stop point and ETA: `plan` (current gate, done, total, per-gate unit statuses) and `halt_at` (`review | arm | blocked | done`, with its gate), computed by the same functions the driver uses to decide, not a second copy of its rules; an `eta` block (`mid`, `lo`, `hi`, `to`, `basis`, `samples`) ported from the hub's estimator, its range re-measured on the loop's own events by a backtest script kept in the repo, and shown by `--watch`. Gate 3, push surfaces: a `progress.event_command` hook in agent-policy that runs on unit started, unit completed, retry, gate reached, unit blocked and stop, with `notify_command`'s conventions (argument list, `SPECFUSE_*` environment, timeout, never fails or slows a run) and bursts coalesced; `specfuse-loop --watch --json`, one line per status change; and Herdr state without a TTY through `hc run` (the hub confirmed `hc label` cannot carry a state, only OSC 7501 on a program's own terminal can, and that `hc run --bg` from a shell with no TTY gives the program its own terminal whose blocked state Herdr takes and reports to the parent: so when `HC_TERMINAL_ID` is set and there is no TTY, the driver is relaunched through `hc run`, or that command is documented, and `herdr.py`'s existing TTY path does the rest). Tell the hub when gates 1 and 2 land so its reader can switch to these fields.

**Benefits.** Any coordinator, whether Herdr, the orchestrator, a CI dashboard or a chat bot, reads one documented file instead of rebuilding the driver's rules. A long broad run is no longer mistaken for a dead driver, or the reverse. The ETA has one implementation, measured on the loop's own data. Retries, gates reached and blocks reach a coordinator as they happen instead of only at the stop, and an agent-driven run shows its state in Herdr.

**Status: planned.**

<a id="feat-loop-2026-0263"></a>
## FEAT-LOOP-2026-0263 — A unit can wait on a time or a check instead of a person: `waits:` front matter and a `waiting` status the driver resumes on its own

**Why.** Every unit with a human part is parked `blocked_human` with `human_step_required`, even when the person's part is done and the unit only waits on the world: a soak period, a scheduled time, a check that will pass later. A consumer's infra unit is a release followed by a 24 h soak checked by a verification run and a status script, and every coordinator shows that as a person being needed. The status vocabulary has no word for "waiting, and the driver will continue by itself". Hub handoff 2026-12-19, "loop run progress contract", item 9. Unlike FEAT-LOOP-2026-0262 this is not a report: a new unit status changes scheduling, and every place that decides a gate must know it.

**Goal.** A unit declares what it waits on, for example `waits: {not_before: <ISO time>, check: <command>, every: <minutes>}`. The driver parks it as `waiting` (not `blocked_human`), re-runs `check` on its own or waits out `not_before`, and continues when the check passes. STATUS.json and the events say what it waits on and until when. Nothing that decides a gate, arm or close treats a `waiting` unit as a human block or as done, and lint validates `waits:`. A unit like the infra example splits into a human "release" unit and an automatic "soak, collect the evidence" unit. Settle in drafting how a run that only has waiting units left behaves: it exits and a later run resumes, or it sleeps until the earliest `not_before`/`every` tick, and how this interacts with the run-level budgets. Herdr's stopgap until then is front matter `waiting:` and `wait_until:` read only by Herdr; checked 2026-12-19: `lint_plan` output is identical with and without those keys, and the driver's `read_frontmatter` / `write_frontmatter_field` read them and keep them when it rewrites `status` and `attempts`.

**Benefits.** Coordinators stop reporting a person as needed when nobody is. A soak or a scheduled check no longer needs a human to come back and re-arm the unit when the world is ready. The evidence of the wait (what was checked, when, and with what result) lands in the event log instead of in someone's memory.

**Status: planned.**

## Notes

- Correlation IDs are allocated here, sequentially per year: `FEAT-YYYY-NNNN`.
  Work units take `FEAT-YYYY-NNNN/TNN` for substantive units,
  `FEAT-YYYY-NNNN/G<n>-(RETRO|LESSONS|DOCS|PLAN)` for the four-WU closing
  sequence, and `FEAT-YYYY-NNNN/G<n>-CLOSE` for the single-gate `close`
  alternative — see `.specfuse/rules/correlation-ids.md`.
- The feature folder name carries the full ID plus a slug, so it greps,
  sorts, and threads cleanly.
- **Read `.specfuse/LEARNINGS.md` before detailing a new feature.** It is
  the accumulated output of every gate's lessons step and exists to make
  the next plan better than the last.
