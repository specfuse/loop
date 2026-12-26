#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Where a run stops and whether it arms the next gate: one copy of the rules.

FEAT-LOOP-2026-0262/T05. Each decision pinned by
`tests/test_halt_decisions_pinned.py` (T04, pins P1-P8) is made by exactly one
function here, and `loop.run()` calls that function at the site where it used
to decide inline. The run-progress report (T06) calls the same functions, so
the report and the driver cannot disagree about where a run stops.

| pin    | function                                                  |
| ------ | --------------------------------------------------------- |
| P1     | `select_gate(gates)`                                      |
| P2     | `gate_entry_stop(units)`                                  |
| P3, P4 | `pre_dispatch_stop(wu_type, ...)` (+ `budget_exceeded`)   |
| P5     | `blocked_stop(units, done_ids)` (+ `ready_units`)         |
| P6, P7 | `gate_end_arms(plan_fm, arm_payload)`                     |
| P8     | `terminal_gate(gate, gates)`                              |
| --     | `next_stop(...)`: the composition of the above            |

Every function takes plain data and returns a decision, so a caller that is not
mid-run can ask it: gates are `GateNode`s (from `loop.load_graph`) or dicts with
`gate`/`number` and `status`; units are `WorkUnit`s or front-matter dicts with
`id`/`wu_id`, `status`, `type` and `depends_on`; the arm payload is the
`arm_predicate_evaluated` event's payload, built by `loop` from
`arm_eval.evaluate_arm_predicate` -- this module reads its `would_arm`, it
never re-evaluates the predicate.

**What `next_stop` does not predict.** It answers "where does a run entered now
stop if every remaining unit passes". The stops a run cannot foresee stay at
their own sites in `loop.run()` and are not modelled here:

* an attempt escalating its unit to `blocked_human` (spinning, attempts spent);
* the once-per-gate broad run failing before a closing unit;
* the driver-restart halt after a squash edits the driver's own code;
* the terminal close's judge-editing stop, and the judge's own verdict;
* the budget brake firing on spend that has not happened yet: the brake is
  evaluated against the spend recorded so far.

This is a decision module: it imports nothing from the progress writer and
reads no file. Nothing in it may depend on what the report writes.
"""

from __future__ import annotations

from dataclasses import dataclass, field, replace

# Vocabulary shared with `loop` (a test asserts the two agree; the driver's
# own copies stay where they are so nothing that imports them moves).
DONE = "done"
ABANDONED = "abandoned"
DRAFT = "draft"
BLOCKED_HUMAN = "blocked_human"
IN_PROGRESS = "in_progress"
WAITING = "waiting"
PASSED = "passed"
AWAITING_REVIEW = "awaiting_review"
HUMAN_WU_TYPE = "human"
DISPATCHABLE = frozenset({"pending", "ready"})
AUTONOMY_AUTO = "auto"

# Stop kinds. `rc` is the return code `run()` gives at that stop.
STOP_FEATURE_COMPLETE = "feature_complete"   # P1, rc 0
STOP_DRAFTS = "drafts"                       # P2, rc 2
STOP_HUMAN_UNIT = "human_unit"               # P3, rc 1
STOP_BUDGET = "budget"                       # P4, rc 1
STOP_BLOCKED = "blocked"                     # P5, rc 1
STOP_GATE_END = "gate_end"                   # P6-P8, rc 0
STOP_WAITING = "waiting"                     # only waiting units block, rc 4


@dataclass(frozen=True)
class Stop:
    """One decided stop. `gate` is the gate number the run stops in (None for
    feature complete); `wu_ids` names the units the stop is about (the drafts,
    the human or next unit, the stranded units), in plan order; `human_wu_ids`
    the subset of a blocked stop that are `human` units already at
    `blocked_human`; `arms_next` whether the gate end arms the next gate;
    `needs_person` whether the run waits on a person after this stop."""

    kind: str
    rc: int
    gate: "int | None" = None
    wu_ids: tuple = ()
    human_wu_ids: tuple = ()
    arms_next: bool = False
    needs_person: bool = True
    terminal: bool = False
    budget_usd: "float | None" = None
    spent_usd: "float | None" = None
    extra: dict = field(default_factory=dict, compare=False)


# --------------------------------------------------------------------------- #
# Plain-data accessors                                                        #
# --------------------------------------------------------------------------- #


def _get(obj, attr: str, key: str, default=None):
    # A dict is front matter (a missing key takes the loader's default); an
    # object is a loaded `GateNode`/`WorkUnit`, read as-is.
    if isinstance(obj, dict):
        return obj.get(key, default)
    return getattr(obj, attr)


def _gate_number(gate):
    if isinstance(gate, dict):
        return gate.get("gate", gate.get("number"))
    return getattr(gate, "number", None)


def _gate_status(gate) -> str:
    return _get(gate, "status", "status", "open")


def _unit_id(unit) -> str:
    if isinstance(unit, dict):
        return unit.get("id", unit.get("wu_id"))
    return unit.wu_id


def _unit_status(unit) -> str:
    return _get(unit, "status", "status", "pending")


def _unit_type(unit) -> str:
    return _get(unit, "type", "type", "implementation")


def _unit_deps(unit) -> list:
    return _get(unit, "depends_on", "depends_on", None) or []


# --------------------------------------------------------------------------- #
# P1 / P8 -- gate selection and the terminal gate                             #
# --------------------------------------------------------------------------- #


def select_gate(gates):
    """P1. The gate a run enters: the first gate whose status is not
    `passed`, in plan order. None when every gate has passed (the run reports
    the feature complete, rc 0, and dispatches nothing)."""
    return next((g for g in gates if _gate_status(g) != PASSED), None)


def terminal_gate(gate, gates) -> bool:
    """P8. True when `gate` is the plan's last gate."""
    if not gates:
        return False
    last = gates[-1]
    if gate is last:
        return True
    number = _gate_number(gate)
    return number is not None and number == _gate_number(last)


# --------------------------------------------------------------------------- #
# P2 -- drafts in the entered gate                                            #
# --------------------------------------------------------------------------- #


def gate_entry_stop(units, gate_number=None) -> "Stop | None":
    """P2. The entered gate has `draft` units: nothing is dispatched, rc 2.
    The check precedes every dispatch, so one draft stops the whole gate even
    when a sibling is `pending`."""
    drafts = tuple(_unit_id(u) for u in units if _unit_status(u) == DRAFT)
    if not drafts:
        return None
    return Stop(kind=STOP_DRAFTS, rc=2, gate=gate_number, wu_ids=drafts)


# --------------------------------------------------------------------------- #
# P3 / P4 -- before each unit is dispatched                                   #
# --------------------------------------------------------------------------- #


def budget_exceeded(budget_usd, spent_usd) -> bool:
    """P4's comparison: a declared budget the gate's spend has reached or
    passed. No budget (None) never brakes."""
    if budget_usd is None:
        return False
    return (spent_usd or 0.0) >= budget_usd


def pre_dispatch_stop(
    wu_type, *, gate_status=None, budget_usd=None, spent_usd=None,
    wu_id=None, gate_number=None,
) -> "Stop | None":
    """P3 and P4, in the order the driver checks them before a unit.

    P4 (budget brake): the gate is not already `awaiting_review` and its
    spend has reached `cost_budget_usd` -> the gate parks `awaiting_review`
    with a `gate_budget_exceeded` escalation, rc 1. Callers that do not apply
    the brake at this unit (a dry run, a batch member) pass no budget.

    P3 (human unit): a `human` unit is reached -> it is never dispatched; it
    goes `blocked_human`, rc 1.
    """
    if gate_status != AWAITING_REVIEW and budget_exceeded(budget_usd, spent_usd):
        return Stop(kind=STOP_BUDGET, rc=1, gate=gate_number,
                    wu_ids=(wu_id,) if wu_id else (),
                    budget_usd=budget_usd, spent_usd=spent_usd)
    if wu_type == HUMAN_WU_TYPE:
        return Stop(kind=STOP_HUMAN_UNIT, rc=1, gate=gate_number,
                    wu_ids=(wu_id,) if wu_id else ())
    return None


# --------------------------------------------------------------------------- #
# P5 -- units that can never finish                                           #
# --------------------------------------------------------------------------- #


def ready_units(units, done_ids) -> list:
    """The dispatch frontier: dispatchable units whose every dependency is
    done. A `blocked_human` or `abandoned` unit never satisfies a dependency,
    so its dependents never become ready."""
    return [u for u in units
            if _unit_status(u) in DISPATCHABLE
            and all(d in done_ids for d in _unit_deps(u))]


def _stranded(units, done_ids) -> "tuple[dict, set, tuple]":
    """The P5 simulation: once every unit that can run has run (each assumed
    to pass; `human` units never run without a person), the units still
    neither `done` nor `abandoned`. Returns `(status, done, stranded_ids)`:
    each unit's simulated status, the simulated done set, the stranded ids in
    plan order. A `waiting` unit never runs here, so it is stranded."""
    status = {_unit_id(u): _unit_status(u) for u in units}
    done = set(done_ids)
    while True:
        frontier = [u for u in ready_units(
                        [u for u in units if status[_unit_id(u)] != DONE], done)
                    if _unit_type(u) != HUMAN_WU_TYPE]
        if not frontier:
            break
        for u in frontier:
            status[_unit_id(u)] = DONE
            done.add(_unit_id(u))
    stranded = tuple(_unit_id(u) for u in units
                     if status[_unit_id(u)] not in (DONE, ABANDONED))
    return status, done, stranded


def _explained_by_waiting(units, status, done, stranded) -> set:
    """The stranded units that only time explains: every `waiting` unit, and
    every stranded unit whose unmet dependencies are all themselves explained
    by waiting. A unit that also depends on a `blocked_human` or `abandoned`
    unit is not explained by waiting alone."""
    by_id = {_unit_id(u): u for u in units}
    explained = {i for i in stranded if status[i] == WAITING}
    grew = True
    while grew:
        grew = False
        for i in stranded:
            if i in explained or status[i] in (BLOCKED_HUMAN, IN_PROGRESS):
                continue
            unmet = [d for d in _unit_deps(by_id[i]) if d not in done]
            if unmet and all(d in explained for d in unmet):
                explained.add(i)
                grew = True
    return explained


def blocked_stop(units, done_ids, gate_number=None) -> "Stop | None":
    """P5. The gate cannot end: once every unit that can run has run (each
    assumed to pass; `human` units never run without a person), some unit is
    neither `done` nor `abandoned` -- a `blocked_human` unit, or a unit
    depending on one. The run dispatches what does not depend on it, then
    stops here with rc 1, the gate neither reached nor armed. None when the
    gate can end.

    A `waiting` unit (and what sits only behind it) is not reported: nothing
    is wrong and nobody is needed, so that stop is `waiting_stop`'s, rc 4
    (FEAT-LOOP-2026-0263/T04). The gate still cannot end, which the caller
    reads from `waiting_stop`.

    Mid-run (after the dispatch loop, where the frontier is already empty) the
    simulation adds nothing and this is exactly "some unit is not done".
    """
    status, done, stranded_ids = _stranded(units, done_ids)
    explained = _explained_by_waiting(units, status, done, stranded_ids)
    stranded = tuple(i for i in stranded_ids if i not in explained)
    if not stranded:
        return None
    human = tuple(_unit_id(u) for u in units
                  if _unit_id(u) in stranded
                  and _unit_type(u) == HUMAN_WU_TYPE
                  and status[_unit_id(u)] == BLOCKED_HUMAN)
    return Stop(kind=STOP_BLOCKED, rc=1, gate=gate_number,
                wu_ids=stranded, human_wu_ids=human)


def waiting_stop(units, done_ids, gate_number=None) -> "Stop | None":
    """The gate cannot end and the only thing in the way is time: every
    stranded unit is `waiting` or sits behind a `waiting` unit, and none is a
    person's (FEAT-LOOP-2026-0263/T01). rc 4: nothing is wrong and nobody is
    needed; a later run resumes the unit once its wait is over.

    None when nothing waits, or when some stranded unit is stranded for
    another reason (`blocked_human`, an `abandoned` dependency): that stop is
    `blocked_stop`'s, rc 1, and a person is needed.
    """
    status, done, stranded = _stranded(units, done_ids)
    waiting = tuple(i for i in stranded if status[i] == WAITING)
    if not waiting:
        return None
    explained = _explained_by_waiting(units, status, done, stranded)
    if any(i not in explained for i in stranded):
        return None
    return Stop(kind=STOP_WAITING, rc=4, gate=gate_number,
                wu_ids=waiting, needs_person=False)


# --------------------------------------------------------------------------- #
# P6 / P7 -- the gate end                                                     #
# --------------------------------------------------------------------------- #


def gate_end_arms(plan_fm, arm_payload) -> bool:
    """P6 and P7. At a gate end the driver arms the next gate exactly when the
    feature's `autonomy_default` is `auto` and the arm predicate's payload
    says `would_arm`. Any other dial (`review`, `supervised`, absent) parks
    the gate `awaiting_review` for a person."""
    if (plan_fm or {}).get("autonomy_default") != AUTONOMY_AUTO:
        return False
    return bool((arm_payload or {}).get("would_arm"))


# --------------------------------------------------------------------------- #
# The composition                                                             #
# --------------------------------------------------------------------------- #


def _with_dispatched(stop: Stop, dispatched) -> Stop:
    """`stop` with the ids `next_stop` dispatched before it, in `extra` (which
    never takes part in equality): a count for the report, not a decision."""
    return replace(stop, extra={**stop.extra, "dispatched": tuple(dispatched)})


def next_stop(
    gates, units_by_gate, plan_fm, *, done_ids=(), arm_payload=None,
    budget_usd=None, spent_usd=None,
) -> Stop:
    """Where a run entered now stops if every remaining unit passes.

    `units_by_gate` maps a gate number to that gate's units; `done_ids` holds
    the ids of units already `done` in earlier gates (cross-gate
    dependencies); `arm_payload` is the entered gate's arm predicate payload
    (None reads as "would not arm"); `budget_usd`/`spent_usd` the entered
    gate's budget and the spend recorded so far.

    Composes P1-P8 in the order `run()` meets them and decides nothing on its
    own. See the module docstring for the stops it does not predict.
    """
    gate = select_gate(gates)
    if gate is None:
        return Stop(kind=STOP_FEATURE_COMPLETE, rc=0, needs_person=False)
    number = _gate_number(gate)
    gstatus = _gate_status(gate)
    units = list(units_by_gate.get(number, []) or [])

    entry = gate_entry_stop(units, gate_number=number)
    if entry is not None:
        return _with_dispatched(entry, ())

    status = {_unit_id(u): _unit_status(u) for u in units}
    done = set(done_ids) | {i for i, s in status.items() if s == DONE}
    # Units this walk dispatches before the stop (for the report's count).
    dispatched: list = []

    def _as_of_now(u):
        return {"id": _unit_id(u), "status": status[_unit_id(u)],
                "type": _unit_type(u), "depends_on": _unit_deps(u)}

    # A unit `in_progress` is running now (T08): the walk counts it as
    # dispatched and passing. Its dependencies were met and P3/P4 were checked
    # when the driver dispatched it, so no pre-dispatch rule applies to it
    # again. Only this walk does so: `ready_units` and `blocked_stop` keep
    # excluding it (the driver's dispatch loop reads them), and an
    # `in_progress` unit at run start is the driver-restart halt, which this
    # function does not predict.
    for u in units:
        if status[_unit_id(u)] == IN_PROGRESS:
            status[_unit_id(u)] = DONE
            done.add(_unit_id(u))
            dispatched.append(_unit_id(u))

    while True:
        pending = ready_units([_as_of_now(u) for u in units], done)
        if not pending:
            break
        for wu in pending:
            stop = pre_dispatch_stop(
                wu["type"], gate_status=gstatus, budget_usd=budget_usd,
                spent_usd=spent_usd, wu_id=wu["id"], gate_number=number)
            if stop is not None:
                return _with_dispatched(stop, dispatched)
            status[wu["id"]] = DONE
            done.add(wu["id"])
            dispatched.append(wu["id"])

    as_of_now = [_as_of_now(u) for u in units]
    blocked = blocked_stop(as_of_now, done, gate_number=number)
    if blocked is not None:
        return _with_dispatched(blocked, dispatched)
    # Only time stands in the way: the gate does not end, and no person is
    # needed (FEAT-LOOP-2026-0263/T04).
    waiting = waiting_stop(as_of_now, done, gate_number=number)
    if waiting is not None:
        return _with_dispatched(waiting, dispatched)

    terminal = terminal_gate(gate, gates)
    arms = gate_end_arms(plan_fm, arm_payload) and not terminal
    return _with_dispatched(
        Stop(kind=STOP_GATE_END, rc=0, gate=number,
             arms_next=arms, needs_person=not arms, terminal=terminal),
        dispatched)
