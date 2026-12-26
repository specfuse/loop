#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Run events as they happen: `escalation.event_command`
(FEAT-LOOP-2026-0262/T09).

A project that sets `escalation.event_command` in `.specfuse/agent-policy.yml`
hears about a run while it runs: the command is run on each of `EVENTS`, as
`shlex.split(command) + [event]`, never through a shell, with the run's
identity and its `halt_at` in `SPECFUSE_*` environment variables (`ENV_KEYS`).

`emit` only enqueues; it never starts a process on the caller's thread. One
worker thread runs one command at a time, stdin/stdout/stderr to /dev/null,
killed after `EVENT_TIMEOUT_SECONDS`. A failure logs a warning with the
exception type or exit code only: the command text may hold a token.

Bursts coalesce: a queued event of the same type for the same unit is replaced
by the newer one. `unit_blocked`, `gate_reached` and `stop` are never dropped;
past `MAX_QUEUED` queued events the oldest droppable one goes, and the dropped
count is logged. `drain` waits, within a bound, for the queue to empty, so
`stop` is delivered before the process exits.

Where the run stops next is the caller's `halt_at`, copied as given: this
module decides nothing, reads no plan, writes nothing to `events.jsonl` or
STATUS.json, and no verdict reads it.
"""

from __future__ import annotations

import logging
import os
import shlex
import subprocess
import threading
import time
from dataclasses import dataclass
from typing import Callable

logger = logging.getLogger(__name__)

EVENT_TIMEOUT_SECONDS = 10
MAX_QUEUED = 64
_DRAIN_SLICE_SECONDS = 0.05

EVENTS = ("unit_started", "retry", "unit_completed", "unit_blocked",
          "gate_reached", "stop", "unit_waiting", "wait_check_ran",
          "unit_wait_satisfied")
# Never coalesced, never dropped.
KEPT = frozenset({"unit_blocked", "gate_reached", "stop"})

ENV_KEYS = (
    "SPECFUSE_EVENT", "SPECFUSE_FEATURE", "SPECFUSE_RUN_ID",
    "SPECFUSE_WORK_UNIT", "SPECFUSE_ATTEMPT", "SPECFUSE_GATE",
    "SPECFUSE_STATUS_FILE", "SPECFUSE_HALT_GATE", "SPECFUSE_HALT_KIND",
    "SPECFUSE_UNITS_LEFT", "SPECFUSE_NEEDS_PERSON", "SPECFUSE_MESSAGE",
)


def _text(value: object) -> str:
    """One plain line; an absent value is the empty string, never `None`."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return " ".join("".join(c if c.isprintable() else " "
                            for c in str(value)).split())


def _environment(event: str, fields: dict) -> "dict[str, str]":
    """The `SPECFUSE_*` variables for *event*. `halt_at` is copied key by
    key, never interpreted."""
    halt = fields.get("halt_at")
    halt = halt if isinstance(halt, dict) else {}
    env = {
        "SPECFUSE_EVENT": event,
        "SPECFUSE_FEATURE": _text(fields.get("feature")),
        "SPECFUSE_RUN_ID": _text(fields.get("run_id")),
        "SPECFUSE_WORK_UNIT": _text(fields.get("work_unit")),
        "SPECFUSE_ATTEMPT": _text(fields.get("attempt")),
        "SPECFUSE_GATE": _text(fields.get("gate")),
        "SPECFUSE_STATUS_FILE": _text(fields.get("status_file")),
        "SPECFUSE_HALT_GATE": _text(halt.get("gate")),
        "SPECFUSE_HALT_KIND": _text(halt.get("kind")),
        "SPECFUSE_UNITS_LEFT": _text(halt.get("units_left")),
        "SPECFUSE_NEEDS_PERSON": _text(halt.get("needs_person")),
        "SPECFUSE_MESSAGE": _text(fields.get("message")),
    }
    if "stop_reason" in fields:
        env["SPECFUSE_STOP_REASON"] = _text(fields.get("stop_reason"))
    return env


def _run_command(argv: "list[str]", env: "dict[str, str]",
                 timeout: float) -> int:
    """Run *argv*; `subprocess.run` kills it once *timeout* passes."""
    return subprocess.run(
        argv, env={**os.environ, **env}, timeout=timeout,
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL, check=False).returncode


@dataclass
class _Item:
    event: str
    unit: str
    argv: "list[str]"
    env: "dict[str, str]"


class _Dispatcher:
    """The queue and its one worker thread."""

    def __init__(self, runner: "Callable[..., int] | None" = None,
                 clock: "Callable[[], float] | None" = None):
        self.runner = runner or _run_command
        self.clock = clock or time.monotonic
        self.cond = threading.Condition()
        self.queue: "list[_Item]" = []
        self.busy = False
        self.worker: "threading.Thread | None" = None
        self.dropped = 0

    def put(self, item: _Item) -> None:
        with self.cond:
            if item.event not in KEPT:
                self.queue = [q for q in self.queue
                              if (q.event, q.unit) != (item.event, item.unit)]
            self.queue.append(item)
            if len(self.queue) > MAX_QUEUED:
                for i, queued in enumerate(self.queue):
                    if queued.event not in KEPT:
                        del self.queue[i]
                        self.dropped += 1
                        logger.warning(
                            "event_command: queue full, %d event(s) dropped",
                            self.dropped)
                        break
            if self.worker is None or not self.worker.is_alive():
                self.worker = threading.Thread(
                    target=self._work, name="specfuse-events", daemon=True)
                self.worker.start()
            self.cond.notify_all()

    def _work(self) -> None:
        while True:
            with self.cond:
                while not self.queue:
                    if not self.cond.wait(timeout=60):
                        if not self.queue:
                            self.worker = None
                            return
                item = self.queue.pop(0)
                self.busy = True
            try:
                self._deliver(item)
            finally:
                with self.cond:
                    self.busy = False
                    self.cond.notify_all()

    def _deliver(self, item: _Item) -> None:
        try:
            code = self.runner(item.argv, item.env, EVENT_TIMEOUT_SECONDS)
        except subprocess.TimeoutExpired:
            logger.warning("event_command timed out on %s", item.event)
            return
        except Exception as exc:  # noqa: BLE001 — reporting never fails a run
            # The exception's text repeats the command, which may hold a token.
            logger.warning("event_command failed on %s: %s", item.event,
                           type(exc).__name__)
            return
        if code != 0:
            logger.warning("event_command exited %s on %s", code, item.event)

    def drain(self, timeout: "float | None") -> bool:
        with self.cond:
            remaining = len(self.queue) + (1 if self.busy else 0)
            if not remaining:
                return True
            bound = min(remaining * (EVENT_TIMEOUT_SECONDS + 1),
                        2 * EVENT_TIMEOUT_SECONDS)
            if timeout is not None:
                bound = min(bound, max(0.0, timeout))
            deadline = self.clock() + bound
            while self.queue or self.busy:
                left = deadline - self.clock()
                if left <= 0:
                    logger.warning(
                        "event_command: %d event(s) not delivered",
                        len(self.queue) + (1 if self.busy else 0))
                    return False
                # Short slices: the bound is measured on `clock`.
                self.cond.wait(timeout=min(left, _DRAIN_SLICE_SECONDS))
            return True


_dispatcher = _Dispatcher()


def emit(event: str, **fields) -> None:
    """Queue *event* for `fields["command"]`; a no-op when no command is set.

    Never raises and never starts a process here. *fields*: `command`,
    `feature`, `run_id`, `work_unit`, `attempt`, `gate`, `status_file`,
    `halt_at` (the run's current value, copied), `message`, and on `stop`
    `stop_reason`.
    """
    try:
        command = fields.get("command")
        if not isinstance(command, str) or not command.strip():
            return
        try:
            argv = shlex.split(command) + [event]
        except ValueError as exc:
            logger.warning("event_command not run: %s", type(exc).__name__)
            return
        _dispatcher.put(_Item(event, _text(fields.get("work_unit")), argv,
                              _environment(event, fields)))
    except Exception as exc:  # noqa: BLE001 — reporting never fails a run
        logger.warning("event %s not queued: %s", event, type(exc).__name__)


def drain(timeout: "float | None" = None) -> bool:
    """Wait for queued events to be delivered: at most
    `EVENT_TIMEOUT_SECONDS + 1` per remaining event, never more than
    `2 * EVENT_TIMEOUT_SECONDS` (nor *timeout*) in all. True when every event
    was delivered. Never raises."""
    try:
        return _dispatcher.drain(timeout)
    except Exception as exc:  # noqa: BLE001
        logger.warning("event drain failed: %s", type(exc).__name__)
        return False
