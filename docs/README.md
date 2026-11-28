# Specfuse Loop — docs index

Start here:

- [`getting-started.md`](getting-started.md) — from `specfuse init` to a delivered
  feature, then how to operate a running loop (diagnose halts, arm gates, unblock
  WUs). Read this first.
- [`glossary.md`](glossary.md) — the words Specfuse uses (feature, gate, work
  unit, arm, close, the statuses and verdicts you'll see), in the order you meet
  them. One or two sentences each; read it if a term in the output is unfamiliar.
- [`skills.md`](skills.md) — the Claude Code skills catalog, ordered by lifecycle
  phase (pick → draft → arm → diagnose → wrap).
- [`lifecycles.md`](lifecycles.md) — the six ways work moves through a project
  (feature, bug, autonomous, escalation, maintenance, monitoring), with diagrams, the skills
  each uses, and the specific points where the loop stops and needs a human.
  Read this when you know *what* the skills are and want to know *which
  lifecycle you are in*.
- [`flows.html`](flows.html) — an interactive companion to `lifecycles.md`: click
  through each lifecycle's stages and human checkpoints, and simulate where a
  monitoring finding ends up. Open it in a browser.
- [`methodology.md`](methodology.md) — the canonical definition of the gate cycle:
  unit hierarchy, ownership split, the five-section work-unit contract,
  verification-as-oracle, auto-close, plan-next, LEARNINGS, and autonomy. Shared
  vocabulary between the loop and the orchestrator. Reference-grade.

`getting-started.md`, `glossary.md`, `skills.md`, `lifecycles.md`,
`methodology.md`, and `concepts/` are also
shipped into target repos by `specfuse init`/`upgrade` (under `.specfuse/docs/`),
so an initialized project is self-documenting.

## Concepts (under `concepts/`)

- [`concepts/ralph-lineage.md`](concepts/ralph-lineage.md) — why the loop exists:
  the Ralph / Gas Town lineage and what the loop adds on top (planning rigor at
  work-unit granularity).
- [`concepts/architecture-addendum-gates-and-iterative-planning.md`](concepts/architecture-addendum-gates-and-iterative-planning.md)
  — the architectural extension that introduces the gate / closing-sequence /
  plan-next / learnings layer, and how it maps onto the orchestrator's state
  machine. The loop is the **near-term author** of these contracts.
- [`concepts/autonomy-stop-classes.md`](concepts/autonomy-stop-classes.md) —
  the eight deterministic classes `arm_eval.py` checks before a gate can arm
  automatically under `auto`, one section per class mapping a fired verdict to
  the operator action that clears it, plus how to read an
  `arm_predicate_evaluated` event correctly.
- [`concepts/adopting-auto-mode.md`](concepts/adopting-auto-mode.md) — what a
  driver at this version puts in any Specfuse project, the mid-life baseline
  hazard affecting every feature predating this one, and the numbered
  procedure for moving one feature's `PLAN.md` to `autonomy_default: auto`.
- [`concepts/running-under-herdr.md`](concepts/running-under-herdr.md) — what
  the driver reports to the Herdr terminal multiplexer, and a layout for it.
- [`concepts/monitoring-to-fix.md`](concepts/monitoring-to-fix.md) — from a
  failure in a deployed component to a merged fix: what `specfuse monitor run`
  files, how the `diagnose` and `autofix` dials take a finding further, what
  must be scheduled, and how findings differ from human-written issues.
- [`concepts/monitoring-schema.md`](concepts/monitoring-schema.md) — the
  `.specfuse/monitoring.yml` schema: environments, components, the dials, check
  types and their targets.
- [`concepts/monitoring-runners.md`](concepts/monitoring-runners.md) — where
  the harvest runs (the `runner` dial), the harvest window and its watermark,
  and what `--dry-run` does.

## Binding rules (under `.specfuse/rules/`)

Read by every work-unit session before it acts; the `verification` skill
([`../.specfuse/skills/verification/SKILL.md`](../.specfuse/skills/verification/SKILL.md))
operationalizes them. The single-repo expression of the shared-vocabulary rules
ported from the orchestrator surface.

- [`result-contract.md`](../.specfuse/rules/result-contract.md) — the
  state-intent / act / verify / report cycle, and the RESULT-block format the
  driver consumes as the agent-to-driver interface.
- [`correlation-ids.md`](../.specfuse/rules/correlation-ids.md) — the
  `FEAT-YYYY-NNNN` and `FEAT-YYYY-NNNN/<task-id>` scheme, the surfaces an ID must
  appear on, and how the next ID is chosen.
- [`never-touch.md`](../.specfuse/rules/never-touch.md) — generated directories,
  secrets, and `.git/` internals, off-limits without exception.
- [`security-boundaries.md`](../.specfuse/rules/security-boundaries.md) — the
  posture for secrets, privileged access, authenticated tooling, and log hygiene.

## Authoring craft (under `.specfuse/skills/`)

The full skills catalog is [`skills.md`](skills.md). The reference docs that
inform authoring and conversion:

- [`authoring-work-units/SKILL.md`](../.specfuse/skills/authoring-work-units/SKILL.md)
  — how to fill the five-section WU contract well. Evidence-backed rules, each
  tied to a failure mode observed in a real run.
- [`feature-conversion/SKILL.md`](../.specfuse/skills/feature-conversion/SKILL.md)
  — bring an existing feature folder into conformance with the current scaffold's
  structural contract (the second half of the `--upgrade` story).

## Internal working notes (under `dev/`)

Not user-facing — historical drafts and implementation notes kept for provenance:

- [`dev/handoff-github-feature-pick.md`](dev/handoff-github-feature-pick.md)
- [`dev/wu-draft-loop-concurrency-lock.md`](dev/wu-draft-loop-concurrency-lock.md)
- [`dev/leak-scan-content-action.md`](dev/leak-scan-content-action.md)
