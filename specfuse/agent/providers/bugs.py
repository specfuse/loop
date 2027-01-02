# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The bugs provider (FEAT-2026-0049/T06): T05's protocol over
`specfuse.loop.bug_lane_run.run_bug_lane`.

Selection is the only judgment this module adds: one `kind="bug"` item per
open snapshot issue whose triage category is `"bug"`. Everything downstream
of the invocation -- fix, PR, guardrail evaluation, guarded merge, and the
needs-human issue on `refused` / `could_not_proceed` -- belongs to the lane,
consumed here unmodified.
"""

from __future__ import annotations

import json
import subprocess
import time
from typing import Any, Callable, Optional, Sequence

from specfuse.agent.invoke import (
    resolve_item_timeout_seconds, usage_cost_usd, usage_spend,
)
from specfuse.agent.run import (
    KIND_BUG,
    STATUS_COMPLETED,
    STATUS_ESCALATED,
    ActionItem,
    ActionOutcome,
    EscalationPayload,
    _default_runner,
)
from specfuse.agent.state import AgentSnapshot
from specfuse.loop.agent_policy import (
    bug_lane_ci_wait_seconds,
    meets_severity_floor,
    read_severity_label,
    resolve_min_severity,
    matching_skip_label,
    resolve_skip_labels,
    resolve_severity_aliases,
)
from specfuse.loop.bug_lane import REASON_CI_PENDING, REASON_PR_CONFLICTING
from specfuse.loop.bug_lane_run import (
    OUTCOME_AUTOMERGE_OFF,
    OUTCOME_COULD_NOT_PROCEED,
    OUTCOME_DECLINED,
    OUTCOME_MERGED,
    OUTCOME_REFUSED,
    OUTCOME_SUPERSEDED,
    REASON_PR_NOT_FOUND,
    pr_closes_issue,
    run_bug_lane,
)
from specfuse.loop.escalation import NEEDS_HUMAN_LABEL
from specfuse.loop.triage import BUG_LABEL
from specfuse.monitor.issues import FINDING_LABEL
from specfuse.monitor.sensitivity import REASON_SECURITY_SENSITIVE, SECURITY_LABEL

_ITEM_ID_PREFIX = "bug-"

#: The two outcomes where `/fix-bug` stopped before a PR existed. The lane
#: used to file its own tracking issue for these; it no longer files anything
#: -- every escalation this provider produces is recorded on the bug's own
#: issue, through the one owner in `run.py`.
_FIX_BUG_STOPPED_OUTCOMES = (OUTCOME_REFUSED, OUTCOME_COULD_NOT_PROCEED)

#: Labels that mean "a human already owns this issue". An issue carrying one
#: is parked awaiting a decision, so re-running the lane against it can only
#: repeat the outcome that parked it. Observed live: issue #1183 was refused
#: on three separate runs, and every escalation the agent filed was itself
#: triaged `bug` and became a candidate on the next run -- the lane trying to
#: "fix" its own "PR was declined by the merge guardrails" report.
_HUMAN_OWNED_LABELS = frozenset({NEEDS_HUMAN_LABEL, "blocked-wu"})

def _bounded_runner(
    runner: Callable, timeout_seconds: float, working_dir: str = "."
) -> Callable:
    """Wrap *runner* so the headless `claude` dispatch inside `run_bug_lane`
    (`specfuse.loop.bug_lane_run:595`, off-limits to this WU) gets a real
    wall-clock timeout without editing that module.

    Applies *timeout_seconds* only to the one call whose argv starts with
    `claude` -- `run_bug_lane` reuses this same runner for every `gh` read
    and write along the way, and those must not inherit an item-scale
    deadline meant for one long-running session.

    The same call is started with `cwd=working_dir` (#3420). The item's
    worktree used to reach the session only as a `Working directory:` line in
    its prompt, so a session that followed `/fix-bug`'s own branch workflow
    from where it was launched branched and committed in the operator's
    primary checkout. The process boundary is what isolates it, not the text.

    Any other keyword a caller passes is forwarded untouched (#3452). The
    red-on-base probe runs its command with `cwd=<base worktree>`; a wrapper
    that accepted only `check` raised `TypeError`, which the probe's
    fail-closed `except` turned into `red_on_base_unverified` on every PR.
    """

    def wrapped(argv, check: bool = False, **kwargs):
        kwargs["check"] = check
        if argv and argv[0] == "claude":
            kwargs["timeout"] = timeout_seconds
            kwargs.setdefault("cwd", working_dir)
        return runner(argv, **kwargs)

    return wrapped


def _has_open_pr(snapshot: AgentSnapshot, issue_number: int) -> bool:
    """Whether an open PR already cites `closes #issue_number`.

    Delegates to `bug_lane_run.pr_closes_issue` rather than carrying its own
    regex: selection's "this issue already has a fix in review" and the
    lane's "which PR fixes this issue" are the same question, and two copies
    of the answer is how they drift.
    """
    return any(
        pr_closes_issue(pr.body or "", issue_number, title=pr.title or "")
        for pr in snapshot.prs
    )


def _decode_json_stream(text: str) -> list:
    """Concatenate every JSON array in *text*.

    `gh api --paginate` prints one array per page, back to back, so the whole
    output is not one JSON document.
    """
    decoder = json.JSONDecoder()
    events: list = []
    pos, end = 0, len(text)
    while pos < end:
        if text[pos].isspace():
            pos += 1
            continue
        value, pos = decoder.raw_decode(text, pos)
        if isinstance(value, list):
            events.extend(value)
        else:
            events.append(value)
    return events


def _merged_fix_from_timeline(events: Sequence[Any], repo: str) -> Optional[tuple]:
    """`(pr_number, merged_at)` of the latest merged same-repo PR that
    cross-references the issue after its latest `triage:bug` labelling, else
    `None`. With no labelling event, any merged same-repo PR counts."""
    labelled_at = ""
    for event in events:
        if not isinstance(event, dict) or event.get("event") != "labeled":
            continue
        label = event.get("label") or {}
        if label.get("name") == BUG_LABEL:
            labelled_at = max(labelled_at, event.get("created_at") or "")
    found: Optional[tuple] = None
    for event in events:
        if not isinstance(event, dict) or event.get("event") != "cross-referenced":
            continue
        source = (event.get("source") or {}).get("issue") or {}
        if not source.get("pull_request"):
            continue
        merged_at = source["pull_request"].get("merged_at")
        if not merged_at:
            continue
        # GitHub owner and repository names are case-insensitive.
        if ((source.get("repository") or {}).get("full_name") or "").lower() != repo.lower():
            continue
        if merged_at <= labelled_at:
            continue
        if found is None or merged_at > found[1]:
            found = (source.get("number"), merged_at)
    return found


def _merged_fix_payload(issue_number: int, pr_number: Any, merged_at: str) -> EscalationPayload:
    ref = f"PR #{pr_number}"
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"No `/fix-bug` session was started. {ref}, merged "
            f"{merged_at[:10]}, references this issue after it was triaged "
            f"`{BUG_LABEL}`."
        ),
        issue_summary=(
            f"This bug is still open, but {ref} (merged {merged_at[:10]}) "
            f"appears to have fixed it."
        ),
        decision_needed=(
            f"Whether {ref} fixed this issue (close it) or the bug persists "
            f"(re-dispatch the lane)."
        ),
        why_not_auto=(
            "The lane cannot tell from a cross-reference alone whether the "
            "merged PR fixed the bug; running a session against an already "
            "fixed issue spends tokens to rediscover that."
        ),
        options=[
            (
                f"Close the issue as fixed by {ref}",
                "ends the loop of re-selecting a fixed bug",
                "wrong if the PR only touched the bug",
            ),
            (
                "Remove the issue's escalation and re-run the lane",
                "right call if the bug persists after the merge",
                "starts a full `/fix-bug` session",
            ),
        ],
        recommendation=f"Check {ref}; if it fixed the bug, close the issue.",
        category="blocked-wu",
    )


def _pr_ref(pr_number: Optional[int]) -> str:
    return f"PR #{pr_number}" if pr_number else "the PR"


def _evidence_block(evidence: Sequence[str]) -> str:
    """Render the lane's own measurements as prose the human can act on.

    An escalation that names a reason constant and nothing else -- every one
    the first unattended run produced -- makes the reader re-derive the
    measurement by hand. `diff_too_large` without the numbers, or
    `judge_path_touched` without the path, is a label, not a report.
    """
    if not evidence:
        return ""
    return " " + " ".join(evidence)


def _abandoned_work_payload(
    issue_number: int, outcome: str, branch: str, commits: int, rationale: str = ""
) -> EscalationPayload:
    """The stop left committed work behind. Say so, first and loudest.

    `refused` / `could_not_proceed` is accurate for the step the session
    reached and says nothing about what it finished before reaching it. Issue
    #1859's session wrote a skill fix, a new test file and a CHANGELOG entry,
    committed all of it, then stopped -- and the escalation offered "fix it by
    hand", "promote to a feature" and "close the issue", none of which was
    "push the branch that already exists". The work was invisible until
    someone went looking by hand.
    """
    plural = "commit" if commits == 1 else "commits"
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"Headless `/fix-bug` ran against this issue and reported "
            f"`{outcome}` -- but it had already committed work first. Branch "
            f"`{branch}` carries {commits} {plural} that no remote has. The "
            f"most likely reading is that the fix itself completed and the "
            f"push or the PR open is what failed."
            f"{_rationale_block(rationale)}"
        ),
        issue_summary=(
            f"The bug lane stopped on this issue (`{outcome}`), leaving "
            f"{commits} committed {plural} on the local branch `{branch}` "
            f"that was never pushed."
        ),
        decision_needed=(
            "Whether that branch is worth pushing and reviewing, or should be "
            "discarded and the issue fixed another way."
        ),
        why_not_auto=(
            "The lane merges only what reaches a pull request, and this work "
            "never got that far. It is not lost -- it is on the branch named "
            "above, on the machine that ran the agent, and nothing else "
            "references it."
        ),
        options=[
            (
                f"Review `{branch}`, then push it and open a PR",
                "recovers work that is already done and may be complete",
                "needs a human to confirm the work is sound first",
            ),
            (
                "Discard the branch and fix the issue by hand",
                "right call if the committed work is wrong or half-finished",
                "throws away whatever was already correct",
            ),
            (
                "Leave the branch and re-run the lane later",
                "cheap",
                "the branch is local only, so a fresh clone or a wiped "
                "machine loses it silently",
            ),
        ],
        recommendation=(
            f"Look at `{branch}` before deciding anything else. Run the "
            f"project's gates against it -- if they pass, this is a push away "
            f"from being a reviewable PR, and the outcome constant above is "
            f"describing the push step rather than the fix."
        ),
        category="blocked-wu",
    )


def _stopped_with_open_pr_payload(
    issue_number: int, outcome: str, pr_number: int, rationale: str = ""
) -> EscalationPayload:
    """The session stopped, but it had already opened a PR (#3178).

    Item #1481 in the 2026-09-02 run opened PR #1532 and then reported
    `could_not_proceed` -- `_fix_bug_stopped_payload`'s "the bug lane never
    reached a guardrail or merge decision on this path" was false for it: a
    PR existed, ready for the guardrails a re-run (or a human) can still
    evaluate. Naming and linking that PR is the whole point of this payload.
    """
    ref = _pr_ref(pr_number)
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"Headless `/fix-bug` ran against this issue, opened {ref}, and "
            f"then reported `{outcome}` before the bug lane evaluated it."
            f"{_rationale_block(rationale)}"
        ),
        issue_summary=(
            f"The bug lane stopped on this issue (`{outcome}`), but {ref} "
            f"already exists and fixes it -- the stop happened after the PR "
            f"was opened and before any guardrail ran."
        ),
        decision_needed=f"Whether to re-run the lane against {ref} or review it by hand.",
        why_not_auto=(
            f"`/fix-bug` reported `{outcome}` before the bug lane could "
            f"evaluate {ref}'s guardrails, so nothing merged it."
        ),
        options=[
            (
                f"Re-run the lane against {ref}",
                "the guardrails evaluate it and merge if eligible",
                "costs another lane run",
            ),
            (
                f"Review and merge {ref} by hand",
                "unblocks immediately without waiting for a retry",
                "costs a human's time",
            ),
            (
                "Close the PR and fix by hand",
                "right call if the fix turned out to be wrong",
                "discards work that may be correct",
            ),
        ],
        recommendation=(
            f"Check {ref} before doing anything else -- it may already be a "
            f"complete fix that only needs the guardrails run against it."
        ),
        category="blocked-wu",
    )


def _wip_ref_for_item(runner: Callable, item_id: str) -> Optional[tuple]:
    """`(ref, commit_count)` for a `wip/<item_id>` ref left by a prior run's
    per-item worktree (FEAT-2026-0108/T02), else `None`.

    A dirty tree an item's session leaves behind is committed under
    `wip/<item_id>` rather than discarded (`specfuse.agent.worktree`) -- a
    ref this module never created and never mutates, only reads once a
    stopped outcome has neither a PR nor a named fix branch to point at.
    Same shape as `unpushed_work_for_issue`, whose named-branch glob does not
    match this run's own naming convention.
    """
    ref = f"wip/{item_id}"
    try:
        listed = runner(
            ["git", "branch", "--list", ref, "--format=%(refname:short)"],
            check=False,
        )
    except Exception:  # noqa: BLE001 - a reporting aid must never break the lane
        return None
    if getattr(listed, "returncode", 1) != 0:
        return None
    if not (getattr(listed, "stdout", "") or "").strip():
        return None
    try:
        log = runner(
            ["git", "log", ref, "--not", "--remotes", "--format=%H"], check=False
        )
    except Exception:  # noqa: BLE001
        return None
    if getattr(log, "returncode", 1) != 0:
        return None
    commits = [line for line in (getattr(log, "stdout", "") or "").split() if line]
    if not commits:
        return None
    return (ref, len(commits))


def _rationale_block(rationale: str) -> str:
    """The session's own words, quoted, or a statement that it gave none."""
    if not rationale:
        return (
            "\n\nThe session recorded no reason for stopping. That is itself "
            "worth noting -- `/fix-bug`'s contract says the recorded reason "
            "names which criterion fired."
        )
    quoted = "\n".join(
        f"> {line}" if line.strip() else ">" for line in rationale.splitlines()
    )
    return f"\n\nIts own account of why:\n\n{quoted}"


def _fix_bug_stopped_payload(
    issue_number: int, outcome: str, rationale: str = "",
    *, outcome_named: bool = True,
) -> EscalationPayload:
    """The halt brief for a `/fix-bug` session that stopped without a PR.

    `outcome_named` is whether the session actually said one of the outcome
    words (#3343). When it did not, `classify_outcome` failed closed to
    `could_not_proceed` and **nothing about a refusal is established** — the
    session may never have started. Defaults True so a caller predating this
    keeps today's text rather than silently getting the weaker claim.

    A named `could_not_proceed` gets its own wording (#3773): it means a
    precondition was missing -- the environment, a repro that will not reduce
    to a test, a gate needing a decision, or nothing left to code -- not that
    the fix is feature-scoped, and the session's closing report usually frames
    the real decision already. Only `refused` points at promoting.
    """
    generic_options = [
        ("Fix it by hand", "unblocks the issue directly", "costs a human's time"),
        (
            "Promote to a feature via /draft-feature",
            "right call if the fix turned out to be feature-scoped",
            "slower than a bug fix would have been",
        ),
        (
            "Close the issue",
            "right call if it is not actionable",
            "loses whatever the report was pointing at",
        ),
    ]
    options = generic_options
    decision_needed = (
        "Whether a human should fix this bug directly, promote it to a "
        "feature, or close it."
    )
    if outcome_named and outcome == OUTCOME_REFUSED:
        why_not_auto = (
            "`/fix-bug`'s own refusal check stopped the run before a PR "
            "existed; the bug lane never reached a guardrail or merge "
            "decision on this path."
        )
        recommendation = (
            "Read `/fix-bug`'s own reasoning first -- a `refused` outcome "
            "usually means the fix is feature-scoped, which points at "
            "promoting rather than forcing a bug-sized fix. Re-running the "
            "lane unchanged will reach the same outcome."
        )
    elif outcome_named:
        why_not_auto = (
            "`/fix-bug` stopped on a missing precondition before a PR "
            "existed -- the environment, a repro that would not reduce to a "
            "failing test, a gate failure needing a decision, or nothing left "
            "to code. That is not a judgement that the fix is feature-scoped, "
            "and the bug lane never reached a guardrail or merge decision on "
            "this path."
        )
        decision_needed = (
            "What to do about the precondition the session says is missing. "
            "Its own account above names it and, when it framed options, "
            "which one it recommends."
        )
        options = [
            (
                "Act on the session's own recommendation above",
                "it framed the decision with the issue and the code in front of it",
                "check the preconditions it lists first; the action may be one "
                "the bug lane cannot take, such as a production write",
            ),
            (
                "Supply the missing precondition and re-run the lane",
                "right call when the blocker was environmental or a missing repro",
                "re-running unchanged reaches the same outcome",
            ),
            (
                "Close the issue",
                "right call when nothing is left to do, for example the fix is "
                "already on the default branch",
                "loses whatever follow-up the report pointed at",
            ),
        ]
        recommendation = (
            "Read the session's account above first and start from its own "
            "options. A `could_not_proceed` means a precondition was missing, "
            "not a verdict on the size of the fix, so promoting the issue to a "
            "feature is rarely the answer. Re-running the lane unchanged will "
            "reach the same outcome."
        )
    else:
        why_not_auto = (
            "The session did **not name exactly one outcome** -- either none "
            "at all, or several that disagree -- so nothing about this issue "
            "is established: `classify_outcome` fails closed to "
            "`could_not_proceed` for both (#3771). No outcome usually means "
            "the session never started; several means it ran but its result "
            "is ambiguous. Its output above is the evidence for which "
            "happened. Do not read this as `/fix-bug` having judged the issue."
        )
        recommendation = (
            "Read the session's output above first. If it names no outcome, "
            "check the runner's own setup before touching this issue -- such "
            "a session usually did not run at all (a command that does not "
            "resolve, a missing binary, an auth failure), and that cause is "
            "identical for every issue in the queue. If it names several, "
            "decide from its account which one it reached. Either way, "
            "promoting this to a feature on the strength of this escalation "
            "would be acting on a judgement nobody made."
        )
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"Headless `/fix-bug` ran against this issue and stopped without "
            f"opening a mergeable PR -- it reported `{outcome}`."
            f"{_rationale_block(rationale)}"
        ),
        issue_summary=(
            f"The bug lane could not fix this issue automatically -- "
            f"`/fix-bug` reported `{outcome}`."
        ),
        decision_needed=decision_needed,
        why_not_auto=why_not_auto,
        options=options,
        recommendation=recommendation,
        category="blocked-wu",
    )


def _pr_not_found_payload(issue_number: int) -> EscalationPayload:
    """`pr_not_found` is a lookup failure, not a guardrail decline (#3180).

    `/fix-bug` reported `completed`, so a branch and very likely a PR exist,
    but the lane could not find a PR whose body closes this issue. The
    generic declined text asserted the PR existed, fixed the issue, and was
    refused, then offered "merge it by hand" with nothing to link. Say what
    is actually known and where to look.
    """
    branch_hint = f"fix/issue-{issue_number}-*"
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            "Headless `/fix-bug` reported `completed` for this issue, but the "
            "bug lane found no open PR whose body closes it, so no guardrail "
            "was evaluated and nothing was merged."
        ),
        issue_summary=(
            "The bug lane has no PR number for this issue -- `pr_not_found`. "
            f"Look for a pushed branch named `{branch_hint}` and a PR opened "
            "from it; if one exists, its body does not reference this issue "
            "the way the lane matches on (`closes #<n>`)."
        ),
        decision_needed=(
            "Whether the fix exists on a branch or PR that needs linking to "
            "this issue, or whether `/fix-bug`'s report was wrong and the fix "
            "must be redone."
        ),
        why_not_auto=(
            "The lane merges only a PR it can find and evaluate. Without a "
            "PR number it can neither run the guardrails nor merge, and it "
            "will not guess which open PR belongs to this issue."
        ),
        options=[
            (
                f"Find the branch `{branch_hint}` or its PR and add "
                f"`Closes #{issue_number}` to the PR body, then re-run the lane",
                "recovers the completed work; the guardrails then evaluate it",
                "costs a lookup",
            ),
            (
                "Fix it by hand",
                "unblocks the issue directly",
                "discards whatever `/fix-bug` produced",
            ),
            (
                "Re-run the lane",
                "cheap if the lookup failed on GitHub read-after-write lag",
                "repeats the fix session if the PR really was never opened",
            ),
        ],
        recommendation=(
            f"Check `git branch -r --list 'origin/{branch_hint}'` first: a "
            "branch with commits means the work exists and only the PR link "
            "is missing. Re-run the lane only if there is no branch."
        ),
        category="blocked-wu",
    )


def _automerge_off_payload(
    issue_number: int, pr_number: Optional[int]
) -> EscalationPayload:
    ref = _pr_ref(pr_number)
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"The bug lane fixed this issue, opened {ref}, and evaluated the "
            f"merge guardrails. Every guardrail passed."
        ),
        issue_summary=(
            f"{ref} fixes this issue and is eligible to merge; "
            f"`rules.bugs.automerge` is `off`, so the lane did not merge it."
        ),
        decision_needed=f"Whether to merge {ref}.",
        why_not_auto=(
            "Nothing declined this PR. The merge guardrails returned "
            "`eligible`, and the only thing between it and a merge is the "
            "`rules.bugs.automerge` dial in `.specfuse/agent-policy.yml`, "
            "which is set to `off`."
        ),
        options=[
            (
                f"Review and merge {ref}",
                "lands a fix that already passed every guardrail",
                "costs a review",
            ),
            (
                'Turn `rules.bugs.automerge` to "on"',
                "future eligible PRs merge without this round trip",
                "the guardrails become the only reviewer, on every bug",
            ),
            (
                "Leave the PR open",
                "no immediate cost",
                "the fix sits unmerged and drifts from main",
            ),
        ],
        recommendation=(
            f"Review and merge {ref}. Flipping the dial is a separate, "
            f"wider decision -- make it deliberately, not as a side effect of "
            f"one PR."
        ),
        category="merge-approval",
    )


def _declined_payload(
    issue_number: int,
    pr_number: Optional[int],
    reason: str,
    evidence: Sequence[str] = (),
    label_written: bool = True,
) -> EscalationPayload:
    ref = _pr_ref(pr_number)
    # The declining reason is also written to the PR as a label, which is the
    # only thing making declined PRs findable (`gh pr list --label
    # bug-lane:<reason>`). That write can fail, and until #2081 the failure
    # was computed, returned as `label_written=False`, and read by nobody --
    # so a filter that silently returns nothing looked like "no PR was ever
    # declined for this reason". Say it where the decline is read.
    label_note = (
        ""
        if label_written
        else (
            " The declining reason could NOT be written to the PR as a label, "
            "so this PR will not appear under `gh pr list --label "
            "bug-lane:...`. The verdict above is the record; the label is only "
            "a projection of it."
        )
    )
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"The bug lane fixed this issue, opened {ref}, and evaluated the "
            f"merge guardrails."
        ),
        issue_summary=(
            f"{ref} fixes this issue but was declined by the merge "
            f"guardrails -- `{reason}`.{_evidence_block(evidence)}{label_note}"
        ),
        decision_needed=f"Whether a human should review and merge {ref} by hand.",
        why_not_auto=(
            f"The `{reason}` guardrail declined the PR. The bug lane merges "
            f"only when every guardrail returns eligible, so this PR is left "
            f"open for a human."
        ),
        options=[
            (
                f"Review and merge {ref} by hand",
                "unblocks the fix directly",
                "costs a human's time",
            ),
            (
                "Close the PR and fix by hand",
                "right call if the lane's fix is wrong rather than just unmergeable",
                "discards work that may be correct",
            ),
            (
                "Leave the PR open",
                "no immediate cost",
                "the bug stays unfixed",
            ),
        ],
        recommendation=(
            f"Review {ref} by hand. `{reason}` is a policy limit on what may "
            f"merge unattended, not a judgement that the fix is wrong."
        ),
        category="blocked-wu",
    )


def _ci_pending_payload(
    issue_number: int, pr_number: Optional[int], wait_minutes: int
) -> EscalationPayload:
    """`ci_pending` is a "wait and retry" verdict, not a red build (#3177).

    The generic `_declined_payload` text says "declined by the merge
    guardrails" and recommends a by-hand review -- correct for a real
    guardrail failure, misleading for a build that simply had not finished.
    Seven escalations on 2026-09-02 read that generic text about a PR that
    went green minutes later and was merged by hand.
    """
    ref = _pr_ref(pr_number)
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"The bug lane fixed this issue and opened {ref}, but its CI had "
            f"not concluded after {wait_minutes} minutes; re-run the lane."
        ),
        issue_summary=(
            f"{ref} fixes this issue. Its checks were still pending when the "
            f"bug lane's wait ran out, so no guardrail verdict was reached -- "
            f"CI had not concluded after {wait_minutes} minutes; re-run the "
            f"lane."
        ),
        decision_needed=f"Whether to re-run the lane against {ref} once CI concludes.",
        why_not_auto=(
            f"CI had not concluded after {wait_minutes} minutes; re-run the "
            f"lane. This is not a guardrail failure -- the PR may already be "
            f"green."
        ),
        options=[
            (
                "Re-run the lane once CI finishes",
                "the usual, unattended path once checks conclude",
                "costs another lane run",
            ),
            (
                f"Check {ref}'s CI status and merge by hand if green",
                "unblocks immediately without waiting for a retry",
                "costs a human's time",
            ),
            (
                "Leave the PR open",
                "no immediate cost",
                "the fix sits unmerged until someone retries",
            ),
        ],
        recommendation=(
            f"Check {ref}'s CI status; if it has since concluded, re-run the "
            f"lane rather than merging by hand."
        ),
        category="blocked-wu",
    )


def _pr_conflicting_payload(
    issue_number: int, pr_number: Optional[int]
) -> EscalationPayload:
    """`pr_conflicting`: the PR conflicts with its base, so CI never ran (#3965).

    GitHub does not run `pull_request` workflows on a conflicted PR. The
    `ci_pending` text this case used to get -- "re-run the lane" -- changes
    nothing until the branch is rebased.
    """
    ref = _pr_ref(pr_number)
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"The bug lane fixed this issue and opened {ref}, but {ref} "
            f"conflicts with its base branch, so no CI ran on it."
        ),
        issue_summary=(
            f"{ref} fixes this issue but conflicts with its base branch. "
            f"GitHub does not run pull-request CI on a conflicted PR, so no "
            f"check ran and none will until the branch is rebased."
        ),
        decision_needed=(
            f"Whether to rebase {ref} onto the base branch, push, and re-run "
            f"the lane."
        ),
        why_not_auto=(
            f"{ref} conflicts with its base branch, so CI cannot run and the "
            f"lane merges only on green CI. Re-running the lane without a "
            f"rebase changes nothing."
        ),
        options=[
            (
                f"Rebase {ref} onto the base branch, push, then re-run the lane",
                "CI runs on the rebased branch and the lane can merge unattended",
                "costs a human's time to resolve the conflict",
            ),
            (
                f"Rebase {ref}, push, and merge by hand once CI is green",
                "skips another lane run",
                "costs a human's time and a by-hand review",
            ),
            (
                "Close the PR and fix by hand",
                "right call if the conflict means the fix is now wrong",
                "discards work that may be correct",
            ),
        ],
        recommendation=(
            f"Rebase {ref} onto the base branch, push, then re-run the lane."
        ),
        category="blocked-wu",
    )


def _timed_out_payload(issue_number: int, elapsed_seconds: float) -> EscalationPayload:
    """The headless `/fix-bug` session ran past the item timeout.

    Distinct from `_fix_bug_stopped_payload`: that one reports what the
    session itself said before stopping; this one fires when the session
    never got the chance to say anything, because the runner cut it off
    (FEAT-2026-0108/T03, #3178) rather than the skill reaching its own
    `could_not_proceed`.
    """
    elapsed = f"{elapsed_seconds:.0f}s"
    return EscalationPayload(
        target_issue=issue_number,
        done_so_far=(
            f"Headless `/fix-bug` was dispatched against this issue and ran "
            f"for {elapsed} without finishing -- the run's own timeout ended "
            f"the session before it reported an outcome."
        ),
        issue_summary=(
            f"The bug lane's `could_not_proceed`: the `/fix-bug` session "
            f"exceeded its `budgets.item_timeout_minutes` deadline "
            f"({elapsed} elapsed) with no recorded outcome."
        ),
        decision_needed=(
            "Whether the fix was likely close to done (raise the timeout and "
            "re-run) or the issue needs a human to work it directly."
        ),
        why_not_auto=(
            "A session that outran its deadline may have left partial, "
            "uncommitted work on its own branch or none at all -- the lane "
            "has no way to tell which without a human looking."
        ),
        options=[
            (
                "Raise `budgets.item_timeout_minutes` and re-run the lane",
                "cheap if the fix was genuinely close to finishing",
                "wastes another full timeout if the issue was never bug-sized",
            ),
            (
                "Fix it by hand",
                "unblocks the issue directly",
                "costs a human's time",
            ),
            (
                "Re-run the lane unchanged",
                "cheap if the timeout was a one-off (e.g. a slow CI runner)",
                "repeats the same timeout if the fix itself is what's slow",
            ),
        ],
        recommendation=(
            "Check for a local branch named for this issue before deciding "
            "anything else -- a session that timed out mid-gate-run may have "
            "already committed a working fix."
        ),
        category="blocked-wu",
    )


def _dispatch_profile_note(profile) -> str:
    """` [dispatched opus/high via diagnosis:large]`, or empty (#3391).

    Appended to every bug-lane item's `detail` so the run log states what each
    item cost and why. The proposal's closing point was that without it the
    effect of selecting a model by `fix_scope` is unmeasurable; a dial nobody
    can evaluate is worse than no dial, because it looks like evidence.

    Empty for a result carrying no profile, so a caller predating this reads
    exactly as it did.
    """
    if not profile or len(profile) != 3:
        return ""
    model, effort, source = profile
    return f" [dispatched {model}/{effort} via {source}]"


class BugsProvider:
    """`ActionProvider` over the bug lane."""

    def __init__(
        self,
        *,
        repo: str,
        runner: Callable = _default_runner,
        working_dir: str = ".",
        policy_path: Any = None,
        now: Optional[float] = None,
        report: Optional[Callable[[str], None]] = None,
    ):
        self._repo = repo
        self._runner = runner
        self._working_dir = working_dir
        self._policy_path = policy_path
        self._now = now
        # Optional so every existing construction site keeps working; a
        # severity skip with nowhere to report is dropped rather than raising
        # (#3339). run() passes its own reporter.
        self._report = report or (lambda _message: None)
        # Parsed timeline result per issue number (#3772): None = no merged fix.
        self._fix_cache: dict = {}

    def _merged_fix(self, issue_number: int) -> Optional[tuple]:
        if issue_number in self._fix_cache:
            return self._fix_cache[issue_number]
        found: Optional[tuple] = None
        try:
            proc = self._runner(
                [
                    "gh", "api", "--paginate",
                    f"repos/{self._repo}/issues/{issue_number}/timeline",
                ],
                check=False,
            )
            if getattr(proc, "returncode", 1) != 0:
                raise RuntimeError(
                    (getattr(proc, "stderr", "") or "").strip() or "gh api failed"
                )
            events = _decode_json_stream(getattr(proc, "stdout", "") or "")
            found = _merged_fix_from_timeline(events, self._repo)
        except Exception as exc:  # noqa: BLE001 - a pre-check must never block the lane
            self._report(
                f"bug #{issue_number}: could not check timeline for a merged fix ({exc})"
            )
        self._fix_cache[issue_number] = found
        return found

    def advertise(self, snapshot: AgentSnapshot) -> Sequence[ActionItem]:
        items = []
        # #3339: `rules.bugs.min_severity` was validated and read by nothing, so
        # a declared floor did not stop `/fix-bug` dispatching on minor issues.
        # Resolved once per advertise rather than per issue -- the policy does
        # not change mid-pass, and re-reading it per issue would make an empty
        # lane cost one file read per open issue.
        floor = resolve_min_severity(self._policy_path)
        # #3349: what this repo's own `severity:*` labels mean, when they are
        # not spelled the way `SEVERITY_ORDER` spells them. Resolved beside the
        # floor and for the same reason -- the policy does not change mid-pass.
        aliases = resolve_severity_aliases(self._policy_path)
        skip_labels = resolve_skip_labels(self._policy_path)
        for issue in snapshot.issues:
            if issue.triage_category != "bug":
                continue
            if _HUMAN_OWNED_LABELS.intersection(issue.labels or ()):
                continue
            if _has_open_pr(snapshot, issue.number):
                continue
            # FEAT-LOOP-2026-0269: a sensitive finding's issue is never fixed
            # or merged by the lane. Both labels, so a `security` label on an
            # ordinary bug is not a refusal.
            labels = issue.labels or ()
            if FINDING_LABEL in labels and SECURITY_LABEL in labels:
                self._report(
                    f"bug #{issue.number} skipped — labelled {FINDING_LABEL} and "
                    f"{SECURITY_LABEL}: {REASON_SECURITY_SENSITIVE}"
                )
                continue
            skipped = matching_skip_label(issue.labels, skip_labels)
            if skipped:
                self._report(f"bug #{issue.number} skipped — labelled {skipped}")
                continue
            severity, via = read_severity_label(issue.labels, aliases)
            ok, why = meets_severity_floor(severity, floor, via=via)
            if not ok:
                # Reported, not silent: with a floor set and nothing labelled,
                # the lane advertises nothing, and an operator needs to see why
                # rather than conclude the lane is broken.
                self._report(f"bug #{issue.number} skipped — {why}")
                continue
            items.append(
                ActionItem(
                    item_id=f"{_ITEM_ID_PREFIX}{issue.number}",
                    kind=KIND_BUG,
                    summary=issue.title,
                    queue_key=None,
                )
            )
        return items

    def execute(self, item: ActionItem) -> ActionOutcome:
        issue_number = int(item.item_id[len(_ITEM_ID_PREFIX) :])
        timeout_seconds = resolve_item_timeout_seconds(self._policy_path)
        fix = self._merged_fix(issue_number)
        if fix is not None:
            pr_number, merged_at = fix
            return ActionOutcome(
                status=STATUS_ESCALATED,
                detail=(
                    f"merged fix: PR #{pr_number} merged {merged_at[:10]} "
                    f"references this issue after its `{BUG_LABEL}` labelling; "
                    f"no /fix-bug session started"
                ),
                escalation=_merged_fix_payload(issue_number, pr_number, merged_at),
                spend=0,
            )
        started = time.monotonic()
        try:
            result = run_bug_lane(
                _bounded_runner(self._runner, timeout_seconds, self._working_dir),
                self._repo,
                issue_number,
                working_dir=self._working_dir,
                policy_path=self._policy_path,
                now=self._now,
            )
        except subprocess.TimeoutExpired:
            elapsed = time.monotonic() - started
            return ActionOutcome(
                status=STATUS_ESCALATED,
                detail=(
                    f"could_not_proceed: headless /fix-bug session timed out "
                    f"after {elapsed:.0f}s (its token spend is not counted)"
                ),
                escalation=_timed_out_payload(issue_number, elapsed),
                # A session cut off by the timeout printed no usage envelope,
                # so its spend is unknown, not zero (#3419) -- said in `detail`.
                spend=0,
            )

        # #3391: state which model this item was dispatched with and where
        # that came from. Without this line nobody can tell afterwards whether
        # selecting by `fix_scope` helped, which makes the dial unmeasurable
        # and therefore unevaluable — the one point the proposal called out as
        # mattering most.
        profile_note = _dispatch_profile_note(result.dispatch_profile)
        # #3419: what the headless `/fix-bug` session spent, on every outcome.
        # Was a hard-coded 0, so `max_tokens` bounded triage alone.
        spend = usage_spend(result.usage)
        cost_usd = usage_cost_usd(result.usage)

        if result.outcome == OUTCOME_MERGED:
            return ActionOutcome(
                status=STATUS_COMPLETED,
                detail=f"{result.reason or ''}{profile_note}", spend=spend,
                cost_usd=cost_usd)

        if result.outcome == OUTCOME_SUPERSEDED:
            # #3447: the issue was closed elsewhere and the lane closed its own
            # duplicate PR. Done, with nothing for a human to merge or decide.
            return ActionOutcome(
                status=STATUS_COMPLETED,
                detail=f"{result.reason}; PR #{result.pr_number} closed{profile_note}",
                spend=spend,
                cost_usd=cost_usd,
            )

        detail = result.reason if result.reason is not None else result.outcome

        if result.outcome in _FIX_BUG_STOPPED_OUTCOMES:
            if result.pr_number:
                escalation = _stopped_with_open_pr_payload(
                    issue_number, result.outcome, result.pr_number,
                    result.stop_rationale,
                )
                detail = f"{detail} — PR #{result.pr_number} already open"
            elif result.unpushed_work:
                branch, commits = result.unpushed_work
                escalation = _abandoned_work_payload(
                    issue_number, result.outcome, branch, commits,
                    result.stop_rationale,
                )
                detail = f"{detail} — {commits} committed on `{branch}`, unpushed"
            else:
                wip = _wip_ref_for_item(self._runner, item.item_id)
                if wip is not None:
                    wip_ref, commits = wip
                    escalation = _abandoned_work_payload(
                        issue_number, result.outcome, wip_ref, commits,
                        result.stop_rationale,
                    )
                    detail = f"{detail} — {commits} committed on `{wip_ref}`, unpushed"
                else:
                    escalation = _fix_bug_stopped_payload(
                        issue_number, result.outcome, result.stop_rationale,
                        outcome_named=result.outcome_named,
                    )
        elif result.outcome == OUTCOME_AUTOMERGE_OFF:
            escalation = _automerge_off_payload(issue_number, result.pr_number)
        elif result.reason == REASON_PR_NOT_FOUND:
            # A lookup failure, not a decline: no PR number exists to point
            # the operator at, so the declined wording would lie (#3180).
            escalation = _pr_not_found_payload(issue_number)
        elif result.reason == REASON_CI_PENDING:
            # "Retry", not "red" (#3177): the generic declined text below
            # would say the merge guardrails declined this PR, which is not
            # what happened -- CI simply had not concluded yet.
            wait_minutes = bug_lane_ci_wait_seconds(self._policy_path) // 60
            escalation = _ci_pending_payload(issue_number, result.pr_number, wait_minutes)
        elif result.reason == REASON_PR_CONFLICTING:
            # #3965: rebase first -- CI cannot run on a conflicted PR, so the
            # `ci_pending` "re-run the lane" advice would change nothing.
            escalation = _pr_conflicting_payload(issue_number, result.pr_number)
        else:
            assert result.outcome == OUTCOME_DECLINED
            escalation = _declined_payload(
                issue_number,
                result.pr_number,
                detail,
                result.evidence,
                label_written=result.label_written,
            )

        # #3372: only a session that produced NO outcome marker can have an
        # environmental cause — a dispatch that failed, an empty result, a
        # crash. `outcome_named` is exactly that distinction, already carried
        # from the session's own text (#3343). A `refused` is `/fix-bug`
        # reading the issue and judging it out of scope; three of those say the
        # queue holds three feature-scoped issues, not that anything is broken.
        # Since #3771 `outcome_named` is also false for a session that named
        # several outcomes; that one ran, so it is not environmental (#3781).
        return ActionOutcome(
            status=STATUS_ESCALATED,
            detail=f"{detail}{profile_note}",
            escalation=escalation,
            environmental=(
                not result.outcome_named and not result.outcomes_conflicting
            ),
            spend=spend,
            cost_usd=cost_usd,
        )

    def reconcile(self, item: ActionItem, outcome: ActionOutcome) -> None:
        return None
