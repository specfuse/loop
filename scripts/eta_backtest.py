#!/usr/bin/env python3
# Copyright 2026 Specfuse contributors.
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Backtest of `specfuse/loop/eta.py` on this repo's own events.

Replays every `.specfuse/features/*/events.jsonl`. At each `task_completed`
with at least three earlier samples (own, or own plus repo history as of that
moment: no look-ahead) the estimate for the rest of that uninterrupted stretch
is `remaining completions x mean`; the actual is the stretch's last completion
minus now. Prints the point count, the median of actual / estimate, its 25th
and 75th percentiles and the share of actuals inside `[ETA_LOW, ETA_HIGH]`.
A second section uses `wall_seconds` (on `task_completed`) as the per-unit
basis where present.
"""

from __future__ import annotations

import datetime as dt
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO))

from specfuse.loop import eta  # noqa: E402

WALL_MIN_POINTS = 30
_EPOCH = dt.datetime.min.replace(tzinfo=dt.timezone.utc)


def percentile(values: "list[float]", q: float) -> float:
    ordered = sorted(values)
    if len(ordered) == 1:
        return ordered[0]
    pos = q * (len(ordered) - 1)
    low = int(pos)
    high = min(low + 1, len(ordered) - 1)
    return ordered[low] + (ordered[high] - ordered[low]) * (pos - low)


def _stretch_end(times: list, i: int) -> int:
    """Index of the last completion of the stretch that holds *i*."""
    end = i
    while (end + 1 < len(times) and 0 <= (times[end + 1] - times[end]
           ).total_seconds() < eta.PAUSE_SECONDS):
        end += 1
    return end


def replay(feature_times: dict, *, peek: bool = False,
           walls: "dict | None" = None) -> "list[tuple[float, float, float]]":
    """`(estimate, actual, ratio)` per point.

    *walls* maps feature name to a list of `(time, wall_seconds | None)`; with
    it the per-unit basis is `wall_seconds` instead of the interval. *peek*
    takes samples from the whole feature, a deliberately wrong replay that is
    only a positive control.
    """
    points = []
    for name, times in sorted(feature_times.items()):
        for i in range(len(times)):
            end = _stretch_end(times, i)
            remaining = end - i
            if remaining < 1:
                continue
            now = times[i]
            if walls is None:
                own = eta.intervals(times if peek else times[:i + 1])
                repo = eta.repo_samples(feature_times, exclude=name,
                                        as_of=now)
            else:
                rows = walls[name] if peek else walls[name][:i + 1]
                own = [w for _t, w in rows if w is not None]
                repo = []
                recent = sorted(
                    (n for n in walls if n != name),
                    key=lambda n: max(
                        (t for t, _w in walls[n] if t <= now),
                        default=_EPOCH), reverse=True)
                for other in recent[:eta.REPO_FEATURES]:
                    got = [w for t, w in walls[other]
                           if t <= now and w is not None]
                    repo.extend(got[-eta.REPO_INTERVALS:])
            samples, _basis = eta.pick_samples(own, repo)
            if len(samples) < eta.MIN_SAMPLES:
                continue
            estimate = remaining * eta.mean(samples)
            actual = (times[end] - now).total_seconds()
            if estimate <= 0:
                continue
            points.append((estimate, actual, actual / estimate))
    return points


def summarize(points: list) -> "dict | None":
    if not points:
        return None
    ratios = [r for _e, _a, r in points]
    inside = sum(1 for e, a, _r in points
                 if e * eta.ETA_LOW <= a <= e * eta.ETA_HIGH)
    return {
        "n": len(points),
        "median": percentile(ratios, 0.5),
        "p25": percentile(ratios, 0.25),
        "p75": percentile(ratios, 0.75),
        "coverage": inside / len(points),
    }


def load_walls(features_dir: Path) -> dict:
    """Per feature: `(time, wall_seconds or None)` for each `task_completed`."""
    out = {}
    for folder in sorted(p for p in Path(features_dir).iterdir()
                         if p.is_dir()):
        rows = []
        for event in eta.read_events(folder / "events.jsonl"):
            if event.get("event_type") != "task_completed":
                continue
            when = eta.parse_time(event.get("timestamp"))
            if when is None:
                continue
            wall = (event.get("payload") or {}).get("wall_seconds")
            rows.append((when, float(wall) if isinstance(
                wall, (int, float)) else None))
        if rows:
            out[folder.name] = sorted(rows, key=lambda r: r[0])
    return out


def _print_section(title: str, summary: "dict | None") -> None:
    print(title)
    if summary is None:
        print("  insufficient (n=0)")
        return
    print(f"  points: {summary['n']}")
    print(f"  median actual/estimate: {summary['median']:.2f}")
    print(f"  25th percentile: {summary['p25']:.2f}")
    print(f"  75th percentile: {summary['p75']:.2f}")
    print(f"  coverage of [{eta.ETA_LOW}, {eta.ETA_HIGH}]: "
          f"{summary['coverage'] * 100:.0f}%")


def main(argv: "list[str] | None" = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    features_dir = Path(args[0]) if args else REPO / ".specfuse" / "features"
    feature_times = eta.load_feature_times(features_dir)
    _print_section("Interval basis (gaps between task_completed events)",
                   summarize(replay(feature_times)))
    walls = load_walls(features_dir)
    wall_points = replay(
        {n: [t for t, _w in rows] for n, rows in walls.items()}, walls=walls)
    # Points need three earlier wall samples, so only where present.
    summary = summarize(wall_points)
    print()
    if summary is None or summary["n"] < WALL_MIN_POINTS:
        print("wall_seconds basis (gate 1, on task_completed)")
        print(f"  insufficient (n={summary['n'] if summary else 0})")
    else:
        _print_section("wall_seconds basis (gate 1, on task_completed)",
                       summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
