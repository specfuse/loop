#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""List the fix issues a release shipped, to be marked with its `vX.Y.Z` milestone.

The release range is the first-parent commits after the previous release commit
whose version differs, up to and including this release's commit. A candidate is
an issue a `fix(...)` subject names as `(#N)`, other than the trailing PR number.

Only ``--dry-run`` exists so far; it makes read calls only.

Exit 0 = every candidate handled; 1 = a GitHub call failed (each named);
2 = usage or setup error. GitHub is reached with ``gh api`` through an injectable
``runner(args, check=...)``. Stdlib only.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from typing import Callable, Optional

from specfuse.loop.escalation import _default_runner

RELEASE_SUBJECT = re.compile(r"^chore\(release\): (?:\S+ )?v?(\d+\.\d+\.\d+)\b")
FIX_SUBJECT = re.compile(r"^fix(?:\([^)]*\))?!?:")
PR_NUMBER = re.compile(r"\(#(\d+)\)\s*$")
SUBJECT_ISSUE = re.compile(r"\(#(\d+)\)")


class SetupError(Exception):
    """Usage or setup problem: exit 2."""


class ApiError(Exception):
    """A GitHub call failed: exit 1."""


def _git(*args: str) -> str:
    try:
        return subprocess.run(
            ["git", *args], check=True, capture_output=True, text=True
        ).stdout
    except (OSError, subprocess.CalledProcessError) as e:
        detail = (getattr(e, "stderr", None) or str(e)).strip().splitlines()
        raise SetupError(f"git {args[0]} failed: {detail[0] if detail else e}") from e


def _history(start: str) -> list[tuple[str, str]]:
    """(sha, subject) of the first-parent commits from `start`, newest first."""
    log = _git("log", "--first-parent", "--format=%H%x00%s", start, "--")
    return [tuple(line.split("\x00", 1)) for line in log.splitlines() if line]


def release_range(version: str, start: str) -> tuple[str, str]:
    """(previous release sha, release sha) for `version`, searching from `start`."""
    release = None
    for sha, subject in _history(start):
        m = RELEASE_SUBJECT.match(subject)
        if not m:
            continue
        if release is None:
            if m.group(1) == version:
                release = sha
        elif m.group(1) != version:
            return sha, release
    if release is None:
        raise SetupError(f"no release commit for {version} reachable from {start}")
    raise SetupError(f"no previous release commit before {version}")


def collect(prev: str, release: str) -> dict[int, list[str]]:
    """Issue number -> the reasons a commit in prev..release links it."""
    found: dict[int, list[str]] = {}
    log = _git("log", "--first-parent", "--format=%H%x00%s", f"{prev}..{release}")
    for line in log.splitlines():
        sha, subject = line.split("\x00", 1)
        if RELEASE_SUBJECT.match(subject) or not FIX_SUBJECT.match(subject):
            continue
        pr_match = PR_NUMBER.search(subject)
        pr = pr_match.group(1) if pr_match else None
        label = f"#{pr}" if pr else sha[:9]
        refs = SUBJECT_ISSUE.findall(subject)
        for n in refs[:-1] if pr else refs:
            found.setdefault(int(n), []).append(f"fix {label} names it")
    return found


def origin_repo() -> str:
    url = _git("remote", "get-url", "origin").strip().rstrip("/").removesuffix(".git")
    m = re.search(r"[:/]([^/:]+/[^/]+)$", url)
    if not m:
        raise SetupError(f"cannot read owner/repo from origin {url!r}; pass --repo")
    return m.group(1)


def read_issue(runner: Callable, repo: str, number: int) -> dict:
    path = f"repos/{repo}/issues/{number}"
    try:
        result = runner(["gh", "api", path], check=False)
    except OSError as e:
        raise ApiError(f"gh api {path}: {e}") from e
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        raise ApiError(f"gh api {path}: {detail[0] if detail else result.returncode}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise ApiError(f"gh api {path}: unreadable response ({e})") from e


def list_candidates(
    runner: Callable, repo: str, version: str, found: dict[int, list[str]]
) -> int:
    tag = f"v{version}"
    failures: list[str] = []
    listed = 0
    for number in sorted(found):
        try:
            issue = read_issue(runner, repo, number)
        except ApiError as e:
            failures.append(f"#{number}: {e}")
            continue
        reasons = ", ".join(dict.fromkeys(found[number]))
        print(f"would tag {tag}: #{number} {issue.get('title', '')} ({reasons})")
        listed += 1
    print(f"{tag}: {len(found)} candidate(s), {listed} would be tagged")
    for failure in failures:
        print(f"FAILED {failure}")
    return 1 if failures else 0


def main(argv: Optional[list[str]] = None, runner: Optional[Callable] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="release_milestone",
        description="List the issues a release shipped, for its vX.Y.Z milestone.",
    )
    parser.add_argument("version", help="the release, X.Y.Z (no leading v)")
    parser.add_argument("--dry-run", action="store_true",
                        help="list the issues; write nothing")
    parser.add_argument("--from", dest="start", default="HEAD",
                        help="search for the release commit from here (default HEAD)")
    parser.add_argument("--repo", help="owner/repo holding the issues (default: origin's)")
    args = parser.parse_args(argv)
    runner = runner if runner is not None else _default_runner
    try:
        if not re.fullmatch(r"\d+\.\d+\.\d+", args.version):
            raise SetupError(f"version {args.version!r} is not X.Y.Z")
        if not args.dry_run:
            raise SetupError("writing is not implemented yet; pass --dry-run")
        prev, release = release_range(args.version, args.start)
        repo = args.repo or origin_repo()
        found = collect(prev, release)
    except SetupError as e:
        print(f"release_milestone: {e}", file=sys.stderr)
        return 2
    print(f"release {args.version} ({release[:9]}), since {prev[:9]}")
    return list_candidates(runner, repo, args.version, found)


if __name__ == "__main__":
    sys.exit(main())
