# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Permission profile carried by every headless session an agent run spawns
(FEAT-LOOP-2026-0259/T01, issue #3642).

`run_agent` resolves a `SessionProfile`, activates it for the length of the run
(two environment variables), and `build_claude_argv` appends `session_argv()`
to every session argv. Outside a run neither variable is set and the argv is
unchanged.

Walking skeleton: the profile is a minimal hard-coded allowlist. T02 replaces
it with the real default and the `verification.yml` rules.
"""

from __future__ import annotations

import contextlib
import json
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterator, Mapping, Optional

__all__ = (
    "MODE_ENV",
    "SETTINGS_ENV",
    "SessionProfile",
    "resolve_session_profile",
    "activated",
    "session_argv",
)

MODE_ENV = "SPECFUSE_SESSION_PERMISSION_MODE"
SETTINGS_ENV = "SPECFUSE_SESSION_SETTINGS"

#: Stub allowlist (T01 only); T02 derives the real one.
_MINIMAL_ALLOW = ["Read", "Edit", "Write", "Glob", "Grep"]


@dataclass(frozen=True)
class SessionProfile:
    mode: str
    settings: dict = field(default_factory=dict)
    source: str = "default"


def resolve_session_profile(specfuse_dir: Optional[Path] = None) -> SessionProfile:
    """The profile an agent run's sessions carry. Minimal in T01."""
    return SessionProfile(
        mode="dontAsk",
        settings={"permissions": {"allow": list(_MINIMAL_ALLOW)}},
        source="default",
    )


@contextlib.contextmanager
def activated(profile: SessionProfile) -> Iterator[SessionProfile]:
    """Set both variables for the block; restore prior values on exit,
    exceptions included."""
    previous = {k: os.environ.get(k) for k in (MODE_ENV, SETTINGS_ENV)}
    os.environ[MODE_ENV] = profile.mode
    os.environ[SETTINGS_ENV] = json.dumps(
        profile.settings, separators=(",", ":"), sort_keys=True
    )
    try:
        yield profile
    finally:
        for key, value in previous.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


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
