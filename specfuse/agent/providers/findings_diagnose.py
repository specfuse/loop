# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The findings-diagnose provider (FEAT-2026-0049/T10): T05's protocol over
`specfuse.monitor.diagnose_cli.render_headless`, with
`specfuse.agent.diagnose_invoke` supplying the headless analysis step and
`specfuse.agent.monitoring_read` (T09) supplying the component/dial reads
`AgentSnapshot` cannot answer.

`advertise` returns one `kind="finding-diagnose"` item per open snapshot
issue carrying `specfuse.monitor.issues.FINDING_LABEL` that needs a diagnosis:
none yet, a monitor reopen comment newer than its latest diagnosis, or the
`rediagnose` label (#3487). The snapshot's `IssueSummary` carries no body, so this
provider reads each candidate's body and comments itself with
`gh issue view N --json body,comments` -- the same read
`autofix_run._read_finding_issue` performs and the same softening of "the
selector reads a value, not a call" T08 accepted (`GATE-02-REVIEW.md`). An
existing diagnosis is detected with `specfuse.monitor.diagnosis.parse`, not
a marker string spelled here.

A component whose `diagnose` dial is not `auto`, or a finding whose
component cannot be resolved from its body, or an absent monitoring config
entirely, is not advertised (OQ-2 in `GATE-03-REVIEW.md`; drafted
conservatively on purpose).

The rendered comment body is `diagnosis.render`'s, unaltered -- this module
holds no heading template and no marker string of its own. An unparseable
analysis result posts nothing: `execute` escalates with the parse error's
own message and never retries, defaults a field, or posts a partial body.
This provider performs no git mutation. Its only label write is the
`severity:<value>` label of a diagnosis that carries a severity.
"""

from __future__ import annotations

import json
from typing import Any, Callable, Optional, Sequence

from specfuse.agent.diagnose_invoke import AnalysisParseError, build_invocation, read_result
from specfuse.agent.invoke import run_claude, usage_cost_usd, usage_spend
from specfuse.agent.monitoring_read import (
    component_diagnose_dial,
    component_for_finding,
    load_monitoring_config,
)
from specfuse.agent.run import (
    KIND_FINDING_DIAGNOSE,
    STATUS_COMPLETED,
    STATUS_ESCALATED,
    ActionItem,
    ActionOutcome,
    EscalationPayload,
    _default_runner,
)
from specfuse.agent.state import AgentSnapshot
from specfuse.loop.agent_policy import SEVERITY_LABEL_PREFIX
from specfuse.monitor.diagnosis import DiagnosisParseError, parse
from specfuse.monitor.issues import FINDING_LABEL, REDIAGNOSE_LABEL, is_reopen_comment
from specfuse.monitor.sensitivity import (
    diagnosis_allowed,
    finding_identity,
    refusal_line,
    resolve_finding_sensitivity,
)

_ITEM_ID_PREFIX = "finding-diagnose-"
_DEFAULT_MONITORING_CONFIG_PATH = ".specfuse/monitoring.yml"
_DIAGNOSE_DIAL_AUTO = "auto"



def _read_issue(runner: Callable, repo: str, issue_number: int) -> dict:
    result = runner(
        ["gh", "issue", "view", str(issue_number), "--repo", repo, "--json", "body,comments"],
        check=False,
    )
    if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
        return {}
    try:
        parsed = json.loads(result.stdout)
    except ValueError:
        return {}
    return parsed if isinstance(parsed, dict) else {}


def _is_diagnosis(body: str) -> bool:
    try:
        return parse(body) is not None
    except DiagnosisParseError:
        return False


def _needs_diagnosis(comments: list) -> bool:
    """True when the finding has no diagnosis yet, or the monitor reopened it
    after its latest diagnosis (#3487: a regression after a fix is diagnosed
    again, once per reopen). `gh issue view` lists comments oldest first."""
    last_diagnosis = last_reopen = -1
    for index, comment in enumerate(comments or []):
        body = comment.get("body", "") if isinstance(comment, dict) else ""
        if _is_diagnosis(body):
            last_diagnosis = index
        elif is_reopen_comment(body):
            last_reopen = index
    return last_diagnosis < 0 or last_reopen > last_diagnosis


def _unparseable_diagnosis_payload(number: int, error: str) -> EscalationPayload:
    return EscalationPayload(
        target_issue=number,
        done_so_far=(
            f"The agent ran a headless diagnosis session against this finding. "
            f"The session returned output that could not be parsed as a "
            f"diagnosis: {error}"
        ),
        issue_summary=(
            f"Finding #{number} could not be diagnosed automatically -- the "
            f"session's output did not parse."
        ),
        decision_needed=(
            "Whether a human should diagnose this finding by hand, or leave it "
            "for a later run."
        ),
        why_not_auto=(
            "A diagnosis is only useful if it carries the structured fields "
            "downstream decisions read. Unparseable output has none of them, "
            "so nothing can be recorded on the finding."
        ),
        options=[
            (
                "Diagnose by hand",
                "unblocks the finding and records a usable root cause",
                "costs a human's time",
            ),
            (
                "Leave it for a later run",
                "cheap; a transient session failure may not repeat",
                "the finding stays undiagnosed and nothing routes it",
            ),
        ],
        recommendation=(
            "Read the session output before re-running -- output that does not "
            "parse is usually a prompt or component-context problem that will "
            "repeat, not a transient failure."
        ),
        category="blocked-wu",
    )


class FindingsDiagnoseProvider:
    """`ActionProvider` over `diagnose_cli.render_headless` plus headless
    analysis."""

    def __init__(
        self,
        *,
        repo: str,
        runner: Callable = _default_runner,
        working_dir: str = ".",
        policy_path: Any = None,
        monitoring_config_path: str = _DEFAULT_MONITORING_CONFIG_PATH,
        report: Optional[Callable[[str], None]] = None,
    ):
        self._repo = repo
        self._runner = runner
        self._working_dir = working_dir
        self._policy_path = policy_path
        self._monitoring_config_path = monitoring_config_path
        # Optional so existing construction sites keep working; run() passes
        # its reporter (FEAT-LOOP-2026-0269).
        self._report = report or (lambda _message: None)
        self._rows: dict = {}

    def advertise(self, snapshot: AgentSnapshot) -> Sequence[ActionItem]:
        self._rows = {}
        monitoring_config = load_monitoring_config(self._monitoring_config_path)
        if monitoring_config is None:
            return ()

        items = []
        for issue in snapshot.issues:
            if FINDING_LABEL not in issue.labels:
                continue

            raw = _read_issue(self._runner, self._repo, issue.number)
            body = raw.get("body", "") or ""
            comments = raw.get("comments", []) or []

            component = component_for_finding(body)
            if component is None:
                continue
            dial = component_diagnose_dial(monitoring_config, component)
            relabelled = REDIAGNOSE_LABEL in issue.labels

            # FEAT-LOOP-2026-0269: a sensitive finding is not diagnosed
            # automatically unless every matching check allows it.
            sensitive, indexes = resolve_finding_sensitivity(body, monitoring_config, component)
            refuse = sensitive and not diagnosis_allowed(body, monitoring_config, component)
            if refuse and relabelled:
                # Whatever the dial: the request gets one explaining comment.
                pass
            elif dial != _DIAGNOSE_DIAL_AUTO:
                continue
            elif not relabelled and not _needs_diagnosis(comments):
                continue
            elif refuse:
                self._report(refusal_line(issue.number, body, indexes, what="diagnosis"))
                continue

            item_id = f"{_ITEM_ID_PREFIX}{issue.number}"
            self._rows[item_id] = {
                "number": issue.number, "title": issue.title, "body": body,
                "relabelled": relabelled, "labels": tuple(issue.labels),
                "refuse": refuse and relabelled, "indexes": indexes,
            }
            items.append(
                ActionItem(
                    item_id=item_id,
                    kind=KIND_FINDING_DIAGNOSE,
                    summary=issue.title,
                    queue_key=None,
                )
            )
        return items

    def execute(self, item: ActionItem) -> ActionOutcome:
        number = int(item.item_id[len(_ITEM_ID_PREFIX) :])
        row = self._rows.get(item.item_id)
        if row is None:
            return ActionOutcome(
                status=STATUS_ESCALATED,
                detail=f"issue #{number} is no longer available for diagnosis",
                escalation_waived=(
                    "the finding left the diagnosable set between the snapshot "
                    "and this item; nothing for a human to decide"
                ),
            )

        title = row["title"]
        body = row["body"]

        if row.get("refuse"):
            return self._refuse_rediagnose(number, body, row.get("indexes"))

        argv, prompt = build_invocation(number, title, body, self._repo, self._working_dir)
        invoked = run_claude(argv, prompt, runner=self._runner)
        spend = usage_spend(invoked.usage)
        cost_usd = usage_cost_usd(invoked.usage)

        try:
            rendered = read_result(invoked.text)
        except AnalysisParseError as exc:
            return ActionOutcome(
                status=STATUS_ESCALATED,
                detail=f"issue #{number}: {exc}",
                escalation=_unparseable_diagnosis_payload(number, str(exc)),
                spend=spend,
                cost_usd=cost_usd,
            )

        self._runner(
            [
                "gh", "issue", "comment", str(number),
                "--repo", self._repo,
                "--body", rendered,
            ],
            check=False,
        )
        self._label_severity(number, rendered, row.get("labels", ()))
        if row.get("relabelled"):
            # Consume the request so the next run does not diagnose again.
            self._runner(
                ["gh", "issue", "edit", str(number), "--repo", self._repo,
                 "--remove-label", REDIAGNOSE_LABEL],
                check=False,
            )
        return ActionOutcome(
            status=STATUS_COMPLETED,
            detail=f"issue #{number} diagnosed",
            spend=spend,
            cost_usd=cost_usd,
        )

    def _refuse_rediagnose(self, number: int, body: str, indexes) -> ActionOutcome:
        """A `rediagnose` label on a sensitive finding without permission: one
        comment saying why, the label consumed, no session."""
        _, check_type = finding_identity(body)
        if indexes:
            check = ", ".join(f"checks[{i}]" for i in indexes)
        else:
            check = f"check type {check_type}" if check_type else "its check"
        comment = (
            f"Not re-diagnosing automatically: this finding comes from {check}, "
            f"which is security-sensitive (`sensitivity: security`). Set "
            f"`allow_diagnosis: true` on that check to allow automatic diagnosis, "
            f"or have a person run `/diagnose-issue {number}`."
        )
        self._runner(
            ["gh", "issue", "comment", str(number), "--repo", self._repo, "--body", comment],
            check=False,
        )
        self._runner(
            ["gh", "issue", "edit", str(number), "--repo", self._repo,
             "--remove-label", REDIAGNOSE_LABEL],
            check=False,
        )
        return ActionOutcome(
            status=STATUS_COMPLETED,
            detail=f"issue #{number}: rediagnose refused — security_sensitive",
        )

    def _read_labels(self, number: int) -> set:
        result = self._runner(
            ["gh", "issue", "view", str(number), "--repo", self._repo, "--json", "labels"],
            check=False,
        )
        if getattr(result, "returncode", 1) != 0 or not getattr(result, "stdout", None):
            return set()
        try:
            parsed = json.loads(result.stdout)
        except ValueError:
            return set()
        entries = parsed.get("labels") if isinstance(parsed, dict) else None
        return {
            e["name"] for e in entries or []
            if isinstance(e, dict) and isinstance(e.get("name"), str)
        }

    def _label_severity(self, number: int, rendered: str, labels) -> None:
        """Give the finding exactly one `severity:<value>` label, replacing any
        previous one. No severity on the diagnosis, no label write."""
        diagnosis = parse(rendered)
        severity = diagnosis.severity if diagnosis is not None else None
        if severity is None:
            return
        wanted = f"{SEVERITY_LABEL_PREFIX}{severity}"
        self._runner(
            ["gh", "label", "create", wanted, "--force", "--repo", self._repo],
            check=False,
        )
        current = set(labels) | self._read_labels(number)
        stale = [
            label for label in sorted(current)
            if label.startswith(SEVERITY_LABEL_PREFIX) and label != wanted
        ]
        argv = ["gh", "issue", "edit", str(number), "--repo", self._repo]
        for label in stale:
            argv += ["--remove-label", label]
        argv += ["--add-label", wanted]
        self._runner(argv, check=False)

    def reconcile(self, item: ActionItem, outcome: ActionOutcome) -> None:
        return None
