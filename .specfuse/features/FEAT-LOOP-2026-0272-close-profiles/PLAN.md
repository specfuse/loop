---
feature_id: FEAT-LOOP-2026-0272
title: Close profiles — a `light` close for adopted and small features, `full` when a gate goes off plan
slug: close-profiles
branch: feat/FEAT-LOOP-2026-0272-close-profiles
roadmap_goal: A closed set of two close profiles chosen in PLAN frontmatter as `close_profile: full | light`, where `light` keeps the oracle re-run, measurements, verdict, follow-ups and changelog and drops the narrative retrospective and staged lessons, a PLAN with `initiative:` defaults to `light`, a gate that went off plan is closed under `full` whatever the PLAN says, and a PLAN without the key behaves as today.
autonomy_default: auto
status: active
github_issue: 3936
planned_cost_usd: 31.00
---

# Plan: close profiles

Every dispatched close carries the full standalone ceremony, whatever the feature (#3936). On one
consumer's event logs the terminal close is 27.1% of agent spend on 36 orchestrator-dispatched
features against 12.5% on 88 standalone ones, and all 26 `plan-next` and `close-intermediate` units
on the orchestrated features passed at attempt 1. Part of that close duplicates what the
orchestrator did upstream (it planned the gates, it reviewed the contract change) and part is
written to surfaces nothing reads in that mode: the narrative retrospective and
`LEARNINGS-pending.md`. Closing obligations are keyed by unit type only
(`closing_requirements.requirements_for`); there is no notion of a profile. This feature adds one,
with the off-plan signal the loop already computes as the safety net.

## Decisions (2026-12-28)

Decisions 1–10 were supplied by the operator with the drafting request (answers-supplied mode); they
are decided, not assumed. Decisions 11–22 are where the code left a question the supplied answers do
not settle, or contradicts the issue's reading of it: each is the drafter's recommendation, recorded
here as an **assumption** for the gate-1 reviewer.

1. **Key (operator).** `close_profile: full | light` in PLAN.md frontmatter, a closed set. Additive:
   a PLAN without the key behaves exactly as today. `lint_plan` rejects any other value.
2. **Default (operator).** A PLAN with `initiative:` (adopted) defaults to `light`; a standalone PLAN
   defaults to `full`. An explicit `close_profile:` overrides either default.
3. **`full` (operator).** Today's ceremony, unchanged byte for byte in requirements.
4. **`light` (operator).** Requires the fresh oracle re-run, `## Measurements`, the binary verdict
   (in the close unit's frontmatter, as today), `FOLLOW-UPS.md` and the changelog entry. The narrative
   retrospective sections, `LEARNINGS-pending.md` and the LEARNINGS-append / "nothing generalizes"
   requirement become optional: required neither by `lint --closing` nor by the driver's guards. The
   minimum `RETROSPECTIVE.md` keeps whatever the judge bundle and the orchestrator's merge watcher
   read (decision 12).
5. **Contract enumeration (operator).** Under `light`, a planned-versus-shipped check: the close lists
   the consumer-visible changes it shipped and flags any the plan did not name; only an unplanned
   change needs the human acknowledgement. Under `full`, unchanged.
6. **Off plan forces `full` (operator).** A gate that went off plan by the existing
   ceremony-proportionality signal (blocked unit, `replan`, cost overrun) is closed under `full`
   whatever the PLAN says. One function decides the effective profile; lint, the driver guards, the
   dispatch skeleton and the close's prompt all read it.
7. **Intermediate ceremony (operator).** For an adopted multi-gate feature, `plan-next` and
   `close-intermediate` auto-close when on plan, with the existing auto-close predicate, instead of
   always running. Standalone multi-gate behaviour unchanged.
8. **Judge (operator).** The terminal judge and the verdict are unchanged under every profile.
9. **Authoring and arming (operator).** `/draft-feature` recommends `light` for small standalone
   features (threshold: decision 21) and writes the key; the arming path shows the effective
   profile. `close-discipline.md` (both copies) names the profiles, what each requires, the off-plan
   fallback, and why.
10. **Out of scope (operator).** An orchestrator-side lessons collector (#3936 item 4: the loop
    already leaves `LEARNINGS-pending.md` as a stable file when a close writes one); a third profile;
    changing the judge.
11. **Where the narrative is actually required (assumption — the code differs from the issue).**
    The registry does not require a narrative retrospective today: no per-clause section and no
    "what the loop did not verify" heading is in `CLOSING_REQUIREMENTS`, and `## Cost analysis`
    (close-e) and `### Failure-class breakdown` (close-f) are already skipped on an on-plan gate
    (FEAT-2026-0106/T03). The narrative is asked for by the close unit's own acceptance criteria
    (`adopt_feature._close_wu` criterion 1: per-clause records with a `## Cost analysis`) and by
    `close-discipline.md`. So `light` drops exactly two registry requirements, close-b and
    close-intermediate-b; the rest of the saving comes from the adopted close scaffold, the close's
    prompt section and the rule saying what `light` leaves out (T03, T06). An adopted fixture that
    writes verdict, measurements, follow-ups and changelog but no lesson fails today on close-b
    alone; that is what the oracle turns green.
12. **The minimum `RETROSPECTIVE.md` under `light` (assumption).** The file exists (close-a; it is
    also close-c's documentation deliverable) and holds `## Measurements`, with close-n's
    `### feature_oracle: PASS|FAIL` line and close-o's carry line when owed, and
    `## Consumer-visible contract changes` (decision 18). Nothing else. The judge bundle slices
    `## Measurements` out of it (`judge.closing_measurements`). The verdict stays in the close unit's
    frontmatter (close-d): #3936's table says the merge watcher reads it from `RETROSPECTIVE.md`
    frontmatter, where the loop has never written it. That reading is the orchestrator's; it is a
    cross-repo value to verify before arming (authoring-work-units §8), and this feature does not
    move the verdict.
13. **`FOLLOW-UPS.md` under `light` (assumption — the code differs from decision 4).** Today it is
    required only when the verdict is `not_met` (close-m). Kept so under `light`: requiring it on a
    `met` close would make `light` stricter than `full` and hand the driver's follow-up filing an
    empty file. A reviewer who wants it on every light close changes close-m's `applies_when` for
    `light` only.
14. **Changelog under `light` (assumption).** close-k unchanged: an entry tracing to the FEAT-ID
    whenever the contract section names a real change, none for the `n/a` line; the terminal
    auto-close still refuses without an entry (#3448).
15. **close-i under `light` (assumption).** Kept: it forbids editing `.specfuse/LEARNINGS.md` directly
    under `auto`, a protection rather than ceremony. A light close that records a lesson anyway
    stages it in `LEARNINGS-pending.md`, the stable file decision 10 relies on.
16. **The resolver (assumption).** New module `specfuse/loop/close_profile.py`: `CLOSE_PROFILES`
    (`full`, `light`), `CLOSE_PROFILE_KEY`, `declared_close_profile(plan_fm)` (explicit key, else
    `light` when `initiative:` is a non-empty string — the reading
    `loop._initiative_without_roadmap_row` already uses — else `full`, with the source of the
    choice), and `effective_close_profile(feature_dir, gate_n)` returning the profile and its reason:
    a declared `light` becomes `full` when `loop.reflection_required(feature_dir, gate_n)` is true.
    That function is the off-plan signal close-e, close-f and `ClosingContext.off_plan()` already
    read (`gate_eval.evaluate_off_plan_signal` plus eventful history), and it fails closed, so an
    unreadable gate closes under `full`. `loop` is imported inside the function (it is heavy and
    imports this module). The module is classified in `arm_eval.JUDGE_MODULES`
    (`tests/test_judge_path_registry.py` enforces a classification). Its CLI,
    `python3 -m specfuse.loop.close_profile <feature-dir> [--gate N]`, prints one line naming the
    effective profile and why: the arming path's display (decision 9).
17. **Registry shape (assumption).** `Requirement` gains
    `profiles: frozenset = frozenset({"full", "light"})`; `requirements_for(wu_type, profile="full")`
    filters on it. `requirements_for(t)` and `requirements_for(t, "full")` return today's list, same
    ids in the same order (decision 3). close-b and close-intermediate-b carry `{"full"}`; the new
    close-p (decision 18) carries `{"light"}`. The driver's `CLOSING_ASSERTIONS_BY_TYPE` guards run
    only when their registry entry's profiles include the effective profile, matched by
    `enforced_by` name, so lint and guards cannot disagree.
18. **The planned-versus-shipped check (assumption — no mechanism exists today).** Nothing in code
    enforces `close-discipline.md` §3's "human acknowledgement": there is no field and no halt, so
    under `auto` it amounts to PR review. Under `light` it is built new, as close-p: every change is
    one bullet in `## Consumer-visible contract changes` ending `— planned: "<quote>"` or
    `— unplanned`; a planned quote must occur (whitespace collapsed, case ignored) in `PLAN.md`, a
    `GATE-NN.md`, or a substantive unit file of the feature (the plan and, for an adopted feature,
    its brief); the `n/a` line still stands. `lint --closing` and the guard fail an absent section,
    an untagged bullet, or a quote the plan does not contain. An `unplanned` bullet does not fail the
    close: after the closing guards pass and before the terminal judge runs, the driver halts the
    close `blocked_human` with a six-part escalation (`escalate_unit`, as
    `stop_for_terminal_judge_edit` does) naming each unplanned change, unless the close unit carries
    an operator-written `contract_changes_acknowledged:` naming them; `lint --closing` prints a NOTE
    for it. The close never writes that field. Rejected: sending unplanned changes to
    `FOLLOW-UPS.md` without a halt, which never asks a person, so "only an unplanned change needs the
    human" would be untrue.
19. **Intermediate auto-close (assumption — the code differs from the issue).** `close-intermediate`
    already auto-closes on plan for every feature (`maybe_auto_close_intermediate`,
    FEAT-2026-0018/T05) unless its unit or the PLAN sets `auto_close_disabled: true` or the run
    passes `--force-full-close`; #3936's 13 of 13 most likely reflects that per-unit flag, which
    `lint_plan`'s load-bearing WARN pushes authors to set. This feature keeps honouring an explicit
    flag and adds only the `plan-next` auto-close: for a feature with `initiative:` whose effective
    profile for the gate is `light`, a `plan-next` unit auto-closes when
    `evaluate_auto_close(feature_dir, gate)` is on plan **and** the next gate already lists at least
    one drafted unit besides its close (plan-next-b already holds). It writes
    `GATE-(N+1)-REVIEW.md` as a stub naming the predicate, marks the unit `done` with
    `auto_close: true`, and emits `auto_close_decision` with `gate_type: plan-next`. When the next
    gate has nothing drafted, `plan-next` runs: there is nothing to skip. Arming at the gate boundary
    is unchanged. An adopted PLAN with explicit `close_profile: full` keeps today's behaviour.
20. **Skeleton, prompt and scaffold (assumption).** Under an effective `light`,
    `precreate_dispatch_skeleton` pre-creates `## Measurements` and
    `## Consumer-visible contract changes` in `RETROSPECTIVE.md` (idempotent, never a verdict) and
    does not append the failure-class breakdown; under `full`, unchanged. `prepare_unit_dispatch`
    appends a `## Close profile` section to a `close` / `close-intermediate` unit's prompt naming the
    effective profile, its reason, what is required and what is optional. `adopt_feature._close_wu`
    writes a light-shaped close body when the candidate has an initiative.
21. **`/draft-feature` threshold (assumption).** Recommend `light` for a standalone feature with one
    gate and at most 5 planned substantive units, and write `close_profile: light`; otherwise write
    nothing. `/arm-gate` runs the decision-16 CLI for the gate it arms and shows the line.
22. **Read at use, never stored (assumption).** The effective profile is computed each time a reader
    needs it, never written to a file: a gate that goes off plan between the skeleton and the guard
    is held to `full` by the guard.

**Judge surfaces.** This feature edits `.specfuse/rules/close-discipline.md` and its packaged copy,
`closing_requirements.py`, `lint_closing.py`, `lint_plan.py`, `loop.py` and `arm_eval.py`, all in
`arm_eval.JUDGE_PATHS`. The terminal close is therefore expected to halt before the close for the
operator's `judge_edit_acknowledged` on `WU-90-gate-1-close.md` and `/unblock-wu`. No unit writes
that field.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep commands run:**
  - `grep -n "requirements_for\|enforced_by=\|phase=\|applies_when\|learnings_staging_is_required" specfuse/loop/closing_requirements.py`
  - `grep -n "off_plan\|reflection_required\|_CHECKS\|requirements_for" specfuse/loop/lint_closing.py`
  - `grep -n "^def assert_\|CLOSING_ASSERTIONS_BY_TYPE\|POST_PASS_INVARIANTS_BY_TYPE\|def precreate_dispatch_skeleton\|def prepare_unit_dispatch\|def reflection_required\|def _initiative_without_roadmap_row" specfuse/loop/loop.py`
  - `grep -n "def evaluate_auto_close\|def evaluate_off_plan_signal\|def maybe_auto_close_intermediate\|def maybe_auto_close_terminal\|def stop_for_terminal_judge_edit" specfuse/loop/gate_eval.py specfuse/loop/loop.py`
  - `grep -rn -i "acknowledg\|consumer-visible\|consumer_visible" specfuse/loop/*.py .specfuse/rules/close-discipline.md`
  - `grep -rn "initiative" specfuse/loop/*.py`
  - `grep -rn -i "close_profile\|close profile" docs specfuse .specfuse/rules plugins`
  - `grep -n "REQUIRED_FEATURE_KEYS\|VALID_FEATURE_STATUS\|MAX_CRITERIA_PER_GATE_WARN" specfuse/loop/lint_plan.py`
- **Verdict:** no profile exists (the last-but-one grep has no hit). Found and reused: the
  `CLOSING_REQUIREMENTS` registry and `requirements_for` (extended with a `profiles` field, not
  forked); `loop.reflection_required` as the one off-plan signal (decision 16; "already computes
  that signal, verdict-independent, from events the driver holds" — `tests/test_conditional_reflection.py`);
  `evaluate_auto_close` and the `maybe_auto_close_intermediate` shape for the `plan-next` auto-close;
  `_initiative_without_roadmap_row`'s reading of `initiative:`; `escalate_unit` and the
  `judge_edit_acknowledged` pattern for the unplanned-change halt; `find_consumer_visible_section` and
  `consumer_visible_section_is_na` for parsing the contract section; `lint_plan`'s
  frontmatter-value check shape (`VALID_FEATURE_STATUS`). Not found: any code enforcing §3's human
  acknowledgement (decision 18 builds it for `light` only).

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

- **What does each new check report on an input already in its intended final state?** Zero. The
  `lint_plan` ERROR fires only on a `close_profile` outside `{full, light}`; a PLAN without the key or
  with either value reports nothing. close-p reports nothing on a section whose every bullet is
  tagged with a quote the plan contains, or on the `n/a` line. A PLAN without the key resolves to
  `full`, whose requirement list is today's, so no existing feature gains a finding.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0272/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0272/T02
        file: WU-02-profile-resolution.md
        depends_on: [FEAT-LOOP-2026-0272/T01]
      - id: FEAT-LOOP-2026-0272/T03
        file: WU-03-guards-skeleton-prompt.md
        depends_on: [FEAT-LOOP-2026-0272/T02]
      - id: FEAT-LOOP-2026-0272/T04
        file: WU-04-planned-vs-shipped.md
        depends_on: [FEAT-LOOP-2026-0272/T03]
      - id: FEAT-LOOP-2026-0272/T05
        file: WU-05-adopted-plan-next-auto-close.md
        depends_on: [FEAT-LOOP-2026-0272/T04]
      - id: FEAT-LOOP-2026-0272/T06
        file: WU-06-skills-and-rules.md
        depends_on: [FEAT-LOOP-2026-0272/T05]
      - id: FEAT-LOOP-2026-0272/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0272/T06]
```

## Post-merge checklist

- On a consumer repository, an orchestrator-adopted feature (`initiative:` in PLAN.md) closes on plan
  with a `RETROSPECTIVE.md` holding only `## Measurements` and `## Consumer-visible contract changes`,
  no `LEARNINGS-pending.md`, and the orchestrator's merge watcher still records it done.
- A real adopted close whose contract section carries an `unplanned` change halts for the operator,
  and resumes after `contract_changes_acknowledged` and `/unblock-wu`.

## Notes

- Ceremony: six implementation units, one gate, one terminal `close` (planned substantive count 6,
  under the ≤ 12 single-gate line; 20 substantive acceptance criteria, at `lint_plan`'s per-gate
  cap). No human decision sits between the parts, so a second gate would only add a `plan-next`, a
  `close-intermediate` and a wait.
- Every unit edits `closing_requirements.py`, `lint_closing.py`, `loop.py` or the new
  `close_profile.py`, so they run in sequence.
- Autonomy `auto`: the judge, not the close, writes the terminal verdict. The judge-surface edits
  halt the terminal close for `judge_edit_acknowledged` (see "Judge surfaces" above).
- This feature's own close runs under `full` (no `initiative:`, no key), and its contract section
  enumerates the new key, the new CLI and the changed close-discipline rule as consumer-visible.
