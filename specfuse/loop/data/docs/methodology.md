# The Specfuse gate-cycle methodology

This document is the canonical definition of the gate cycle: the shared
vocabulary and contracts that the Specfuse Loop and the Specfuse Orchestrator
both implement. It is written to be implementation-agnostic — the loop runs it
single-repo with a driver script; the orchestrator runs it multi-repo with
agents and a polling loop — but the *concepts* defined here mean the same thing
on both surfaces.

> **Ownership.** This document is owned by the loop (specfuse/specfuse#137).
> Core carried a copy that had become a stale snapshot of this one — no lines of
> its own, and wrong wherever this text had since been corrected — and deletes
> it in favour of linking here. The loop runs real features first, and what it
> learns revises these contracts; the orchestrator's frozen baselines follow
> this document rather than the other way round. See [`concepts/architecture-addendum-gates-and-iterative-planning.md`](concepts/architecture-addendum-gates-and-iterative-planning.md)
> for how the cycle maps onto the orchestrator's state machine and agent roles.

---

## 1. The unit hierarchy

- **Roadmap** — the master index of features for a repository/project, with each
  feature's status (`planned → active → done`/`abandoned`). A feature may also be
  parked in one of two states — `blocked` or `deferred`. Nothing is
  loop-dispatchable in either, so the driver skips them (like `abandoned`), but
  both stay resumable: a human flips the feature back to `active` when the
  obstacle clears. Both are distinct from `abandoned` (dead) and `done`
  (complete).
  - `blocked` — cannot proceed because a **named** dependency is unmet: a decision
    awaiting approval (ADR or decision entry, per `layout.yml`), or an upstream `FEAT-YYYY-NNNN` that must complete first.
    A blocked feature always names and links its blocker, so the roadmap shows
    the dependency at a glance. Only `planned` or `active` may be blocked.
  - `deferred` — a *voluntary* park with no named blocker, pending an external
    decision or dependency. The absence of a named blocker is the entire
    difference from `blocked`.
- **Feature** — a spec-driven *or directly-authored* unit of value, identified by
  a correlation ID `FEAT-YYYY-NNNN` (or `FEAT-<KEY>-YYYY-NNNN` when the repo sets
  `ids.key`; see *Project key* below). A feature owns an ordered list of gates.
- **Gate** — a milestone partition of a feature: an ordered batch of substantive
  work units followed by a mandatory closing sequence and a human review-and-arm
  checkpoint. Gates are numbered within a feature.
- **Work unit (WU)** — a single, self-contained unit of work identified by a
  task-level correlation ID `FEAT-YYYY-NNNN/TNN` for substantive units,
  `FEAT-YYYY-NNNN/TNNH[N…]` for hygiene units that precede a target substantive
  unit, `FEAT-YYYY-NNNN/G<n>-(RETRO|LESSONS|DOCS|PLAN)` for the legacy four-WU
  closing sequence, `FEAT-YYYY-NNNN/G<n>-CLOSE-INTERMEDIATE` +
  `FEAT-YYYY-NNNN/G<n>-PLAN` for the two-WU intermediate closing (non-terminal
  gates), or `FEAT-YYYY-NNNN/G<n>-CLOSE` for the single-WU terminal close.
  A WU is crafted to be completed in one focused agent session.
  It carries its own prompt and is the contract between the planner and the
  executor.

**Project key.** A repo may set an optional `ids.key` in `.specfuse/layout.yml`.
With a key set, new features are allocated as `FEAT-<KEY>-YYYY-NNNN`, and the
folder anchor uses the lower-cased key (`FEAT-<key>-YYYY-NNNN-slug`). Numbering
stays per repo and continues from the highest ordinal of either form. Legacy
unkeyed IDs are permanent: existing IDs are never renamed. The one exception to
leaving old rows alone is `ids migrate --planned-only`, which re-keys folderless
planned roadmap rows. Pick a short key distinct across the repos of one project;
uniqueness is by convention, not enforced. No prompt asks for the key; it is read
from `layout.yml`. The ID shape lives in `specfuse.loop.ids`.

**Renaming existing features.** `ids migrate --all` is the opt-in full rename: it
re-keys every feature of the repository, rewriting folder names, PLAN and WU
frontmatter, roadmap rows and anchors, and `events.jsonl` correlation IDs, and
records each old-to-new pair in `.specfuse/id-aliases.yml`. It cannot reach git
history, GitHub issue and PR titles, or other repositories, which keep the old
IDs. The loop resolves an old ID through the alias map (one hop) wherever an
operator types one: `--feature`, `gate_eval`, and `[FEAT-…]` issue titles. Prose
mentions are listed for review (`--include-prose` rewrites them) rather than
rewritten silently.
`--rehearse` proves a rename first: it applies it (with post-apply validation) on a
throwaway worktree of `HEAD`, runs the `tests` gate command there (or
`--rehearse-command`), reports the failing tests, and removes the worktree; the real
tree is never written and must have no uncommitted tracked changes.

The correlation ID threads the entire lifecycle — it appears in the feature
folder name, the WU file, every event-log entry, the branch, the commit trailer
(`Feature: FEAT-YYYY-NNNN/TNN`), and (in the orchestrator) the GitHub issue.

## 2. Ownership — one fact, one home

- The **PLAN** owns the *shape*: gate order, which WUs belong to each gate, and
  the dependency edges between them.
- The **GATE** owns the *gate*: its status, its definition of done, and the
  human's reflection notes.
- The **WU** owns *itself*: its type, model, status, attempts, and prompt body.

Dependencies live in the PLAN, not in WU frontmatter: a dispatched session never
needs to know its own dependencies — they are satisfied by the time the unit is
handed to it. Dependency edges are scheduling metadata, and scheduling belongs to
the driver/PM, not to the executing session.

### 2.1 WU frontmatter fields — the one home

`WU.template.md` carries the shape; the semantics live here, one line per field,
so a drafting agent reads a 70-line template instead of 120 lines of field notes
it mostly does not need. Author-set unless marked driver-owned.

- `id` — task-level correlation ID; must match the PLAN.md graph entry. Pattern:
  `.specfuse/rules/correlation-ids.md`.
- `type` — one of the eight in §3; selects the gate set the driver runs
  (`implementation` → `code`; `retrospective`/`lessons`/`docs` → `doc`;
  `plan-next`/`close`/`close-intermediate` → `plannext`).
- `status` — lifecycle position. Authors write `draft` (unarmed) or `pending`
  (armed); the driver writes `in_progress`, `in_review`, `done`, `blocked_human`.
- `model` — OPTIONAL. Family alias (`sonnet`/`opus`/`haiku`) or a full
  `claude-*` ID to pin a release. Absent → the type default in `MODEL_BY_TYPE`.
- `effort` — OPTIONAL. `low`|`medium`|`high`|`xhigh`|`max` thinking budget.
  Absent → the type default; `low`/`medium` add a terseness directive.
- `planned_cost_usd` — OPTIONAL estimate at draft time, compared against actual
  in the close. Floors for planning WUs: `.specfuse/rules/planning-discipline.md` §5.
- `generated_surfaces` — OPTIONAL. Generated files this unit's acceptance depends on.
- `oracle_env` — OPTIONAL. Where the verifying oracle runs: `macos_local`,
  `linux_docker`, `github_actions_ci`, or an operator-named string.
- `feature_oracle` — GATE-level, not WU-level: lives in `GATE-NN.md`
  frontmatter, one per gate. The executable proof of that gate's definition of
  done, exercising the user-visible outcome end to end. Required to start
  **red** and go **green** at the gate's walking skeleton (its first
  implementation unit, permitted to stub anything off the thinnest end-to-end
  path — `.specfuse/skills/authoring-work-units/SKILL.md` §14). The driver
  runs it as part of every unit's verification in that gate and again at the
  close, which records the verdict, so the oracle must pass after every unit: the first
  unit creates each file it reaches as a skipped skeleton (`planning-discipline.md` §6).
  `GATE.template.md` carries the key;
  `/draft-feature` refuses to draft a gate without one
  (`.specfuse/rules/close-discipline.md` §5, FEAT-2026-0101).
  A gate may also declare a gate-level `oracle_env` (`macos_local`,
  `linux_docker`, `github_actions_ci`, or an operator-named string) when the
  oracle needs a local stack; lint errors on an empty or non-string value and
  warns when a `feature_oracle` using `localhost`, `docker` or `curl` omits it.
  **Judge rule:** the terminal judge takes a passing driver run of the oracle on
  the exact tree, in an environment the judge cannot enter, as evidence and
  lists those criteria on its `settled_by_driver_record:` line, recorded in the
  `judged` event; every other criterion is re-run by the judge, except one
  resting on a long driver suite (§ "The judge writes the verdict", #3851).
- `produces` — OPTIONAL. Path(s) or glob(s) this unit must yield; the driver's
  presence gate refuses `complete` when one is missing or empty.
- `runs_tests` — OPTIONAL. Test file path(s) (string or list; no globs or runner
  selectors) this unit runs without having to change them. Not a deliverable: no
  presence or diff check reads it. The per-attempt selection is `produces:` ∪
  `runs_tests:` (each filtered to the gate's `narrow_selection.test_roots`) ∪
  the gate's `changed_path_map` for the attempt's changed paths ∪ its `always`
  (only when something else already narrows). A changed path the map does not
  know, outside `test_roots`, or an empty selection, runs the gate's full
  `command`. A listed path under `test_roots` that does not exist is a
  CONFIGURATION ERROR. `specfuse run --show-narrow <WU-ID>` prints the resolved
  commands; map syntax is in `.specfuse/verification.yml.example`.
- `produces_driver_helper` — OPTIONAL. Symbol(s) this unit adds to the driver.
  Lint WARNs when the body mentions driver wiring and the field is absent.
- `prep` — OPTIONAL. A `verification.yml` set run **before dispatch**, fail-fast:
  the first non-zero exit halts dispatch, no session runs.
- `oracles` — OPTIONAL. A `verification.yml` set run before dispatch, capture-all;
  its output is injected into the session prompt as real repo state.
- `extra_gates` — OPTIONAL. A `verification.yml` set unioned onto the
  type-selected gate set **at exit**, ANDed into the same pass/fail verdict.
- `waits:` — OPTIONAL block mapping (no inline `{…}`) on an `implementation` or `qa_*`
  unit that only waits on the world, not a person. At least one of `not_before` and
  `check`; `human`, `close`, `close-intermediate` and `plan-next` units may not carry it.
  - `not_before` — ISO-8601 time with an offset; the unit is not dispatched earlier.
  - `check` — a name from `wait_checks:` in `.specfuse/verification.yml`; exit 0
    satisfies the wait. With `not_before`, the check starts at `not_before`.
  - `every` — minutes between check runs; integer ≥ 1, default 15, only with `check`.
  - `give_up_after` — duration, default `7d`, counted from when the unit was first
    parked (`waiting_since`). Past it the unit becomes `blocked_human`.

  A unit whose dependencies are done and whose wait is unsatisfied is `waiting`: not
  done, not a human block. The driver resumes it (back to `pending`, dispatched in the
  same run) when the wait is over; nobody re-arms it. When only `waiting` units remain,
  the driver sleeps until the next tick if it is within `--wait-limit` (default `60m`;
  `0` never sleeps), else exits with return code 4 (`EXIT_WAITING`) and STATUS.json
  names what is awaited and `resume_at`. Example split: a `human` "release" unit, then
  a `waiting` "soak, collect the evidence" unit with `not_before` or a named `check`.
- `max_attempts` — OPTIONAL. Attempt ceiling for this unit, overriding the
  project default and the built-in 3. Below 1, non-integer, or `true` is an error.
- `iterate_on_failure` — OPTIONAL, default false. Opt in only when the oracle is
  a convergent whole-tree validator emitting a `FINDINGS: <n>` line: an attempt
  that lowers findings keeps its tree, one that does not is rolled back, and two
  non-improving attempts escalate `convergence_plateau`.
- `auto_close_disabled` — OPTIONAL. Set `true` on a load-bearing close so the
  auto-close predicate cannot skip it (`.specfuse/rules/close-discipline.md`).
- `human_only` — OPTIONAL, veto-only: the planner's self-flag on a draft it knows
  needs a human. Never grants autonomy, only subtracts it.
- `provenance` — OPTIONAL, veto-only: a string citing the retrospective item or
  `events.jsonl` event that motivated a unit added beyond the plan baseline.
- `open_questions` — lives in `GATE-{N+1}-REVIEW.md` frontmatter, not here. A
  required explicit list; `[]` means nothing blocks, and a **missing field is not
  an empty list** — it parks the feature under `auto`.
- Driver-owned, written at dispatch and outcome time (authors leave them absent):
  `attempts`, `cost_usd`, `input_tokens`, `output_tokens`, `duration_seconds`,
  `cumulative_*`, `re_arm_count`, `re_arm_history`, `folded_through_re_arm`,
  `model`/`effort` as resolved, `gate_set`, `driver_version`, `started_at`,
  `cost_settled_through`.
- `produces_dropped` — driver-owned. Written when a RESULT's `produces_amended:`
  entries are accepted (`defaults.produces_amendable: true`): the paths dropped
  from this unit's recorded `produces:` (`.specfuse/rules/result-contract.md`).
- `covers` — driver-seeded, on a `GATE-NN-CRITERIA.md` entry, not WU frontmatter.
  The path(s) that criterion's oracle actually exercises; absent when no path is
  derivable, in which case the criterion is never carried forward.
- `carried_from_attempt` — driver-owned, on a carried `GATE-NN-CRITERIA.md`
  entry. The attempt number whose run proved the green being carried.
- `invalidated_by` — driver-owned, on a `GATE-NN-CRITERIA.md` entry whose
  carried green was invalidated. Names the path in `covers:` the gate diff
  touched since `proved_at_sha`.

`defaults.carry_forward_narrow_greens` (`verification.yml`, default `true`) —
whether a re-close may carry forward a prior attempt's `narrow` green at all;
see `.specfuse/verification.yml.example` and
`.specfuse/rules/close-discipline.md` §5.

## 3. Work unit types

Nine types share one state machine; type affects only who handles the unit and
what its prompt contains.

Substantive:
- `implementation` — code.
- `qa_authoring` / `qa_execution` / `qa_curation` — test-plan authoring,
  execution, and regression-suite curation.

Performed by a person (FEAT-2026-0085):
- `human` — a step no agent can take: reply on an issue, sign something, click
  through a console, run something interactively. The driver never dispatches
  it; when it is ready the driver prints the operator brief and halts. The
  operator performs the step and marks it `done` with `evidence:`
  (`/unblock-wu <WU-ID> --done --evidence "<what you did>"`), and the run
  resumes; a `done` `human` unit with no `evidence` is a lint ERROR. It has no
  model and no gate set, and needs only Objective, Context, and Acceptance
  criteria. Place it *before* the close that depends on it, so the human step
  is recorded as work rather than softened into the verdict afterwards.

Closing sequence — every gate ends with **one** of three forms:

*Two-WU intermediate* (non-terminal gates — preferred over the legacy four-WU sequence):
- `close-intermediate` — folds retrospective, lessons, and docs into one session:
  writes `RETROSPECTIVE.md`, promotes lessons to `LEARNINGS.md`, and reconciles
  documentation. Paired with the `plan-next` unit that follows.
- `plan-next` — drafts the next gate and writes the human review summary.

*Single-WU terminal* (terminal gate of any feature):
- `close` — collapses all four ceremonies into one session: writes
  `RETROSPECTIVE.md`, promotes lessons to `LEARNINGS.md`, reconciles docs and
  roadmap, and writes the terminal feature-arc verdict. `lint_plan.py` rejects
  this type on any non-terminal gate.

*Legacy four-WU sequence* (accepted by lint but emits WARN; use two-WU or single-WU forms instead):
- `retrospective` — feature-local raw observations for the gate.
- `lessons` — promotes the *generalizable* subset of the retrospective into the
  cross-feature `LEARNINGS.md`.
- `docs` — reconciles documentation and roadmap status with what was built.
- `plan-next` — drafts the next gate and writes the human review summary.

### Deterministic auto-close path (FEAT-2026-0018)

The driver evaluates a deterministic predicate (`gate_eval.py`, predicate=v1) at
every gate boundary — intermediate and terminal — before dispatching any close WU.
The predicate exists to eliminate the human `/arm-gate` round-trip and the
hollow-pass / wiring-race brittleness class on fully on-plan gates; the full close
ceremony (retrospective, lessons, docs) remains valuable precisely when things go
off-plan, and the predicate routes each gate to the right path without AI judgment.
For the full design rationale see `PLAN.md` for FEAT-2026-0018.

**Predicate v1 — a gate auto-closes iff ALL hold:**

1. **No blocked_human in attempt chain** — no WU in this gate has `blocked_human`
   in its lifecycle events (`events.jsonl`) for this run. Re-arm history from
   FEAT-2026-0016, if present, is also inspected — any prior `blocked_human`
   cycle disables auto.
2. **No replan** — no `replan` event in `events.jsonl` for this gate's WUs.
   A replan fires when a unit's next attempt would be its last permitted one
   (the ceiling `resolve_max_attempts` resolves for that unit, not a bare
   count of two) — the driver runs a fresh re-plan session instead of
   retrying the same failing body verbatim. Units with `iterate_on_failure:
   true` are exempt: they fail on purpose against a convergent validator, and
   a replan there would misread deliberate iteration as spinning. Seeing this
   check disable auto-close means a unit was mis-sized at authoring time (see
   `/authoring-work-units` §6), not that anything is broken. A unit that
   still spins out after this automatic re-plan escalates to a human — see
   the escalation brief below for what that escalation tells the operator.
3. **Per-WU cost ≤ 1.5× planned** — every substantive WU's `cost_usd` ≤
   `planned_cost_usd × 1.5`. If `planned_cost_usd` absent: skip this check for
   that WU (graceful degrade — emits a warning reason in the decision but doesn't
   disable auto).
4. **No WU > 2× planned** — even one substantive WU exceeding plan by > 2×
   disables auto regardless of others. Catches estimation drift like
   FEAT-2026-0015/G1-PLAN (3.8× over).
5. **Plan-next ≤ 1.5× planned** — the `plan-next` type WU is held to the same
   1.5× ceiling, enforced separately so plan-next overrun is a visible reason
   in the decision.
6. **Gate total ≤ `cost_budget_usd`** — if `GATE-NN.md` declares a budget, sum
   of all WU `cost_usd` in the gate must be ≤ budget. Absent budget: skip.
7. **No test/lint/security failures in attempt notes** — every substantive WU's
   final attempt's `attempt_outcome` must be `passed`. Earlier attempts may have
   failed (already governed by check 1 if blocked), but the FINAL outcome on
   each WU must be clean.

**The escalation brief (FEAT-2026-0104)** — **every** `blocked_human`
escalation of a work unit, not only the spin-out that follows the automatic
re-plan above, halts with a six-part operator brief
(`.specfuse/rules/operator-escalation.md`'s six parts, in order), printed to
the console and recorded verbatim in the `human_escalation` event's `message`
field in `events.jsonl`. Gate-level halts — a gate budget exceeded, a
pre-existing gate failure, a failing broad run — are excluded: those are keyed
on the feature rather than on one unit, and there is no single unit to brief
about. The escalation `reason` decides
whether the brief's first option is re-planning the remaining gate:
`spinning_detected`, `spinning_signature_repeat`, `convergence_plateau`, and
`replan_unchanged_body` carry it, because for those a wider re-scope is the
remedy; `all_attempts_zero_token`, `deterministic_refusal_repeat`,
`produces_shape_invalid`, `spinning_reproduction_missing`, `prep_halted`, and
`agent_reported_blocked` do not, because re-planning would fix nothing about
that reason's actual cause (`REPLAN_OPTION_SCOPE` in `loop.py` is the single
table both the brief and its tests consult). When it applies, the option is a
recommendation, not an action the driver performs: the brief names
`/unblock-wu` for the operator to run, re-arming the unit(s) so the driver's
own automatic re-plan trigger (check 2 above) becomes reachable again for
each — it resets `attempts`, it does not itself rewrite a body.

**Auto-close terminal** — when the predicate fires on a terminal gate, the driver
writes a stub `RETROSPECTIVE.md`, marks the close WU `status: done` with
`auto_close: true` frontmatter, and fires `fire_terminal_flips` directly. The
close WU's dispatch is skipped. The FEAT-2026-0017 invariant guard
(`assert_terminal_flips_fired`) still runs — the driver calls it after the stub
is written, so the guard exercises the same path regardless of ceremony form.

**Auto-close intermediate (option A)** — on a non-terminal gate that auto-closes,
the `close-intermediate` WU dispatch is skipped (no retrospective session, no
lessons promotion), but `plan-next` still dispatches to author the next gate's
draft work units. The human review-and-arm checkpoint therefore still fires;
auto-close only eliminates the reflective overhead, not the forward-design step.

**Override surfaces** — two escape hatches exist. Pass `--force-full-close
<feature-id>` on the CLI to bypass the predicate for a single gate and run the
full close ceremony regardless of predicate outcome. Alternatively, set
`auto_close_disabled: true` in a feature's `PLAN.md` frontmatter to disable
auto-close permanently for that feature (e.g., for features that are inherently
exploratory and expect off-plan behavior). For a single **substantive close**
— a `close` (or `close-intermediate`) WU whose acceptance criteria assert on the
source tree, reconcile prior gates, or observe runtime behaviour rather than
just writing the retrospective stub — set `auto_close_disabled: true` in **that
WU's** frontmatter. The predicate keys on the implementation WUs' cost and
plan-conformance and cannot see what a close verifies, so a substantive close
must be marked must-run or its verification is silently skipped (#189).

**The verdict is binary** (FEAT-2026-0085) — a close records `met` or
`not_met`, and nothing in between. Across 273 features in 12 repositories, 48%
of verdict-bearing closes ended on one of the two soft-success verdicts this
release retired, and 59 of those were later flipped to `met` by an acceptance
skill with nothing re-run: the hedge had become a polite synonym for "unknown".
A `not_met` close leaves every terminal surface un-flipped (gate
`awaiting_review`, roadmap row `active`, PLAN.md `active`) and must write
`FOLLOW-UPS.md` in the feature folder — one `### `-headed entry per failed
criterion, carrying the criterion verbatim, the evidence (the command run and
its exit code or output line), and the re-run condition that would satisfy it.
`close-m` refuses a `not_met` close whose `FOLLOW-UPS.md` is absent or empty,
pre-squash and via `specfuse lint --closing`.

**What a hedge used to carry now has three honest channels.** Of 101 hedged
features, 42 hedged because a criterion asked the loop to observe production,
16 because a human had to sign or act, and 9 because auto-closed gates had
seeded every criterion into the retrospective as debt the terminal close could
not reconcile. So: a criterion that needs a person is a `type: human` work unit
placed before the close; a criterion that can only be observed in production is
a `## Post-merge checklist` line in `PLAN.md`, never an acceptance criterion;
and work that simply did not get done is `not_met` plus a follow-up entry. See
`.specfuse/rules/close-discipline.md` §2 for the close-time obligations.

### The judge writes the verdict (FEAT-2026-0100)

A binary verdict is only worth what its author's independence is worth, and
until this feature the close wrote its own — the same kind of session that did
the work, reading its own retrospective while deciding whether the work was
done. Every surveyed loop that holds up moves that decision elsewhere, for the
plain reason that models skew positive on their own output.

So on a **terminal** gate the driver dispatches a **judge**: a short, fresh
session (`judge.py`, dispatched from `judge_close` in `loop.py`) that runs
*after* the close's closing-deliverable guards — never judging a structurally
incomplete close — and *before* the driver re-reads `verdict:` for the flips.
Both readings therefore go through the one field every downstream consumer
already reads; the flips, the `FOLLOW-UPS.md` filing, and `gate-status` needed
no change.

**What the judge reads** is evidence and nothing else: the gate's
`## Definition of done`, the `GATE-NN-CRITERIA.md` per-criterion state (via the
shipped `criteria_state` parser), the gate's diff from the gate-start SHA, and
the close's `## Measurements` section. **What it never reads** is the close's
opinion of its own work — any `Verdict` or `Retrospective` section is stripped
out of every evidence string before the prompt is rendered, including when it
arrives inside a diff hunk. A judge that reads "verdict: met — every criterion
holds" before deciding is the same session grading itself with extra steps.

It also reads **the driver's verification runs**: the gate file's `broad_run:`
and `close_suite:` records, each said to cover this tree or not. They are
evidence the judge may reproduce, with one exception (#3851): a record that
covers this exact tree and gate set, is green, and whose recorded
`duration_seconds` is above half the judge's time budget is taken as the
evidence instead of re-run, since re-running it would spend the session the
judge needs for everything else. Its line says how long the run took, a
numbered rule in the prompt names the suite, and the judge lists the criteria
it settles that way on the same `settled_by_driver_record:` line the
driver-oracle rule uses. A red record, one at another tree, or one with no
recorded duration is never taken; neither are the durations the close wrote in
its own `## Measurements`.

**It can lower a verdict and never raise one.** On `not_met` over a close's
`met`, the driver rewrites the close WU's `verdict:`, appends the judge's
per-criterion findings verbatim to `FOLLOW-UPS.md` (appending, never
overwriting the close's own entries), and fires no terminal flips. On `met`
over a close's `not_met` the disagreement is recorded and *not* acted on: a
second opinion must not overrule the session that actually ran the oracles and
found them red. A judge that times out (after 30 minutes), cannot be run,
returns unreadable output or hits a defect in its own path gives no verdict.
The close's verdict is then kept as written, but an unjudged `met` does not
finish the feature: the terminal flips are withheld and the run halts with
`judge_unavailable_terminal` (#3620). The operator either re-arms the close so
the judge runs again, or accepts the close without a judge by setting
`judge_disabled: true` with their own reason and re-arming it. An unjudged
`not_met` needs nothing: it fires no flips anyway.

**The `judged` event** is written for every terminal close, including the ones
where no judge ran, so "the judge never fired" is an auditable record rather
than a silence. It carries the gate number, `close_verdict`, `judge_verdict`,
the `verdict` that stands, `lowered`, `disagreed`, the finding count, the diff
base and its source, the session's usage, and a one-line `reason` on every
path that skipped or failed. Reading `close_verdict` against `judge_verdict`
across features is how the judge itself is evaluated: one that never disagrees
is not reading, and one that is usually wrong needs a better evidence bundle.

**`judge_disabled: true`** in `PLAN.md` frontmatter opts a feature out. It is
for the narrow case where a feature's criteria genuinely cannot be judged from
the evidence above — a criterion whose only proof is something the bundle
cannot carry. It is not an escape hatch for a close expected to be
inconvenient; a criterion a judge cannot evaluate from evidence is usually a
criterion that needs rewriting, a `type: human` WU, or a post-merge checklist
line.

**Answer references on human-only fields (FEAT-LOOP-2026-0268).** Four fields
must hold a person's own words: `re_arm_history[].reason`,
`judge_edit_acknowledged.reason`, a `type: human` unit's `evidence`, and
PLAN.md `judge_disabled_reason`. In an orchestrated feature each can carry a
sibling `answer_ref` naming the orchestrator's recorded answer
(`judge_disabled_reason` uses `judge_disabled_answer_ref`). The reference
matches `INIT-YYYY-NNNN#(needs_human|standing)/<slug>`. The lint resolves it
with `specfuse pm answer show` against `SPECFUSE_ORCH_STATE` and requires the
field text to equal `answer.text` byte for byte; with `SPECFUSE_ORCH_STATE`
unset or no `specfuse` on PATH it prints a `NOTE:` and checks the pattern
only. A field with text and no reference prints a `WARN:`. The rule applies to
`INIT-` features only; any other feature is untouched.

A `standing` reference is accepted only in `re_arm_history[].answer_ref`, and
only when: the authorization covers `re-arm-non-code-failure`; it was recorded
at or before the entry's `timestamp` and not revoked before it; the unit's
last `attempt_outcome` before the entry is `could_not_run` with
`failure_class` `sandbox` or `environment`; and the entry's `failure_evidence`
(`gate`, `command`, `output`, copied by `/unblock-wu` from that
`could_not_run` event) has a non-empty `command` and `output`. Its text is not
compared with the field.

**Unfinished work becomes tracked issues, not prose.** After a `not_met`
close's squash, `file_followup_issues` files one GitHub issue per
`FOLLOW-UPS.md` entry under `specfuse:follow-up`, titled from the entry's
heading text (`[FEAT-2026-0155 follow-up] <heading>`), carrying the entry body
verbatim behind a `<!-- specfuse:followup id=… -->` marker, and writing
`**Tracked as #N.**` back under the heading so the entry is filed once across
every later attempt — an entry that already carries that line, by the driver's
hand or a person's, is skipped; on a `met` close it files the optional
`## Post-merge checklist` section as one `specfuse:post-merge` issue and writes
the same line under that heading in `PLAN.md`. `gh` absent or failing leaves
`FOLLOW-UPS.md` itself as the record — the driver never deletes or rewrites an
entry, it only adds the tracked line — and emits one `followups_recorded` event naming
the `filed` and `unfiled` counts.

**Re-firing the flips out of band** (FEAT-2026-0070) — `fire_terminal_flips`
runs at close-WU-*outcome* time and the driver never re-dispatches a `done`
close WU, so a verdict corrected after the fact needs an entry point.
`specfuse run --recheck-verdict <FEATURE_ID>` re-reads the terminal close WU's
verdict from disk and fires the flips if it now permits them, without
re-dispatching the WU. It **does not write terminal state itself** — it routes
through the one owner. It is a no-op (exit `0`, printing why) when the feature
is already `done` or the verdict on disk does not permit the flips. This is
also the path a migrated legacy close takes; see
[Migrating a hedged close](#migrating-a-hedged-close).

**The row flips from any non-`done` status** (FEAT-2026-0070) — the terminal
roadmap-row flip previously fired only on `active → done`, so an `autonomy: auto`
feature that self-dispatched from a `planned` row stayed `planned` through a
correct close and escalated `roadmap_row_not_done`. Any non-`done` row now flips.

**Terminal state has exactly one writer.** `fire_terminal_flips` in
`specfuse/loop/loop.py` owns the gate → `passed`, roadmap row → `done`, PLAN.md →
`done`, and auto-archive transitions. Every close path — dispatched, auto-closed,
and out-of-band re-check — calls that one function; no skill and no agent writes
those surfaces. Issue #49 exists because two paths once diverged, and
`[FEAT-2026-0023/G1-CLOSE]` is the rule that came out of it: do **not** add a "flip
PLAN.md to done" acceptance criterion to a close WU, and do not let a skill
hand-edit a terminal surface — if a new path needs the flip, give the driver an
entry point and call it.

**Predicate-version transparency** — every `auto_close_decision` event in
`events.jsonl` carries a `predicate_version` field (e.g., `predicate_version:
v1`). Future revisions to the predicate constants increment this version, so
the audit trail for any gate boundary remains interpretable retroactively even
after v2+ revisions ship.

### Per-attempt outcome events (FEAT-2026-0016)

Every dispatched attempt emits exactly one `attempt_outcome` event to
`events.jsonl`. The payload carries a standardized set of fields:
`outcome`, `failure_class`, `failure_signature`, `failure_excerpt`,
`failing_tests`, `cost_usd`, `duration_seconds`, `attempt`, and
`re_arm_count`. For the field-by-field schema see
`.specfuse/features/FEAT-LOOP-2026-0016-attempt-outcome-rearm-contract/PLAN.md`
§ "Event payload shape — `attempt_outcome` v1". The full payload is
not restated here (one fact, one home).

`failing_tests` is the sorted, de-duplicated list of failing test ids
`extract_failing_tests` recognised in the gate report (empty when no
runner-recognised per-test id was found); for `failure_class: tests`,
`detect_spinning_signature_repeat` treats two non-empty `failing_tests`
sets as the same failure iff they are equal as sets, ahead of the
`(failure_class, failure_signature)` comparison (FEAT-2026-0116).

`outcome` taxonomy, as `loop.py` actually emits it — seventeen values,
bound to the emitter by `tests/test_attempt_outcome_contract.py`:

| outcome | meaning |
|---|---|
| `passed` | verify + all driver-side guards clean |
| `failed` | a verification gate failed |
| `blocked` | the agent reported `status: blocked` |
| `prep_halted` | a declared `prep`/`oracles` set halted before dispatch — no session spawned (FEAT-2026-0057/T04) |
| `zero_token_skip` | the session produced no tokens; nothing ran |
| `files_changed_mismatch` | RESULT declared paths that show no diff |
| `closing_deliverable_missing` | a closing-WU guard refused (see `close-discipline.md` §4) |
| `deliverable_missing` | a declared `produces:` path is absent; refused before verification unless `defaults.fail_fast_deliverables: false` |
| `no_deliverable_files` | the squash names only the WU file / events; refused before verification unless `defaults.fail_fast_deliverables: false` |
| `produces_not_in_diff` | `produces:` path exists but is not in the squash, and the RESULT's `produces_unchanged:` did not justify it; refused before verification unless `defaults.fail_fast_deliverables: false` |
| `squash_commit_failed` | `git commit` for the squash was rejected |
| `smoke_import_failed` | a declared smoke-import line failed post-squash |
| `parallel_apply_conflict` | a parallel session's diff did not apply to the moved `HEAD`; its cost is recorded, no attempt is consumed, and the same attempt is dispatched serially, so that attempt emits a second, ordinary outcome (FEAT-LOOP-2026-0105) |
| `could_not_run` | a verification gate failed and its output matched an environment marker (`failure_class` `sandbox`); the attempt is given back, not charged, the unit becomes `blocked_human`, and the run halts with `human_escalation` reason `could_not_run`; the event carries `gate`, `command`, `marker` and `output` (FEAT-LOOP-2026-0267) |
| `unplanned_contract_change` | a `light` terminal close's retrospective names an unplanned, unacknowledged consumer-visible contract change; the close's squash is discarded, the attempt is given back, not charged, the unit becomes `blocked_human`, and the run halts with `human_escalation` reason `unplanned_contract_change`; the event carries the session's usage and `changes` (FEAT-LOOP-2026-0272, #3990) |
| `undeclared_driver_edit` | in an unpinned run, a parallel session edited a driver module (`specfuse/loop/`) its unit does not declare in `produces:`; its squash is rolled back and its work kept at `refs/specfuse/attempts/<WU-ID>/1`, no attempt is consumed, the rest of the batch is judged, and the run halts before the next dispatch; later runs keep the unit out of any batch, so its retry is serial (#3673) |
| `learnings_not_staged` | a closing WU under `autonomy_default: auto` touched `.specfuse/LEARNINGS.md` directly instead of staging to `LEARNINGS-pending.md` (FEAT-2026-0053/T09) |

Extending it is a breaking change for every consumer below and requires a
deliberate versioning decision — **and an update here in the same commit.**
Five of the values above shipped without that step, and the drift was
found only when someone mined the corpus (#270).

**Timings (FEAT-LOOP-2026-0250).** `attempt_outcome` carries `agent_seconds`
(the dispatched session) and `verify_seconds` (the gate set); their sum is at
most `duration_seconds`. An attempt that stopped before verification, such as
a `blocked` one, records `verify_seconds: 0`. Events written before this
feature lack both fields, and `specfuse stats` reports them as `not recorded`,
never as zero.

**Partly read usage (FEAT-LOOP-2026-0271).** An `attempt_outcome` whose
session usage could not be read in full carries `usage_partial: true` and a
`usage_partial_reason`. Both keys are absent otherwise, including with cost
tracking off.

`usage_partial_reason` is one of:

- `no_envelope`: cost tracking is on and no usage was parsed from the
  session's output. The spend is unknown; no cost or tokens are recorded.
- `no_total_cost`: the JSON envelope has no numeric `total_cost_usd`. The
  spend is unknown; no cost is recorded.
- `tokens_not_running_total`: `modelUsage` `outputTokens`, summed across
  models, exceed twice `usage.output_tokens`. The token counts are low;
  `cost_usd` stands.

`specfuse stats` leaves `no_envelope` and `no_total_cost` attempts out of the
passing-cost figures and the waste sum, and counts them per unit type as
`cost_unread`. The marker blocks nothing. The judge session's usage and the
agent's own sessions (`specfuse/agent/invoke.py`) are not marked.

Each gate a run executes also emits one `gate_result` event, payload
`attempt`, `gate`, `ok`, `skipped`, `duration_seconds`, `phase`. `phase` is one
of three values: `attempt` (the per-attempt verify, `feature_oracle` included;
`attempt` is the attempt number), `baseline` (the baseline probe) and `broad`
(the once-per-gate broad run); the last two carry `attempt: null`. A gate
skipped because a dependency failed records `ok: false`, `skipped: true`,
`duration_seconds: 0`. A broad run skipped because the tree is unchanged emits
none. Attempt-phase events are buffered in memory and flushed with the
attempt's `attempt_outcome`, so an attempt killed before its outcome is
recorded loses its `gate_result` events too; stats undercount such attempts.

`failure_class` taxonomy is **locked at v1**: `tests | lint |
security | coverage | symbol_existence | bandit | other | null`.
`failure_class: other` is the explicit catch-all for paths not yet
classified; `null` means the outcome was `passed` (no failure).

**Where the diagnostic lives depends on the outcome.** This is the part that
misleads readers of the "standardized set" above: `failure_class` /
`failure_excerpt` are not populated on every non-`passed` outcome, and a
consumer that queries only those concludes the record is empty when it is not.

| outcome | carries its reason in |
|---|---|
| `failed`, `files_changed_mismatch`, `produces_not_in_diff` | `failure_class` + `failure_signature` + `failure_excerpt` |
| `blocked` | **`agent_blocked_reason`** (plus a sibling `human_escalation` event) |
| `prep_halted` | **`halt_class`** + **`summary`** (plus a sibling `human_escalation` event) |
| `closing_deliverable_missing`, `no_deliverable_files`, `deliverable_missing`, `squash_commit_failed`, `learnings_not_staged` | **`summary`** |
| `files_changed_mismatch` (pre-0.3.23) | **`unchanged_paths`** only — `failure_*` was added by #182 |
| `zero_token_skip` | nothing, correctly — no attempt ran |
| `parallel_apply_conflict` | nothing beyond the outcome name and the session's usage |
| `could_not_run` | `gate`, `command`, `marker`, `output` |
| `unplanned_contract_change` | `changes` (the unplanned changes, as the sibling `human_escalation` names them) |
| `undeclared_driver_edit` | `driver_paths` (the undeclared driver paths), `saved_ref`, `summary` |

**Read every field in that table before concluding a record is undiagnosable.**
A cross-repo audit reported three separate "missing diagnostic" findings that
were all query errors against this contract, none of which existed (#270).

**Presence refusals run before verification (FEAT-LOOP-2026-0251).**
`produces_not_in_diff`, `deliverable_missing` and `no_deliverable_files` judge
only the attempt's diff against `produces:`, so the driver decides them before
any verification gate runs, and a refused attempt pays for no gate. Setting
`defaults.fail_fast_deliverables: false` in `verification.yml` restores the old
order, in which they run only after verification passes. What is refused does
not change, only when. The retry note for these refusals also lists the paths
the attempt did change. `specfuse lint` warns before arming when a unit's body
never mentions a `produces:` path (full path, file name or parent directory).
A deliverable refusal takes precedence over every check that runs after the
agent session: on an attempt that also fails a gate, `files_changed_mismatch`,
the smoke-import guard, the blocked-verdict guard or a closing-deliverable
guard, only the deliverable refusal is recorded, and the other check runs on a
later attempt. Because the early refusal follows `retain_on_guard_refusal`, such
an attempt keeps its tree by default where the smoke-import and
closing-deliverable refusals would have reset it.

**Could not run (FEAT-LOOP-2026-0267).** A gate that fails because the
session's environment refused something it needs is not the code's fault, so
the driver does not charge the attempt or blame the branch. Two failure
classes carry that meaning: `sandbox` (the sandbox refused an operation) and
`environment` (something outside the code was unreachable). The built-in marker
catalogue, matched only against the output of a gate that already failed, is:
`listen EPERM`, a `bind`/`mkdir`/`mktemp` line with `Operation not permitted`
or `EACCES` (`sandbox`); a refused connection to `localhost`, `127.0.0.1` or
`::1`, `ECONNREFUSED`, and `Cannot connect to the Docker daemon`
(`environment`). A passing gate is never reclassified, and no retry runs. The
unit becomes `blocked_human` and the run halts with `human_escalation` reason
`could_not_run`. A close lists a gate that could not run under
"What the loop did NOT verify"; it is never `met_locally`.

`defaults.environment_markers` in `verification.yml` adds project markers: a
list of `{pattern, class}` entries, where `pattern` is a regular expression
and `class` is `sandbox` or `environment`. Project markers are tried before
the built-in catalogue. An entry that is not a mapping, has no pattern, has a
pattern that does not compile, or has any other class is a configuration
error.

**Retain-and-repair (FEAT-2026-0103).** `files_changed_mismatch`,
`produces_not_in_diff`, `deliverable_missing`, and `no_deliverable_files` —
the guard-refusal outcomes — record `tree_retained: true` in `extras` by
default: the driver uncommits the squash but leaves the working tree exactly
as the refused attempt left it, so the next attempt repairs in place instead
of re-authoring from scratch. Controlled by `defaults.retain_on_guard_refusal`
in `verification.yml` (default `true`; set `false` to restore the pre-0.18
discard-and-restart behaviour) — see `specfuse/loop/data/verification.yml.example`
for the four covered outcomes and the exact default. A `passed` outcome may
separately carry `auto_repaired_files_changed` in `extras`: the list of
declared-but-unchanged `files_changed` paths the driver dropped on the
WU's behalf rather than failing the attempt over.

**Dispatch without the skills index (#3423).** A dispatched session runs
`claude -p --disable-slash-commands` by default: a work unit invokes no
skill, and the project's skills index (34 skills, 1,534 words of descriptions
in the loop repository) is fixed context carried in every turn's cache read.
`defaults.dispatch_skills: true` in `verification.yml` restores the index for
a project whose units do call `/skill-name` in-session.

**The post-merge checklist travels with the archive (#3424).** A `met`
terminal close no longer files PLAN.md's `## Post-merge checklist` as a
`specfuse:post-merge` issue (ten filed across two repositories, eight never
actioned); `auto_archive_feature` appends it under the feature's archived
detail section in `roadmap-archive.md`. `defaults.post_merge_issue: true` in
`verification.yml` restores the issue.

**A RESULT may amend the plan, never add to it (FEAT-2026-0114).** A session's
`produces_amended:` entry claims a planned `produces:` path the solution did
not need; `defaults.produces_amendable: true` in `verification.yml` lets the
driver accept it, dropping the path into `produces_dropped` on the unit.
Default `false` — an unrecognized amendment is judged as an unjustified
unchanged deliverable (`.specfuse/rules/result-contract.md`).

**A block may name its own fix (FEAT-2026-0115).** A `blocked` RESULT's
`blocked_next:` names a drafted fix unit; once the arm checks clear, the
driver inserts it ahead of the blocked unit and emits `fix_unit_inserted` to
`events.jsonl` on re-arm. `defaults.fix_unit_insertion: true` in
`verification.yml` gates the feature accepting one at all;
`defaults.max_fix_units_per_unit: 2` caps insertions per blocked unit.

**Closing sessions run on sonnet (#3425).** `close`, `close-intermediate`
and `plan-next` default to `sonnet` at effort `high`, the same model as the
judge that checks them (lower-only, about $0.46 per close). Opus was 56% of
all spend while implementation ran on sonnet. A unit's own
`model:` still overrides the default, and every `judged` event carries
`close_model` so judge agreement can be read per close model.

Retention interacts with spinning detection, not around it:
`detect_deterministic_refusal_repeat` (#1415) escalates a WU to
`blocked_human` when two consecutive attempts emit an identical refusal
summary over an identical touched-paths set. A retained tree that the repair
attempt leaves untouched reproduces exactly that signature on its next
refusal, so a session that ignores the retained-tree brief still escalates
after two refusals rather than grinding to the attempt ceiling — retention
does not weaken the spinning guard, it feeds it a cleaner signal.

Consumers that read `attempt_outcome` events (the auto-close
predicate, `/gate-status`, the spinning-detector hook, close-ceremony
cost analysis) treat the `outcome` and `failure_class` values as an
enum — new values are a breaking change.

### Re-arm WU frontmatter additions (FEAT-2026-0016)

When a WU is re-armed from `blocked_human` back to `pending`, six
cumulative audit fields track cross-attempt state:
`re_arm_count`, `re_arm_history`, `cumulative_cost_usd`,
`cumulative_duration_seconds`, `cumulative_input_tokens`,
`cumulative_output_tokens`. For the field-level spec (initialization
values, write ownership, append semantics) see
`.specfuse/templates/WU.template.md` frontmatter notes. The driver
maintains the cumulative fields; `/unblock-wu` runs
`python3 -m specfuse.loop.rearm` (`specfuse rearm`), which writes the
`re_arm_history` entry in one frontmatter write, reopens the gate and prints
the resume command; `/gate-status` surfaces `re_arm_count` prominently on any WU
where it is > 0.

**What `task_completed` records (FEAT-LOOP-2026-0271).**

| field | meaning |
|---|---|
| `cost_usd` | every attempt of the current re-arm cycle, recovered ones included |
| `cumulative_cost_usd` | prior cycles (the frontmatter's `cumulative_cost_usd`) plus `cost_usd` |
| `last_attempt_cost_usd` | the final attempt's own cost |
| `recovered_cost_usd` | the cost of the recovered attempts; 0.0 when none |
| `recovered_attempts` | one `{timestamp, attempt, outcome, cost_usd}` per recovered attempt; empty when none |

`attempts`, `attempts_usage` and `attempts_lifetime` still count only the
attempts of the driver process that completed the unit.

**Recovery of a dead process's attempts.** A driver process can end after it
flushed an `attempt_outcome` and before the unit's cost was written. At the
next dispatch, after the re-arm fold, the driver starts the unit's usage from
what is settled plus what is not, and prints how many attempts it recovered.

- *Settled* is the unit's frontmatter `cost_usd`, token counts and
  `duration_seconds`. They are carried only when `cost_settled_through` exists.
  The driver stamps that field each time it writes the unit's cost, also when
  there is no cost to write.
- *Unsettled* is every `attempt_outcome` for the unit that is later than the
  latest of `cost_settled_through`, its latest `task_completed` and its latest
  `re_arm_dispatched`. With none of the three, every attempt counts.

Seeding writes nothing, so any number of restarts before the unit settles
count each flushed attempt once. The recovered figures reach frontmatter
`cost_usd`, the token counts and `duration_seconds`.

Known limits:

- An attempt killed before its `attempt_outcome` was flushed leaves no record
  and cannot be recovered.
- A gate revert that removes events removes their cost.
- History is not re-priced.
- Dead attempts followed by a block that writes no cost (a pre-dispatch
  refusal) and then a re-arm fall behind the `re_arm_dispatched` floor and are
  not recovered.

## 4. The five-section work-unit contract

Every dispatchable WU prompt has these five mandatory sections (a sixth,
`Objective`, is recommended but not enforced):

- **Context** — what this is part of, the correlation ID, the grounding specs/files.
- **Acceptance criteria** — explicit, machine-checkable statements of done.
- **Do not touch** — generated dirs, other units' files, secrets, branch
  protection, `.git/`.
- **Verification** — the exact gate commands that must pass.
- **Escalation triggers** — conditions under which to stop and report `blocked`
  rather than push through.

This is the same five-section contract as the orchestrator's work-unit issue
body (architecture §8). Pattern enforcement (TDD order, a required structure)
belongs in the WU prompt and the shared rules, **not** in finer WU granularity.

## 5. Verification is the exit oracle

The executing session's self-report is **advisory**. The driver (loop) or the
branch-protection gate (orchestrator) re-runs the unit's verification and *that*
decides done. For `implementation` units the gates mirror branch protection:
tests pass, coverage ≥ threshold, zero warnings, lint clean, security scan clean.
A unit that passes its own checks but would fail the real gate has done the wrong
thing. Keep the loop's `verification.yml` `code` set in lock-step with branch
protection wherever both exist.

**Parallel and cached gates (FEAT-LOOP-2026-0253).** Both are off by default.
With `defaults.max_parallel` above 1 in `verification.yml`, gates of one set run
concurrently, each only after every gate it `needs` has passed, and results keep
the set's order. A gate declaring `inputs:` (git pathspec globs) may, in the
per-attempt verify only, reuse its earlier `PASS`, reported `PASS (cached)`, when
its command and the matching files are unchanged. The cache never serves the
once-per-gate broad run, the baseline probe, the `feature_oracle` or a gate
another gate `needs`, so no gate-level or terminal verdict rests on a reused
result. A bad value for either key is a `CONFIGURATION ERROR` before any gate
runs.

### 5.1 Operator scripts are software, not docs

A unit that ships an **executable artifact for human operators** — a committed
`.sh` script, an installer helper, a runbook whose body is a sequence an operator
copy-pastes — is not exercised by a default `code` gate set: no unit test, no
syntax check, nothing that catches the quirks shell ships with on a fresh
workstation. The unit passes on "the file exists with these sections" and the
operator finds the bugs against real systems, post-merge.

Such a unit's acceptance criteria must include all three, each phrased so a gate
can check it mechanically:

1. **`shellcheck <script>` produces zero warnings**, or every
   `# shellcheck disable=SCxxxx` carries an inline justification naming the reason.
2. **`bash -n <script>` parses clean** — catches typos and unterminated
   constructs a shellcheck pass skips when it cannot parse.
3. **At least one bats-core test against the happy path**, with every external
   command (`az`, `kubectl`, `curl`, `gh`, `terraform`, …) replaced by a
   PATH-shimmed stub. The stubs assert the call shape; the test asserts exit code
   and observable output. The happy path alone catches the lifecycle bugs
   (trap-revoke ordering, `set -e` silent abort, premature exit); error-branch
   coverage is a bonus, not a requirement.

Name the corresponding gate command in the unit's Verification section — usually
a `code` gate entry like `bash -n scripts/<name>.sh && shellcheck
scripts/<name>.sh && bats tests/<name>.bats`. If `verification.yml` declares no
bats gate yet, adding one is the hygiene precursor.

The rule fires on the presence of a committed executable, not on the unit's type:
a markdown-only runbook, a Terraform module, a Helm chart, or a config file is
out of scope.

> **Provenance.** An Argo CD session shipped two ~500-LoC bootstrap scripts as
> docs artifacts; post-merge the operator spent ~3.5hr over 10 patches on
> portability (`${VAR,,}` does not work on stock macOS bash 3.2), lifecycle
> (trap-revoke fired before the revoke was needed, a KV read aborted silently
> under `set -e`), and surface (`az ad sp create` raced with re-runs).
> `shellcheck` flags the portability issue statically; one bats happy-path test
> with `az` stubbed catches the rest. ~15min per script at authoring time.

## 6. The gate cycle

For each gate, in order:

1. **Plan.** The current gate's WUs are detailed (the first gate by the human/PM
   at feature planning; every later gate by the prior gate's `plan-next`).
2. **Execute.** The driver/PM walks the gate's ready WUs (dependencies met),
   dispatches each as a **fresh** session, verifies, and commits one squashed
   commit per unit. A failed gate is retried with a fresh session carrying the
   failure evidence, up to three attempts (the spinning threshold), then
   escalated for human attention.
3. **Close.** The closing sequence runs as the gate's last units. Three forms:
   - **Two-WU intermediate** (non-terminal gate): `close-intermediate` (folds
     retrospective + lessons + docs into one session) then `plan-next` (drafts the
     next gate and writes the human review summary).
   - **Single-WU terminal** (terminal gate): a single `close` WU collapses all
     four ceremonies; no forward-design `plan-next` is needed when there is no
     next gate.
   - **Legacy four-WU** (emits WARN): `retrospective → lessons → docs →
     plan-next` in fixed order.
4. **Review and arm.** The cycle stops for the human, who reviews the next gate's
   draft (guided by the review summary), edits or accepts it, arms the accepted
   units, and signals approval. Then the cycle repeats for the next gate.

The final gate has no next gate to plan; `plan-next` instead signals feature
completion.

**Parallel sessions (FEAT-LOOP-2026-0105).** Off by default. With
`defaults.max_parallel_sessions` above 1 in `verification.yml` (distinct from
`defaults.max_parallel`, which parallelizes verification gates), the driver may
run several agent sessions at once. Only sessions are concurrent; judging stays
serial.

- **Batches.** From the ready units the driver forms a batch and starts each
  member's first attempt at once, at most `max_parallel_sessions` running at a
  time; the setting does not cap the batch's size. Each member gets its own
  detached worktree of the same `HEAD`, where its pre-dispatch steps run. A
  member whose `prep` halts leaves the batch and is reached serially. Fewer than
  two members is not a batch, and no session runs ahead. The driver then walks
  the units in plan order: it waits for a member's session, applies its diff to
  the main tree, and parses, verifies and squashes it as in a serial run.
  Retries, and units outside the batch, run serially in the main tree, after the
  batch's sessions have finished.
- **Eligibility.** Checked in plan order: (1) the type is `implementation` or
  `qa_*`; (2) no earlier member lists one of the unit's `produces:` paths;
  (3) no `produces:` path is on the driver's own importable surface; (4) when the
  gate declares a budget, the unit declares `planned_cost_usd` and the unspent
  budget covers it plus the earlier members' planned costs. A unit that fails is
  left out; a later unit can still join.
- **Halts.** When a member blocks or escalates, the driver still judges the
  other members, then halts. The budget brake never stops a running batch: it
  stops the next batch from starting, and holds back units outside the batch.
- **Conflict fallback.** A member's diff that will not apply is discarded. The
  session's cost is recorded in an `attempt_outcome` with outcome
  `parallel_apply_conflict`, and the unit is re-dispatched serially as the same
  attempt, so no attempt is consumed.
- **Worktrees.** They live outside the working tree, under
  `$(git rev-parse --git-common-dir)/specfuse-sessions/<run-id>/<unit>`, and are
  removed when the batch ends. If the run is interrupted or fails with members
  unjudged, the driver stops their sessions, tries to save each one's changes
  under `refs/specfuse/attempts/<WU-ID>/1`, and removes the worktrees. A later
  run removes any that a dead run left behind.
- **Events.** `parallel_batch` records the `members` and the `excluded` units,
  each with the rule it failed (`type`, `shared_produces`, `driver_surface` or
  `budget`). `parallel_batch_finished`, written once every member is judged,
  records `members`, their `outcomes`, `wall_seconds` and
  `sum_session_seconds`.

### Ceremony proportionality

Closing ceremony cost should scale with feature size. A feature whose
**planned substantive** WU count (types `implementation`, `qa_authoring`,
`qa_execution`, `qa_curation`) is **≤ 12** drafts as a **single gate** with
a **single terminal `close` WU** — no `close-intermediate`, no `plan-next`.
This is the proportional shape: small features do not pay multi-WU closing
overhead sized for large ones.

**Planned count is the key.** The threshold is evaluated against the WUs
declared at planning time, not the WUs that actually ran. A feature whose
scope is revised mid-execution is an off-plan feature by definition.

**Off-plan safety net.** The decision rule is authoring-layer only. A
single-gate feature whose gate goes off-plan (blocked WU, replan event,
cost overrun) still receives the full close ceremony via the `gate_eval`
auto-close predicate (§3 "Deterministic auto-close path"): the predicate
disables auto-close and the driver dispatches the closing WU as a normal
reflective session. Ceremony proportionality trades reflection only on
features that stay small **and** on-plan. The `gate_eval.py` predicate is
the safety net; this rule does not replace it.

The line moved from 8 to 12 on 2026-09-26 (#3426): post-review features
average 10.7 substantive units, every extra gate costs a `plan-next` plus a
`close-intermediate` and an `awaiting_review` wait, and the arm predicate
would have armed only 18 of 74 gate boundaries it evaluated — the wait was a
human redraft, not a review. A feature goes multi-gate when a human decision
sits between its gates, not because it is large.

**Reflective prose is conditional too (FEAT-2026-0106).** The roadmap once
asked for a retrospective "only on `not_met` or on request" — superseded,
for an ordering reason: the close writes `RETROSPECTIVE.md` before the judge
produces a verdict, so there is nothing to condition on at write time. The
close instead keys its reflective sections (`## Cost analysis`,
`### Failure-class breakdown`) on the same off-plan signal named above
(blocked WU, replan event, cost overrun) rather than on the verdict. Every
other closing obligation — measurements above all, since the judge's evidence
bundle depends on them regardless of how the gate went — stays unconditional;
see [`close-discipline.md`](../.specfuse/rules/close-discipline.md) §1a for
which is which.

The canonical threshold is **8** (stated here, in `docs/methodology.md`;
referenced, not re-defined, in `.specfuse/skills/draft-feature/SKILL.md`).

### Fresh context per dispatch

Each WU is executed by a new session. All durable state lives in the PLAN, the
GATE/WU files, git history, the event log, and per-unit failure notes — never in
a context window. This is the Ralph property, kept at work-unit granularity
because units are sized to land in one pass.

## 7. plan-next and the review summary

`plan-next` is forward design — the one act in the cycle that is not synthesis
against a log — and takes the strongest model. It reads the gate retrospective
and the cross-feature `LEARNINGS.md`, drafts the next gate's WUs, and may revise
*not-yet-reached* gates (split/merge/re-scope), surfacing any such change loudly
in the review summary. It never touches a gate already passed.

It **drafts but never arms.** Arming — accepting the drafted units so they
execute — is the human's act (or, under automatic mode, a mechanically-gated
auto-arm; see §9). This preserves the highest-leverage human checkpoint: catching
a misframed gate before it becomes merged code.

The review summary is weighted toward **doubt**, not completeness: decisions and
their rationale, an explicit "if you check only three things, check these" list,
a roadmap-anchor check (with a loud flag if the goal itself seems to be drifting),
and open questions — each mapped to the draft WU it affects. The summary is
advisory and owns no state.

**The oracle-progression obligation.** `plan-next` also drafts the next gate's
`feature_oracle`, and its review summary must state how the drafted oracle
advances the prior gate's oracle — in prose, as a judgment call, not as a
lint rule. Nothing can decide mechanically whether one shell command is a
"stronger" proof than another, so this is the one place an
unenforceable-but-important question belongs: the summary is already weighted
toward doubt and already carries the roadmap-anchor check above it
(FEAT-2026-0101).

## 8. LEARNINGS — the cross-feature feedback loop

`LEARNINGS.md` is an append-only, cross-feature log of durable, reusable rules
distilled by each gate's `lessons` unit. It is read at planning time so each
plan is better than the last. Feature-specific observations stay in that
feature's `RETROSPECTIVE.md`; only rules that would change how a *future* WU is
written or executed graduate to `LEARNINGS.md`. This is the human-scale analogue
of the Ralph loop feeding errors back into the prompt.

### The binding-block word budget (FEAT-2026-0111)

The `.claude/CLAUDE.md` "Specfuse binding rules" block — every `@`-referenced
file a dispatched work-unit session is held to — is capped at 2,500 words
(`BINDING_BLOCK_WORD_CAP` in `specfuse/loop/loop.py`), enforced by
`check_binding_block_budget`. Every rule added to that block, including a
project-authored entry under `.specfuse/rules-local/`, is counted against this
one shared cap; a project adding a local rule spends the same allowance the
loop's own rules already draw from.

`.specfuse/rules-local/learnings-distilled.md` — the LEARNINGS-derived
distillate wired into the block — carries its own 500-word sub-budget
(`LEARNINGS_DISTILLED_WORD_CAP`) inside the 2,500-word total. `score_learnings_entries`
ranks candidate entries and a human accept step (`apply_distilled_decisions`)
cuts the accepted set to that 500-word sub-budget, not to an entry count.

The ranking's `reach` field — the count of other feature files that cite an
entry — is **a tiebreaker with an age bias, not a ranking signal**: it counts
citations in planning documents, and planning agents cite what they have
already read in `LEARNINGS.md`, so visibility inflates its own count, and it
favors older entries that have had more features' worth of planning sessions
in which to be cited. Neither `reach` nor `cost_usd` measures whether a rule
actually improves a session's work — that is a judgment the accept step still
has to make by reading the entry, not a property either weight computes.

## 9. Autonomy

Three levels — `auto`, `review`, `supervised` — set once as a feature default
in `PLAN.md` frontmatter (`autonomy_default`). No consumer reads a per-gate
autonomy field: the per-gate, tightening-only override described in earlier
drafts of this section is designed but **unbuilt**. Likewise `review` and
`supervised` are, today, the same behavior — every consumer branches only on
`== "auto"`; the three-way distinction is a name, not yet a mechanism.

At every gate close the driver evaluates `evaluate_arm_predicate` (see
`specfuse/loop/arm_eval.py`) and emits its verdict as an `arm_predicate_evaluated`
event, regardless of autonomy level. Under `review` and `supervised` that
verdict is recorded and nothing acts on it — the gate always halts
`awaiting_review` for a human. Under `auto`, the verdict is acted on at exactly
one flip site in `loop.py`: if the predicate's `would_arm` is `True`, the same
bookkeeping commit that would otherwise just mark the gate `awaiting_review`
instead also flips every next-gate WU `draft` -> `pending` and the just-closed
gate `awaiting_review` -> `passed`, logging a `gate_auto_armed` event. If
`would_arm` is `False`, `auto` takes the same halt-for-human path as the other
two levels — nothing in the predicate distinguishes an `auto` feature from a
`review` one except whether the verdict is consulted.

The predicate itself is eight named stop classes (`budget_projection`,
`judge_editing`, `decision_class_paths`, `retroactive_edits`, `drift_caps`,
`missing_provenance`, `open_questions_human_only`, `plan_next_lint`), each
returning `fired` / `clean` / `not_evaluable`; `would_arm` is `True` only if
none fired. Three of the eight — `missing_provenance`, `open_questions_human_only`,
`plan_next_lint` — are veto channels fed by model-authored output; the rest
are mechanical counters, path checks, and hardcoded caps. The full per-class
meaning is T11's stop-class reference, not restated here.

Escalation overrides autonomy by control flow, not by a checked condition: the
two escalation flip sites (`blocked_human` after `MAX_ATTEMPTS`, and the
dry-run/blocked early returns) return before the arm branch in `loop.py` is
ever reached, so an escalated gate cannot be armed regardless of
`autonomy_default` — there is no autonomy check to forget. Given that, the
human checkpoints on an `auto` feature are exactly: any escalation during the
gate, the PR review, and the merge. Auto-arm advances a feature toward the
*next* gate's execution; it never auto-merges — the merge gate stays human
until the QA loop is trusted.

**`auto` is the recommended default (FEAT-2026-0100).** `PLAN.template.md`
carries `autonomy_default: auto`, and `/draft-feature` recommends it unless
the feature gives a reason to tighten. The reason it can be recommended is the
judge in §3, not a change to the mechanism above: **the arm predicate is
untouched** — the same eight stop classes, the same `would_arm`, the same
single flip site. What changed is what an armed gate is armed *on*. Before the
judge, an `auto` feature let the session that did the work write the verdict
that advanced the feature; now a fresh evaluator that never sees that session's
prose writes it, and can only lower it. The `judge_editing` stop class vetoes
arming a successor gate whose drafted units would edit a judge surface. The
terminal gate has no successor, so a separate check covers it: when a done
substantive unit of the last gate declares a judge-surface path, the driver
halts before the close, at every autonomy level, and the operator clears the
stop by writing `judge_edit_acknowledged` on the close unit and running
`/unblock-wu`. `review` adds no terminal checkpoint; choose it only when a
wrong arm is expensive to undo.

Tighten to `review` when the judge cannot do its job — a feature whose criteria
are not judgeable from the evidence bundle (see `judge_disabled` in §3), or one
whose blast radius makes a wrong arm expensive to undo. That is a decision to
make deliberately, per feature, with a reason recorded; it is no longer the
posture every feature starts from by default.

An auto-arm is exactly one commit. Before that commit is written, the driver
tags the pre-arm `HEAD` as `pre-arm/<feature-id>/gate-<N>`, so an arm crash
leaves the repository in exactly one of two recoverable states — armed, or not
armed — never a partial third. See `docs/dev/auto-arm-recovery.md` for the
recovery procedure; that concept lives here, the procedure lives there.

An `auto` feature also produces two artifacts a `review` feature does not:
`FEATURE-REVIEW.md` (the closing-gate review a human would otherwise have
written by hand) and `LEARNINGS-pending.md` (staged LEARNINGS entries held for
human promotion instead of landing directly). See T12's migration guide for
when and how these get created.

## 10. The two execution surfaces

| Concern        | Loop (single-repo)                  | Orchestrator (multi-repo)              |
|----------------|-------------------------------------|----------------------------------------|
| State backend  | WU / GATE file frontmatter          | GitHub issue labels + feature registry |
| Dispatch       | driver shells out (`claude -p`)     | inbox files + polling loop             |
| Branch / merge | one branch, squash per WU            | branch + PR per task, merge watcher    |
| Spec front-end | one of: **none** (task graph authored directly), **consumed** (specs authored upstream, the loop implements against a handoff manifest), or **authored** (the spec tree is the deliverable — work units author spec files) | spec-first (specs agent + codegen), from a dossier **or** from an upstream handoff manifest |

The loop's spec front-end is three-valued because a repository whose entire
deliverable **is** the spec tree fits neither of the two values this row
carried before (#3407): it is not "optional", and the task graph is not
"authored directly" — the work units author spec files. One consumer carried
that third case in about forty lines of project `CLAUDE.md` because the row
could not express it. In the **authored** mode the work-unit contract picks up
two constraints that do not apply to code units — see
`authoring-work-units` §6 (the whole tree validates) and §12 (a structural
assertion substitutes for the red test).

Everything above those rows — the unit hierarchy, ownership split, WU contract,
verification-as-oracle, the gate cycle, plan-next, LEARNINGS, and autonomy — is
shared and means the same thing on both surfaces.

## Migrating a hedged close

FEAT-2026-0085 retired the two soft-success verdicts, `met_locally` and
`partially_met`. They stay **readable**: 42 closes across the corpus are
`status: done` carrying one, `load_wu` and `recheck_terminal_verdict` parse
them rather than crash, and `lint_plan` validates `verdict` only on a non-`done`
close — so a standing hedged close reports no new error and needs no urgent
action. They are not **writable**: `assert_verdict_well_formed` rejects them on
any close dispatched from now on, and `recheck_terminal_verdict` refuses the
terminal flips on one, naming this section in the refusal.

`/accept-hedged-close` no longer exists. There is no path that softens a verdict
to get past `/wrap-feature`'s refusal; migrate the close instead.

Pick one of two routes per standing hedged close. Find them with:

```bash
grep -l "^verdict: met_locally\|^verdict: partially_met" .specfuse/features/*/WU-9*.md
```

**Route A — discharge, then record `met`.** Use this when the old follow-up
record's re-run condition is reachable today, or when it was an
`acceptance-discharged` entry that a signature was always going to settle. Run
the re-run condition and read the exit code. If it passes, edit the close WU's
`verdict:` to `met`, then:

```bash
specfuse run --recheck-verdict <FEATURE_ID>
```

That re-reads the verdict from disk and fires the terminal flips through their
one owner — gate `passed`, roadmap row `done`, PLAN.md `done`, auto-archive.
It never writes those surfaces itself, and it does not re-dispatch the close.

**Route B — record `not_met` and track what is left.** Use this when the work is
genuinely unfinished. Edit the close WU's `verdict:` to `not_met`, then write
`FOLLOW-UPS.md` in the feature folder from the old `## Hedged-verdict follow-up
record` — one `### `-headed entry per unmet criterion, carrying the criterion
verbatim, the evidence, and the re-run condition. Then re-arm the unit that
failed (`/unblock-wu <WU-ID>`) so the loop can finish it, or leave the close
`not_met` and let the driver file the follow-up issues on its next pass.

Translating the old `kind:` values, which no longer exist:

| Old `kind:` | Where it goes now |
|---|---|
| `acceptance-discharged` | a `type: human` unit placed before the close (route A after it is `done` with `evidence:`) |
| `externally-verifiable-later` | a `## Post-merge checklist` line in `PLAN.md` if it needs production; otherwise a `FOLLOW-UPS.md` entry |
| `routed-finding` | already tracked elsewhere — link that issue from the `FOLLOW-UPS.md` entry |
| `inherent` | not assertable, ever: it was never a legitimate acceptance criterion. Delete it from the criteria and say so in the retrospective |

**Do not rewrite the history.** Existing `RETROSPECTIVE.md` files keep their
`## Hedged-verdict follow-up record` sections as written — they are the record
of what was true at the time. Migration edits the close WU's `verdict:` and adds
`FOLLOW-UPS.md`; it does not revise past retrospectives.
