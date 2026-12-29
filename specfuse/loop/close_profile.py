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

import sys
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


SOURCE_EXPLICIT = "explicit"
SOURCE_INITIATIVE = "initiative"
SOURCE_DEFAULT = "default"


class DeclaredProfile(NamedTuple):
    """The profile PLAN.md frontmatter asks for, and where that came from."""

    profile: str
    source: str  # SOURCE_EXPLICIT | SOURCE_INITIATIVE | SOURCE_DEFAULT
    reason: str = ""


def declared_close_profile(plan_fm: dict) -> DeclaredProfile:
    """The profile PLAN.md frontmatter asks for, and its source.

    An explicit ``close_profile:`` wins, in both directions. Without one, a
    non-empty string ``initiative:`` (the reading
    ``loop._initiative_without_roadmap_row`` uses) resolves to ``light`` from
    source ``initiative``; anything else resolves to ``full`` from ``default``.
    An explicit value outside ``CLOSE_PROFILES`` resolves to ``full`` (source
    ``explicit``) — ``lint_plan`` rejects it, and the stricter profile is the
    safe reading until it does.
    """
    explicit = plan_fm.get(CLOSE_PROFILE_KEY)
    if explicit is not None:
        if isinstance(explicit, str) and explicit in CLOSE_PROFILES:
            return DeclaredProfile(
                explicit, SOURCE_EXPLICIT,
                f"{CLOSE_PROFILE_KEY}: {explicit} declared in PLAN.md",
            )
        return DeclaredProfile(
            FULL, SOURCE_EXPLICIT,
            f"{CLOSE_PROFILE_KEY}: {explicit!r} is not one of {list(CLOSE_PROFILES)}",
        )
    initiative = plan_fm.get("initiative")
    if isinstance(initiative, str) and initiative.strip():
        return DeclaredProfile(
            LIGHT, SOURCE_INITIATIVE,
            "adopted feature (initiative: set) defaults to light",
        )
    return DeclaredProfile(
        FULL, SOURCE_DEFAULT, "no initiative: and no close_profile: — defaults to full",
    )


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
        return EffectiveProfile(declared.profile, declared.reason)
    if gate_n is None:
        return EffectiveProfile(FULL, "gate not identified — closes under full")
    from . import loop  # imported here: loop is heavy and imports this module

    if loop.reflection_required(feature_dir, gate_n):
        return EffectiveProfile(
            FULL,
            f"gate {gate_n} went off plan (loop.reflection_required) — "
            f"{declared.reason}, held to full",
        )
    return EffectiveProfile(declared.profile, declared.reason)


def _first_open_gate(feature_dir: Path) -> int | None:
    """The first gate in the PLAN graph whose GATE file is not ``passed``."""
    from .plan_baseline import load_plan_graph

    graph = load_plan_graph(feature_dir)
    gates = graph.get("gates") or []
    for gate in gates:
        status = None
        gate_file = gate.get("file")
        if gate_file:
            try:
                gfm, _ = read_frontmatter(feature_dir / gate_file)
                status = gfm.get("status")
            except Exception:  # noqa: BLE001 - an unreadable gate file counts as not passed
                status = None
        if status != "passed":
            return int(gate["gate"])
    return int(gates[-1]["gate"]) if gates else None


def describe(feature_dir: Path, gate_n: int | None = None) -> str:
    """The one-line display: effective profile, its source and the gate state."""
    feature_dir = Path(feature_dir)
    plan_fm, _ = read_frontmatter(feature_dir / "PLAN.md")
    declared = declared_close_profile(plan_fm)
    if gate_n is None:
        try:
            gate_n = _first_open_gate(feature_dir)
        except Exception:  # noqa: BLE001 - no readable graph: report without a gate
            gate_n = None
    effective = effective_close_profile(feature_dir, gate_n)
    if declared.source == SOURCE_INITIATIVE:
        origin = f"initiative {plan_fm.get('initiative')}"
    elif declared.source == SOURCE_EXPLICIT:
        origin = f"{CLOSE_PROFILE_KEY}: declared"
    else:
        origin = "default"
    if effective.profile != declared.profile:
        gate_part = f"gate {gate_n} off plan ({effective.reason})"
    elif gate_n is None:
        gate_part = "no gate identified"
    elif declared.profile == LIGHT:
        gate_part = f"gate {gate_n} on plan"
    else:
        gate_part = f"gate {gate_n}"
    return f"close profile: {effective.profile} ({origin}; {gate_part})"


def main(argv: list[str] | None = None) -> int:
    import argparse

    ap = argparse.ArgumentParser(
        prog="python3 -m specfuse.loop.close_profile",
        description="Print the effective close profile of a feature and why.",
    )
    ap.add_argument("feature_dir", type=Path)
    ap.add_argument("--gate", type=int, default=None,
                    help="gate number (default: the first gate not passed)")
    args = ap.parse_args(argv)
    if not (args.feature_dir / "PLAN.md").is_file():
        print(f"close_profile: no PLAN.md in {args.feature_dir}", file=sys.stderr)
        return 2
    print(describe(args.feature_dir, args.gate))
    return 0


if __name__ == "__main__":
    sys.exit(main())
