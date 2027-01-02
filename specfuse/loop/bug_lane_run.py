# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Run the bug lane end to end (FEAT-2026-0048/T04): fix, PR, guarded merge.

Composes three already-shipped mechanisms and adds the one that does not
exist yet:

- `specfuse.monitor.autofix_invoke.build_invocation` / `classify_outcome` --
  invokes headless `/fix-bug` and classifies its result into `OUTCOMES`.
- `specfuse.loop.bug_lane.evaluate_merge_guardrails` -- the eligibility
  predicate, T02's.
- `specfuse.loop.bug_lane_state.GitHubMergeCapState` / `record_merge` -- the
  durable merge cap, T03's.
- `specfuse.loop.agent_policy.resolve_bug_automerge` / `bug_lane_limits` --
  the dial and the limits it reads.

This module files no issue and posts no comment. Recording a halt for a human
belongs to the caller, which knows the issue the halt is about; the lane
returns a verdict and nothing else.

`pr_ci_conclusion` is the one wrapper this WU builds: `gh pr checks` has no
existing reader, and this predicate's fail-closed contract (T02's) requires a
bare conclusion string that is never `"success"` on a read it cannot trust.

Merge is gated on exactly one `if dial and decision.eligible:` -- the module
contains exactly one call site that issues `gh pr merge`, reached only there.
Every other path -- dial off, any guardrail failing, a `/fix-bug` refusal or
failure -- leaves the PR open, optionally labelled with the declining reason.
"""

from __future__ import annotations

import json
import tempfile
import re
import time
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any, Callable, Optional

from specfuse.loop.agent_policy import (
    bug_lane_ci_wait_seconds,
    resolve_required_checks,
    bug_lane_limits,
    resolve_bug_automerge,
    resolve_model_by_fix_scope,
    resolve_require_red_on_base,
    resolve_red_on_base_command,
)
from specfuse.loop.bug_lane import (
    DECLINE_LABELS,
    REASON_DIFF_TOO_LARGE,
    REASON_JUDGE_PATH_TOUCHED,
    REASON_NO_TEST_EVIDENCE,
    REASON_RED_ON_BASE_UNVERIFIED,
    evaluate_merge_guardrails,
    evaluate_pr_shape_guardrails,
    judge_paths_touched,
)
from specfuse.loop.bug_lane_state import GitHubMergeCapState, record_merge
from specfuse.loop.labels import provision_labels
from specfuse.loop.loop import parse_claude_json_output
from specfuse.loop.red_on_base import probe_red_on_base, select_test_files
from specfuse.loop.scratch import scratch_root as _scratch_root
from specfuse.loop.session_profile import with_session_argv
from specfuse.loop.triage import parse_marker
from specfuse.monitor.diagnosis import DiagnosisParseError
from specfuse.monitor.diagnosis import parse as parse_diagnosis
from specfuse.monitor.autofix_invoke import (
    build_invocation,
    classify_outcome,
    outcome_naming,
    outcome_was_named,
    extract_stop_rationale,
)

__all__ = (
    "BugLaneResult",
    "CORRELATION_ID",
    "OUTCOME_REFUSED",
    "OUTCOME_COULD_NOT_PROCEED",
    "OUTCOME_MERGED",
    "OUTCOME_DECLINED",
    "OUTCOME_AUTOMERGE_OFF",
    "OUTCOME_SUPERSEDED",
    "run_bug_lane",
    "pr_ci_conclusion",
    "add_guardrail_label",
    "pr_closes_issue",
    "unpushed_work_for_issue",
    "extract_pr_number",
)

# This WU's own correlation ID. Retained as the lane's public identity (it is
# exported and referenced by consumers); it is no longer used to file an issue,
# because the lane no longer files one.
CORRELATION_ID = "FEAT-2026-0048/T04"

OUTCOME_REFUSED = "refused"
OUTCOME_COULD_NOT_PROCEED = "could_not_proceed"
OUTCOME_NEEDS_DECISION = "needs_decision"
OUTCOME_MERGED = "merged"
OUTCOME_DECLINED = "declined"

#: Every guardrail passed and `rules.bugs.automerge` is `off`. Distinct from
#: `OUTCOME_DECLINED` because nothing declined: the PR is mergeable and the
#: operator has simply not armed the dial. Folding the two together produced
#: the self-contradicting report observed live on issue #296 -- "declined by
#: the merge guardrails -- `eligible`", under a "why it did not close
#: automatically" section that read "the merge guardrails declined the PR",
#: when the guardrails had passed and the dial was the only thing in the way.
OUTCOME_AUTOMERGE_OFF = "automerge_off"

#: The issue was closed while the item ran -- by another PR, or by hand -- so
#: the lane's PR duplicates work already done and was closed (#3447). Not an
#: escalation: nothing is left for a human to decide, and asking one to merge
#: a duplicate of a closed fix was the bug.
OUTCOME_SUPERSEDED = "superseded"

#: `needs_decision` escalates like the other two: the session opened no PR,
#: so there is nothing for the guardrails to evaluate, and what the operator
#: owes is an answer rather than a review (#3390).
_ESCALATING_OUTCOMES = (
    OUTCOME_REFUSED, OUTCOME_COULD_NOT_PROCEED, OUTCOME_NEEDS_DECISION,
)

_CI_UNKNOWN = "unknown"
#: Checks exist but have not concluded yet -- internal to this module; never
#: reaches `evaluate_merge_guardrails`, which sees only a conclusion or unknown.
_CI_PENDING = "__pending__"

_REASON_PR_NOT_FOUND = "pr_not_found"
#: Public spelling for consumers that must render this reason differently
#: from a guardrail decline (#3180): it means the lookup failed, not that a
#: PR was evaluated and refused.
REASON_PR_NOT_FOUND = _REASON_PR_NOT_FOUND

_DEFAULT_WORKING_DIR = "."

#: How many open PRs to scan for the `closes #<n>` linkage.
_PR_LIST_LIMIT = 100


@dataclass(frozen=True)
class BugLaneResult:
    """What `run_bug_lane` decided.

    `reason` is `None` for the two `/fix-bug` outcomes that never reach a
    guardrail evaluation (`refused`, `could_not_proceed`); otherwise it is
    the guardrail's reason constant, `REASON_ELIGIBLE` on a merge, or
    `_REASON_PR_NOT_FOUND` when `/fix-bug` reported `completed` but no PR
    could be found for the issue.
    """

    outcome: str
    reason: Optional[str]
    pr_number: Optional[int]
    #: Whether the declining reason reached the PR as a label (#1785).
    #: Defaults True so existing callers and their tests are unaffected; only
    #: a declining path that tried and failed sets it False. The lane no
    #: longer dies on that failure -- `reason` above is the verdict, and the
    #: label is a projection of it, so losing the projection must not lose
    #: the item. Mirrors `apply_triage`'s `label_written` row exactly.
    label_written: bool = True
    #: The measurements behind a declining `reason`, as ready-to-read
    #: sentences -- which judge path was touched, how the diff compared to the
    #: cap. Empty for outcomes carrying no measurement. A reason constant on
    #: its own makes the human re-derive from the diff what the lane already
    #: computed, which is the whole content of every escalation the first
    #: unattended run produced.
    evidence: tuple = ()
    #: The session's own account of why it stopped, for `refused` /
    #: `could_not_proceed`. `/fix-bug`'s contract promises one -- "the
    #: recorded reason names which criterion fired" -- and `classify_outcome`
    #: was throwing it away, so three refusals in one run were three
    #: identical escalations saying only which word came back.
    stop_rationale: str = ""
    #: `(model, effort, source)` this issue was dispatched with, and where that
    #: profile came from -- `diagnosis:<fix_scope>` or `default` (#3391).
    #: Carried so a run can state it per item: without that line nobody can
    #: tell afterwards whether selecting the model by scope helped, which
    #: would make the dial unmeasurable and therefore unevaluable.
    dispatch_profile: tuple = ()
    #: Whether the session actually named one of `OUTCOMES`, as opposed to
    #: `classify_outcome` failing closed to `could_not_proceed` for output
    #: naming none (#3343). Defaults True so a caller constructing a result by
    #: hand keeps today's escalation wording; only the real dispatch path sets
    #: it from the session's own text. "The skill refused" and "the session
    #: never started" are different situations with different fixes, and the
    #: escalation asserted the first for 55 issues when the second was true.
    outcome_named: bool = True
    #: Whether an unnamed outcome was unnamed because the session named
    #: *several* that disagree, rather than none (#3781). Since #3771
    #: `outcome_named` is false for both; only "none" can mean the session
    #: never started. A session that named several ran and read the issue, so
    #: its stop is about that issue, not the runner, and must not feed the
    #: run-level breaker. Defaults False so a hand-built result keeps today's
    #: reading.
    outcomes_conflicting: bool = False
    #: `(branch, commit_count)` when a stopped run left committed work behind
    #: that no remote has. `None` when the stop really did leave nothing --
    #: the two are not distinguishable from the outcome constant alone, and
    #: telling them apart is the difference between "fix this by hand" and
    #: "push the branch that already exists".
    unpushed_work: Optional[tuple] = None
    #: The headless session's usage envelope (#3419), `None` when the CLI
    #: printed none. `BugsProvider` turns it into `ActionOutcome.spend`;
    #: without it `max_tokens` never bounded the lane that spends.
    usage: Optional[dict] = None


#: How long to wait for a freshly-opened PR's checks to reach a conclusion,
#: and how often to re-read while waiting (#1786). The lane reads CI moments
#: after `/fix-bug` opens the PR, so a pending conclusion is the GUARANTEED
#: first observation, not an exceptional one.
CI_WAIT_SECONDS = 600
CI_POLL_SECONDS = 15

#: How long to wait before the one retry of `_find_pr_for_issue` when the
#: RESULT block carried no `pr_number:` (#3180). Short: the fallback list
#: read is not the search index (#1984 already fixed that), only a plain
#: `gh pr list` a moment after the PR opened -- one short wait covers that
#: gap without paying `CI_WAIT_SECONDS`-scale patience for it.
PR_LOOKUP_RETRY_SECONDS = 5


#: The `--json` fields this module reads. `gh pr checks` has NO `conclusion`
#: field (#1826) -- asking for one exits 1 with `Unknown JSON field`, which is
#: why CI was unreadable on every PR since the lane shipped and
#: `rules.bugs.automerge` could never fire. Verbatim from `gh pr checks --json`:
#: bucket, completedAt, description, event, link, name, startedAt, state,
#: workflow. `tests/test_pr_checks_json_field.py` compares this list against
#: the installed binary, which is the check that was missing.
CI_JSON_FIELDS = "bucket,name,state"

#: `bucket` is gh's own normalisation across check providers. A skipped check
#: is not a failure: a required check that did not need to run must not block a
#: merge forever.
_BUCKETS_OK = frozenset({"pass", "skipping"})
_BUCKET_PENDING = "pending"

_CI_FAILING = "fail"

#: What `gh pr checks` prints on stderr, with empty stdout and exit 1, for a PR
#: that has no check runs at all (#3445).
_NO_CHECKS_REPORTED = "no checks reported"


def _required_checks_verdict(rows: list, required) -> str:
    """`""` when every required check is present and passing, else why not.

    A required check that **never ran** is the case #3373 is about: the
    repository's PR job was green and the check that would have caught the
    defect was not in the list at all. It is not a failure — nothing failed —
    and it is equally not the green the operator asked the lane to require.

    A required check that was **skipped** is treated the same way. Skipping is
    not a failure in general, which is why `_BUCKETS_OK` tolerates it, but a
    check an operator named as required and that did not run cannot establish
    what it was required to establish.
    """
    if not required:
        return ""
    by_name = {}
    for row in rows:
        name = row.get("name")
        if isinstance(name, str):
            by_name[name] = str(row.get("bucket") or "").lower()
    for name in required:
        bucket = by_name.get(name)
        if bucket is None:
            return f"required check never ran: {name}"
        if bucket == _BUCKET_PENDING:
            return _CI_PENDING
        if bucket != "pass":
            return f"required check not passing: {name} ({bucket})"
    return ""


#: `gh pr view` mergeability values that mean the PR conflicts with its base
#: (#3965). `mergeable` is `UNKNOWN` for a few seconds after a push while
#: GitHub computes it; that is not a conflict and keeps the caller polling.
_CONFLICT_MERGEABLE = "CONFLICTING"
_CONFLICT_MERGE_STATE = "DIRTY"

#: The conclusion `pr_ci_conclusion` returns for a conflicted PR with no checks;
#: `evaluate_merge_guardrails` declines it as `REASON_PR_CONFLICTING`.
_CI_CONFLICTING = "conflicting"


def _pr_conflicts_with_base(runner: Callable, repo: str, pr_number: int) -> bool:
    """True only when GitHub says *pr_number* conflicts with its base.

    Asked only when the checks read is empty: GitHub never runs
    `pull_request` workflows on a conflicted PR, so such a PR has no checks
    and never will until it is rebased (#3965). Anything unreadable, or an
    `UNKNOWN` not yet computed, is False -- the caller keeps polling exactly
    as it did before this read existed.
    """
    try:
        result = runner(
            ["gh", "pr", "view", str(pr_number), "--repo", repo,
             "--json", "mergeable,mergeStateStatus"],
            check=False,
        )
        state = json.loads(getattr(result, "stdout", None) or "")
    except Exception:  # noqa: BLE001 - an unreadable state is "not known"
        return False
    if not isinstance(state, dict):
        return False
    return (
        state.get("mergeable") == _CONFLICT_MERGEABLE
        or state.get("mergeStateStatus") == _CONFLICT_MERGE_STATE
    )


def _no_checks_conclusion(runner: Callable, repo: str, pr_number: int) -> str:
    """An empty checks read: pending, unless the PR conflicts with its base.

    A conflicted PR used to read as pending here and wait out the whole
    `ci_wait_minutes` for CI that cannot start, then escalate `ci_pending`
    with advice to re-run the lane (#3965).
    """
    if _pr_conflicts_with_base(runner, repo, pr_number):
        return _CI_CONFLICTING
    return _CI_PENDING


def _read_ci_conclusion_once(
    runner: Callable, repo: str, pr_number: int, required=()
) -> str:
    """One `gh pr checks` read, mapped through `bucket`.

    `_CI_PENDING` when any check is queued or running, or when no check is
    registered yet; `_CI_CONFLICTING` when no check is registered because the
    PR conflicts with its base (#3965); `_CI_UNKNOWN` when the output cannot
    be parsed at all.
    """
    try:
        result = runner(
            ["gh", "pr", "checks", str(pr_number), "--repo", repo,
             "--json", CI_JSON_FIELDS],
            check=False,
        )
    except Exception:  # noqa: BLE001 - a raising runner still fails closed
        return _CI_UNKNOWN

    # Deliberately NOT gated on returncode. `gh pr checks` exits non-zero when
    # checks are FAILING (1) or partly skipped (8), not only when the
    # invocation is bad -- so exit code alone cannot distinguish "CI is red"
    # from "the command broke". The output is the authority; the exit code is
    # only a fallback when there is no parseable output.
    stdout = getattr(result, "stdout", None)
    if not stdout:
        # #3445: `gh` never prints `[]` for a PR with no check runs. It prints
        # nothing, says `no checks reported on the '<branch>' branch` on stderr
        # and exits 1. That is the "no check registered yet" state below, not
        # an unreadable read, and must not decline as `ci_not_green`.
        if _NO_CHECKS_REPORTED in (getattr(result, "stderr", None) or ""):
            return _no_checks_conclusion(runner, repo, pr_number)
        return _CI_UNKNOWN

    try:
        rows = json.loads(stdout)
    except ValueError:
        return _CI_UNKNOWN

    if not isinstance(rows, list):
        return _CI_UNKNOWN
    if not rows:
        # No check registered yet -- the first state of a brand-new PR, which
        # is pending rather than unreadable. Bounded by the caller's deadline.
        return _no_checks_conclusion(runner, repo, pr_number)

    buckets = set()
    for row in rows:
        if not isinstance(row, dict):
            return _CI_UNKNOWN
        bucket = row.get("bucket")
        if not isinstance(bucket, str) or not bucket:
            return _CI_UNKNOWN
        buckets.add(bucket.lower())

    if _BUCKET_PENDING in buckets:
        return _CI_PENDING

    # #3373: the operator's own list, checked before the aggregate verdict.
    # A repository whose PR job deliberately excludes a test group can point
    # the lane at the complete check instead of the fast one.
    verdict = _required_checks_verdict(rows, required)
    if verdict:
        return verdict

    if buckets <= _BUCKETS_OK:
        return "success"
    return _CI_FAILING


def pr_ci_conclusion(
    runner: Callable,
    repo: str,
    pr_number: int,
    *,
    sleep: Callable = time.sleep,
    clock: Callable = time.monotonic,
    deadline_seconds: float = CI_WAIT_SECONDS,
    poll_seconds: float = CI_POLL_SECONDS,
    required_checks=(),
) -> str:
    """Wait for `pr_number`'s CI to reach a conclusion, then return it.

    Returns a bare conclusion string (e.g. `"success"`, `"failure"`) once every
    check has one. Returns `_CI_UNKNOWN` -- never raises -- when the command
    fails, the output cannot be parsed, the conclusions disagree, or the
    checks are still pending when *deadline_seconds* expires.
    `evaluate_merge_guardrails` declines on anything but a literal `"success"`,
    so an unreadable conclusion still fails closed.

    Polls rather than reading once (#1786). `run_bug_lane` calls this moments
    after `/fix-bug` opens the PR, when checks are queued by definition, so the
    single read returned `_CI_UNKNOWN` every time: `rules.bugs.automerge` could
    never fire, and a green PR was labelled `bug-lane:ci-not-green`. A settled
    PR still costs exactly one call -- the wait is paid only when there is
    something to wait for.

    A pending-at-deadline result is reported as the public string `"pending"`
    (FEAT-2026-0108/T04, #3177) rather than folded into `_CI_UNKNOWN`. Seven
    escalations on 2026-09-02 said `ci_not_green` about a build that was
    still queued and went green minutes later -- `evaluate_merge_guardrails`
    now declines that case as `REASON_CI_PENDING`, a distinct reason with its
    own label, so the escalation reads "retry" rather than "red".

    A PR with no checks because it conflicts with its base returns
    `"conflicting"` at once rather than waiting (#3965): CI cannot start on
    it, so the wait could only ever end in a misleading `ci_pending`.
    """
    started = clock()
    while True:
        conclusion = _read_ci_conclusion_once(
            runner, repo, pr_number, required_checks
        )
        if conclusion != _CI_PENDING:
            return conclusion
        if clock() - started >= deadline_seconds:
            return "pending"
        sleep(poll_seconds)


def red_on_base_worktree_root(cwd: "Path | None" = None) -> str:
    """Where the red-on-base checkout goes: the repository's own
    ``<git-common-dir>/specfuse-tmp``, not the system temp dir every agent in
    a sandbox shares (#3789). The system temp dir only outside a repository,
    where the checkout cannot be made anyway."""
    root = _scratch_root(cwd if cwd is not None else Path.cwd())
    return str(root) if root is not None else tempfile.gettempdir()


def add_guardrail_label(
    runner: Callable,
    repo: str,
    pr_number: int,
    label: str,
    *,
    target: Any = _DEFAULT_WORKING_DIR,
) -> bool:
    """Label *pr_number* with the lane's declining reason. Never raises (#1785).

    Returns True when the label landed, False when it did not.

    This used to run with ``check=True``. A label that is registered in
    ``LABEL_REGISTRY`` but never created on the repository therefore raised
    ``CalledProcessError`` out of the lane, and on a live run that discarded
    29.8 minutes of correct work -- a test-first fix and a mergeable PR --
    replacing the guardrail verdict with an exception repr. Eight of the
    registry's twenty-one labels were absent; the registry was complete and
    nothing had ever provisioned them.

    ``apply_triage`` already treats this exact condition as best-effort,
    recording ``label_written: False`` and continuing. Two consumers of one
    registry must not disagree about whether a missing label is survivable,
    so the lane now matches it: **the reason is the verdict, and the label is
    only a projection of it.** Losing the projection must not lose the item.

    On failure the label is provisioned on demand -- ``provision_labels`` is
    idempotent and captures its own failure modes rather than raising -- and
    the write retried exactly once. A label that already exists costs one
    call and no provisioning, so the happy path is unchanged.
    """
    argv = ["gh", "pr", "edit", str(pr_number), "--repo", repo, "--add-label", label]

    def _attempt() -> bool:
        try:
            result = runner(argv, check=False)
        except Exception:  # noqa: BLE001 - a raising runner must not kill the item
            return False
        return getattr(result, "returncode", 1) == 0

    if _attempt():
        return True

    try:
        # `repo=` is load-bearing (#2081): without it `provision_labels` calls
        # the runner with `cwd=`, which this module's runner does not accept,
        # so the whole on-demand path died on a TypeError it then swallowed.
        provision_labels(target, runner=runner, repo=repo)
    except Exception:  # noqa: BLE001 - best-effort by contract; never fatal here
        return False

    return _attempt()


#: `/fix-bug` cites its issue as `closes #<n>` in the PR body by hard contract
#: (SKILL.md Step 7). Matched with word boundaries on both sides: a bare
#: `f"#{issue_number}"` substring test made `#198` match a PR closing `#1984`,
#: which the search query happened to mask until the search itself was removed.
_CLOSES_RE = r"\bcloses\s+#{number}\b"


def pr_closes_issue(body: str, issue_number: int, *, title: str = "") -> bool:
    """Whether *body* or *title* cites `closes #issue_number`, case-insensitively.

    One predicate, shared with `specfuse.agent.providers.bugs`, so the lane's
    "which PR fixes this issue" and selection's "does this issue already have
    a PR" cannot disagree about what the linkage is.

    **The title counts too (#3366).** `/specfuse:fix-bug`'s own `gh pr create`
    example puts `(closes #<n>)` in the title while its body template opens
    with `Closes #<n>.`, and GitHub closes an issue from either — so a PR that
    satisfies the title and not the body is correct to every human and to
    GitHub, and was invisible here. A completed fix for clabonte/generator#1916
    escalated `pr_not_found` on exactly that: real fix, pushed branch, PR with a
    regression test, and no guardrail ever evaluated it.

    `title` is keyword-only and defaults empty, so a caller that predates this
    is unaffected rather than silently changed.
    """
    pattern = _CLOSES_RE.format(number=issue_number)
    for haystack in (body or "", title or ""):
        if re.search(pattern, haystack, re.IGNORECASE) is not None:
            return True
    return False


#: `/fix-bug` headless mode's own RESULT block, when it opened a PR, carries
#: `pr_number:` alongside `status:`/`summary:` (SKILL.md Headless mode).
#: Matched line-anchored so a PR number mentioned in prose elsewhere in the
#: session output is never mistaken for the field.
_PR_NUMBER_RE = re.compile(r"(?m)^\s*pr_number:\s*(\d+)\s*$")


def extract_pr_number(session_output: str) -> Optional[int]:
    """The PR number `/fix-bug` itself reported opening, or `None`.

    Three items in the 2026-09-02 run escalated `pr_not_found` for PRs that
    existed (#3180): `_find_pr_for_issue` re-discovers the PR from a list
    read moments after `/fix-bug` opens it, and that read can lose the race.
    The session already knows the number it opened -- step 7 captures the
    URL -- so `run_bug_lane` prefers this and only falls back to the list
    when the RESULT block carried none.

    `None` on empty, missing, or malformed input; never a guess.
    """
    if not session_output:
        return None
    match = _PR_NUMBER_RE.search(session_output)
    if match is None:
        return None
    return int(match.group(1))


def _find_pr_for_issue(runner: Callable, repo: str, issue_number: int) -> Optional[int]:
    """Find the open PR `/fix-bug` opened for `issue_number`.

    **Deliberately does not use `gh pr list --search`.** That hits GitHub's
    search index, which lags object creation by seconds to minutes, and this
    function is called immediately after `/fix-bug` opens the PR. Observed
    live: issue #1984's fix ran 17 minutes, opened PR #2016 with a correct
    `Closes #1984` body, and the lane reported `pr_not_found` -- the same
    search returned the PR minutes later. The result was 17 minutes of
    correct work reported as failure and a PR left un-evaluated by every
    guardrail.

    Listing without `--search` reads the repository's pull requests directly
    rather than an index built from them, so a PR opened one second ago is
    visible. The `closes #<n>` match then happens client-side -- the same
    shape `triage.list_untriaged` uses, which "filters `gh issue list`'s
    output client-side rather than trusting a label listing".

    Bounded by `_PR_LIST_LIMIT`: a repository with more open PRs than that
    could still miss one. That is a far smaller window than the index lag it
    replaces, and it fails the same way -- `pr_not_found`, no merge.
    """
    result = runner(
        [
            "gh", "pr", "list",
            "--repo", repo,
            "--state", "open",
            "--limit", str(_PR_LIST_LIMIT),
            # title as well as body: the reference is valid in either and
            # /fix-bug's own example puts it in the title (#3366).
            "--json", "number,body,title",
        ],
        check=False,
    )
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return None
    try:
        rows = json.loads(result.stdout)
    except ValueError:
        return None
    if not isinstance(rows, list):
        return None

    for row in rows:
        if not isinstance(row, dict):
            continue
        if pr_closes_issue(
            row.get("body") or "", issue_number, title=row.get("title") or ""
        ):
            number = row.get("number")
            if isinstance(number, int) and not isinstance(number, bool):
                return number
    return None


def _generated_paths(
    runner: Callable, working_dir: str, base_ref: Any, paths: list,
) -> set:
    """The *paths* the PR's base branch marks `linguist-generated` (#3770).

    Read with `git check-attr --source` from `origin/<base_ref>`, never from
    the checkout: the checkout is the PR's own tree, and a fix that marks its
    hand-written file generated must not shrink its own size count. Empty --
    so every file counts, as before -- when there is no base ref, the ref is
    not fetched, git is too old for `--source`, or anything else fails.
    """
    if not isinstance(base_ref, str) or not base_ref or not paths:
        return set()
    try:
        result = runner(
            ["git", "-C", working_dir, "check-attr", "-z",
             f"--source=origin/{base_ref}", "linguist-generated", "--", *paths],
            check=False,
        )
    except Exception:  # noqa: BLE001 - a failed lookup counts every file
        return set()
    if getattr(result, "returncode", 1) != 0:
        return set()
    fields = (getattr(result, "stdout", "") or "").split("\0")
    generated = set()
    for index in range(0, len(fields) - 2, 3):
        path, _, value = fields[index:index + 3]
        if value in ("set", "true"):
            generated.add(path)
    return generated


def _pr_changed_files_and_diff_lines(
    runner: Callable, repo: str, pr_number: int, test_paths=(),
    working_dir: str = _DEFAULT_WORKING_DIR,
) -> tuple[list[str], int, int, int]:
    """`(changed files, production lines, test lines, generated lines)` of the PR.

    A line in a file under *test_paths* counts as a test line, not toward
    `rules.bugs.max_diff_lines` (#3731): the lane asks for a red-test-first
    fix, so the cap must not charge it for the test it asked for. Neither
    does a line in a file the base branch's `.gitattributes` marks
    `linguist-generated` (#3770), such as an EF Core migration's
    `.Designer.cs` snapshot.
    """
    result = runner(
        ["gh", "pr", "view", str(pr_number), "--repo", repo,
         "--json", "files,baseRefName"],
        check=False,
    )
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return [], 0, 0, 0
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return [], 0, 0, 0
    files = data.get("files") if isinstance(data, dict) else None
    if not isinstance(files, list):
        return [], 0, 0, 0

    entries = [entry for entry in files if isinstance(entry, dict)]
    changed_files = [e["path"] for e in entries if isinstance(e.get("path"), str)]
    generated = _generated_paths(
        runner, working_dir, data.get("baseRefName"), changed_files)
    diff_lines = 0
    test_lines = 0
    generated_lines = 0
    for entry in entries:
        path = entry.get("path")
        is_test = isinstance(path, str) and bool(select_test_files([path], test_paths))
        for key in ("additions", "deletions"):
            value = entry.get(key)
            if isinstance(value, int) and not isinstance(value, bool):
                if is_test:
                    test_lines += value
                elif path in generated:
                    generated_lines += value
                else:
                    diff_lines += value
    return changed_files, diff_lines, test_lines, generated_lines


def _issue_provenance(runner: Callable, repo: str, issue_number: int) -> Optional[dict]:
    """Trace `issue_number` back to a triaged-bug marker (T01's format,
    `specfuse.loop.triage`) on the issue body. Returns `None` -- untraceable
    -- when the issue cannot be read or carries no `bug`-category marker.

    This is a defense-in-depth re-check, not a duplicate of
    `bug_lane_state.triaged_bug_intake`'s own filtering: that list may be
    stale by the time a fix lands, so the merge decision re-reads the
    issue's own marker rather than trusting the caller's earlier scan.
    """
    result = runner(
        ["gh", "issue", "view", str(issue_number), "--repo", repo, "--json", "body"],
        check=False,
    )
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return None
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return None
    body = data.get("body") if isinstance(data, dict) else None
    parsed = parse_marker(body or "")
    if parsed is None:
        return None
    category, _confidence = parsed
    if category != "bug":
        return None
    return {"kind": "triaged_issue", "ref": str(issue_number)}


def _superseded_by(
    runner: Callable, repo: str, issue_number: int, own_pr: int
) -> tuple[bool, Optional[int]]:
    """Whether *issue_number* was closed by something other than *own_pr*,
    and the PR that closed it when GitHub knows one (#3447).

    Fails open: an unreadable issue reads as not superseded, so a `gh` hiccup
    leaves the lane exactly where it was before this check existed rather than
    closing a PR that may be the only fix.
    """
    result = runner(
        [
            "gh", "issue", "view", str(issue_number), "--repo", repo,
            "--json", "state,closedByPullRequestsReferences",
        ],
        check=False,
    )
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return False, None
    try:
        data = json.loads(result.stdout)
    except ValueError:
        return False, None
    if not isinstance(data, dict) or data.get("state") != "CLOSED":
        return False, None
    closers = [
        ref.get("number")
        for ref in data.get("closedByPullRequestsReferences") or ()
        if isinstance(ref, dict)
    ]
    closers = [n for n in closers if isinstance(n, int) and not isinstance(n, bool)]
    if own_pr in closers:
        return False, None
    return True, (closers[0] if closers else None)


def _close_superseded(
    runner: Callable,
    repo: str,
    issue_number: int,
    pr_number: int,
    by_pr: Optional[int],
    dispatch_profile: tuple,
) -> BugLaneResult:
    """Close the lane's own PR as a duplicate of a fix already done (#3447)."""
    by = f"PR #{by_pr}" if by_pr else "another change"
    runner(
        [
            "gh", "pr", "close", str(pr_number), "--repo", repo,
            "--comment",
            f"Superseded: issue #{issue_number} was closed by {by} while the "
            "bug lane was evaluating this PR. Closing it as a duplicate.",
        ],
        check=False,
    )
    return BugLaneResult(
        outcome=OUTCOME_SUPERSEDED,
        reason=f"superseded by {by}",
        pr_number=pr_number,
        evidence=(f"Issue #{issue_number} was closed by {by}.",),
        dispatch_profile=dispatch_profile,
    )


#: Branch shape `/fix-bug` uses for an issue it is fixing.
_WORK_BRANCH_GLOB = "fix/issue-{number}-*"


def unpushed_work_for_issue(runner: Callable, issue_number: int) -> Optional[tuple]:
    """Return `(branch, commit_count)` for committed-but-unpushed work, else None.

    A `refused` / `could_not_proceed` outcome is not proof that nothing
    happened. Observed live on issue #1859: the session did the whole job --
    a skill fix, a new test file, a CHANGELOG entry, 143 insertions across 4
    files -- committed it as "Closes #1859", and then stopped. Most likely it
    failed at the push or the PR open; the outcome is accurate for the step it
    reached and says nothing about the finished work sitting on disk.

    The escalation the operator got offered three options -- fix by hand,
    promote to a feature, close the issue -- and none of them was "push the
    branch that already exists". Twenty minutes of green, tested work was
    invisible until someone went looking for it by hand.

    Read-only: `git branch --list` and `git log`, no mutation. `--not
    --remotes` is the whole predicate -- commits reachable from the branch and
    from no remote ref are exactly the ones nobody but this machine can see,
    which is base-branch-agnostic and stays correct if the work was partially
    pushed.
    """
    try:
        listed = runner(
            ["git", "branch", "--list",
             _WORK_BRANCH_GLOB.format(number=issue_number),
             "--format=%(refname:short)"],
            check=False,
        )
    except Exception:  # noqa: BLE001 - a reporting aid must never break the lane
        return None
    if getattr(listed, "returncode", 1) != 0:
        return None

    for branch in (getattr(listed, "stdout", "") or "").split():
        try:
            log = runner(
                ["git", "log", branch, "--not", "--remotes", "--format=%H"],
                check=False,
            )
        except Exception:  # noqa: BLE001
            continue
        if getattr(log, "returncode", 1) != 0:
            continue
        commits = [line for line in (getattr(log, "stdout", "") or "").split() if line]
        if commits:
            return (branch, len(commits))
    return None



def _evidence_for(
    reason: str,
    changed_files: list,
    diff_lines: int,
    limits: dict,
    *,
    red_on_base_reason: str = "",
    test_lines: int = 0,
    generated_lines: int = 0,
) -> tuple:
    """Render the measurement behind *reason* as sentences a human can read."""
    if reason == REASON_RED_ON_BASE_UNVERIFIED and red_on_base_reason:
        # #3416: which step of the probe gave up. Without it `unverified` is
        # the one decline nobody can act on short of re-running it by hand.
        return (
            f"The red-on-base probe could not run the PR's tests at the merge "
            f"base: {red_on_base_reason}.",
        )
    if reason == REASON_JUDGE_PATH_TOUCHED:
        hits = judge_paths_touched(changed_files)
        if not hits:
            return ()
        shown = ", ".join(f"`{p}`" for p in hits[:5])
        more = f" (and {len(hits) - 5} more)" if len(hits) > 5 else ""
        return (
            f"Judge paths touched: {shown}{more}. A judge path is one the "
            f"merge decision itself depends on, so a fix that edits it "
            f"cannot approve its own guardrail.",
        )
    if reason == REASON_DIFF_TOO_LARGE:
        return (
            f"Diff is {diff_lines} production lines against a "
            f"`rules.bugs.max_diff_lines` cap of {limits.get('max_diff_lines')}, "
            f"plus {test_lines} test lines under `rules.bugs.test_paths`"
            + (f" and {generated_lines} lines in files the base branch's "
               f"`.gitattributes` marks `linguist-generated`"
               if generated_lines else "")
            + ", which the cap does not count.",
        )
    if reason == REASON_NO_TEST_EVIDENCE:
        paths = ", ".join(f"`{p}`" for p in limits.get("test_paths") or ())
        return (
            f"No changed file falls under the declared test paths"
            f"{': ' + paths if paths else ''}.",
        )
    return ()


def _declined(
    runner: Callable,
    repo: str,
    pr_number: int,
    reason: str,
    working_dir: str,
    *,
    evidence: tuple = (),
    dispatch_profile: tuple = (),
) -> BugLaneResult:
    """Label the PR with *reason* (best-effort) and return the declined result."""
    # The public label name, never the raw reason constant (#1420): the
    # constant is an internal identifier that provision_labels does not
    # create, so labelling with it failed on every declining path.
    label_written = True
    label = DECLINE_LABELS.get(reason)
    if label is not None:
        label_written = add_guardrail_label(
            runner, repo, pr_number, label, target=working_dir,
        )
    return BugLaneResult(
        outcome=OUTCOME_DECLINED,
        reason=reason,
        pr_number=pr_number,
        label_written=label_written,
        evidence=evidence,
        dispatch_profile=dispatch_profile,
    )


def _pr_base_and_head(runner: Callable, repo: str, pr_number: int) -> tuple[str, str]:
    """`(baseRefOid, headRefOid)` for the PR, `""` for whichever is unknown.

    `baseRefOid` is the tip of the base branch as GitHub sees it now, which is
    what the PR would merge into -- the tree its new test must fail on
    (#3377). `headRefOid` is the PR's own commit, whose test files the probe
    runs on that tree (#3417). An empty string makes the probe decline rather
    than guess a commit.
    """
    try:
        result = runner(
            ["gh", "pr", "view", str(pr_number), "--repo", repo,
             "--json", "baseRefOid,headRefOid"],
            check=False,
        )
    except Exception:  # noqa: BLE001 - a lookup failure declines, never raises
        return "", ""
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return "", ""
    try:
        payload = json.loads(result.stdout)
    except ValueError:
        return "", ""
    if not isinstance(payload, dict):
        return "", ""

    def _sha(key: str) -> str:
        value = payload.get(key)
        return value.strip() if isinstance(value, str) else ""

    return _sha("baseRefOid"), _sha("headRefOid")


def dispatch_profile_for(
    runner: Callable, repo: str, issue_number: int, policy_path: Any = None,
) -> tuple:
    """`(model, effort, source)` for one issue's `/fix-bug` dispatch (#3391).

    Every bug was dispatched at `sonnet`/`medium` — `build_invocation`'s
    defaults, never overridden — whether it was a one-line template fix or a
    change whose direction has architectural consequences. Of seven bugs a run
    dispatched, the two that produced correct fixes had issues already carrying
    a diagnosis that named the file and the shape of the fix; the two closed on
    review as wrong reported a symptom and left the fix location open.

    The signal read here is `fix_scope`, from the `/diagnose-issue` comment
    `specfuse.monitor.diagnosis.parse` recovers. That is deliberate: the
    alternative proposal was an `effort=` field triage guesses from issue text
    in about eight seconds, and effort is a property of the codebase rather
    than of the report — the issue in that run that *read* as most mechanical
    was the one whose correct fix required knowing where a seed value came
    from. `fix_scope` rests on something a tool produced.

    `source` names where the profile came from (`diagnosis:<scope>` or
    `default`) so the run can say it. Without that line nobody can tell
    afterwards whether the dial helped, which makes the whole change
    unmeasurable.

    Never raises. An unreadable issue, an absent diagnosis and a malformed
    marker all resolve to the historical default, so this can only ever spend
    more deliberately — never refuse to dispatch.
    """
    profiles = resolve_model_by_fix_scope(policy_path)
    default = profiles["small"]
    try:
        result = runner(
            ["gh", "issue", "view", str(issue_number), "--repo", repo,
             "--json", "body,comments"],
            check=False,
        )
    except Exception:  # noqa: BLE001 - a diagnostic read never stops a dispatch
        return (*default, "default")
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return (*default, "default")
    try:
        payload = json.loads(result.stdout)
    except ValueError:
        return (*default, "default")
    if not isinstance(payload, dict):
        return (*default, "default")

    bodies = [payload.get("body") or ""]
    for comment in payload.get("comments") or []:
        if isinstance(comment, dict):
            bodies.append(comment.get("body") or "")

    for body in bodies:
        try:
            diagnosis = parse_diagnosis(body)
        except DiagnosisParseError:
            continue
        if diagnosis is None:
            continue
        scope = getattr(diagnosis, "fix_scope", None)
        if scope in profiles:
            return (*profiles[scope], f"diagnosis:{scope}")
    return (*default, "default")


def run_bug_lane(
    runner: Callable,
    repo: str,
    issue_number: int,
    *,
    working_dir: str = _DEFAULT_WORKING_DIR,
    policy_path: Any = None,
    now: Optional[float] = None,
    ci_sleep: Callable = time.sleep,
    ci_clock: Callable = time.monotonic,
    ci_deadline_seconds: Optional[float] = None,
    pr_lookup_sleep: Callable = time.sleep,
) -> BugLaneResult:
    """Run the bug lane for one issue: fix, PR, guarded merge.

    Invokes headless `/fix-bug` at every dial setting -- the dial governs
    merging, never whether the fix runs. On `refused` / `could_not_proceed`,
    escalates and returns with no PR. On `completed`, evaluates the merge
    guardrails (always, regardless of the dial, so the declining reason is
    always accurate) and merges only when the dial is `on` *and* the
    guardrails are eligible -- the module's single merge call site.
    """
    session: dict = {}
    result = _run_bug_lane(
        runner, repo, issue_number,
        working_dir=working_dir, policy_path=policy_path, now=now,
        ci_sleep=ci_sleep, ci_clock=ci_clock,
        ci_deadline_seconds=ci_deadline_seconds,
        pr_lookup_sleep=pr_lookup_sleep, session=session,
    )
    # #3419: every outcome carries the session's usage, whichever of the
    # lane's many return paths produced it.
    return replace(result, usage=session.get("usage"))


def _run_bug_lane(
    runner: Callable,
    repo: str,
    issue_number: int,
    *,
    working_dir: str,
    policy_path: Any,
    now: Optional[float],
    ci_sleep: Callable,
    ci_clock: Callable,
    ci_deadline_seconds: Optional[float],
    pr_lookup_sleep: Callable,
    session: dict,
) -> BugLaneResult:
    model, effort, profile_source = dispatch_profile_for(
        runner, repo, issue_number, policy_path
    )
    _profile = (model, effort, profile_source)
    argv, prompt = build_invocation(
        issue_number, repo, working_dir, model=model, effort=effort
    )
    argv = with_session_argv(argv)  # #3962
    # #3419: ask for the CLI's JSON envelope so the session's usage is known.
    # Its `result` is the same final text plain `-p` printed, so everything
    # below reads `session_output` exactly as before.
    invocation = runner(argv + ["--output-format", "json", prompt], check=False)
    session_output, session["usage"] = parse_claude_json_output(
        getattr(invocation, "stdout", "") or ""
    )
    outcome = classify_outcome(session_output)

    if outcome in _ESCALATING_OUTCOMES:
        # The lane files nothing. It used to open its own tracking issue here,
        # which meant one halt produced a second issue the human then had to
        # correlate back to the bug by hand -- and a repeated refusal produced
        # a third and a fourth (issue #1183, three runs, three issues). The
        # caller records the halt on the bug's own issue instead, through the
        # single escalation owner in `specfuse.agent.run`.
        return BugLaneResult(
            outcome=outcome,
            reason=None,
            pr_number=extract_pr_number(session_output),
            unpushed_work=unpushed_work_for_issue(runner, issue_number),
            stop_rationale=extract_stop_rationale(session_output),
            outcome_named=outcome_was_named(session_output),
            outcomes_conflicting=outcome_naming(session_output) == "several",
            dispatch_profile=_profile
        )

    # The session's own account first (#3180) -- it never re-discovers what it
    # already knows it opened. The list is a fallback, retried once after a
    # short wait, only when the RESULT block carried no `pr_number:`.
    pr_number = extract_pr_number(session_output)
    if pr_number is None:
        pr_number = _find_pr_for_issue(runner, repo, issue_number)
    if pr_number is None:
        pr_lookup_sleep(PR_LOOKUP_RETRY_SECONDS)
        pr_number = _find_pr_for_issue(runner, repo, issue_number)
    if pr_number is None:
        return BugLaneResult(
            outcome=OUTCOME_DECLINED, reason=_REASON_PR_NOT_FOUND,
            pr_number=None, dispatch_profile=_profile)

    # #3447: another session may have fixed the issue while this one ran.
    superseded, by_pr = _superseded_by(runner, repo, issue_number, pr_number)
    if superseded:
        return _close_superseded(
            runner, repo, issue_number, pr_number, by_pr, _profile,
        )

    limits = bug_lane_limits(policy_path)
    changed_files, diff_lines, test_lines, generated_lines = (
        _pr_changed_files_and_diff_lines(
            runner, repo, pr_number, limits["test_paths"], working_dir))
    provenance = _issue_provenance(runner, repo, issue_number)

    # Shape first, CI second. Every guardrail below is decidable from the PR
    # itself, and a PR they decline can never merge whatever CI reports -- so
    # waiting up to `CI_WAIT_SECONDS` for a conclusion first bought nothing
    # but ten minutes per item. Two of eight items in the first unattended
    # run paid that wait to be declined `judge_path_touched`.
    shape = evaluate_pr_shape_guardrails(
        changed_files=changed_files,
        diff_lines=diff_lines,
        max_diff_lines=limits["max_diff_lines"],
        provenance=provenance,
        test_paths=limits["test_paths"],
    )
    if not shape.eligible:
        return _declined(
            runner, repo, pr_number, shape.reason, working_dir,
            evidence=_evidence_for(
                shape.reason, changed_files, diff_lines, limits,
                test_lines=test_lines, generated_lines=generated_lines,
            ),
            dispatch_profile=_profile,
        )

    deadline_seconds = (
        ci_deadline_seconds
        if ci_deadline_seconds is not None
        else bug_lane_ci_wait_seconds(policy_path)
    )
    ci_conclusion = pr_ci_conclusion(
        runner, repo, pr_number,
        sleep=ci_sleep, clock=ci_clock, deadline_seconds=deadline_seconds,
        # #3373: the checks this repository says must be green before the lane
        # may merge unattended. Empty unless declared, so behaviour is
        # unchanged for anyone who has not pointed the lane at a complete
        # check.
        required_checks=resolve_required_checks(policy_path),
    )
    state_reader = GitHubMergeCapState(runner=runner, repo=repo, now=now)

    # #3377: the only guardrail that asks whether the change works rather than
    # what shape it has. Computed here and not inside the predicate, which
    # stays pure — and only when the deployment asked for it, since it costs a
    # test run.
    require_red = resolve_require_red_on_base(policy_path)
    red_on_base = None
    red_on_base_reason = ""
    if require_red:
        base_sha, head_sha = _pr_base_and_head(runner, repo, pr_number)
        probe = probe_red_on_base(
            runner,
            base_sha=base_sha,
            head_sha=head_sha,
            test_files=select_test_files(changed_files, limits["test_paths"]),
            command_template=resolve_red_on_base_command(policy_path),
            worktree_root=red_on_base_worktree_root(),
        )
        red_on_base, red_on_base_reason = probe.verdict, probe.reason

    decision = evaluate_merge_guardrails(
        changed_files=changed_files,
        ci_conclusion=ci_conclusion,
        diff_lines=diff_lines,
        max_diff_lines=limits["max_diff_lines"],
        provenance=provenance,
        max_merges_per_day=limits["max_merges_per_day"],
        test_paths=limits["test_paths"],
        require_red_on_base=require_red,
        red_on_base=red_on_base,
        state_reader=state_reader,
    )
    dial = resolve_bug_automerge(policy_path)

    # #3447: asked again after the CI wait, the longest stretch an item spends
    # -- the observed duplicates were closed elsewhere during exactly this
    # window. Neither merging nor escalating a duplicate of a closed fix.
    superseded, by_pr = _superseded_by(runner, repo, issue_number, pr_number)
    if superseded:
        return _close_superseded(
            runner, repo, issue_number, pr_number, by_pr, _profile,
        )

    if dial and decision.eligible:
        runner(
            ["gh", "pr", "merge", str(pr_number), "--repo", repo, "--squash", "--delete-branch"],
            check=True,
        )
        record_merge(runner, repo, pr_number, at=time.time() if now is None else now)
        return BugLaneResult(
            outcome=OUTCOME_MERGED, reason=decision.reason,
            pr_number=pr_number, dispatch_profile=_profile)

    if decision.eligible:
        # Eligible but not merged: the dial is the only thing in the way, and
        # saying so is the whole point of this branch. No label -- there is no
        # declining reason to project, and `DECLINE_LABELS` deliberately has no
        # entry for `REASON_ELIGIBLE`.
        return BugLaneResult(
            outcome=OUTCOME_AUTOMERGE_OFF, reason=decision.reason,
            pr_number=pr_number, dispatch_profile=_profile,
        )

    # Reaching here means `decision.eligible` is False, so the reason is a real
    # declining one and never `REASON_ELIGIBLE` -- the eligible-but-not-merged
    # case returned above.
    return _declined(
        runner, repo, pr_number, decision.reason, working_dir,
        evidence=_evidence_for(
            decision.reason, changed_files, diff_lines, limits,
            red_on_base_reason=red_on_base_reason, test_lines=test_lines,
            generated_lines=generated_lines,
        ),
        dispatch_profile=_profile,
    )
