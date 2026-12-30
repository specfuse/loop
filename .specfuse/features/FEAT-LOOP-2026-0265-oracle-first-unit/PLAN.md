---
feature_id: FEAT-LOOP-2026-0265
title: Arming warns when a gate's `feature_oracle` cannot pass after its first unit
slug: oracle-first-unit
branch: feat/FEAT-LOOP-2026-0265-oracle-first-unit
roadmap_goal: At arming (`/arm-gate`, or `specfuse lint` with an arming flag), map each file a gate's `feature_oracle` needs to the unit whose `produces:` names it, and warn, or with the flag refuse, when a unit that the driver runs before that producer would face the oracle without the file, listing the files, the units, and the fix (a skipped skeleton created by the first unit, the pattern FEAT-LOOP-2026-0262 used).
autonomy_default: auto
status: active
github_issue: 3839
close_profile: light
planned_cost_usd: 17.50
---

# Plan: arming warns when a gate's oracle cannot pass after its first unit

The driver runs a gate's `feature_oracle` after every attempt of every unit (`verify()` in
`loop.py` appends it untiered, FEAT-2026-0101), not only at the close. So the oracle must be
passable after each unit, given only what the units dispatched so far have built. Nothing checks
this, and the author finds out when a correct unit fails on the oracle alone (#3839). Twice so far:
on a consumer (2026-12-25), four functional cases and two file anchors that only T03 and T04 could
satisfy failed T01's first attempt; and in this repository's FEAT-LOOP-2026-0262 gate 2, the oracle
named `tests.test_status_plan_contract`, which the plan had T06 create, so T04's first two attempts
died on `ModuleNotFoundError` and the driver escalated `spinning_signature_repeat`. The lesson
`[FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE]` ("every module a gate's `feature_oracle` names must
exist from the gate's first unit on, as a skipped placeholder") is prose. This feature makes it a
lint check: deterministic, cheap, and run where an arm is decided.

## Decisions (2026-12-29)

Decisions 1–4 were supplied by the operator with the drafting request (answers-supplied mode); they
are decided, not assumed. Decisions 5–25 are where the supplied answers leave a question open: each
is the drafter's recommendation, recorded here as an **assumption** for the gate-1 reviewer. The
three with medium confidence (7, 10, 11) say so and name the alternative.

1. **Who it serves (operator).** The operator or PM arming a gate (`/arm-gate`), and the agent
   drafting one (`/draft-feature`, a `plan-next` unit). The roadmap goal above is the north star.
2. **Autonomy `auto` (operator).** This feature edits judge surfaces (decision 21), so the terminal
   close halts for the operator's acknowledgment at every autonomy level; `auto` stays correct
   because a fresh judge, not the close, writes the verdict.
3. **Out of scope (operator).** Rewriting an oracle or a plan automatically; changing how or when
   the driver runs the oracle per attempt; runners and languages beyond what can be detected
   generically (decision 14 draws the line).
4. **Size (operator).** One gate, one terminal `close`: five substantive units, under the ≤ 12 line
   of `docs/methodology.md` §6.
5. **Static, not dynamic (assumption, high confidence).** The check reads files; it never runs the
   oracle. Reason: at arm time the oracle's own module usually does not exist yet (the first unit
   creates it), so a red run reports one import error that the command already names; mapping a
   red case to a unit needs the same `produces:` mapping either way; and a run costs a suite per
   lint, depends on the environment, and would execute inside every caller of `lint_plan.lint()`
   (`rearm.py`, `ids.py`, the driver's fix-unit insertion). Static catches both observed cases:
   0262 from the command alone; the consumer's file anchors and test files from the command and,
   when the oracle's file already exists, from its source (decision 6).
6. **What "a file the oracle needs" means (assumption, high).** A path that some unit in the gate
   lists in `produces:` and that is absent on disk, reached by one of: (a) a token of the
   `feature_oracle` command equal to the path, or equal to it before `::` or after `=` (any runner:
   `pytest tests/x.py::t`, `bash scripts/x.sh`, `test -f docs/x.md`); (b) a produced file under a
   `code` gate's `narrow_selection.test_roots`, rendered through that gate's selection format
   (`render_selected_tests`: `python_module` by default, `class_name`, `path`), appearing in the
   command at a segment boundary (`tests.test_x` matches `tests.test_x.Cls.test_y`); (c) for a
   Python oracle file that already exists: a module-level `import` resolving to an absent produced
   module, a dotted target naming a class the existing module does not define at top level, and a
   string literal equal to an absent produced path.
7. **When a needed file has landed (assumption, MEDIUM confidence).** The rule follows the order the
   driver actually runs units in: waves of `stop_rules.ready_units` (the driver's own frontier
   function), plan order within a wave, every unit assumed to pass, `draft` read as armed, `done`
   as already landed, `blocked_human` and `abandoned` never landing. For a substantive unit U, the
   landed set is the units done before the run plus every unit at or before U in that order. A
   needed file is red after U when no unit in U's landed set produces it. So with two independent
   first units A and B (plan order A, B), a file B produces is red after A; a file A produces is
   fine for B. *Alternative:* count only dependency edges (a file is landed for U only when an
   ancestor of U, or U itself, produces it). That is stricter: it also flags a plan that works
   when every unit passes but breaks when an earlier independent producer blocks, and it reports a
   finding on correct plans that rely on plan order, which would make the auto-arm veto (decision
   11) fire on plans that are fine. *Recommendation:* the dispatch-order rule; it answers the
   issue's question ("can this unit's attempt ever pass the oracle?") exactly, and its finding set
   on a correct plan is empty (escalation-predicate section).
8. **The walking skeleton changes nothing (assumption, high).** The first unit is in its own landed
   set, so whatever it produces is fine for it. The tracer-bullet rule (`/authoring-work-units`
   §14) is the fix this check points to, not an exemption from it: create each needed module in
   the first unit, its cases `unittest.skip`-ped naming the unit that fills them. A skeleton that
   creates the file but leaves a case red (not skipped) is content, not a file, and is not
   detected (decision 23).
9. **Surface: a `specfuse lint` WARN (assumption, high).** One printed line per (gate, needed path),
   not appended to the error list, so the exit code is unchanged without the flag (WARN-first,
   `[FEAT-LOOP-2026-0015/G2-CLOSE]`). `/arm-gate` step 3 and `/draft-feature` step 6 already run
   `specfuse lint` and read its WARNs; `specfuse rearm` prints them too.
10. **The refuse flag: `specfuse lint --arming` (assumption, MEDIUM confidence).** With `--arming`,
    each *definite* finding (decision 12) is reported as an `ERROR:` line in the error list and the
    lint exits 1; probable findings stay WARN. Only this check escalates; every other check reports
    as without the flag. `lint()` gains a keyword `arming: bool = False`; every existing caller
    keeps the default. *Alternatives:* `--arming-run` (the spelling the roadmap and #3839 used for a
    proposal; "run" reads as `specfuse run`), or a single-purpose `--strict-oracle` (narrower, but
    the next arm-time check in the #209 family would need its own flag). *Recommendation:*
    `--arming`: it names the moment, matches `--closing`, and other arm-time escalations can join
    it later.
11. **The `auto` arm path is vetoed, not refused (assumption, MEDIUM confidence).** Under `auto` the
    driver arms a gate `plan-next` drafted with no person running lint, which is how 0262 gate 2
    was armed. `lint_plan_next_draft(feature, N)` adds gate N+1's definite findings to the list it
    returns, so `arm_eval`'s existing veto class `plan_next_lint` fires and the gate waits for
    `/arm-gate`; the driver's plan-next hook prints them and records them in its existing
    `plan_next_draft_lint` event. No change to `arm_eval`'s logic or classes. *Alternative:* WARN
    and `--arming` only, leaving the auto path as today. That is narrower but leaves the observed
    0262 path unguarded. *Recommendation:* the veto: a veto only hands the arm to a person, it
    refuses nothing, and "model-authored signals may only veto" is the arm predicate's own rule.
    Flag-scope table in `GATE-01.md`.
12. **Definite and probable findings (assumption, high).** (a), (b), the module-level import and the
    dotted class target in decision 6 are definite: a command or loader naming an absent file
    fails. A string literal is probable: the test may only mention the path. Probable findings are
    WARN-only, labelled `(probable)`, never escalated by `--arming` and never in
    `lint_plan_next_draft`. This is what keeps the escalated set at zero on a correct plan.
13. **One new module (assumption, high).** `specfuse/loop/oracle_reach.py` holds the mapping, the
    dispatch-order simulation and the finding type; `lint_plan.py` calls it and owns the printing
    and the severity. It joins `arm_eval.JUDGE_MODULES` ("decides what `lint --arming` refuses and
    what vetoes an auto-arm"), per the registry rule `[FEAT-LOOP-2026-0247/G1-CLOSE]`; each public
    function has a caller in `lint_plan.py`.
14. **Languages and runners (assumption, high).** Python `unittest` and `pytest` in this repository
    are covered in full. Any runner is covered by path tokens and by the project's declared
    `narrow_selection` format (a JVM `-Dtest=FooTest` via `class_name`, a JS path via `path`).
    Source scanning (decision 6c) is Python only; JS/TS/Java/Go import scanning is out.
15. **Which gates and units (assumption, high).** Gates whose status is not `passed` and whose
    `feature_oracle` is a non-empty string, in features not `done` or `abandoned`. Red-after units
    are substantive types only (`implementation`, `qa_*`): a `human` unit gets no driver
    verification and a closing unit runs after every substantive unit. Producers are any unit in
    the gate.
16. **Paths are repository-relative (assumption, high).** The repository root is the feature
    folder's grandparent's parent (`<root>/.specfuse/features/<folder>`), never the working
    directory. A path that exists on disk is landed, whoever produces it, which is how an edited
    file (`specfuse/loop/loop.py`) and a done unit's output drop out.
17. **Not reported (assumption, high).** An oracle-named file that no unit produces and that does
    not exist (red for every unit; the first attempt says so plainly, and it is not this issue);
    imports inside functions or methods (a skipped placeholder's deferred import is the recommended
    skeleton and must not be flagged).
18. **The message (assumption, high).** One line per needed path: the gate (`<feature>/GATE-NN`),
    the path and how the oracle reaches it (the command token, the rendered item, or the source
    file and line), the producing unit(s), the units it is red after, and the fix: "have
    `<first unit>`, the first unit the driver runs, create it as a skipped skeleton (each case
    `unittest.skip`-ped naming the unit that fills it) and list it in its `produces:`; see
    FEAT-LOOP-2026-0262". Every unit is named by its full correlation ID.
19. **No schema change (assumption, high).** No event type, payload key or frontmatter key is added.
    `plan_next_draft_lint` already carries `warns: [...]`; the CLI flag is not schema.
20. **Close profile `light` (assumption, high).** A standalone feature with one gate and five
    substantive units: `/draft-feature`'s close-profile rule recommends `light`
    (`.specfuse/rules/close-discipline.md` §1b). An off-plan gate is held to `full` anyway.
21. **Judge surfaces (assumption, high).** The feature edits `lint_plan.py` and `arm_eval.py`, adds
    `oracle_reach.py` to `JUDGE_MODULES`, and edits `.specfuse/rules/planning-discipline.md`, the
    GATE template and their packaged copies. The terminal close is therefore expected to halt
    before the close for the operator's `judge_edit_acknowledged` on `WU-90-gate-1-close.md` and
    `/unblock-wu`. No unit writes that field.
22. **Not reused: `criteria_state._unittest_module_path` (assumption, high).** It maps only the
    first module after `-m unittest`, against the working directory, for a criterion's `covers:`.
    Decision 6(b) maps every produced test file forward through the project's own selection
    format, which covers every target and every format; the helper and its judge module stay as
    they are.
23. **What this cannot detect (assumption, recorded).** A case whose file has landed (it exists, or
    the first unit creates it) but whose behaviour a later unit implements, e.g. a new function in
    the existing `loop.py`: the consumer's four functional cases are caught only if their test
    files, or the paths they assert on, are produced by later units. The first unit's own imports
    and literals in an oracle file it creates, at arm time (the file does not exist yet; a lint
    re-run after that unit sees them). Non-Python imports. A shell oracle whose script exists but
    calls later behaviour. A failure cascade when an earlier producer blocks (decision 7).
24. **This feature's own oracle passes after T01 (assumption, high).** T01 creates
    `tests/test_oracle_reach_oracle.py` and is every other unit's ancestor; the module imports only
    modules that exist on HEAD (`lint_plan` through `tests._loop_loader`), and drives the lint
    through the CLI in a subprocess. T02–T04 each add one class to it, satisfied by the code they
    ship. After T01, `specfuse lint` on this folder reports no oracle-reach finding.
25. **Docs (assumption, high).** One docs unit (T05): `planning-discipline.md` gains §6, the GATE
    template's arming section a bullet, `/arm-gate` step 3 the `--arming` run, `/draft-feature`
    the skeleton rule and the lint, `/authoring-work-units` §14 one paragraph, and
    `docs/methodology.md`'s `feature_oracle` entry one sentence. Skills are canonical under
    `plugins/specfuse/skills/` and copied to `.specfuse/skills/`; rules and templates are canonical
    under `.specfuse/` and copied to `specfuse/loop/data/`; `docs/methodology.md` is copied to
    `specfuse/loop/data/docs/`. One changelog entry, at the close, citing #3839.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep commands run:**
  - `grep -rln -i "oracle_reach\|oracle.\{0,40\}produces\|produces.\{0,40\}oracle" specfuse/loop/*.py .specfuse/rules plugins/specfuse/skills docs/methodology.md`
  - `grep -rn -i "first ready\|first unit" specfuse/loop/*.py`
  - `grep -n "feature_oracle" specfuse/loop/lint_plan.py specfuse/loop/arm_eval.py specfuse/loop/gate_eval.py specfuse/loop/stop_rules.py specfuse/loop/rearm.py`
  - `grep -n "def check_produces_\|def lint_plan_next_draft\|def lint_feature_oracle_declared\|def lint_gate_oracle_env\|def _verification_config" specfuse/loop/lint_plan.py`
  - `grep -n "def ready_units\|def _stranded" specfuse/loop/stop_rules.py`
  - `grep -n "def render_selected_tests\|def resolve_narrow_selection_config\|def _test_module_name" specfuse/loop/loop.py`
  - `grep -n "plan_next_lint" specfuse/loop/arm_eval.py`
  - `grep -n "_unittest_module_path\|def derive_criterion_covers" specfuse/loop/criteria_state.py`
  - `grep -n "every module a gate's .feature_oracle. names" .specfuse/LEARNINGS.md`
- **Verdict:** no existing check maps a gate's oracle to the units that produce what it needs;
  building one, on four existing parts. The first two greps find no oracle-to-producer check and
  no "first unit" logic; the hits are `criteria_state.derive_criterion_covers` (a criterion's
  `covers:` list, "its producing WU's `produces:` plus the test file its oracle command names"),
  read and not reused for the reason in decision 22. Reused: `stop_rules.ready_units` ("The
  dispatch frontier: dispatchable units whose every dependency is done") for decision 7's order, so
  the check and the driver cannot disagree on who runs first; `render_selected_tests` and
  `resolve_narrow_selection_config` for decision 6(b), the mapping the narrow tier already uses
  from a produced test file to a runner item; `lint_plan`'s WARN family
  (`check_produces_satisfiability` prints, does not append) for decision 9; and the arm predicate's
  `plan_next_lint` veto class ("a clean verdict there withholds nothing, it just declines to block")
  for decision 11. `lint_feature_oracle_declared` and `lint_gate_oracle_env` check that an oracle
  exists and where it runs, not what it needs. The LEARNINGS entry is the prose rule this check
  enforces.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

- **What does each new escalation report on an input already in its intended final state?** Zero.
  A plan in its intended final state is one where every file the oracle needs is produced by a
  unit the driver runs at or before every substantive unit that faces the oracle: with the first
  unit creating each needed module as a skipped skeleton, as the 0262 fix and this feature's own
  T01 do. On such a plan the dispatch-order rule (decision 7) finds a producer in every landed set,
  so there is no definite finding, and only definite findings reach `--arming`'s ERROR and the
  `plan_next_lint` veto (decisions 10–12). Probable findings (string literals), the one kind that
  can fire on a correct plan, never escalate. Done and abandoned features and passed gates are not
  checked, so no history is re-judged. T04 probes this over every folder under
  `.specfuse/features/` and the close re-runs it (`GATE-01.md`).

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0265/T01
        file: WU-01-walking-skeleton.md
        depends_on: []
      - id: FEAT-LOOP-2026-0265/T02
        file: WU-02-dispatch-order-and-formats.md
        depends_on: [FEAT-LOOP-2026-0265/T01]
      - id: FEAT-LOOP-2026-0265/T03
        file: WU-03-python-source-scan.md
        depends_on: [FEAT-LOOP-2026-0265/T02]
      - id: FEAT-LOOP-2026-0265/T04
        file: WU-04-arming-flag-and-auto-arm-veto.md
        depends_on: [FEAT-LOOP-2026-0265/T03]
      - id: FEAT-LOOP-2026-0265/T05
        file: WU-05-docs-rules-skills.md
        depends_on: [FEAT-LOOP-2026-0265/T04]
      - id: FEAT-LOOP-2026-0265/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0265/T05]
```

## Post-merge checklist

- The next time `/arm-gate` runs on a feature here or on a consumer, run `specfuse lint --arming`
  and record whether it reported anything, and whether a finding was real.
- The next `auto` arm of a `plan-next`-drafted gate: confirm a definite finding withholds the arm
  (`plan_next_lint` fired in `gate_auto_armed`'s absence) and that a clean draft still arms.

## Notes

- Ceremony: five implementation units, one gate, one terminal `close` (planned substantive count 5,
  under the ≤ 12 single-gate line in `docs/methodology.md` §6). No human decision sits between the
  parts.
- T01–T04 all edit `oracle_reach.py` or `lint_plan.py` and grow the same oracle module, and T05
  documents what they shipped, so they run in sequence.
- The oracle grows: T01 creates `tests/test_oracle_reach_oracle.py` with the end-to-end class for
  the 0262 shape; T02, T03 and T04 each add one class. The driver runs the oracle on every attempt
  of every unit, so no unit adds a case the code it ships does not already satisfy (decision 24).
- The feature ID was reserved by its own roadmap row (PR #3848); `ids confirm` lists that
  reservation, this tree and the main checkout, and nothing else.
