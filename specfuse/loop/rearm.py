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
    """(feature_dir, ref, gate) for *wu_id*; exits 1 naming the id when unknown."""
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
    found = next(
        ((ref, gate) for gate in gates for ref in gate.refs
         if wu_id in (ref["id"], ref["id"].rsplit("/", 1)[-1])), None)
    if found is None:
        print(f"ERROR: no work unit {wu_id!r} in {feature_dir.name}'s PLAN.md "
              f"graph", file=sys.stderr)
        raise SystemExit(1)
    return feature_dir, found[0], found[1]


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


REARMABLE = ("blocked_human for every non-human type; done for "
             "close and close-intermediate units")
_CLOSE_TYPES = ("close", "close-intermediate")
_SPINNING = "spinning_signature_repeat"


def refusal(fm: dict, wu_id: str, reason: str, reproduced: bool = False,
            override: bool = False) -> Optional[str]:
    """One plain-English line naming why *fm* may not be re-armed, or None."""
    if not reason.strip():
        return "refused: --reason must be a non-empty rationale"
    wu_type = str(fm.get("type") or "")
    status = str(fm.get("status") or "")
    if wu_type == loop.HUMAN_WU_TYPE:
        return (f"refused: {wu_id} is a type: human unit and is never "
                f"re-armed; run /unblock-wu {wu_id} --done --evidence "
                f"\"<what you did>\" instead")
    if not (status == "blocked_human"
            or (status == "done" and wu_type in _CLOSE_TYPES)):
        return (f"refused: {wu_id} has status {status or '<none>'!r} and "
                f"type {wu_type or '<none>'!r}; re-armable: {REARMABLE}")
    spinning = fm.get("escalation_reason") == _SPINNING
    if (reproduced or override) and not spinning:
        return (f"refused: --reproduced/--override apply only to a unit "
                f"escalated with escalation_reason: {_SPINNING}; "
                f"{wu_id} was not")
    if spinning and not (reproduced or override):
        sig = fm.get("escalation_failure_signature") or "<unrecorded>"
        return (f"refused: {wu_id} escalated on {_SPINNING} "
                f"(signature: {sig}); reproduce the failure and pass "
                f"--reproduced, or pass --override to bypass explicitly")
    return None


def _gate_reopen(gate) -> Optional[Path]:
    """The gate file when it reads `awaiting_review`, else None."""
    if gate is None:
        return None
    try:
        fm, _ = loop.read_frontmatter(gate.file)
    except OSError:
        return None
    return gate.file if str(fm.get("status") or "") == "awaiting_review" \
        else None


def _plan(path: Path, reason: str, now: Optional[str], reproduced: bool,
          override: bool):
    """(new_text, change_lines) for re-arming *path*; writes nothing."""
    fm, _body = loop.read_frontmatter(path)
    lines = path.read_text().splitlines()
    j = 1
    while j < len(lines) and not loop.FM.match(lines[j]):
        j += 1
    block = lines[1:j]
    now = now or datetime.now(timezone.utc).isoformat(timespec="seconds")
    entry = _history_entry(fm, reason, now)
    changes: list[str] = []

    def put(key, value):
        _set_scalar(block, key, value)
        changes.append(f"set {key}: {loop._render_frontmatter_scalar(value)}")

    put("status", "pending")
    put("attempts", 0)
    put("re_arm_count", loop._int_or_zero(fm.get("re_arm_count")) + 1)
    if reproduced:
        put("reproduced_signature",
            str(fm.get("escalation_failure_signature") or ""))
    if override:
        put("re_arm_override", "true")
    if (str(fm.get("type") or "") in _CLOSE_TYPES
            and _top_level(block, "verdict") is not None):
        del block[_top_level(block, "verdict")]
        changes.append("remove verdict")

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
    changes.append("add re_arm_history entry:")
    changes.extend(f"  {line}" for line in entry)
    new = ["---", *block, "---", *lines[j + 1:]]
    return "\n".join(new) + "\n", changes


def rearm(path: Path, reason: str, now: Optional[str] = None,
          reproduced: bool = False, override: bool = False) -> None:
    """Re-arm the unit file *path* with a single write."""
    text, _changes = _plan(path, reason, now, reproduced, override)
    path.write_text(text)


def main(argv: Optional[Sequence[str]] = None) -> int:
    ap = argparse.ArgumentParser(
        prog="python3 -m specfuse.loop.rearm",
        description="Re-arm a blocked work unit in one frontmatter write.")
    ap.add_argument("wu_id", help="work-unit id, e.g. FEAT-2026-0039/T02 or T02")
    ap.add_argument("--reason", required=True,
                    help="one-line re-arm rationale")
    ap.add_argument("--feature", default=None,
                    help="feature id or folder when WU_ID is a bare T-number")
    flags = ap.add_mutually_exclusive_group()
    flags.add_argument("--reproduced", action="store_true",
                       help="attest the escalated spinning failure was "
                            "reproduced (sets reproduced_signature)")
    flags.add_argument("--override", action="store_true",
                       help="explicit bypass of the reproduction gate "
                            "(sets re_arm_override: true)")
    ap.add_argument("--dry-run", action="store_true",
                    help="print the planned changes and write nothing")
    args = ap.parse_args(argv)

    feature_dir, ref, gate = _resolve(args.wu_id, args.feature)
    path = feature_dir / ref["file"]
    fm0, _ = loop.read_frontmatter(path)
    why = refusal(fm0, args.wu_id, args.reason, args.reproduced,
                  args.override)
    if why:
        print(f"ERROR: {why}", file=sys.stderr)
        return 2
    reason = args.reason.strip()
    if args.dry_run:
        _text, changes = _plan(path, reason, None, args.reproduced,
                               args.override)
        print(f"dry run: would re-arm {args.wu_id}; nothing written")
        print("\n".join(changes))
        gate_file = _gate_reopen(gate)
        if gate_file is not None:
            print(f"set gate {gate_file.name} status: open "
                  f"(was awaiting_review)")
        return 0
    rearm(path, reason, reproduced=args.reproduced, override=args.override)
    gate_file = _gate_reopen(gate)
    if gate_file is not None:
        loop.write_frontmatter_field(gate_file, "status", "open")
    fm, _graph = loop.load_graph(feature_dir)
    feature_id = fm.get("feature_id") or feature_dir.name
    from . import lint_plan
    findings = lint_plan.lint(feature_dir)
    errs = [f for f in findings if not f.startswith("WARN")]
    if findings:
        print("\n".join(findings), file=sys.stderr)
    if errs:
        print(f"re-arm of {args.wu_id} was written, but the feature fails "
              f"lint; resume command withheld until it is fixed",
              file=sys.stderr)
        return 1
    print(loop.resume_command_for(feature_id))
    return 0


if __name__ == "__main__":
    sys.exit(main())
