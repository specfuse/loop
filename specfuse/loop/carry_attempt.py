#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Carry a blocked attempt's saved work onto the tree before re-arming (#3667).

Since #3657, an attempt that ends `blocked` keeps its uncommitted work under
`refs/specfuse/attempts/<WU-ID>/<N>`: a commit parented on the HEAD the
attempt started from. The `human_escalation` event names it as `saved_ref`.
`/unblock-wu` offers "re-arm from saved work" when a unit has one and runs
this module for it, then re-arms as usual:

  python3 -m specfuse.loop.carry_attempt find  <feature-dir> <WU-ID>
  python3 -m specfuse.loop.carry_attempt carry <feature-dir> <WU-ID>

`find` prints the saved ref, or nothing and exits 1 when there is none.
`carry` applies the saved diff onto the current tree and commits it as
`chore(loop): <WU-ID> carry blocked attempt <N> work`, holding only the saved
work's files; when the diff does not apply (a file it touches moved on, or has
uncommitted changes), it changes nothing, says why on stderr and exits 2.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Optional

__all__ = ("CarryRefused", "carry", "latest_saved_ref")


class CarryRefused(RuntimeError):
    """The saved work cannot be carried over; nothing was changed."""


def latest_saved_ref(feature_dir, wu_id: str) -> Optional[str]:
    """The `saved_ref` of *wu_id*'s most recent `human_escalation`, or None."""
    events = Path(feature_dir) / "events.jsonl"
    try:
        lines = events.read_text(encoding="utf-8").splitlines()
    except OSError:
        return None
    found = None
    for line in lines:
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if (event.get("event_type") == "human_escalation"
                and event.get("correlation_id") == wu_id):
            found = (event.get("payload") or {}).get("saved_ref") or found
    return found


def _git(*args: str, stdin: Optional[str] = None) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], input=stdin, capture_output=True,
                          text=True, check=False)


def carry(ref: str, wu_id: str) -> str:
    """Apply *ref*'s saved diff onto the current tree and commit it.

    Returns the new commit's SHA; the commit holds only the saved work's
    files. Raises `CarryRefused`, with nothing changed, when the ref is
    missing or empty, or its diff does not apply cleanly -- including when a
    file it touches has uncommitted changes.
    """
    if _git("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}").returncode:
        raise CarryRefused(f"saved work {ref} no longer exists.")
    # Other uncommitted files (the skill's own re-arm edits, events.jsonl) are
    # left alone and out of the commit; `apply --index` refuses on its own when
    # a file the saved work touches differs from the index.
    diff = _git("diff", "--binary", "--no-renames", f"{ref}^", ref).stdout
    paths = _git("diff", "--name-only", "--no-renames", f"{ref}^", ref
                 ).stdout.split()
    if not diff.strip():
        raise CarryRefused(f"saved work {ref} holds no changes.")
    check = _git("apply", "--check", "--index", stdin=diff)
    if check.returncode:
        raise CarryRefused(
            f"the saved work in {ref} does not apply to the current tree "
            f"(the files it changes have moved on since the attempt). "
            f"Nothing was changed. git said: "
            f"{(check.stderr or check.stdout).strip().splitlines()[0]}")
    applied = _git("apply", "--index", stdin=diff)
    if applied.returncode:
        raise CarryRefused(f"git apply failed: {applied.stderr.strip()}")
    attempt = ref.rsplit("/", 1)[-1]
    commit = _git("commit", "-q", "-m",
                  f"chore(loop): {wu_id} carry blocked attempt {attempt} work\n\n"
                  f"Applied from {ref} by /unblock-wu before re-arming.",
                  "--", *paths)
    if commit.returncode:
        _git("apply", "-R", "--index", stdin=diff)
        raise CarryRefused(
            f"the commit was rejected, so the change was undone: "
            f"{(commit.stderr or commit.stdout).strip()}")
    return _git("rev-parse", "HEAD").stdout.strip()


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(prog="python3 -m specfuse.loop.carry_attempt")
    parser.add_argument("action", choices=("find", "carry"))
    parser.add_argument("feature_dir")
    parser.add_argument("wu_id")
    args = parser.parse_args(argv)
    ref = latest_saved_ref(args.feature_dir, args.wu_id)
    if ref is None:
        if args.action == "carry":
            print(f"{args.wu_id} has no saved attempt work.", file=sys.stderr)
            return 2
        return 1
    if args.action == "find":
        print(ref)
        return 0
    try:
        sha = carry(ref, args.wu_id)
    except CarryRefused as exc:
        print(f"not carried: {exc}", file=sys.stderr)
        return 2
    print(f"carried {ref} as {sha[:12]}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
