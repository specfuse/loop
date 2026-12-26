#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Show a running driver as an agent in Herdr.

Herdr (https://herdr.dev) is a terminal multiplexer for coding agents. A
terminal shows up in its agents list when its program reports a status with
OSC 7501, ``ESC ] 7501 ; state=<state>:app=<app> ESC \\``, where ``<state>`` is
one of ``working``, ``blocked``, ``done`` or ``idle``. A space or tab takes the
most urgent state of its agents, so a driver that reports ``blocked`` when it
stops at a gate turns the operator's sidebar into the list of features that
need them.

The driver reports:

- ``working`` from the start of a run, and again at each agent session and gate
  (a repeat of the last state writes nothing);
- at the stop, ``done`` when the feature is complete, ``idle`` when every unit
  left only waits on a time or a check (stop reason ``waiting``, return code 4:
  nobody is needed, a later run resumes it) and ``blocked`` for every other
  stop reason (gate awaiting review, halted, error, any other stop): a driver
  that has exited does not continue on its own, so the operator acts.

When it reports. Inside a Herdr terminal (``HC_TERMINAL_ID`` is set) by
default; ``SPECFUSE_HERDR=1`` forces reporting on and ``SPECFUSE_HERDR=0`` off.

One reporter per terminal. The first process that reports records its pid in
``SPECFUSE_HERDR_OWNER``, which its children inherit; a process whose pid is
not the owner's reports nothing. Gate commands, agent sessions, and a test
suite that drives the loop all run under the driver and share its terminal:
without this, a nested run's stop would mark the live driver ``blocked``.

Holding the stop. Herdr shows a state only while the program that reported
it is running: when the driver exits, its ``blocked`` goes with it and only
Herdr's notification remains. With ``--hold`` (or ``SPECFUSE_HERDR_HOLD=1``) a
stopped driver stays in the foreground, showing its stop state, until Enter is
pressed. Holding needs a person at the terminal, so it is never the default:
a script that runs the driver would wait forever.

Where it writes. To the controlling terminal (``/dev/tty``), never to stdout:
the driver's stdout is plain lines with no ANSI (see `progress`), and it is
often piped to a file. With no controlling terminal nothing is written; when
reporting is on because ``HC_TERMINAL_ID`` is set, one line on stderr says so
and points to ``hc run`` (docs/concepts/running-under-herdr.md).

Reports only: never raises, never changes how a run goes or ends, and no gate,
arm, close or merge verdict reads anything written here.
"""

from __future__ import annotations

import os
import sys
import threading
from typing import Callable, Mapping, TextIO

APP = "specfuse-loop"
ENV_SWITCH = "SPECFUSE_HERDR"
ENV_TERMINAL = "HC_TERMINAL_ID"
ENV_OWNER = "SPECFUSE_HERDR_OWNER"
ENV_HOLD = "SPECFUSE_HERDR_HOLD"

WORKING = "working"
BLOCKED = "blocked"
DONE = "done"
IDLE = "idle"
STATES = (WORKING, BLOCKED, DONE, IDLE)

# `progress._stop_reason` values. Anything not listed is BLOCKED. A run that
# stopped because every unit left only waits on a time or a check needs nobody:
# it is IDLE (Herdr's state for "nothing to act on yet"), never BLOCKED.
_STOP_STATES = {"complete": DONE, "waiting": IDLE}

_TTY = "/dev/tty"

_lock = threading.Lock()
_last: "str | None" = None
# The state the last stop reported, while it can still be held.
_stopped: "str | None" = None
# True once the no-terminal hint was written in this process.
_hinted = False

NO_TTY_HINT = (
    "specfuse-loop: Herdr cannot show this run's state: no terminal. "
    'Run it under "hc run" (docs/concepts/running-under-herdr.md).'
)


def enabled(env: "Mapping[str, str] | None" = None) -> bool:
    """True when this process should report to Herdr."""
    env = os.environ if env is None else env
    switch = env.get(ENV_SWITCH, "").strip().lower()
    if switch in ("0", "false", "no", "off"):
        return False
    owner = env.get(ENV_OWNER, "").strip()
    if owner and owner != str(os.getpid()):
        return False
    if switch in ("1", "true", "yes", "on"):
        return True
    return bool(env.get(ENV_TERMINAL, "").strip())


def _hint_no_tty(env: "Mapping[str, str] | None") -> None:
    """Say once per process that Herdr reporting is on but there is no terminal.

    Only when reporting is on because ``HC_TERMINAL_ID`` is set, not when
    ``SPECFUSE_HERDR=1`` forced it. Never raises.
    """
    global _hinted
    try:
        e = os.environ if env is None else env
        if e.get(ENV_SWITCH, "").strip().lower() in ("1", "true", "yes", "on"):
            return
        if not e.get(ENV_TERMINAL, "").strip():
            return
        # Called from `report` with `_lock` held, so no lock here.
        if _hinted:
            return
        _hinted = True
        sys.stderr.write(NO_TTY_HINT + "\n")
        sys.stderr.flush()
    except Exception:  # noqa: BLE001, S110 — a hint never fails a run
        pass


def sequence(state: str, app: str = APP) -> str:
    """The OSC 7501 escape sequence reporting *state*."""
    if state not in STATES:
        raise ValueError(f"unknown Herdr state {state!r}")
    return f"\x1b]7501;state={state}:app={app}\x1b\\"


def state_for_stop(reason: str) -> str:
    """The Herdr state for a `progress` stop reason."""
    return _STOP_STATES.get(reason, BLOCKED)


def _open_tty() -> TextIO:
    return open(_TTY, "w", encoding="utf-8")  # noqa: SIM115 — closed by caller


def report(
    state: str, *,
    env: "Mapping[str, str] | None" = None,
    opener: "Callable[[], TextIO]" = _open_tty,
) -> bool:
    """Report *state* when enabled. Returns True when a sequence was written.

    A repeat of the last reported state writes nothing. Never raises.
    """
    global _last
    try:
        if not enabled(env):
            return False
        text = sequence(state)
        with _lock:
            if state == _last:
                return False
            try:
                tty = opener()
            except OSError:
                _hint_no_tty(env)
                return False
            with tty:
                tty.write(text)
                tty.flush()
            _last = state
            if env is None:
                # Children inherit this and stay quiet (see the module notes).
                os.environ.setdefault(ENV_OWNER, str(os.getpid()))
        return True
    except Exception:  # noqa: BLE001 — reporting never fails a run
        return False


def report_stop(
    reason: str, *,
    env: "Mapping[str, str] | None" = None,
    opener: "Callable[[], TextIO]" = _open_tty,
) -> bool:
    """Report the state for stop *reason*, then forget the last state, so the
    next run in the same process reports `working` again."""
    global _last, _stopped
    state = state_for_stop(reason)
    written = False
    try:
        written = report(state, env=env, opener=opener)
        return written
    finally:
        with _lock:
            _last = None
            _stopped = state if written else None


def hold_requested(flag: bool = False,
                   env: "Mapping[str, str] | None" = None) -> bool:
    """True when the operator asked to hold the stop (`--hold` or the env)."""
    env = os.environ if env is None else env
    return flag or env.get(ENV_HOLD, "").strip().lower() in (
        "1", "true", "yes", "on")


def _open_tty_in() -> TextIO:
    return open(_TTY, encoding="utf-8")  # noqa: SIM115 — closed by caller


def hold(*, writer: "Callable[[], TextIO]" = _open_tty,
         reader: "Callable[[], TextIO]" = _open_tty_in) -> bool:
    """Keep running, so Herdr keeps showing the stop, until Enter.

    Does nothing unless the last stop was reported. Returns True when it held.
    Never raises; Ctrl-C or a closed terminal ends the hold. The terminal is
    opened twice, to write and to read: a tty is not seekable, so one text
    handle opened for both fails on macOS.
    """
    global _stopped
    with _lock:
        state, _stopped = _stopped, None
    if state is None:
        return False
    try:
        with writer() as out:
            out.write(f"\nspecfuse-loop: {state} in Herdr. "
                      "Press Enter to return to the shell. ")
            out.flush()
        with reader() as tty_in:
            tty_in.readline()
        return True
    except (Exception, KeyboardInterrupt):  # noqa: BLE001 — ends the hold
        return False


def reset() -> None:
    """Forget the last reported and stopped states (for tests)."""
    global _last, _stopped, _hinted
    with _lock:
        _last = None
        _stopped = None
        _hinted = False
