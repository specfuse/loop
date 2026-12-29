#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Close profiles — FEAT-LOOP-2026-0272.

A feature's closing ceremony comes in two shapes, chosen in PLAN.md
frontmatter as ``close_profile: full | light``. ``full`` is today's ceremony.
``light`` drops the lesson requirement (close-b, close-intermediate-b) and
keeps everything else. A PLAN with a non-empty ``initiative:`` (an adopted
feature) defaults to ``light``; any other PLAN defaults to ``full``.

A declared ``light`` is held to ``full`` when the gate went off plan, by the
one signal the reflective close sections already read:
``loop.reflection_required``. ``effective_close_profile`` is the single
function that decides; ``lint --closing``, the driver's closing guards and
(later units) the dispatch skeleton and prompt all read it. The result is
computed at use and never stored, so a gate that goes off plan between the
skeleton and the guard is held to ``full`` by the guard.
"""

from __future__ import annotations

from pathlib import Path
from typing import NamedTuple

from .lint_plan import read_frontmatter

CLOSE_PROFILE_KEY = "close_profile"
FULL = "full"
LIGHT = "light"
CLOSE_PROFILES = (FULL, LIGHT)


class EffectiveProfile(NamedTuple):
    """The resolved profile and the one-line reason for it."""

    profile: str
    reason: str


def declared_close_profile(plan_fm: dict) -> EffectiveProfile:
    """The profile PLAN.md frontmatter asks for, and where that came from.

    An explicit ``close_profile:`` wins. Without one, a non-empty string
    ``initiative:`` (the reading ``loop._initiative_without_roadmap_row`` uses)
    resolves to ``light`` and anything else to ``full``. An explicit value
    outside ``CLOSE_PROFILES`` resolves to ``full`` — ``lint_plan`` rejects it,
    and the stricter profile is the safe reading until it does.
    """
    explicit = plan_fm.get(CLOSE_PROFILE_KEY)
    if explicit is not None:
        if isinstance(explicit, str) and explicit in CLOSE_PROFILES:
            return EffectiveProfile(explicit, f"{CLOSE_PROFILE_KEY}: {explicit} declared in PLAN.md")
        return EffectiveProfile(
            FULL,
            f"{CLOSE_PROFILE_KEY}: {explicit!r} is not one of {list(CLOSE_PROFILES)}",
        )
    initiative = plan_fm.get("initiative")
    if isinstance(initiative, str) and initiative.strip():
        return EffectiveProfile(LIGHT, "adopted feature (initiative: set) defaults to light")
    return EffectiveProfile(FULL, "no initiative: and no close_profile: — defaults to full")


def effective_close_profile(feature_dir: Path, gate_n: int | None) -> EffectiveProfile:
    """The profile a close for *gate_n* is held to, and why.

    Fails closed to ``full``: an unreadable PLAN.md, an unknown gate, or an
    off-plan gate (``loop.reflection_required``) all resolve to ``full``.
    """
    feature_dir = Path(feature_dir)
    plan_path = feature_dir / "PLAN.md"
    try:
        plan_fm, _ = read_frontmatter(plan_path)
    except Exception:  # noqa: BLE001 - an unreadable PLAN keeps the full ceremony
        return EffectiveProfile(FULL, "PLAN.md unreadable — closes under full")
    declared = declared_close_profile(plan_fm)
    if declared.profile != LIGHT:
        return declared
    if gate_n is None:
        return EffectiveProfile(FULL, "gate not identified — closes under full")
    from . import loop  # imported here: loop is heavy and imports this module

    if loop.reflection_required(feature_dir, gate_n):
        return EffectiveProfile(
            FULL,
            f"gate {gate_n} went off plan (loop.reflection_required) — "
            f"{declared.reason}, held to full",
        )
    return declared
