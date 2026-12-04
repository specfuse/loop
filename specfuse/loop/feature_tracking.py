#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Give a feature its tracking issue on the next release's milestone.

Run from the repository root with one argument, the feature ID. Reuses the issue
named by the roadmap detail section (`**Tracking issue.** #N`) or creates one,
puts it on the lowest-versioned open `vX.Y.Z` milestone, and records it in the
detail section and (when the feature folder exists) in PLAN.md's `github_issue`.

Exit 0 = recorded; 2 = no usable detail section, or a `gh` call failed (the
command is printed and no file is written). Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import shlex
import sys
from pathlib import Path
from typing import Callable, Optional

from specfuse.loop.escalation import _default_runner

ROADMAP = Path(".specfuse/roadmap.md")
FEATURES = Path(".specfuse/features")
TRACKING = re.compile(r"^\*\*Tracking issue\.\*\* #(\d+)", re.M)
# The rest of a paragraph: lines up to a blank one, a `**` lead, an anchor, a heading.
_REST = r"(?:\n(?!\s*$|\*\*|<a |## ).*)*"
STATUS = re.compile(r"^\*\*Status:.*" + _REST, re.M)
GOAL = re.compile(r"^\*\*Goal\.\*\*.*" + _REST, re.M)
VERSION_TITLE = re.compile(r"v(\d+)\.(\d+)\.(\d+)")


class TrackingError(Exception):
    """Exit 2."""


def _section(text: str, fid: str) -> tuple[int, int, str]:
    """(start, end, short title) of the feature's roadmap detail section."""
    head = re.search(rf"^## {re.escape(fid)} — (.+)$", text, re.M)
    if not head:
        raise TrackingError(f"no detail section for {fid} in {ROADMAP}")
    boundary = re.compile(r"^(?:## |<a id=)", re.M).search(text, head.end())
    end = boundary.start() if boundary else len(text)
    return head.start(), end, head.group(1).split(":", 1)[0].strip()


def _gh(runner: Callable, args: list[str]) -> str:
    command = ["gh", *args]
    try:
        result = runner(command, check=False)
    except OSError as e:
        raise TrackingError(f"gh failed ({e}); run: {shlex.join(command)}") from e
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        why = detail[0] if detail else f"exit {result.returncode}"
        raise TrackingError(f"gh failed ({why}); run: {shlex.join(command)}")
    return result.stdout


def _create_issue(runner: Callable, fid: str, title: str, section: str) -> int:
    quoted = [m.group(0) for m in (GOAL.search(section), STATUS.search(section)) if m]
    body = "\n>\n".join(
        "\n".join(f"> {line}" for line in part.splitlines()) for part in quoted)
    out = _gh(runner, ["issue", "create", "--title", f"{fid}: {title} (tracking)",
                       "--body", body])
    m = re.search(r"/issues/(\d+)\s*$", out)
    if not m:
        raise TrackingError(f"cannot read an issue number from gh issue create: {out!r}")
    return int(m.group(1))


def _next_milestone(runner: Callable) -> Optional[str]:
    # `{owner}/{repo}` is filled in by gh from the current repository.
    args = ["api", "repos/{owner}/{repo}/milestones?state=open&per_page=100"]
    out = _gh(runner, args)
    try:
        titles = [m["title"] for m in json.loads(out)]
    except (json.JSONDecodeError, KeyError, TypeError) as e:
        raise TrackingError(
            f"unreadable milestone list ({e}); run: {shlex.join(['gh', *args])}") from e
    versions = [(tuple(map(int, m.groups())), t)
                for t in titles if (m := VERSION_TITLE.fullmatch(t))]
    return min(versions)[1] if versions else None


def _plan_updates(fid: str, number: int) -> list[tuple[Path, str]]:
    updates = []
    for path in sorted(FEATURES.glob(f"{fid}-*/PLAN.md")):
        text = path.read_text(encoding="utf-8")
        m = re.match(r"^---\n(.*?\n)(?=---\s*$)", text, re.S | re.M)
        if m and not re.search(r"^github_issue:", m.group(1), re.M):
            updates.append(
                (path, f"{text[:m.end()]}github_issue: {number}\n{text[m.end():]}"))
    return updates


def track(runner: Callable, fid: str) -> str:
    """Do the work for `fid`; return the one line to report."""
    try:
        text = ROADMAP.read_text(encoding="utf-8")
    except OSError as e:
        raise TrackingError(f"cannot read {ROADMAP} for {fid}: {e}") from e
    start, end, title = _section(text, fid)
    section = text[start:end]
    named = TRACKING.search(section)
    status = STATUS.search(section)
    if not named and not status:
        raise TrackingError(f"detail section for {fid} has no **Status: line")
    number = int(named.group(1)) if named else _create_issue(runner, fid, title, section)
    try:
        milestone = _next_milestone(runner)
        if milestone:
            _gh(runner, ["issue", "edit", str(number), "--milestone", milestone])
    except TrackingError as e:
        if named:
            raise
        raise TrackingError(
            f"{e}\nissue #{number} was created; add `**Tracking issue.** #{number}` "
            f"to the {fid} detail section before re-running") from e
    if not named:
        at = start + status.end()
        ROADMAP.write_text(
            f"{text[:at]}\n\n**Tracking issue.** #{number}{text[at:]}", encoding="utf-8")
    for path, updated in _plan_updates(fid, number):
        path.write_text(updated, encoding="utf-8")
    where = (f"on milestone {milestone}" if milestone
             else "left off: no open vX.Y.Z milestone")
    return f"{fid}: tracking issue #{number} {where}"


def main(argv: Optional[list[str]] = None, runner: Optional[Callable] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="feature_tracking",
        description="Give a feature its tracking issue on the next release's milestone.",
    )
    parser.add_argument("feature_id", help="the feature, e.g. FEAT-KEY-YYYY-NNNN")
    args = parser.parse_args(argv)
    try:
        line = track(runner if runner is not None else _default_runner, args.feature_id)
    except TrackingError as e:
        print(f"feature_tracking: {e}", file=sys.stderr)
        return 2
    print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
