# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Permission profile carried by every headless session an agent run spawns
(FEAT-LOOP-2026-0259/T01, issue #3642).

`run_agent` resolves a `SessionProfile`, activates it for the length of the run
(two environment variables), and `build_claude_argv` appends `session_argv()`
to every session argv. Outside a run neither variable is set and the argv is
unchanged.

The profile is the project's `agent-settings.json` or the packaged default,
plus one allow rule per `verification.yml` gate command (T02).
"""

from __future__ import annotations

import contextlib
import importlib.resources
import json
import os
import threading
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Mapping, Optional

from . import _miniyaml
from . import agent_policy

__all__ = (
    "MODE_ENV",
    "SETTINGS_ENV",
    "SessionProfile",
    "SessionProfileError",
    "resolve_session_profile",
    "activated",
    "session_argv",
    "with_session_argv",
    "allow_gate_oracle",
    "denial_labels",
    "note_denials",
    "drain_denials",
)

MODE_ENV = "SPECFUSE_SESSION_PERMISSION_MODE"
SETTINGS_ENV = "SPECFUSE_SESSION_SETTINGS"

_PROJECT_FILE = "agent-settings.json"
_EXAMPLE_FILE = "agent-settings.json.example"


class SessionProfileError(Exception):
    """The project's profile file cannot be used; the run must not start."""

    def __init__(self, path, reason: str):
        self.path = str(path)
        self.reason = reason
        super().__init__(f"{self.path}: {reason}")


@dataclass(frozen=True)
class SessionProfile:
    mode: str
    settings: dict = field(default_factory=dict)
    source: str = "default"
    rationale: Optional[str] = None
    ignored_reason: Optional[str] = None


def _packaged_example_text() -> str:
    return (
        importlib.resources.files("specfuse.loop")
        .joinpath("data", _EXAMPLE_FILE)
        .read_text(encoding="utf-8")
    )


def _load_settings(path, text: str) -> dict:
    try:
        settings = json.loads(text)
    except ValueError as exc:
        raise SessionProfileError(path, f"invalid JSON ({exc})") from exc
    if not isinstance(settings, dict):
        raise SessionProfileError(path, "top level must be a JSON object")
    permissions = settings.get("permissions", {})
    if not isinstance(permissions, dict):
        raise SessionProfileError(path, "`permissions` must be an object")
    allow = permissions.get("allow", [])
    if not isinstance(allow, list) or not all(isinstance(x, str) for x in allow):
        raise SessionProfileError(
            path, "`permissions.allow` must be a list of strings"
        )
    return settings


def _gate_commands(verification_path: Path) -> list:
    try:
        data = _miniyaml.parse(verification_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, _miniyaml.MiniYAMLError):
        return []
    if not isinstance(data, dict):
        return []
    commands = []
    for gates in data.values():
        if not isinstance(gates, list):
            continue
        for gate in gates:
            if not isinstance(gate, dict):
                continue
            command = gate.get("command")
            if isinstance(command, str) and command.strip():
                commands.append(command.strip())
            narrow = gate.get("narrow_command")
            if isinstance(narrow, str):
                prefix = narrow.split("{", 1)[0].strip()
                if prefix:
                    commands.append(prefix)
    return commands


def resolve_session_profile(
    specfuse_dir: Optional[Path] = None,
    policy_path: Optional[str] = None,
) -> SessionProfile:
    """The profile an agent run's sessions carry: the project's
    `agent-settings.json` when present, else the packaged default, plus one
    allow rule per `verification.yml` gate command. Raises
    `SessionProfileError` for an unusable project file."""
    specfuse_dir = Path(specfuse_dir) if specfuse_dir is not None else Path(".specfuse")
    project = specfuse_dir / _PROJECT_FILE
    if project.is_file():
        try:
            text = project.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            raise SessionProfileError(project, f"unreadable ({exc})") from exc
        settings = _load_settings(project, text)
        source = "project"
    else:
        settings = _load_settings(_EXAMPLE_FILE, _packaged_example_text())
        source = "default"
    settings = json.loads(json.dumps(settings))
    permissions = settings.setdefault("permissions", {})
    allow = permissions.setdefault("allow", [])
    for command in _gate_commands(specfuse_dir / "verification.yml"):
        rule = f"Bash({command}:*)"
        if rule not in allow:
            allow.append(rule)
    if policy_path is None:
        policy_path = str(specfuse_dir / "agent-policy.yml")
    mode, rationale, ignored = agent_policy.resolve_session_permission(policy_path)
    return SessionProfile(
        mode=mode,
        settings=settings,
        source=source,
        rationale=rationale,
        ignored_reason=ignored,
    )


_DENIAL_LOCK = threading.Lock()
_DENIALS: Counter = Counter()
_ACTIVE_DEPTH = 0


def denial_labels(envelope_denials) -> list:
    """Labels for an envelope's `permission_denials`: `Bash(<first word>)`,
    `Tool(<file_path or path>)` for file tools, else the bare tool name."""
    labels = []
    if not isinstance(envelope_denials, (list, tuple)):
        return labels
    for denial in envelope_denials:
        if not isinstance(denial, dict):
            continue
        tool = denial.get("tool_name")
        if not isinstance(tool, str) or not tool:
            continue
        tool_input = denial.get("tool_input")
        if not isinstance(tool_input, dict):
            tool_input = {}
        detail = None
        if tool == "Bash":
            command = tool_input.get("command")
            if isinstance(command, str) and command.split():
                detail = command.split()[0]
        else:
            for key in ("file_path", "path"):
                value = tool_input.get(key)
                if isinstance(value, str) and value:
                    detail = value
                    break
        labels.append(f"{tool}({detail})" if detail else tool)
    return labels


def note_denials(labels) -> None:
    """Count denied-call labels; a no-op outside `activated(...)`."""
    with _DENIAL_LOCK:
        if _ACTIVE_DEPTH > 0:
            _DENIALS.update(labels)


def drain_denials() -> Counter:
    """Return the counted labels and empty the collector."""
    with _DENIAL_LOCK:
        drained = Counter(_DENIALS)
        _DENIALS.clear()
        return drained


@contextlib.contextmanager
def activated(profile: SessionProfile) -> Iterator[SessionProfile]:
    """Set both variables for the block; restore prior values on exit,
    exceptions included."""
    global _ACTIVE_DEPTH
    previous = {k: os.environ.get(k) for k in (MODE_ENV, SETTINGS_ENV)}
    with _DENIAL_LOCK:
        if _ACTIVE_DEPTH == 0:
            _DENIALS.clear()
        _ACTIVE_DEPTH += 1
    os.environ[MODE_ENV] = profile.mode
    os.environ[SETTINGS_ENV] = json.dumps(
        profile.settings, separators=(",", ":"), sort_keys=True
    )
    try:
        yield profile
    finally:
        with _DENIAL_LOCK:
            _ACTIVE_DEPTH -= 1
            if _ACTIVE_DEPTH == 0:
                _DENIALS.clear()
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


def allow_gate_oracle(oracle: Optional[str]) -> None:
    """Allow the gate's own `feature_oracle` in the active profile (#3816).

    The oracle lives in `GATE-NN.md`, not in `verification.yml`, so the
    profile `resolve_session_profile` built does not allow it; under
    `dontAsk` the judge would be denied re-running it and answer `not_met`.
    The driver calls this for the gate it is about to work. A no-op when no
    profile is active (a hand-run driver) or the gate declares no oracle.
    """
    if not isinstance(oracle, str) or not oracle.strip():
        return
    raw = os.environ.get(SETTINGS_ENV)
    if not os.environ.get(MODE_ENV) or not raw:
        return
    try:
        settings = json.loads(raw)
    except ValueError:
        return
    if not isinstance(settings, dict):
        return
    permissions = settings.setdefault("permissions", {})
    if not isinstance(permissions, dict):
        return
    allow = permissions.setdefault("allow", [])
    if not isinstance(allow, list):
        return
    rule = f"Bash({oracle.strip()}:*)"
    if rule not in allow:
        allow.append(rule)
    os.environ[SETTINGS_ENV] = json.dumps(
        settings, separators=(",", ":"), sort_keys=True)


def session_argv(environ: Optional[Mapping[str, str]] = None) -> list:
    """`claude` flags for the active profile, or `[]` when none is active."""
    env = os.environ if environ is None else environ
    mode = env.get(MODE_ENV)
    settings = env.get(SETTINGS_ENV)
    if not mode or not settings:
        return []
    return [
        "--permission-mode", mode,
        "--setting-sources", "project",
        "--settings", settings,
    ]


def with_session_argv(argv: list, environ: Optional[Mapping[str, str]] = None) -> list:
    """*argv* plus the active profile's flags, or *argv* itself when none is.

    For an argv that already carries its own inline `--settings` (`/fix-bug`'s,
    #3962): the two are merged into one flag, so neither can replace the other.
    """
    profile = session_argv(environ)
    if not profile:
        return argv
    settings = json.loads(profile[-1])
    rest = list(argv)
    if "--settings" in rest:
        at = rest.index("--settings")
        own = json.loads(rest[at + 1])
        del rest[at:at + 2]
        env = {**settings.get("env", {}), **own.pop("env", {})}
        settings = {**settings, **own, **({"env": env} if env else {})}
    return rest + profile[:-1] + [json.dumps(settings, separators=(",", ":"))]
