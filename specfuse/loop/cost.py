#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""One lifetime-cost reader shared by both cost-gated consumers.

`wu_lifetime_cost_usd` answers "what has this work unit cost over its whole
life." FEAT-2026-0067 converged the fold onto one path: every re-arm now
unconditionally folds the prior cycle's spend into `cumulative_cost_usd`
(driven by an explicit `folded_through_re_arm` marker, not by inferring state
from a value), so `cumulative_cost_usd` is the lifetime accumulator and
`re_arm_history[].prior_cost_usd` is a pure audit record of what each cycle
cost — not a second place the fold might or might not have run.

Before that migration, some already-re-armed WUs had a prior cycle's spend
survive only in `re_arm_history[].prior_cost_usd` with `cumulative_cost_usd`
absent — a pre-migration legacy shape that this module's frontmatter fallback
still tolerates for projects that have not run the FEAT-2026-0067 migration,
not an ongoing design a reader needs to branch on.

Summing frontmatter fields cannot distinguish "already folded" from "never
folded" without replaying fold history, and naive summation double-counts a
folded record. Instead this module sums `payload.cost_usd` across every
`attempt_outcome` event for the work unit in `events.jsonl` — a source that
already carries every dispatch cycle's cost exactly once, independent of fold
shape. Frontmatter is used only as a fallback for the units this repo's
corpus shows have no usable event history (see FEAT-2026-0062 criterion 9's
measurement).

Deliberately dependency-light: this module must not import `loop.py` or
`arm_eval.py` (see `arm_eval.py`'s module docstring on the `loop -> arm_eval`
direction; both existing consumers would otherwise need to reach across each
other to share this function). It imports only the standard library and the
sibling `_miniyaml` parser already used to read WU frontmatter elsewhere.

This function is called from budget brakes, so it never raises: a missing
file, an unreadable line, an absent field, or a `bool` where a number is
expected all contribute 0.0 rather than propagating an exception.
"""

from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from . import _miniyaml

_FM_MARKER = re.compile(r"^---\s*$")


def _read_frontmatter(path: Path) -> dict:
    """Best-effort frontmatter read. Any failure yields `{}`."""
    try:
        lines = path.read_text().splitlines()
    except OSError:
        return {}
    if not lines or not _FM_MARKER.match(lines[0]):
        return {}
    j = 1
    while j < len(lines) and not _FM_MARKER.match(lines[j]):
        j += 1
    try:
        return _miniyaml.parse("\n".join(lines[1:j])) or {}
    except _miniyaml.MiniYAMLError:
        return {}


def _numeric(value: object) -> float:
    """Coerce a frontmatter/event scalar to a cost float, or 0.0.

    A `bool` is rejected even though `bool` is an `int` subclass — a stray
    `cost_usd: true` must contribute nothing, not 1.0.
    """
    if isinstance(value, bool):
        return 0.0
    if isinstance(value, (int, float)):
        return float(value)
    return 0.0


def _events_cost_sum(events_path: Path, wu_id: str) -> tuple[float, bool]:
    """Return (sum, any_attempt_outcome_seen) for this WU's events.

    `any_attempt_outcome_seen` distinguishes "no events for this WU" (fall
    back to frontmatter) from "events exist but none had cost_usd" (still
    the events path — contributes 0.0, not a fallback).
    """
    try:
        lines = events_path.read_text().splitlines()
    except OSError:
        return 0.0, False

    total = 0.0
    seen = False
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(event, dict):
            continue
        if event.get("event_type") != "attempt_outcome":
            continue
        if event.get("correlation_id") != wu_id:
            continue
        seen = True
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        total += _numeric(payload.get("cost_usd"))
    return total, seen


def _parse_ts(value: object) -> "dt.datetime | None":
    """Parse an ISO timestamp (or a datetime) to an aware UTC datetime, or None.

    A naive value is read as UTC. Anything unparseable yields None.
    """
    if isinstance(value, dt.datetime):
        parsed = value
    elif isinstance(value, str) and value.strip():
        text = value.strip()
        if text.endswith(("Z", "z")):
            text = text[:-1] + "+00:00"
        try:
            parsed = dt.datetime.fromisoformat(text)
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc)


def unsettled_attempts(events_path: Path, wu_id: str,
                       settled_through: "str | dt.datetime | None") -> list[dict]:
    """Return this unit's `attempt_outcome` payloads not yet in its recorded cost.

    Unsettled means newer than the latest of three floors: `settled_through`
    (the unit's `cost_settled_through` frontmatter value, or None), the unit's
    latest `task_completed` event and its latest `re_arm_dispatched` event.
    With none of the three, every attempt counts. The two events cover an
    outcome stamped after its own cost write, and a unit last settled by a
    driver that wrote no marker. Each returned dict is a copy of the event
    payload plus a `timestamp` key holding the event's own timestamp string, in
    file order.

    Timestamps are compared as parsed datetimes, never as strings, so offset
    spellings (`+00:00`, `Z`) and microsecond widths cannot reorder them. An
    attempt whose timestamp cannot be parsed is treated as unsettled (it cannot
    be shown to pre-date a floor). Never raises: a missing file, a bad line or a
    non-dict payload contributes nothing.
    """
    try:
        lines = Path(events_path).read_text().splitlines()
    except OSError:
        return []
    floor = _parse_ts(settled_through)
    attempts: list[tuple[object, dict]] = []
    for line in lines:
        line = line.strip()
        if not line:
            continue
        try:
            event = json.loads(line)
        except (json.JSONDecodeError, ValueError):
            continue
        if not isinstance(event, dict) or event.get("correlation_id") != wu_id:
            continue
        kind = event.get("event_type")
        stamp = event.get("timestamp")
        if kind in ("task_completed", "re_arm_dispatched"):
            parsed = _parse_ts(stamp)
            if parsed is not None and (floor is None or parsed > floor):
                floor = parsed
        elif kind == "attempt_outcome" and isinstance(event.get("payload"), dict):
            attempts.append((stamp, event["payload"]))
    out: list[dict] = []
    for stamp, payload in attempts:
        parsed = _parse_ts(stamp)
        if floor is not None and parsed is not None and parsed <= floor:
            continue
        out.append({**payload, "timestamp": stamp})
    return out


def unit_cost_rows(events_path: Path, wu_ids: "list[str]") -> dict[str, dict]:
    """Return each unit's recorded cost and its partly-read attempts.

    For each id in `wu_ids`: `attempts` is its `attempt_outcome` count,
    `cost_usd` their sum (every re-arm cycle and every dead process's attempts
    included) and `partial` a list of `{attempt, timestamp, reason}`, one per
    attempt marked `usage_partial`, in file order. A unit with no events gets
    zeros. Never raises: a missing or unreadable file, a bad line or a non-dict
    payload contributes nothing.
    """
    rows = {wu_id: {"attempts": 0, "cost_usd": 0.0, "partial": []}
            for wu_id in wu_ids}
    try:
        lines = Path(events_path).read_text().splitlines()
    except (OSError, ValueError):
        return rows
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("event_type") != "attempt_outcome":
            continue
        wu_id = event.get("correlation_id")
        if not isinstance(wu_id, str) or wu_id not in rows:
            continue
        row = rows[wu_id]
        row["attempts"] += 1
        payload = event.get("payload")
        if not isinstance(payload, dict):
            continue
        row["cost_usd"] += _numeric(payload.get("cost_usd"))
        if payload.get("usage_partial"):
            row["partial"].append({
                "attempt": payload.get("attempt"),
                "timestamp": event.get("timestamp"),
                "reason": payload.get("usage_partial_reason"),
            })
    return rows


def wu_lifetime_cost_usd(wu_path: Path, events_path: Path) -> float:
    """Sum this work unit's cost across its whole life.

    Events first: sum `payload.cost_usd` across every `attempt_outcome`
    event in `events_path` whose `correlation_id` is this WU's `id`. Falls
    back to `cost_usd + cumulative_cost_usd` from `wu_path`'s frontmatter
    only when the WU has no `attempt_outcome` events at all. Never both —
    see the module docstring for why summing all three fields double-counts.
    """
    wu_path = Path(wu_path)
    events_path = Path(events_path)

    fm = _read_frontmatter(wu_path)
    wu_id = fm.get("id")

    if isinstance(wu_id, str) and wu_id:
        events_total, seen = _events_cost_sum(events_path, wu_id)
        if seen:
            return events_total

    return _numeric(fm.get("cost_usd")) + _numeric(fm.get("cumulative_cost_usd"))
