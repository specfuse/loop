# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Whether the default branch actually requires a pull request (FEAT-LOOP-2026-0259/T05).

The bug lane's `automerge: off` stops only the lane's own merge; it does not
stop a direct push. This module reads — never writes — whether the repository
enforces a pull request on its default branch, so the run can say so.

Every read goes through an injected `runner(argv, check=...)`, the same shape
`specfuse/agent/state.py` uses. Only `gh api` GETs are issued.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Callable

ENFORCED = "enforced"
NOT_ENFORCED = "not_enforced"
UNKNOWN = "unknown"

_REQUIRES = "requires"
_NONE = "none"


@dataclass(frozen=True)
class MergePosture:
    state: str
    detail: str = ""


class _Unreadable(Exception):
    pass


def _get(runner: Callable, argv: list, *, allow_404: bool = False):
    """Return parsed JSON, or None for an allowed 404. Raises `_Unreadable`."""
    try:
        result = runner(argv, check=False)
    except Exception as exc:  # noqa: BLE001 - any runner failure is a read failure
        raise _Unreadable(f"{' '.join(argv)}: runner raised: {exc}") from exc
    if result.returncode != 0:
        text = " ".join(
            str(getattr(result, name, "") or "") for name in ("stderr", "stdout")
        )
        if allow_404 and "404" in text:
            return None
        stderr = (getattr(result, "stderr", "") or "").strip()
        raise _Unreadable(f"{' '.join(argv)} exited {result.returncode}: {stderr}")
    try:
        return json.loads(result.stdout)
    except (ValueError, TypeError) as exc:
        raise _Unreadable(f"{' '.join(argv)} returned unparseable JSON: {exc}") from exc


def _protection(runner: Callable, repo: str, branch: str) -> str:
    data = _get(
        runner,
        ["gh", "api", f"repos/{repo}/branches/{branch}/protection"],
        allow_404=True,
    )
    if data is None:
        return _NONE
    if not isinstance(data, dict):
        raise _Unreadable("branch protection returned non-object JSON")
    if isinstance(data.get("required_pull_request_reviews"), dict):
        return _REQUIRES
    return _NONE


def _rules(runner: Callable, repo: str, branch: str) -> str:
    data = _get(runner, ["gh", "api", f"repos/{repo}/rules/branches/{branch}"])
    if not isinstance(data, list):
        raise _Unreadable("branch rules returned non-list JSON")
    for rule in data:
        if isinstance(rule, dict) and rule.get("type") == "pull_request":
            return _REQUIRES
    return _NONE


def read_merge_posture(runner: Callable, repo: str) -> MergePosture:
    """Read whether *repo*'s default branch requires a pull request."""
    try:
        repo_info = _get(runner, ["gh", "api", f"repos/{repo}"])
        branch = repo_info.get("default_branch") if isinstance(repo_info, dict) else None
        if not isinstance(branch, str) or not branch:
            raise _Unreadable("default branch not named by the repository read")
    except _Unreadable as exc:
        return MergePosture(UNKNOWN, str(exc))

    outcomes = []
    problems = []
    for read in (_protection, _rules):
        try:
            outcomes.append(read(runner, repo, branch))
        except _Unreadable as exc:
            problems.append(str(exc))
    if _REQUIRES in outcomes:
        return MergePosture(ENFORCED, f"{branch} requires a pull request")
    if problems:
        return MergePosture(UNKNOWN, "; ".join(problems))
    return MergePosture(NOT_ENFORCED, f"{branch} accepts direct pushes")
