#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""List the fix issues a release shipped, to be marked with its `vX.Y.Z` milestone.

The release range is the first-parent commits after the previous release commit
whose version differs, up to and including this release's commit. A candidate is
an issue any of these links to a commit in the range:

* GitHub's closing reference of the PR named by the subject's trailing `(#M)`;
* a closing keyword (`closes`/`fixes`/`resolves #N`) in the subject or body;
* a `fix(...)` subject's own `(#N)`, other than the trailing PR number;
* the `github_issue` of a feature (its PLAN.md and work units) whose PLAN.md
  reached `status: done` in the range, compared by unkeyed feature ID.

A candidate shipped only when it is an issue (not a pull request), was closed as
completed, and closed no later than an hour after the release commit.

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
from datetime import datetime, timedelta
from typing import Callable, Optional

from specfuse.loop.escalation import _default_runner

RELEASE_SUBJECT = re.compile(r"^chore\(release\): (?:\S+ )?v?(\d+\.\d+\.\d+)\b")
FIX_SUBJECT = re.compile(r"^fix(?:\([^)]*\))?!?:")
PR_NUMBER = re.compile(r"\(#(\d+)\)\s*$")
SUBJECT_ISSUE = re.compile(r"\(#(\d+)\)")
CLOSES_ISSUE = re.compile(r"\b(?:close[sd]?|fix(?:e[sd])?|resolve[sd]?)\s*:?\s+#(\d+)", re.I)
ISSUE_KEY = re.compile(r"^github_issue:\s*['\"]?#?(\d+)", re.M)
FEATURES = ".specfuse/features"
FEATURE_ID = re.compile(r"\b(?:FEAT-(?:[A-Z][A-Z0-9]*-)?\d{4}-\d{4}|F-\d{3})\b")
KEYED_ID = re.compile(r"^FEAT-[A-Z][A-Z0-9]*-(\d{4}-\d{4})$")
# An issue auto-closed by a merge closes before the release commit; the slack covers
# clock skew and a close that lags its merge.
CLOSE_SLACK = timedelta(hours=1)
GRAPHQL_CHUNK = 40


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


def _frontmatter(text: str) -> dict[str, str]:
    m = re.match(r"^---\r?\n(.*?)\r?\n---\s*(?:\r?\n|$)", text, re.S)
    fields: dict[str, str] = {}
    for line in (m.group(1) if m else "").splitlines():
        if line.startswith((" ", "\t", "#")):
            continue
        key, sep, value = line.partition(":")
        if not sep:
            continue
        value = value.strip()
        if not value.startswith(("'", '"')):
            value = re.split(r"\s+#", value, maxsplit=1)[0]
        fields[key.strip()] = value.strip().strip("'\"")
    return fields


def _unkeyed(fid: str) -> str:
    """`FEAT-LOOP-2026-0255` -> `FEAT-2026-0255`; any other ID is returned as is."""
    m = KEYED_ID.match(fid)
    return f"FEAT-{m.group(1)}" if m else fid


def _feature_id(path: str, fields: dict[str, str]) -> str:
    if fields.get("feature_id"):
        return fields["feature_id"]
    folder = path.split("/")[2]
    m = FEATURE_ID.search(folder)
    return m.group(0) if m else folder


def _files(rev: str, directory: str) -> list[str]:
    """Paths of every file under `directory` at `rev`, from the repository root."""
    out = _git("ls-tree", "-r", "-z", "--full-tree", "--name-only", rev, "--", f":/{directory}")
    return [p for p in out.split("\x00") if p]


def _plans(rev: str) -> list[tuple[str, str, dict[str, str]]]:
    """(path, text, frontmatter) of every feature PLAN.md at `rev` reading `status: done`."""
    done = []
    for path in _files(rev, FEATURES):
        if path.count("/") != 3 or not path.endswith("/PLAN.md"):
            continue
        text = _git("show", f"{rev}:{path}")
        fields = _frontmatter(text)
        if fields.get("status") == "done":
            done.append((path, text, fields))
    return done


def _feature_issues(prev: str, release: str, found: dict[int, list[str]]) -> None:
    """Add the `github_issue` of every feature that reached done in prev..release."""
    # Compare unkeyed IDs: a re-key rewrites (and renames) every plan, which must
    # not read as features shipping.
    already_done = {_unkeyed(_feature_id(p, f)) for p, _, f in _plans(prev)}
    for path, text, fields in _plans(release):
        fid = _feature_id(path, fields)
        if _unkeyed(fid) in already_done:
            continue
        folder = path.rsplit("/", 1)[0]
        texts = [text] + [
            _git("show", f"{release}:{p}") for p in _files(release, folder)
            if p.rsplit("/", 1)[0] == folder and p.rsplit("/", 1)[1].startswith("WU-")
        ]
        for body in texts:
            for n in ISSUE_KEY.findall(body):
                found.setdefault(int(n), []).append(f"{fid} done")


def collect(prev: str, release: str) -> tuple[dict[int, list[str]], list[int]]:
    """(issue number -> the reasons git links it, PR numbers merged) in prev..release."""
    found: dict[int, list[str]] = {}
    prs: list[int] = []
    log = _git("log", "--first-parent", "--format=%H%x00%s%x00%b%x1e", f"{prev}..{release}")
    for record in log.split("\x1e"):
        record = record.strip("\n")
        if not record:
            continue
        sha, subject, body = record.split("\x00", 2)
        if RELEASE_SUBJECT.match(subject):
            continue
        pr_match = PR_NUMBER.search(subject)
        pr = pr_match.group(1) if pr_match else None
        label = f"#{pr}" if pr else sha[:9]
        if pr:
            prs.append(int(pr))
        for n in CLOSES_ISSUE.findall(f"{subject}\n{body}"):
            if n != pr:
                found.setdefault(int(n), []).append(f"{label} closes it")
        if FIX_SUBJECT.match(subject):
            refs = SUBJECT_ISSUE.findall(subject)
            for n in refs[:-1] if pr else refs:
                found.setdefault(int(n), []).append(f"fix {label} names it")
    _feature_issues(prev, release, found)
    return found, sorted(set(prs))


def origin_repo() -> str:
    url = _git("remote", "get-url", "origin").strip().rstrip("/").removesuffix(".git")
    m = re.search(r"[:/]([^/:]+/[^/]+)$", url)
    if not m:
        raise SetupError(f"cannot read owner/repo from origin {url!r}; pass --repo")
    return m.group(1)


def _gh_api(runner: Callable, args: list[str], what: str) -> dict:
    try:
        result = runner(["gh", "api", *args], check=False)
    except OSError as e:
        raise ApiError(f"gh api {what}: {e}") from e
    if result.returncode != 0:
        detail = (result.stderr or "").strip().splitlines()
        raise ApiError(f"gh api {what}: {detail[0] if detail else result.returncode}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as e:
        raise ApiError(f"gh api {what}: unreadable response ({e})") from e


def read_issue(runner: Callable, repo: str, number: int) -> dict:
    path = f"repos/{repo}/issues/{number}"
    return _gh_api(runner, [path], path)


def closing_issues(runner: Callable, repo: str, prs: list[int]) -> dict[int, list[int]]:
    """PR number -> the issues GitHub records it as closing; one query per 40 PRs."""
    owner, _, name = repo.partition("/")
    out: dict[int, list[int]] = {}
    for i in range(0, len(prs), GRAPHQL_CHUNK):
        chunk = prs[i:i + GRAPHQL_CHUNK]
        fields = " ".join(
            f"p{n}: pullRequest(number: {n}) {{ closingIssuesReferences(first: 50) "
            f"{{ nodes {{ number }} }} }}" for n in chunk)
        query = f'query {{ repository(owner: "{owner}", name: "{name}") {{ {fields} }} }}'
        what = f"graphql (closing references of #{chunk[0]}..#{chunk[-1]})"
        response = _gh_api(runner, ["graphql", "-f", f"query={query}"], what)
        found = (response.get("data") or {}).get("repository")
        if not found:
            raise ApiError(f"gh api {what}: no repository in response")
        for n in chunk:
            references = (found.get(f"p{n}") or {}).get("closingIssuesReferences") or {}
            out[n] = [node["number"] for node in references.get("nodes", [])]
    return out


def _parse_time(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def eligible(issue: dict, released_at: datetime) -> Optional[str]:
    """None when the issue shipped in the release, else why it is skipped."""
    if "pull_request" in issue:
        return "a pull request"
    if issue.get("state") != "closed":
        return "still open"
    if issue.get("state_reason") not in (None, "completed"):
        return f"closed as {issue['state_reason']}"
    closed = issue.get("closed_at")
    if closed and _parse_time(closed) > released_at + CLOSE_SLACK:
        return f"closed {closed}, after the release"
    return None


def list_candidates(
    runner: Callable, repo: str, version: str, found: dict[int, list[str]],
    prs: list[int], released_at: datetime,
) -> int:
    tag = f"v{version}"
    failures: list[str] = []
    listed = 0
    try:
        for pr, linked in sorted(closing_issues(runner, repo, prs).items()):
            for n in linked:
                found.setdefault(n, []).append(f"#{pr} closes it (GitHub)")
    except ApiError as e:
        failures.append(str(e))
    for number in sorted(found):
        try:
            issue = read_issue(runner, repo, number)
        except ApiError as e:
            failures.append(f"#{number}: {e}")
            continue
        reasons = ", ".join(dict.fromkeys(found[number]))
        why_not = eligible(issue, released_at)
        if why_not:
            print(f"skip #{number}: {why_not} ({reasons})")
            continue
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
        released_at = _parse_time(_git("log", "-1", "--format=%cI", release).strip())
        found, prs = collect(prev, release)
    except SetupError as e:
        print(f"release_milestone: {e}", file=sys.stderr)
        return 2
    print(f"release {args.version} ({release[:9]}), since {prev[:9]}")
    return list_candidates(runner, repo, args.version, found, prs, released_at)


if __name__ == "__main__":
    sys.exit(main())
