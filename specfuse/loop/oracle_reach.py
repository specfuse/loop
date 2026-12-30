#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Static check: does a gate's `feature_oracle` name a file a later unit creates?

An oracle that names a file no unit has produced yet is red after every unit
that runs before the producer, so the first attempt of the first unit can never
pass the driver's per-attempt oracle (FEAT-LOOP-2026-0262, gate 2). This module
reads the plan and the units' frontmatter, never runs the oracle, and reports
one `Finding` per (gate, needed path) with the units it is red after and the
fix (FEAT-LOOP-2026-0265, PLAN.md decisions 5-18).

`lint_plan.py` owns printing and severity; this module owns the mapping, the
dispatch-order simulation and the finding type.
"""

from __future__ import annotations

import re
import shlex
from dataclasses import dataclass
from pathlib import Path

# A unit that never lands its `produces:` whatever the order (PLAN.md decision 7).
_NEVER_LANDS = frozenset({"blocked_human", "abandoned"})
# A feature past this is not worth warning about (decision 15).
_FINISHED_FEATURE = frozenset({"done", "abandoned"})


@dataclass(frozen=True)
class Finding:
    """One needed-but-absent file a gate's oracle reaches."""

    gate: str                   # "<feature>/GATE-NN"
    path: str                   # repository-relative path the oracle needs
    reached_by: str             # the command token or rendered item that reaches it
    producers: tuple            # unit IDs that list it in `produces:`
    red_after: tuple            # unit IDs the oracle is red after
    first_unit: str             # the first unit the driver runs
    definite: bool = True


def _command_tokens(command: str) -> set[str]:
    """Every path-like candidate in an oracle command (decision 6(a)).

    Each shell token yields itself, the part before `::` (a pytest node id) and
    the part after `=` (`--rootdir=x`, `FILE=x`). Operators such as `&&` split
    tokens; quotes are removed.
    """
    try:
        lexer = shlex.shlex(command, posix=True, punctuation_chars=True)
        lexer.whitespace_split = True
        tokens = list(lexer)
    except ValueError:
        tokens = command.split()
    out: set[str] = set()
    for tok in tokens:
        for cand in (tok, tok.split("::", 1)[0], tok.split("=", 1)[-1],
                     tok.split("=", 1)[-1].split("::", 1)[0]):
            cand = cand.strip().strip("\"'")
            if cand.startswith("./"):
                cand = cand[2:]
            if cand:
                out.add(cand)
    return out


def _item_in_command(item: str, command: str) -> bool:
    """True when *item* appears in *command* at a dotted segment boundary:
    `tests.test_x` matches `tests.test_x.Cls.test_y`, not `tests.test_xy`."""
    return re.search(
        r"(?<![\w.])" + re.escape(item) + r"(?![\w])", command) is not None


def _is_substantive(wu: dict) -> bool:
    wu_type = str(wu["type"])
    return wu_type == "implementation" or wu_type.startswith("qa")


def _load_units(feature_dir: Path, gate_ref: dict) -> list[dict]:
    from .lint_plan import read_frontmatter  # lint_plan imports this module

    units: list[dict] = []
    for ref in gate_ref.get("work_units") or []:
        if not isinstance(ref, dict) or "file" not in ref:
            continue
        try:
            fm, _ = read_frontmatter(feature_dir / ref["file"])
        except Exception:  # noqa: BLE001 - an unreadable unit is another check's finding
            continue
        produces = fm.get("produces") or []
        if not isinstance(produces, list):
            produces = []
        units.append({
            "id": str(ref.get("id", fm.get("id", ref["file"]))),
            "type": fm.get("type", "implementation"),
            "status": str(fm.get("status", "pending")),
            "produces": [str(p) for p in produces if isinstance(p, str)],
        })
    return units


def _red_after(units: list[dict], path: str) -> list[str]:
    """Substantive units the oracle is red after: the driver's order is plan
    order, every unit passing, `done` units already landed."""
    landed = any(path in u["produces"] for u in units if u["status"] == "done")
    red: list[str] = []
    for u in units:
        if u["status"] == "done":
            continue
        if u["status"] not in _NEVER_LANDS and path in u["produces"]:
            landed = True
        if not landed and _is_substantive(u) and u["status"] not in _NEVER_LANDS:
            red.append(u["id"])
    return red


def oracle_reach_findings(feature_dir, cfg=None, gates=None) -> list[Finding]:
    """Findings for every open gate of *feature_dir* whose oracle needs a file
    a later unit produces.

    *cfg* is the parsed `verification.yml` (accepted for the selection formats
    later units read from it); *gates* optionally restricts the gate numbers
    examined.
    """
    from . import plan_baseline
    from .lint_plan import read_frontmatter
    from .loop import DEFAULT_NARROW_SELECTION_CONFIG, render_selected_tests

    feature_dir = Path(feature_dir).resolve()
    if len(feature_dir.parents) < 3:
        return []
    root = feature_dir.parents[2]
    try:
        plan_fm, _ = read_frontmatter(feature_dir / "PLAN.md")
        graph = plan_baseline.load_plan_graph(feature_dir)
    except Exception:  # noqa: BLE001 - another check reports an unreadable plan
        return []
    if plan_fm.get("status") in _FINISHED_FEATURE:
        return []
    feature_id = plan_fm.get("feature_id", feature_dir.name)
    sel_cfg = DEFAULT_NARROW_SELECTION_CONFIG
    roots = tuple(sel_cfg["test_roots"])

    findings: list[Finding] = []
    for gate_ref in graph.get("gates") or []:
        if not isinstance(gate_ref, dict) or "file" not in gate_ref:
            continue
        if gates is not None and gate_ref.get("gate") not in gates:
            continue
        try:
            gfm, _ = read_frontmatter(feature_dir / gate_ref["file"])
        except Exception:  # noqa: BLE001
            continue
        oracle = gfm.get("feature_oracle")
        if gfm.get("status") == "passed" or not (
                isinstance(oracle, str) and oracle.strip()):
            continue
        units = _load_units(feature_dir, gate_ref)
        first = next((u["id"] for u in units
                      if u["status"] != "done" and u["status"] not in _NEVER_LANDS
                      and _is_substantive(u)), None)
        if first is None:
            continue
        tokens = _command_tokens(oracle)
        label = f"{feature_id}/{Path(gate_ref['file']).stem}"
        seen: set[str] = set()
        for u in units:
            for path in u["produces"]:
                if path in seen or (root / path).exists():
                    continue
                seen.add(path)
                reached = path if path in tokens else None
                if reached is None and path.startswith(roots):
                    for item in render_selected_tests([path], sel_cfg):
                        if _item_in_command(item, oracle):
                            reached = item
                            break
                if reached is None:
                    continue
                red = _red_after(units, path)
                if not red:
                    continue
                producers = tuple(p["id"] for p in units if path in p["produces"])
                findings.append(Finding(
                    gate=label, path=path, reached_by=reached,
                    producers=producers, red_after=tuple(red),
                    first_unit=first))
    return findings


def format_finding(f: Finding) -> str:
    """One line per needed path (PLAN.md decision 18)."""
    tag = "" if f.definite else " (probable)"
    return (
        f"{f.gate}: oracle-reach{tag}: `feature_oracle` needs `{f.path}` "
        f"(reached as `{f.reached_by}`), which does not exist yet; "
        f"{', '.join(f.producers)} produces it, so the oracle is red after "
        f"{', '.join(f.red_after)}. Fix: have {f.first_unit}, the first unit "
        f"the driver runs, create it as a skipped skeleton (each case "
        f"`unittest.skip`-ped naming the unit that fills it) and list it in "
        f"its `produces:`; see FEAT-LOOP-2026-0262."
    )
