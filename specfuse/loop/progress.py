#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Live progress of a running driver (FEAT-LOOP-2026-0252).

One function per phase change. Each appends its event to `events.jsonl` at
once (never through a unit's buffered `wu_events`), rewrites the status file
`<feature>/work/STATUS.json`, and prints one plain line: no carriage return,
no ANSI. While an attempt runs, a heartbeat thread, started by `begin_run` and stopped by `end_run`, also
rewrites the status file, so its elapsed time stays current through gates,
judges, closes and batch waits; during an attempt it also refreshes the
touched files.

While batched sessions run ahead of the serial walk
(FEAT-LOOP-2026-0105/T07), the status file also lists them in
`batch_sessions`, beside the unit being judged. The key is absent when none
runs, so a serial run's status file is unaffected.

Gates may run in parallel (FEAT-LOOP-2026-0253), so `gate_started` and
`gate_finished` arrive from worker threads. One lock serialises every write to
`events.jsonl` and the status file; it is held for a write, never for a gate.

Every function is a no-op unless `begin_run` was called, so a caller that runs
a gate set or an attempt outside `run()` writes nothing.

`build_event` and `flush_events` are passed in by the driver: it imports this
module, so this module does not import it.

`watch` is the `specfuse-loop --watch` reader, run from a second terminal. It
only reads the status file: it takes no run lock and writes nothing.

`notify_stop` runs once, after `run()` has ended: it works out why the run
stopped from the events that run appended, and tells the operator.

Inside a Herdr terminal the run also reports its state to Herdr (`herdr`):
working while it runs, blocked or done when it stops.

`plan` and `halt_at` (FEAT-LOOP-2026-0262/T06) say what is left and where this
run stops. `halt_at` is the value of `stop_rules.next_stop`, the function the
driver's own stop sites call; this module only reads that decision and shapes
it, it decides nothing. The driver passes the inputs through `begin_run`'s
`outlook`.

`escalation.event_command` (FEAT-LOOP-2026-0262/T09) hears about the run as
it happens: `begin_attempt` (unit_started, retry), `report_event` (called by the
driver for unit_completed, unit_blocked, gate_reached) and `notify_stop` (stop)
hand `progress_events` the run's identity and its current `halt_at`; that
module queues the command and returns at once.

Reports only; no merge, arm or close verdict reads anything written here.
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import shlex
import shutil
import socket
import subprocess
import sys
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from . import agent_policy, eta as eta_mod, herdr, notify, stop_rules
from . import progress_events

logger = logging.getLogger(__name__)

STATUS_FILENAME = "STATUS.json"
# Bump when a key's meaning changes or a key is removed; adding a key keeps it.
SCHEMA_VERSION = 1

PHASE_AGENT = "agent"
PHASE_GATE = "gate"
PHASE_BETWEEN = "between"
PHASE_STOPPED = "stopped"

ACTIVITIES = (
    "attempt", "broad_run", "close_suite", "judge", "close", "batch_wait",
    "between",
)

# `work/` is gitignored by the scaffold. This keeps the status file out of git
# in a project whose ignore rules do not cover it, and ignores nothing else.
_WORK_IGNORE = f"/.gitignore\n/{STATUS_FILENAME}*\n"


@dataclass
class _Run:
    feature: str
    feature_dir: Path
    events_path: Path
    build_event: Callable
    flush_events: Callable
    wu_id: "str | None" = None
    attempt: "int | None" = None
    max_attempts: "int | None" = None
    phase: str = PHASE_BETWEEN
    gate: "str | None" = None
    gates_running: "list[str]" = field(default_factory=list)  # start order
    started_at: str = ""
    started_clock: float = 0.0
    agent_clock: float = 0.0
    files_touched: "list[str]" = field(default_factory=list)
    # Running batched sessions: wu_id to start time, in start order.
    batch_sessions: "dict[str, str]" = field(default_factory=dict)
    # Identity, computed once in `begin_run` and written on every status write.
    pid: int = 0
    host: str = ""
    heartbeat_seconds: "int | None" = None
    branch: "str | None" = None
    repo_root: "str | None" = None
    run_id: str = ""
    activity: str = "between"
    # Set while an attempt runs; the beat then refreshes `files_touched`.
    files_cb: "Callable[[], list[str] | None] | None" = None
    # Where the driver's inputs for `plan`/`halt_at` come from, and the last
    # value computed from them (a beat reuses it: the arm predicate reads the
    # tree, so it is not recomputed on a timer).
    outlook: "Callable[[], dict] | None" = None
    entered_gate: "int | None" = None
    plan: "dict | None" = None
    halt_at: "dict | None" = None
    # What `eta` keeps between beats (`eta.base`), the repo's interval history
    # (read once per run) and when the run began.
    eta_fixed: "dict | None" = None
    eta_repo: "list[float] | None" = None
    run_started: "dt.datetime | None" = None
    # `escalation.event_command`, read once in `begin_run`, and the units a
    # `unit_blocked` was already sent for since their attempt began.
    event_command: "str | None" = None
    blocked_sent: "set[str]" = field(default_factory=set)


_run: "_Run | None" = None
# Identity of the latest run that reached `begin_run`, for its stop write.
_identity: "dict | None" = None
_heartbeat: "tuple[threading.Thread, threading.Event] | None" = None
# What the latest run that reached `begin_run` knew when it ended, for the
# `stop` event: its `halt_at` (the value its status file carries) and its unit.
_ended: "dict | None" = None
# The heartbeat, the driver and parallel gate threads rewrite the status file
# through the same temporary name, and gate threads append to `events.jsonl`.
# Reentrant: a gate change holds it across its own status and event writes.
_write_lock = threading.RLock()


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat()


def _restart_clock(run: _Run) -> None:
    run.started_at = _now()
    run.started_clock = time.monotonic()


def status_path(feature_dir: Path) -> Path:
    return Path(feature_dir) / "work" / STATUS_FILENAME


def write_status(feature_dir: Path, status: dict) -> None:
    """Replace the status file atomically. A write failure is swallowed:
    progress reporting never fails a run."""
    path = status_path(feature_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        ignore = path.parent / ".gitignore"
        if not ignore.exists():
            ignore.write_text(_WORK_IGNORE, encoding="utf-8")
        tmp = path.with_name(f"{STATUS_FILENAME}.{os.getpid()}.tmp")
        tmp.write_text(json.dumps(status) + "\n", encoding="utf-8")
        os.replace(tmp, path)
    except OSError:
        pass


def _rewrite_status(stop_reason: "str | None" = None) -> None:
    run = _run
    with _write_lock:
        status = {
            "schema_version": SCHEMA_VERSION,
            "pid": run.pid,
            "host": run.host,
            "heartbeat_seconds": run.heartbeat_seconds,
            "branch": run.branch,
            "repo_root": run.repo_root,
            "run_id": run.run_id,
            "feature": run.feature,
            "wu_id": run.wu_id,
            "attempt": run.attempt,
            "max_attempts": run.max_attempts,
            "phase": run.phase,
            "activity": run.activity,
            "gate": run.gate,
            "gates_running": list(run.gates_running),
            "started_at": run.started_at,
            "updated_at": _now(),
            "elapsed_seconds": round(time.monotonic() - run.started_clock, 3),
            "files_touched": run.files_touched,
            "stop_reason": stop_reason,
        }
        if run.plan is not None:
            status["plan"] = run.plan
        if run.halt_at is not None:
            status["halt_at"] = run.halt_at
        if run.halt_at is not None:
            status["eta"] = eta_mod.render(
                run.eta_fixed, run.run_started,
                dt.datetime.now(dt.timezone.utc),
                live=stop_reason is None and run.phase != PHASE_STOPPED)
        if run.batch_sessions:
            status["batch_sessions"] = [
                {"wu_id": wu_id, "started_at": started_at}
                for wu_id, started_at in run.batch_sessions.items()]
        write_status(run.feature_dir, status)


_HALT_REASONS = {
    stop_rules.STOP_FEATURE_COMPLETE: "every gate has passed",
    stop_rules.STOP_DRAFTS: "the entered gate has draft units to arm",
    stop_rules.STOP_HUMAN_UNIT: "a human unit is reached",
    stop_rules.STOP_BUDGET: "the gate's cost budget is reached",
    stop_rules.STOP_BLOCKED: "a unit can never finish",
    stop_rules.STOP_GATE_END: "every unit of the gate is done",
    stop_rules.STOP_WAITING: (
        "every unit left waits on a time or a check; nobody is needed"),
}


def _unit_view(u: dict) -> dict:
    """One unit of `plan`. A unit the driver parked `waiting` also says what it
    waits on and when the driver will look again (copied, never decided here)."""
    view = {"id": u["id"], "status": u["status"], "type": u["type"]}
    for key in ("waits_on", "resume_at"):
        if u.get(key) is not None:
            view[key] = u[key]
    return view


def _plan_view(gates, units_by_gate, entered) -> dict:
    """The gate graph as the driver loaded it: statuses are copied, never
    compared."""
    return {
        "gate": entered,
        "gates": [
            {"gate": g.number, "status": g.status,
             "units": [_unit_view(u) for u in units_by_gate.get(g.number, [])]}
            for g in gates],
    }


def _halt_view(stop, inputs: dict) -> dict:
    """`stop_rules.next_stop`'s decision as the `halt_at` key."""
    kind = {
        stop_rules.STOP_FEATURE_COMPLETE: "done",
        stop_rules.STOP_DRAFTS: "arm",
        stop_rules.STOP_HUMAN_UNIT: "human",
        stop_rules.STOP_BUDGET: "budget",
        stop_rules.STOP_BLOCKED: "blocked",
        stop_rules.STOP_GATE_END: "gate_end",
        stop_rules.STOP_WAITING: "waiting",
    }[stop.kind]
    names_unit = stop.kind in (stop_rules.STOP_HUMAN_UNIT,
                               stop_rules.STOP_BUDGET,
                               stop_rules.STOP_BLOCKED,
                               stop_rules.STOP_WAITING)
    arms_next = None
    needs_person = stop.needs_person
    if stop.kind == stop_rules.STOP_GATE_END:
        if stop.terminal:
            kind = "done"
            needs_person = False
        else:
            # Whether the dial is `auto` is the arm rule's to say.
            dial_arms = stop_rules.gate_end_arms(
                inputs.get("plan_fm"), {"would_arm": True})
            if not dial_arms:
                arms_next = False
            elif inputs.get("next_gate_drafted"):
                arms_next = stop.arms_next
            else:
                # plan-next writes the next gate's drafts at the gate end.
                arms_next = None
                needs_person = None
            if arms_next is not None:
                needs_person = not arms_next
    return {
        "gate": stop.gate,
        "kind": kind,
        "unit": stop.wu_ids[0] if names_unit and stop.wu_ids else None,
        "units_left": len(stop.extra.get("dispatched", ())),
        "arms_next": arms_next,
        "needs_person": needs_person,
        "reason": _HALT_REASONS[stop.kind],
    }


def _compute_outlook(inputs: dict) -> "tuple[dict, dict]":
    stop = stop_rules.next_stop(
        inputs["gates"], inputs["units_by_gate"], inputs.get("plan_fm"),
        done_ids=inputs.get("done_ids", ()),
        arm_payload=inputs.get("arm_payload"),
        budget_usd=inputs.get("budget_usd"),
        spent_usd=inputs.get("spent_usd"))
    entered = inputs.get("entered_gate")
    if entered is None:
        gate = stop_rules.select_gate(inputs["gates"])
        entered = getattr(gate, "number", None)
    return (_plan_view(inputs["gates"], inputs["units_by_gate"], entered),
            _halt_view(stop, inputs))


def _eta_fixed(run: _Run, plan: dict, halt_at: dict) -> "dict | None":
    """`eta.base` over this feature's events and the repo's. A failed reading
    gives no ETA."""
    try:
        if run.eta_repo is None:
            run.eta_repo = eta_mod.repo_samples(
                eta_mod.load_feature_times(run.feature_dir.parent),
                exclude=run.feature_dir.name)
        own = eta_mod.completion_times(eta_mod.read_events(run.events_path))
        numbers = [g["gate"] for g in plan["gates"]]
        return eta_mod.base(halt_at, own, run.eta_repo,
                            max(numbers) if numbers else None)
    except Exception:  # noqa: BLE001 — reporting never fails a run
        return None


def refresh_outlook(write: bool = True) -> None:
    """Recompute `plan` and `halt_at` from the driver's inputs; the next
    status write carries them. A failed reading keeps the last value:
    reporting never fails a run."""
    run = _run
    if run is None or run.outlook is None:
        return
    try:
        inputs = run.outlook()
        if run.entered_gate is not None:
            inputs = {**inputs, "entered_gate": run.entered_gate}
        plan, halt_at = _compute_outlook(inputs)
    except (Exception, SystemExit):  # noqa: BLE001
        return
    with _write_lock:
        if _run is not run:
            return
        if run.entered_gate is None:
            run.entered_gate = plan["gate"]
        run.plan, run.halt_at = plan, halt_at
        run.eta_fixed = _eta_fixed(run, plan, halt_at)
        if write:
            _rewrite_status()


def _append_event(event_type: str, payload: dict) -> None:
    run = _run
    with _write_lock:
        run.flush_events(run.events_path, [run.build_event(
            event_type, run.wu_id or run.feature, payload)])


def _clear_gates(run: _Run) -> None:
    run.gate = None
    run.gates_running = []


def _plain(text: str) -> str:
    return "".join(c if c.isprintable() else " " for c in text)


def _say(text: str) -> None:
    print(f"   [{time.strftime('%H:%M:%S')}] {_plain(text)}", flush=True)


def begin_run(
    feature: str, feature_dir: Path, events_path: Path, *,
    build_event: Callable, flush_events: Callable,
    heartbeat_seconds: "int | None" = None,
    branch: "str | None" = None, repo_root: "str | None" = None,
    outlook: "Callable[[], dict] | None" = None,
) -> None:
    global _run, _identity
    _run = _Run(feature, Path(feature_dir), Path(events_path),
                build_event, flush_events)
    _restart_clock(_run)
    _run.run_started = dt.datetime.now(dt.timezone.utc)
    started = dt.datetime.fromisoformat(_run.started_at).astimezone(
        dt.timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    _run.pid = os.getpid()
    _run.host = socket.gethostname()
    _run.heartbeat_seconds = heartbeat_seconds
    _run.branch = branch
    _run.repo_root = repo_root
    _run.run_id = f"{feature}@{started}-{_run.pid}"
    _identity = {
        "schema_version": SCHEMA_VERSION, "pid": _run.pid, "host": _run.host,
        "heartbeat_seconds": heartbeat_seconds, "branch": branch,
        "repo_root": repo_root, "run_id": _run.run_id,
    }
    _run.event_command = _policy_command("event_command")
    herdr.report(herdr.WORKING)
    if heartbeat_seconds:
        _ensure_beat(heartbeat_seconds)
    _run.outlook = outlook
    if outlook is not None:
        refresh_outlook()


def set_activity(activity: str) -> "str | None":
    """Record what the run is doing; returns the previous activity (None when
    no run). The next write carries it."""
    if _run is None:
        return None
    with _write_lock:
        previous = _run.activity
        _run.activity = activity
        _rewrite_status()
    return previous


def end_run(stop_reason: "str | None" = None) -> None:
    """Mark the run stopped. A run that never reached a unit writes the status
    file too, so a reader never sees an earlier run's live phase."""
    global _run, _ended
    if _run is None:
        return
    _end_beat()
    _ended = {"halt_at": _run.halt_at, "wu_id": _run.wu_id,
              "attempt": _run.attempt}
    _run.phase = PHASE_STOPPED
    _clear_gates(_run)
    _rewrite_status(stop_reason)
    _run = None


def begin_attempt(wu_id: str, attempt: int, max_attempts: int) -> None:
    if _run is None:
        return
    _run.wu_id = wu_id
    _run.attempt = attempt
    _run.max_attempts = max_attempts
    _run.phase = PHASE_BETWEEN
    _clear_gates(_run)
    _run.files_touched = []
    _restart_clock(_run)
    _rewrite_status()
    _run.blocked_sent.discard(wu_id)
    _emit("unit_started" if attempt <= 1 else "retry", wu_id,
          f"{wu_id} attempt {attempt}/{max_attempts} started")


def _gate_of(run: _Run, wu_id: "str | None") -> "int | None":
    """The gate whose units list *wu_id* in `plan`, else the entered gate."""
    plan = run.plan or {}
    for gate in plan.get("gates", ()):
        if any(u.get("id") == wu_id for u in gate.get("units", ())):
            return gate.get("gate")
    return plan.get("gate", run.entered_gate)


def _emit(event: str, wu_id: "str | None", message: str,
          gate: "int | None" = None) -> None:
    """Queue *event* for `escalation.event_command` with the run's identity
    and its current `halt_at`. Never raises."""
    run = _run
    if run is None or not run.event_command:
        return
    try:
        progress_events.emit(
            event, command=run.event_command, feature=run.feature,
            run_id=run.run_id, work_unit=wu_id,
            attempt=run.attempt if wu_id and wu_id == run.wu_id else None,
            gate=gate if gate is not None else _gate_of(run, wu_id),
            status_file=str(status_path(run.feature_dir).absolute()),
            halt_at=run.halt_at, message=message)
    except Exception as exc:  # noqa: BLE001 — reporting never fails a run
        logger.warning("event %s not sent: %s", event, type(exc).__name__)


def report_event(event: str, wu_id: "str | None" = None,
                 gate: "int | None" = None) -> None:
    """The driver reached *event* (`unit_completed`, `unit_blocked`,
    `gate_reached`, `unit_waiting`, `wait_check_ran`, `unit_wait_satisfied`). A unit's `unit_blocked` is sent once per attempt: its
    status write and its escalation both name it."""
    run = _run
    if run is None or not run.event_command:
        return
    if event == "unit_blocked":
        if not wu_id or wu_id in run.blocked_sent:
            return
        run.blocked_sent.add(wu_id)
        message = f"{wu_id} blocked: needs a person"
    elif event == "unit_completed":
        message = f"{wu_id} completed"
    elif event == "gate_reached":
        message = f"gate {gate} reached"
    elif event == "unit_waiting":
        message = f"{wu_id} waiting: no person needed"
    elif event == "wait_check_ran":
        message = f"{wu_id} wait check ran"
    elif event == "unit_wait_satisfied":
        message = f"{wu_id} wait satisfied"
    else:
        message = event
    _emit(event, wu_id, message, gate)


def _ensure_beat(interval_seconds: float) -> None:
    """Start the run-wide beat thread unless one runs. It rewrites the status
    file every *interval_seconds* until `end_run`."""
    global _heartbeat
    if _run is None or _heartbeat is not None:
        return
    run = _run
    stop = threading.Event()

    def beat() -> None:
        while not stop.wait(interval_seconds):
            callback = run.files_cb
            touched = None
            if callback is not None:
                try:
                    touched = callback()
                except Exception:  # noqa: BLE001 — reporting never fails a run
                    touched = None
            with _write_lock:
                if stop.is_set() or _run is not run:
                    return
                if touched is not None and run.files_cb is callback:
                    run.files_touched = touched
                _rewrite_status()

    thread = threading.Thread(
        target=beat, name="specfuse-heartbeat", daemon=True)
    thread.start()
    _heartbeat = (thread, stop)


def start_heartbeat(
    interval_seconds: float,
    files_touched: "Callable[[], list[str] | None]",
) -> None:
    """An attempt began: the run-wide beat also refreshes `files_touched`
    from *files_touched* until `stop_heartbeat`. It returning None, or
    raising, keeps the last list: a failed reading never stops the beat."""
    if _run is None:
        return
    _run.files_cb = files_touched
    _ensure_beat(interval_seconds)


def stop_heartbeat() -> None:
    """The attempt ended: the beat keeps running, without `files_touched`."""
    if _run is not None:
        _run.files_cb = None


def _end_beat() -> None:
    """Stop the beat thread and wait for it to end."""
    global _heartbeat
    if _heartbeat is None:
        return
    thread, stop = _heartbeat
    stop.set()
    _heartbeat = None
    if thread is not threading.current_thread():
        thread.join()


def clear_unit() -> None:
    """No unit is running: gates run from here belong to the feature."""
    if _run is None or _run.wu_id is None:
        return
    _run.wu_id = _run.attempt = _run.max_attempts = None
    _run.files_touched = []
    _run.phase = PHASE_BETWEEN
    _clear_gates(_run)
    _restart_clock(_run)
    _rewrite_status()
    refresh_outlook()


def agent_session_started() -> None:
    if _run is None:
        return
    _run.phase = PHASE_AGENT
    _clear_gates(_run)
    _run.agent_clock = time.monotonic()
    _rewrite_status()
    herdr.report(herdr.WORKING)
    _append_event("agent_session_started", {"attempt": _run.attempt})
    _say("agent session started")


def agent_session_finished() -> None:
    if _run is None:
        return
    seconds = time.monotonic() - _run.agent_clock
    _run.phase = PHASE_BETWEEN
    _rewrite_status()
    _append_event("agent_session_finished", {"attempt": _run.attempt})
    _say(f"agent session finished ({seconds:.1f}s)")


def batch_session_started(wu_id: str) -> None:
    """A batched session began. Called from its worker thread."""
    if _run is None:
        return
    with _write_lock:
        _run.batch_sessions[wu_id] = _now()
        _rewrite_status()


def batch_session_finished(wu_id: str) -> None:
    """A batched session ended. Called from its worker thread."""
    if _run is None:
        return
    with _write_lock:
        _run.batch_sessions.pop(wu_id, None)
        _rewrite_status()


def gate_started(name: str) -> None:
    if _run is None:
        return
    with _write_lock:
        _run.phase = PHASE_GATE
        _run.gates_running.append(name)
        _run.gate = name
        _rewrite_status()
        _append_event("gate_started", {"attempt": _run.attempt, "gate": name})
        herdr.report(herdr.WORKING)
        _say(f"gate {name} started")


def gate_finished(name: str, ok: bool, duration_seconds: float) -> None:
    if _run is None:
        return
    with _write_lock:
        if name in _run.gates_running:
            _run.gates_running.remove(name)
        running = _run.gates_running
        _run.phase = PHASE_GATE if running else PHASE_BETWEEN
        _run.gate = running[-1] if running else None
        _rewrite_status()
        _append_event("gate_finished", {
            "attempt": _run.attempt, "gate": name, "ok": bool(ok),
            "duration_seconds": duration_seconds})
        _say(f"gate {name} {'PASS' if ok else 'FAIL'} "
             f"({duration_seconds:.1f}s)")


_NOTIFY_TIMEOUT_SECONDS = 30


@dataclass
class _Stop:
    """What `notify_stop` needs once `run()` has ended."""

    feature: str
    feature_dir: Path
    events_path: Path
    started_at: "dt.datetime"
    load_graph: Callable
    owns_status: bool = True
    # Set when the run ends at return code 4: only waiting units are left.
    waiting: bool = False


_stop: "_Stop | None" = None


def note_waiting_stop() -> None:
    """The run is about to end at return code 4 (only waiting units are left):
    its stop reason is `waiting`, not a stop that needs a person."""
    if _stop is not None:
        _stop.waiting = True


def remember_run(
    feature: str, feature_dir: Path, events_path: Path, *,
    load_graph: Callable,
) -> None:
    """Call as the run starts, before it appends any event.

    The run's events are later told apart by timestamp, not by a byte offset:
    `run()` may check out the feature branch, whose `events.jsonl` can be
    longer or shorter than the one the run started on (#3626).

    Paths are made absolute here (#3784). `run()` passes a relative feature
    folder; a stop record resolved against a later cwd writes the status file
    into whatever folder that is -- every test run wrote one into the loop
    checkout's own `.specfuse/` that way.
    """
    global _stop, _identity, _ended
    _identity = None
    _ended = None
    _stop = _Stop(feature, Path(feature_dir).absolute(),
                  Path(events_path).absolute(),
                  dt.datetime.now(dt.timezone.utc), load_graph)


def disown_status() -> None:
    """Another driver holds the tree: its status file is not ours to write."""
    if _stop is not None:
        _stop.owns_status = False


def forget_run() -> None:
    global _stop
    _stop = None


def _event_time(event: dict) -> "dt.datetime | None":
    try:
        when = dt.datetime.fromisoformat(str(event.get("timestamp", "")))
    except ValueError:
        return None
    return when if when.tzinfo is not None else None


def _events_since(path: Path, started_at: "dt.datetime") -> "list[dict]":
    """Events in *path* stamped at or after *started_at*. An event with no
    readable timezone-aware timestamp was not written by this run."""
    try:
        lines = path.read_bytes().decode("utf-8", errors="replace").splitlines()
    except OSError:
        return []
    events = []
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict):
            continue
        when = _event_time(event)
        if when is not None and when >= started_at:
            events.append(event)
    return events


def _stop_reason(
    stop: "_Stop | None", events: "list[dict]", raised: bool,
) -> str:
    fallback = "error" if raised else "stopped"
    if stop is None:
        return fallback
    if stop.waiting:
        return "waiting"
    if any(e.get("event_type") == "human_escalation" for e in events):
        return "halted"
    try:
        plan, gates = stop.load_graph(stop.feature_dir)
    except (Exception, SystemExit):  # noqa: BLE001 — an unreadable plan
        return fallback
    reached = {(e.get("payload") or {}).get("gate") for e in events
               if e.get("event_type") == "gate_reached"}
    if any(g.number in reached and g.status == "awaiting_review"
           for g in gates):
        return "awaiting_review"
    if plan.get("status") == "done":
        return "complete"
    return fallback


def _stop_work_unit(events: "list[dict]") -> str:
    """The unit of the last escalation, else the last unit the run wrote
    about. A feature-level escalation may name the unit it halted before."""
    escalations = [e for e in events
                   if e.get("event_type") == "human_escalation"]
    if escalations:
        last = escalations[-1]
        unit = str(last.get("correlation_id", ""))
        if "/" in unit:
            return unit
        return str((last.get("payload") or {}).get("next_wu_id") or "")
    for event in reversed(events):
        unit = str(event.get("correlation_id", ""))
        if "/" in unit:
            return unit
    return ""


def _policy_command(key: str) -> "str | None":
    """`escalation.<key>` from the agent policy, when set to a non-empty
    string. A missing or unreadable policy gives None."""
    try:
        policy = agent_policy.load_policy(None)
    except Exception:  # noqa: BLE001 — reporting never fails a run
        return None
    escalation = policy.get("escalation") if isinstance(policy, dict) else None
    command = (escalation.get(key) if isinstance(escalation, dict) else None)
    if not isinstance(command, str) or not command.strip():
        return None
    return command


def _run_notify_command(env: "dict[str, str]") -> None:
    """Run `escalation.notify_command`, when set, as an argument list."""
    try:
        policy = agent_policy.load_policy(None)
    except FileNotFoundError:
        return
    escalation = policy.get("escalation") if isinstance(policy, dict) else None
    command = (escalation.get("notify_command")
               if isinstance(escalation, dict) else None)
    if not isinstance(command, str) or not command.strip():
        return
    try:
        done = subprocess.run(
            shlex.split(command), env={**os.environ, **env},
            timeout=_NOTIFY_TIMEOUT_SECONDS, stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            check=False)
    except (OSError, ValueError, subprocess.SubprocessError) as exc:
        # The exception's text repeats the command, which may hold a token.
        logger.warning("notify_command failed: %s", type(exc).__name__)
        return
    if done.returncode != 0:
        logger.warning("notify_command exited %s", done.returncode)


def notify_stop(*, raised: bool, feature_arg: "str | None" = None) -> None:
    """Record why the run stopped and send it once to each configured channel.

    Never raises: reporting does not change how a run ends. A run that failed
    before it found its feature is reported under *feature_arg*.
    """
    global _stop
    stop, _stop = _stop, None
    try:
        events = ([] if stop is None
                  else _events_since(stop.events_path, stop.started_at))
        reason = _stop_reason(stop, events, raised)
        feature = stop.feature if stop else (feature_arg or "")
        unit = _stop_work_unit(events)
        if stop is not None and stop.owns_status:
            _write_stop_reason(stop, reason)
        message = f"specfuse-loop {reason}: {feature or 'unknown feature'}"
        if unit:
            message += f" (last unit {unit})"
    except Exception as exc:  # noqa: BLE001
        logger.warning("stop notification not built: %s", type(exc).__name__)
        # Herdr would otherwise keep showing `working` for a stopped run.
        herdr.report_stop("error")
        return
    # Local and instant: before the webhook, which may take its whole timeout.
    herdr.report_stop(reason)
    # Queued before the webhook so it runs beside it; drained last.
    _emit_stop(stop, reason, feature, unit, message)
    try:
        notify.post_notification(message)
    except Exception as exc:  # noqa: BLE001
        logger.warning("stop webhook failed: %s", type(exc).__name__)
    try:
        _run_notify_command({
            "SPECFUSE_STOP_REASON": reason,
            "SPECFUSE_FEATURE": feature,
            "SPECFUSE_WORK_UNIT": unit,
            "SPECFUSE_MESSAGE": message,
        })
    except Exception as exc:  # noqa: BLE001
        logger.warning("notify_command failed: %s", type(exc).__name__)
    progress_events.drain(2 * progress_events.EVENT_TIMEOUT_SECONDS)


def _emit_stop(stop: "_Stop | None", reason: str, feature: str, unit: str,
               message: str) -> None:
    """Queue `stop` for `escalation.event_command`. `halt_at` is the one this
    run's status file carries; `stop_reason` is what happened. Never raises."""
    try:
        command = _policy_command("event_command")
        if command is None:
            return
        ended = _ended if _identity is not None else None
        ended = ended or {}
        progress_events.emit(
            "stop", command=command, feature=feature,
            run_id=(_identity or {}).get("run_id"), work_unit=unit,
            attempt=(ended.get("attempt")
                     if unit and unit == ended.get("wu_id") else None),
            gate=None,
            status_file=(str(status_path(stop.feature_dir))
                         if stop is not None else None),
            halt_at=ended.get("halt_at"), message=message,
            stop_reason=reason)
    except Exception as exc:  # noqa: BLE001
        logger.warning("stop event not sent: %s", type(exc).__name__)


def _write_stop_reason(stop: _Stop, reason: str) -> None:
    """Set `stop_reason` on the status file. A run that ended before
    `begin_run` replaces whatever an earlier run left there."""
    now = _now()
    status = _read_status(status_path(stop.feature_dir)) or {
        "feature": stop.feature, "wu_id": None, "attempt": None,
        "max_attempts": None, "started_at": now, "elapsed_seconds": 0.0,
        "files_touched": [],
    }
    # Identity: this run's when it reached `begin_run`, else null (never an
    # earlier run's values left in the file).
    status.update(_identity or {
        "schema_version": SCHEMA_VERSION, "pid": os.getpid(),
        "host": socket.gethostname(), "heartbeat_seconds": None, "branch": None, "repo_root": None,
        "run_id": None,
    })
    status.update(phase=PHASE_STOPPED, activity="between", gate=None, gates_running=[],
                  updated_at=now, stop_reason=reason)
    write_status(stop.feature_dir, status)


# A watcher is stale after this many heartbeat intervals without a rewrite.
_STALE_INTERVALS = 3
_WATCH_POLL_SECONDS = 1.0
# `end_run` writes `stopped`; `notify_stop` adds `stop_reason` a moment later.
# `--watch --json` waits this long for it, so the last line carries the reason.
_WATCH_REASON_GRACE_SECONDS = 5.0


def _read_status(path: Path) -> "dict | None":
    try:
        status = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return status if isinstance(status, dict) else None


def _age_seconds(status: dict) -> "float | None":
    try:
        updated = dt.datetime.fromisoformat(status["updated_at"])
        return (dt.datetime.now(dt.timezone.utc) - updated).total_seconds()
    except (KeyError, TypeError, ValueError):
        return None


def _watch_line(status: dict, stale_age: "float | None") -> str:
    attempt = "-"
    if status.get("attempt") is not None:
        attempt = f"{status['attempt']}/{status.get('max_attempts')}"
    elapsed = status.get("elapsed_seconds")
    elapsed = f"{int(elapsed)}s" if isinstance(elapsed, (int, float)) else "-"
    line = (f"{status.get('wu_id') or status.get('feature')}  "
            f"attempt {attempt}  phase {status.get('phase')}  "
            f"gate {status.get('gate') or '-'}  elapsed {elapsed}")
    estimate = eta_mod.format_eta(status.get("eta"))
    if estimate:
        line = f"{line}  {estimate}"
    if stale_age is not None:
        # First, so cutting the line to the terminal width keeps it.
        line = f"no update for {int(stale_age)}s  {line}"
    return _plain(line)


# A change in any of these prints a `--watch --json` line. `updated_at`,
# `elapsed_seconds` and `eta` move on every beat and are left out on purpose.
_JSON_WATCH_KEYS = ("wu_id", "attempt", "phase", "activity", "gate",
                    "gates_running", "stop_reason", "halt_at", "plan")


def _watch_json_line(status: dict, stale: bool, age: "float | None") -> str:
    return json.dumps({"status": status, "stale": stale, "age_seconds": age},
                      separators=(",", ":"), ensure_ascii=False)


def _watch_json(path: Path, heartbeat_seconds: float) -> int:
    """`watch` with `json_lines`: one compact JSON object per status change."""
    out = sys.stdout
    shown = None
    stopped_since = None
    try:
        while True:
            status = _read_status(path)
            if status is None:
                if not path.is_file():
                    print(f"No status file at {path}. `specfuse-loop` writes "
                          f"it while it runs this feature.", file=sys.stderr)
                    return 1
                time.sleep(_WATCH_POLL_SECONDS)
                continue
            stopped = status.get("phase") == PHASE_STOPPED
            age = _age_seconds(status)
            stale = bool(not stopped and age is not None
                         and age > _STALE_INTERVALS * heartbeat_seconds)
            key = (tuple(status.get(k) for k in _JSON_WATCH_KEYS), stale)
            if key != shown:
                out.write(_watch_json_line(status, stale, age) + "\n")
                out.flush()
                shown = key
            if stopped:
                if stopped_since is None:
                    stopped_since = time.monotonic()
                if (status.get("stop_reason") is not None
                        or time.monotonic() - stopped_since
                        >= _WATCH_REASON_GRACE_SECONDS):
                    return 0
            time.sleep(_WATCH_POLL_SECONDS)
    except KeyboardInterrupt:
        return 130


def watch(feature_dir: Path, heartbeat_seconds: float,
          json_lines: bool = False) -> int:
    """Follow the status file of *feature_dir* until its phase is `stopped`.

    With *json_lines*, print one JSON line per change (see `_watch_json`).

    On a terminal one line is redrawn in place. Otherwise a line is printed
    when the unit, attempt, phase or gate changes, and once each time the file
    goes stale. Returns 0 when the run stopped, 1 when there is no status file,
    130 on Ctrl-C.
    """
    path = status_path(feature_dir)
    if json_lines:
        return _watch_json(path, heartbeat_seconds)
    out = sys.stdout
    tty = out.isatty()
    shown = None
    drawn = 0
    try:
        while True:
            status = _read_status(path)
            if status is None:
                if not path.is_file():
                    if drawn:
                        out.write("\n")
                    print(f"No status file at {path}. `specfuse-loop` writes "
                          f"it while it runs this feature.", file=sys.stderr)
                    return 1
                time.sleep(_WATCH_POLL_SECONDS)
                continue
            stopped = status.get("phase") == PHASE_STOPPED
            age = _age_seconds(status)
            stale = (not stopped and age is not None
                     and age > _STALE_INTERVALS * heartbeat_seconds)
            line = _watch_line(status, age if stale else None)
            if tty:
                width = max(shutil.get_terminal_size().columns - 1, 1)
                text = line[:width]
                # Padding covers a longer previous line without ANSI codes.
                out.write("\r" + text.ljust(min(drawn, width)))
                out.flush()
                drawn = len(text)
            else:
                key = tuple(status.get(k) for k in (
                    "wu_id", "attempt", "phase", "gate")) + (stale,)
                # Leaving the stale state alone is not a change to report.
                if key != shown and not (
                        shown and shown[-1] and not stale
                        and key[:-1] == shown[:-1]):
                    print(line, file=out, flush=True)
                shown = key
            if stopped:
                if tty:
                    out.write("\n")
                return 0
            time.sleep(_WATCH_POLL_SECONDS)
    except KeyboardInterrupt:
        if drawn:
            out.write("\n")
        return 130
