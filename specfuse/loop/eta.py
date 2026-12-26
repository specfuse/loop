# Copyright 2026 Specfuse contributors.
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The ETA in STATUS.json (FEAT-LOOP-2026-0262/T07).

Ported from the hub's Herdr `loop-progress.py` (`describe()` / `unit_time()` /
`gaps()`), pure functions over event lists and paths. It reads `halt_at`'s
`units_left`, `kind` and `gate` as inputs and decides no stop.

Rules:

- Samples are the intervals between consecutive `task_completed` timestamps of
  the feature; an interval of 3 h or more is a pause and is dropped. Under four
  own samples the most recent 40 intervals of each of the repo's eight most
  recently active other features are added (`basis: repo`, else `feature`).
- `mid = max(units_left * mean - since, 0.2 * mean)`; `since` is the time from
  the later of run start and the feature's last completion to now, while the
  run is live. `lo = mid * ETA_LOW`, `hi = mid * ETA_HIGH`.
- No ETA (`None`) with fewer than three samples, with no unit left, or when the
  halt is an `arm`, `human`, `budget` or `blocked` stop.

`ETA_LOW` / `ETA_HIGH` are this repo's measured 25th and 75th percentiles of
actual / estimate (`scripts/eta_backtest.py`), measured 2026-12-24 over 617
points. The hub's own factors were x0.66 / x1.44.
"""

from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

ETA_LOW = 0.56
ETA_HIGH = 1.46

PAUSE_SECONDS = 3 * 3600
MIN_SAMPLES = 3
OWN_ENOUGH = 4
REPO_FEATURES = 8
REPO_INTERVALS = 40
FLOOR = 0.2

# `waiting`: the stop is a time or a check, not work the loop can time.
NO_ETA_KINDS = ("arm", "human", "budget", "blocked", "waiting")


def parse_time(text) -> "dt.datetime | None":
    try:
        when = dt.datetime.fromisoformat(str(text))
    except ValueError:
        return None
    if when.tzinfo is None:
        when = when.replace(tzinfo=dt.timezone.utc)
    return when


def completion_times(events: "list[dict]") -> "list[dt.datetime]":
    """Sorted timestamps of the `task_completed` events."""
    times = []
    for event in events:
        if event.get("event_type") != "task_completed":
            continue
        when = parse_time(event.get("timestamp"))
        if when is not None:
            times.append(when)
    return sorted(times)


def intervals(times: "list[dt.datetime]") -> "list[float]":
    """Seconds between consecutive completions; pauses (3 h or more) dropped."""
    out = []
    for before, after in zip(times, times[1:], strict=False):
        gap = (after - before).total_seconds()
        if 0 <= gap < PAUSE_SECONDS:
            out.append(gap)
    return out


def read_events(path: Path) -> "list[dict]":
    events = []
    try:
        lines = Path(path).read_text(encoding="utf-8").splitlines()
    except OSError:
        return events
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            events.append(event)
    return events


def load_feature_times(features_dir: Path) -> "dict[str, list[dt.datetime]]":
    """Completion times of every feature folder under *features_dir*."""
    out = {}
    try:
        folders = sorted(p for p in Path(features_dir).iterdir() if p.is_dir())
    except OSError:
        return out
    for folder in folders:
        times = completion_times(read_events(folder / "events.jsonl"))
        if times:
            out[folder.name] = times
    return out


def repo_samples(feature_times: "dict[str, list[dt.datetime]]",
                 exclude: "str | None" = None,
                 as_of: "dt.datetime | None" = None) -> "list[float]":
    """The last 40 intervals of each of the eight most recently active other
    features. With *as_of*, only completions up to that moment count."""
    live = {}
    for name, times in feature_times.items():
        if name == exclude:
            continue
        if as_of is not None:
            times = [t for t in times if t <= as_of]
        if times:
            live[name] = times
    recent = sorted(live, key=lambda n: live[n][-1], reverse=True)
    samples: "list[float]" = []
    for name in recent[:REPO_FEATURES]:
        samples.extend(intervals(live[name])[-REPO_INTERVALS:])
    return samples


def pick_samples(own: "list[float]",
                 repo: "list[float]") -> "tuple[list[float], str]":
    """Own intervals, plus repo history when there are under four."""
    if len(own) >= OWN_ENOUGH:
        return own, "feature"
    return own + repo, "repo"


def mean(values: "list[float]") -> float:
    return sum(values) / len(values)


def since_seconds(last_completion: "dt.datetime | None",
                  run_started: "dt.datetime | None",
                  now: dt.datetime, live: bool) -> float:
    """Time from the later of run start and the last completion to now; zero
    when the run is not live."""
    if not live:
        return 0.0
    anchors = [t for t in (last_completion, run_started) if t is not None]
    if not anchors:
        return 0.0
    return max((now - max(anchors)).total_seconds(), 0.0)


def mid_seconds(units_left: int, mean_interval: float, since: float) -> float:
    return max(units_left * mean_interval - since, FLOOR * mean_interval)


def eta_to(halt_at: dict, last_gate: "int | None" = None) -> str:
    """`done`, or `gate <n>` for the gate the run stops in."""
    gate = halt_at.get("gate")
    if halt_at.get("kind") == "done" or gate is None:
        return "done"
    if last_gate is not None and gate == last_gate:
        return "done"
    return f"gate {gate}"


def base(halt_at: "dict | None", own_times: "list[dt.datetime]",
         repo: "list[float]", last_gate: "int | None" = None
         ) -> "dict | None":
    """What stays fixed between beats: mean, units left, samples, basis, `to`.
    None where nothing is to be estimated."""
    if not halt_at or halt_at.get("kind") in NO_ETA_KINDS:
        return None
    units_left = halt_at.get("units_left") or 0
    if units_left <= 0:
        return None
    samples, basis = pick_samples(intervals(own_times), repo)
    if len(samples) < MIN_SAMPLES:
        return None
    return {
        "units_left": units_left, "mean": mean(samples),
        "samples": len(samples), "basis": basis,
        "to": eta_to(halt_at, last_gate),
        "last_completion": own_times[-1] if own_times else None,
    }


def render(fixed: "dict | None", run_started: "dt.datetime | None",
           now: dt.datetime, live: bool) -> "dict | None":
    """The STATUS.json `eta` value at *now*."""
    if fixed is None:
        return None
    since = since_seconds(fixed["last_completion"], run_started, now, live)
    mid = mid_seconds(fixed["units_left"], fixed["mean"], since)
    return {
        "mid_seconds": round(mid, 1),
        "lo_seconds": round(mid * ETA_LOW, 1),
        "hi_seconds": round(mid * ETA_HIGH, 1),
        "to": fixed["to"], "basis": fixed["basis"],
        "samples": fixed["samples"],
    }


def format_duration(seconds: float) -> str:
    minutes = int(round(seconds / 60))
    if minutes < 120:
        return f"{max(minutes, 1)}m"
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h{minutes:02d}m" if minutes else f"{hours}h"


def format_eta(eta: "dict | None") -> str:
    """`~42m (28m\u201360m) to gate 2`, or an empty string."""
    if not isinstance(eta, dict):
        return ""
    try:
        return (f"~{format_duration(eta['mid_seconds'])} "
                f"({format_duration(eta['lo_seconds'])}\u2013"
                f"{format_duration(eta['hi_seconds'])}) to {eta['to']}")
    except (KeyError, TypeError, ValueError):
        return ""
