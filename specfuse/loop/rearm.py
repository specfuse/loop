#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Re-arm a blocked work unit in one frontmatter write (FEAT-LOOP-2026-0264).

  python3 -m specfuse.loop.rearm <WU-ID> --reason "<one line>" [--feature <ID>]

Flips a `blocked_human` unit to `pending`, zeroes `attempts`, bumps
`re_arm_count`, appends a `re_arm_history` entry (the shape
`/unblock-wu` §3 documents) and prints the resume command. The new
frontmatter is built in memory and written once, so a crash cannot leave a
half-applied re-arm.
"""

from __future__ import annotations

import argparse
import re
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Sequence

from . import loop

__all__ = ("main", "rearm")


def _resolve(wu_id: str, feature_arg: Optional[str]):
    """(feature_dir, ref) for *wu_id*; exits 1 naming the id when unknown."""
    try:
        if feature_arg is None and "/" in wu_id:
            feature_dir = loop._resolve_feature_dir(
                loop._feature_arg_for_wu_id(wu_id))
        else:
            feature_dir = loop.find_feature(feature_arg)
        _fm, gates = loop.load_graph(feature_dir)
    except SystemExit as exc:
        if exc.code not in (None, 0):
            print(f"ERROR: cannot resolve {wu_id!r}: {exc.code}",
                  file=sys.stderr)
        raise SystemExit(1) from None
    ref = next(
        (ref for gate in gates for ref in gate.refs
         if wu_id in (ref["id"], ref["id"].rsplit("/", 1)[-1])), None)
    if ref is None:
        print(f"ERROR: no work unit {wu_id!r} in {feature_dir.name}'s PLAN.md "
              f"graph", file=sys.stderr)
        raise SystemExit(1)
    return feature_dir, ref


def _top_level(block: list[str], key: str) -> Optional[int]:
    pat = re.compile(rf"^{re.escape(key)}:")
    for idx, line in enumerate(block):
        if pat.match(line):
            return idx
    return None


def _set_scalar(block: list[str], key: str, value) -> None:
    rendered = f"{key}: {loop._render_frontmatter_scalar(value)}"
    idx = _top_level(block, key)
    if idx is None:
        block.append(rendered)
    else:
        block[idx] = rendered


def _history_entry(fm: dict, reason: str, now: str) -> list[str]:
    def num(key):
        try:
            return float(fm.get(key) or 0.0)
        except (TypeError, ValueError):
            return 0.0

    q = loop._render_frontmatter_scalar
    return [
        "  -",
        f"    timestamp: {now}",
        f"    prior_status: {q(str(fm.get('status', '')))}",
        f"    prior_attempts: {loop._int_or_zero(fm.get('attempts'))}",
        f"    prior_cost_usd: {num('cost_usd')}",
        f"    prior_duration_seconds: {num('duration_seconds')}",
        f"    reason: {q(reason)}",
    ]


def rearm(path: Path, reason: str, now: Optional[str] = None) -> None:
    """Re-arm the unit file *path* with a single write."""
    fm, _body = loop.read_frontmatter(path)
    lines = path.read_text().splitlines()
    j = 1
    while j < len(lines) and not loop.FM.match(lines[j]):
        j += 1
    block = lines[1:j]
    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry = _history_entry(fm, reason, now)

    _set_scalar(block, "status", "pending")
    _set_scalar(block, "attempts", 0)
    _set_scalar(block, "re_arm_count", loop._int_or_zero(fm.get("re_arm_count")) + 1)

    start = _top_level(block, "re_arm_history")
    if start is None:
        block += ["re_arm_history:", *entry]
    else:
        end = start + 1
        while end < len(block):
            line = block[end]
            if line.strip() == "" or line[0] in " \t-":
                end += 1
                continue
            break
        while end > start + 1 and block[end - 1].strip() == "":
            end -= 1
        if block[start].strip() != "re_arm_history:":
            # inline form (`re_arm_history: []`): replace with a block list
            block[start] = "re_arm_history:"
        block[end:end] = entry
    new = ["---", *block, "---", *lines[j + 1:]]
    path.write_text("\n".join(new) + "\n")


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python3 -m specfuse.loop.rearm",
        description="Re-arm a blocked work unit in one frontmatter write.")
    ap.add_argument("wu_id", help="work-unit id, e.g. FEAT-2026-0039/T02 or T02")
    ap.add_argument("--reason", required=True,
                    help="one-line re-arm rationale")
    ap.add_argument("--feature", default=None,
                    help="feature id or folder when WU_ID is a bare T-number")
    args = ap.parse_args(argv)

    feature_dir, ref = _resolve(args.wu_id, args.feature)
    path = feature_dir / ref["file"]
    rearm(path, args.reason.strip())
    fm, _graph = loop.load_graph(feature_dir)
    feature_id = fm.get("feature_id") or feature_dir.name
    print(loop.resume_command_for(feature_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
