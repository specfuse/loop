#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Mark the issues a release shipped with its `vX.Y.Z` milestone, and say so on each.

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

Each shipped issue gets one comment linking the release, then the milestone (created
if absent). The comment's marker, not the milestone, says an issue was commented,
and it is posted first, so an interrupted run neither skips nor repeats it. Open
issues left on the milestone are named as slipped, the milestone is closed, and the
next minor one is opened when no `vX.Y.Z` milestone is open. No call is retried (a
repeated comment or new milestone would repeat its effect); re-running is safe.
``--dry-run`` makes read calls only and previews the milestone changes.

`.specfuse/release.yml` may set `release_name` and `release_url` (a template with
`{version}` and `{tag}`); they default to the repository name and its GitHub release
page.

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
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, Optional

from specfuse.loop import _miniyaml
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
PAGE_SIZE = 100
MILESTONE_TITLE = re.compile(r"v\d+\.\d+\.\d+")
RELEASE_CONFIG = ".specfuse/release.yml"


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


def wording(repo: str) -> tuple[str, str]:
    """(release name, release URL template) from the repository's release config."""
    path = Path(_git("rev-parse", "--show-toplevel").strip()) / RELEASE_CONFIG
    data: dict = {}
    if path.exists():
        try:
            data = _miniyaml.parse(path.read_text(encoding="utf-8")) or {}
        except (OSError, ValueError, _miniyaml.MiniYAMLError) as e:
            raise SetupError(f"cannot read {RELEASE_CONFIG}: {e}") from e
        if not isinstance(data, dict):
            raise SetupError(f"cannot read {RELEASE_CONFIG}: not a mapping")
    name = data.get("release_name") or repo.rpartition("/")[2]
    url = data.get("release_url") or f"https://github.com/{repo}/releases/tag/{{tag}}"
    return str(name), str(url)


def _gh_api(runner: Callable, args: list[str], what: str):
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


def _paged(runner: Callable, path: str) -> list[dict]:
    """Every item of a list endpoint."""
    items: list[dict] = []
    joiner = "&" if "?" in path else "?"
    page = 1
    while True:
        url = f"{path}{joiner}per_page={PAGE_SIZE}&page={page}"
        batch = _gh_api(runner, [url], url)
        items += batch
        if len(batch) < PAGE_SIZE:
            return items
        page += 1


def _write(runner: Callable, method: str, path: str, *fields: str) -> dict:
    """One write, sent once: `fields` are the `-f`/`-F` flags and their values."""
    return _gh_api(runner, ["-X", method, path, *fields], f"-X {method} {path}")


def marker(tag: str) -> str:
    return f"<!-- specfuse-release: {tag} -->"


def comment_body(tag: str, name: str, url: str, moved_from: Optional[str]) -> str:
    text = f"Shipped in {name} [{tag}]({url})."
    if moved_from:
        text += f" (Moved from milestone {moved_from}: this release carries the later fix.)"
    return f"{text}\n\n{marker(tag)}"


def has_comment(runner: Callable, repo: str, number: int, tag: str) -> bool:
    comments = _paged(runner, f"repos/{repo}/issues/{number}/comments")
    return any(marker(tag) in (c.get("body") or "") for c in comments)


def create_milestone(runner: Callable, repo: str, title: str, description: str,
                     due_on: Optional[str] = None) -> dict:
    fields = ["-f", f"title={title}", "-f", f"description={description}"]
    if due_on:
        fields += ["-f", f"due_on={due_on}"]
    return _write(runner, "POST", f"repos/{repo}/milestones", *fields)


def list_milestones(runner: Callable, repo: str) -> list[dict]:
    return _paged(runner, f"repos/{repo}/milestones?state=all")


def needs_milestone(milestone: Optional[dict], shipped: int) -> bool:
    """Whether the release's own milestone has to be created."""
    return milestone is None and shipped > 0


def needs_close(milestone: Optional[dict]) -> bool:
    return milestone is not None and milestone.get("state") != "closed"


def next_milestone(milestones: list[dict], version: str) -> Optional[str]:
    """The next minor milestone to open, given the state after the close; else None."""
    major, minor, _ = version.split(".")
    following = f"v{major}.{int(minor) + 1}.0"
    release_open = any(
        m.get("state") == "open" and MILESTONE_TITLE.fullmatch(m["title"])
        for m in milestones)
    # A closed milestone of that title (an old release re-run) cannot be created again.
    if release_open or any(m["title"] == following for m in milestones):
        return None
    return following


def preview_milestones(
    milestones: list[dict], version: str, shipped: int,
) -> tuple[list[str], list[str]]:
    """The dry run's milestone lines: (before tagging, after tagging)."""
    tag = f"v{version}"
    after_run = [dict(m) for m in milestones]
    milestone = next((m for m in after_run if m["title"] == tag), None)
    before, after = [], []
    if needs_milestone(milestone, shipped):
        milestone = {"title": tag, "state": "open"}
        after_run.append(milestone)
        before.append(f"would create milestone {tag}")
    if needs_close(milestone):
        milestone["state"] = "closed"
        after.append(f"would close milestone {tag}")
    following = next_milestone(after_run, version)
    if following:
        after.append(f"would create milestone {following}")
    return before, after


def shipped_issues(
    runner: Callable, repo: str, found: dict[int, list[str]], prs: list[int],
    released_at: datetime, failures: list[str],
) -> list[tuple[int, dict, str]]:
    """(number, issue, reasons) of every candidate that shipped; prints the skipped."""
    try:
        for pr, linked in sorted(closing_issues(runner, repo, prs).items()):
            for n in linked:
                found.setdefault(n, []).append(f"#{pr} closes it (GitHub)")
    except ApiError as e:
        failures.append(str(e))
    shipped = []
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
        shipped.append((number, issue, reasons))
    return shipped


def tag_issue(
    runner: Callable, repo: str, tag: str, words: tuple[str, str],
    milestone: Optional[dict], number: int, issue: dict, reasons: str, dry_run: bool,
) -> bool:
    """Comment on one shipped issue, then set its milestone; False if nothing to do."""
    current = (issue.get("milestone") or {}).get("title")
    on_tag = current == tag
    # A dry run reads comments only where they decide the outcome.
    commented = (on_tag or not dry_run) and has_comment(runner, repo, number, tag)
    if on_tag and commented:
        print(f"ok #{number}: already on {tag} ({reasons})")
        return False
    verb = "comment on" if on_tag else f"move from {current} to" if current else "tag"
    target = f"#{number}" if on_tag else f"{tag}: #{number}"
    if not dry_run:
        if not commented:
            name, url = words
            url = url.replace("{version}", tag[1:]).replace("{tag}", tag)
            body = comment_body(tag, name, url, None if on_tag else current)
            _write(runner, "POST", f"repos/{repo}/issues/{number}/comments",
                   "-f", f"body={body}")
        if not on_tag:
            _write(runner, "PATCH", f"repos/{repo}/issues/{number}",
                   "-F", f"milestone={milestone['number']}")
    prefix = "would " if dry_run else ""
    print(f"{prefix}{verb} {target} {issue.get('title', '')} ({reasons})")
    return True


def list_candidates(
    runner: Callable, repo: str, version: str, found: dict[int, list[str]],
    prs: list[int], released_at: datetime,
) -> int:
    """The dry run: what `apply_release` would tag, with read calls only."""
    tag = f"v{version}"
    failures: list[str] = []
    listed = 0
    shipped = shipped_issues(runner, repo, found, prs, released_at, failures)
    before: list[str] = []
    after: list[str] = []
    try:
        before, after = preview_milestones(
            list_milestones(runner, repo), version, len(shipped))
    except ApiError as e:
        failures.append(f"list milestones: {e}")
    for line in before:
        print(line)
    for number, issue, reasons in shipped:
        try:
            listed += tag_issue(
                runner, repo, tag, ("", ""), None, number, issue, reasons, True)
        except ApiError as e:
            failures.append(f"#{number}: {e}")
    for line in after:
        print(line)
    print(f"{tag}: {len(found)} candidate(s), {listed} would be tagged")
    return _report(failures)


def apply_release(
    runner: Callable, repo: str, version: str, found: dict[int, list[str]],
    prs: list[int], released_at: datetime, words: tuple[str, str],
) -> int:
    """Tag what shipped, close the release's milestone and keep a next one open."""
    tag = f"v{version}"
    name = words[0]
    failures: list[str] = []
    shipped = shipped_issues(runner, repo, found, prs, released_at, failures)
    try:
        milestones = list_milestones(runner, repo)
    except ApiError as e:
        return _report([*failures, f"list milestones: {e}"])
    milestone = next((m for m in milestones if m["title"] == tag), None)
    if needs_milestone(milestone, len(shipped)):
        due_on = released_at.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        try:
            milestone = create_milestone(
                runner, repo, tag, f"Issues shipped in {name} {version}.", due_on)
        except ApiError as e:
            return _report([*failures, f"create milestone {tag}: {e}"])
        milestones.append(milestone)
        print(f"created milestone {tag}")

    tagged = 0
    for number, issue, reasons in shipped:
        try:
            tagged += tag_issue(
                runner, repo, tag, words, milestone, number, issue, reasons, False)
        except ApiError as e:
            failures.append(f"#{number}: {e}")

    if milestone is not None:
        number = milestone["number"]
        try:
            for issue in _paged(runner, f"repos/{repo}/issues?milestone={number}&state=open"):
                if "pull_request" not in issue:
                    print(f"slipped #{issue['number']}: still open on {tag}; move it by hand")
        except ApiError as e:
            failures.append(f"open issues on {tag}: {e}")
        if needs_close(milestone):
            try:
                _write(runner, "PATCH", f"repos/{repo}/milestones/{number}",
                       "-f", "state=closed")
                milestone["state"] = "closed"
                print(f"closed milestone {tag}")
            except ApiError as e:
                failures.append(f"close milestone {tag}: {e}")

    following = next_milestone(milestones, version)
    if following:
        try:
            create_milestone(runner, repo, following, f"{name} release after {version}.")
            print(f"created milestone {following}")
        except ApiError as e:
            failures.append(f"create milestone {following}: {e}")

    print(f"{tag}: {len(found)} candidate(s), {len(shipped)} shipped, {tagged} tagged now")
    return _report(failures)


def _report(failures: list[str]) -> int:
    for failure in failures:
        print(f"FAILED {failure}")
    return 1 if failures else 0


def main(argv: Optional[list[str]] = None, runner: Optional[Callable] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="release_milestone",
        description="Put the issues a release shipped on its vX.Y.Z milestone.",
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
        prev, release = release_range(args.version, args.start)
        repo = args.repo or origin_repo()
        released_at = _parse_time(_git("log", "-1", "--format=%cI", release).strip())
        found, prs = collect(prev, release)
        words = wording(repo)
    except SetupError as e:
        print(f"release_milestone: {e}", file=sys.stderr)
        return 2
    print(f"release {args.version} ({release[:9]}), since {prev[:9]}")
    if args.dry_run:
        return list_candidates(runner, repo, args.version, found, prs, released_at)
    return apply_release(runner, repo, args.version, found, prs, released_at, words)


if __name__ == "__main__":
    sys.exit(main())
