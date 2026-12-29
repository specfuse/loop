# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Fingerprint-keyed GitHub issue lifecycle (FEAT-2026-0040/T09).

One issue per fingerprint: find-or-create, bump an occurrence record under a
throttle on repeat sightings, and annotate a fingerprint that has gone quiet.
This module never closes an issue — that is a deliberate scope boundary
(see ``PLAN.md``'s scope-boundary section): a monitoring tool that
auto-closes on silence erases the evidence of an intermittent fault, so
closing stays a human decision. It does reopen one: a fingerprint whose
issue a human closed and that then recurs inside the lookup window is a
regression, and refiling it forks the history (FEAT-2026-0204 decision 1).

Reused from ``specfuse.loop.escalation`` on purpose: the injected-runner seam
(``runner(args, check=...)`` defaulting to ``_default_runner``),
``_extract_issue_number``'s ``/issues/(\\d+)`` parse of ``gh issue create``'s
stdout, the HTML-comment marker convention, and the find-then-create
ordering with a client-side ``marker in body`` re-check on every candidate
row.

**Not** reused: ``_find_existing_issue``'s search strategy. FEAT-2026-0046's
retrospective records that GitHub's issue search index does not reliably
tokenise HTML-comment content passed to ``--search`` — the existing
``marker in body`` re-check makes a too-broad match safe, but a search that
returns *nothing* is indistinguishable from "no existing issue" and silently
files a duplicate on every retry. For an escalation that fires a handful of
times that is noise; for a harvester whose entire value is deduplication
across thousands of occurrences, it is the defect that makes the feature
worthless while every gate stays green.

So ``_list_findings`` below drops ``--search`` entirely and filters
``gh issue list --label ... --json number,body,title`` client-side, with an
explicit ``--limit``. A full page with no match is the same failure by a
different route — pagination instead of a bad search term — so it is never
silently treated as "not found": it raises ``TruncatedListingError`` naming
the truncation. The fingerprint is also embedded in the issue title, since
GitHub does index titles and that keeps a title-scoped narrowing available
for large repositories, but correctness never rests on it — the marker in
the body, re-checked client-side, is the sole authority.
"""

from __future__ import annotations

import calendar
import hashlib
import json
import math
import re
import sys
import time
from datetime import datetime, timezone
from dataclasses import dataclass
from typing import Callable, Optional, Sequence

from specfuse.loop.escalation import _default_runner, _extract_issue_number
from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.fingerprint import fingerprint_artifact
from specfuse.monitor.redaction import redact_artifact
from specfuse.monitor.sensitivity import SECURITY, SECURITY_LABEL, SENSITIVITY_MARKER

# Distinct from escalation.py's NEEDS_HUMAN_LABEL on purpose: these are
# harvester findings, not generic operator escalations, and keeping their
# own label lets `gh issue list` scope to exactly this lifecycle's issues.
FINDING_LABEL = "monitoring-finding"
# FEAT-LOOP-2026-0270/T08: cosmetic like `component:*`; never blocks a filing.
KNOWN_EXPLOITED_LABEL = "known-exploited"

# The per-component summary issue that holds findings rolled up past the
# issue cap. Its own label keeps it out of the finding lookups, which list by
# FINDING_LABEL.
ROLLUP_LABEL = "monitoring-finding-rollup"

# GitHub rejects a label name longer than this (HTTP 422, #3656).
_LABEL_MAX = 50


def _label(prefix: str, value: str) -> str:
    """`prefix:value`, shortened to fit GitHub's label limit (#3656).

    A name that fits is returned unchanged. A longer one keeps as much of
    `value` as fits and ends in 8 hex characters of its SHA-256, so the label
    is the same every cycle and two long names sharing a prefix stay distinct.
    Nothing reads these labels back: a finding is found by its body marker.
    """
    label = f"{prefix}:{value}"
    if len(label) <= _LABEL_MAX:
        return label
    digest = hashlib.sha256(value.encode("utf-8")).hexdigest()[:8]
    keep = _LABEL_MAX - len(prefix) - 1 - len(digest) - 1
    return f"{prefix}:{value[:keep]}-{digest}"

#: Leads the comment `record_finding` posts when it reopens a closed finding.
#: `specfuse.agent.providers.findings_diagnose` reads it to re-diagnose a
#: regression once (#3487); the marker, not the prose, is the authority.
REOPENED_MARKER = "<!-- specfuse:finding-reopened -->"

#: A person asks for a fresh diagnosis of a finding by adding this label; the
#: findings-diagnose provider removes it once the new diagnosis is posted
#: (#3487).
REDIAGNOSE_LABEL = "rediagnose"

DEFAULT_LIST_LIMIT = 100
# The finding lookups' own limit, apart from DEFAULT_LIST_LIMIT (which triage
# borrows as a page size). `gh issue list` pages internally and stops when the
# repo runs out, so a high limit costs nothing on a small repo. 100 was low
# enough that a busy project crossed it and every new fingerprint raised
# TruncatedListingError (#3579); a full page at this limit still raises.
FINDING_LIST_LIMIT = 2000
DEFAULT_THROTTLE_SECONDS = 6 * 60 * 60
# A finding with no sighting for this long is annotated as a close candidate
# (#3502). Elapsed time, not a run count: the meta records when a fingerprint
# was last seen, and nothing records how many runs have passed since, so a run
# count could only be kept by editing every quiet issue on every run.
DEFAULT_QUIET_AFTER_SECONDS = 7 * 24 * 60 * 60
# How long after closing an issue still counts as "the same finding" (PLAN.md decision 3).
CLOSED_LOOKUP_DAYS = 90

_MARKER_TEMPLATE = "<!-- specfuse:finding fingerprint={fingerprint} -->"
_QUIET_MARKER = "<!-- specfuse:finding-quiet-annotated -->"


def _marker(fingerprint: str) -> str:
    return _MARKER_TEMPLATE.format(fingerprint=fingerprint)


_MARKER_PREFIX = _MARKER_TEMPLATE.split("{fingerprint}")[0]


def is_reopen_comment(body: object) -> bool:
    """True iff `body` is a comment `record_finding` posted when it reopened a
    closed finding. Never raises: anything that is not a string carrying the
    full marker reads as "not a reopen"."""
    return isinstance(body, str) and REOPENED_MARKER in body


def has_finding_marker(body: str) -> bool:
    """True iff `body` carries a specfuse finding marker, any fingerprint.

    Narrow public predicate over the private `_marker` convention this
    module already owns, added for FEAT-2026-0045/T01 so a caller (e.g.
    `specfuse.loop.triage.list_untriaged`) can recognise a harvester issue
    without re-typing the marker literal.
    """
    return _MARKER_PREFIX in (body or "")


class TruncatedListingError(RuntimeError):
    """Raised when a listing page is full and carries no fingerprint match.

    A page of exactly ``--limit`` rows with none matching is indistinguishable
    from "no existing issue" without reading the next page. Reporting
    not-found here would reproduce, via pagination, the exact silent-duplicate
    failure this module exists to close off for ``--search``. This module
    refuses rather than guesses; a caller that wants to page on can catch this
    and retry with a raised ``limit``.
    """


class FindingListingError(RuntimeError):
    """Raised when ``gh issue list`` fails or prints no listing (#3661).

    A failed lookup is not "no existing issue": reading it that way filed a
    new issue for every fingerprint that already had one, once per cycle,
    for as long as the listing kept failing. A missed filing is retried next
    cycle; a duplicate needs a person to clean up. The message carries what
    ``gh`` printed to stderr.
    """


MESSAGES_CAP = 50


@dataclass(frozen=True)
class SeenThisRun:
    """What one harvest cycle saw of a fingerprint: row count, first and last
    row timestamps (ISO, UTC) when the rows carried one, and the instances."""

    count: int
    first: Optional[str] = None
    last: Optional[str] = None
    instances: tuple = ()


@dataclass(frozen=True)
class _Meta:
    occurrences: int
    last_seen: float
    first_seen: Optional[float] = None
    messages: Optional[tuple] = None


def _to_int(value: str) -> Optional[int]:
    try:
        number = int(value)
    except ValueError:
        return None
    return number if number >= 0 else None


def _to_epoch(value: str) -> Optional[float]:
    try:
        number = float(value)
    except ValueError:
        return None
    return number if math.isfinite(number) and number >= 0 else None


def _to_messages(value: str) -> Optional[tuple]:
    ids = value.split(",")
    if not value or any(not i for i in ids):
        return None
    return tuple(ids[-MESSAGES_CAP:])


def _parse_meta(body: str) -> Optional[_Meta]:
    """Read the finding-meta marker; never raises.

    Anything not fully understood is absent: an unreadable required field
    (``occurrences``, ``last_seen``, or either duplicated) yields ``None`` for
    the whole meta, an unreadable optional field (``first_seen``, ``messages``)
    is absent from an otherwise valid meta.
    """
    body = body or ""
    marker_start = body.find("<!-- specfuse:finding-meta ")
    if marker_start == -1:
        return None
    marker_end = body.find("-->", marker_start)
    if marker_end == -1:
        return None
    seen: dict = {}
    dupes: set = set()
    for token in body[marker_start:marker_end].split():
        key, sep, value = token.partition("=")
        if not sep or key not in ("occurrences", "last_seen", "first_seen", "messages"):
            continue
        if key in seen:
            dupes.add(key)
        seen[key] = value
    occurrences = None if "occurrences" in dupes else _to_int(seen.get("occurrences", ""))
    last_seen = None if "last_seen" in dupes else _to_epoch(seen.get("last_seen", ""))
    if occurrences is None or last_seen is None:
        return None
    first_seen = None if "first_seen" in dupes else _to_epoch(seen.get("first_seen", ""))
    messages = None if "messages" in dupes else _to_messages(seen.get("messages", ""))
    return _Meta(occurrences=occurrences, last_seen=last_seen, first_seen=first_seen, messages=messages)


def _render_meta(*, occurrences: int, last_seen: float, first_seen: float, messages: Optional[tuple]) -> str:
    parts = f"occurrences={occurrences} last_seen={last_seen} first_seen={first_seen}"
    if messages:
        parts += " messages=" + ",".join(messages[-MESSAGES_CAP:])
    return f"<!-- specfuse:finding-meta {parts} -->"


def _iso(ts: float) -> str:
    return _utc(ts).strftime("%Y-%m-%dT%H:%M:%SZ")


def _where_type(context) -> Optional[str]:
    """The type named by the context's ``Where`` entry (``Type.Method (assembly)``
    -> ``Type``), or None when the context names no location."""
    where = (context or {}).get("Where")
    if not where:
        return None
    frame = where.split(" (", 1)[0].strip()
    return frame.rsplit(".", 1)[0] if "." in frame else (frame or None)


# GitHub rejects an issue title longer than this, failing the filing (#3689).
_TITLE_MAX = 256


def _security_label_args(artifact: FailureArtifact) -> list:
    """``--add-label security`` for a sensitive finding's body edit, else ``[]``
    (the edit of any other finding is byte-identical to before)."""
    return ["--add-label", SECURITY_LABEL] if artifact.sensitivity == SECURITY else []


def _known_exploited_label_args(
    artifact: FailureArtifact,
    fingerprint: str,
    ensure_label: Optional[Callable[[str], None]],
    verb: str,
) -> list:
    """``--add-label known-exploited`` for a listed advisory's body edit, else ``[]``.

    The label is ensured first (an issue filed before the advisory entered the
    catalog may live in a repository that lacks it, and ``--add-label`` of a
    missing label fails the whole edit). A failed ensure leaves the label off
    with a stderr line; it never blocks the edit.
    """
    if not artifact.known_exploited:
        return []
    if ensure_label is not None:
        try:
            ensure_label(KNOWN_EXPLOITED_LABEL)
        except Exception as exc:  # noqa: BLE001 — a cosmetic label never blocks the edit
            print(
                f"specfuse monitor: finding {fingerprint[:12]} {verb} "
                f"without label {KNOWN_EXPLOITED_LABEL!r}: {_first_error_line(exc)}",
                file=sys.stderr,
            )
            return []
    return ["--add-label", KNOWN_EXPLOITED_LABEL]


def _render_title(artifact: FailureArtifact) -> str:
    """`{component}: {failure_class} in {where}`, cut to GitHub's title limit.

    A failure class can be a whole serialized payload (a browser
    `window.onerror` JSON blob, #3689): GitHub rejected the title, the filing
    errored and held the environment's watermark back every cycle. An
    over-long title keeps the component and ` in {where}` and shortens the
    failure class, ending it in `…`; the result is the same every cycle. A
    finding is matched by its body marker, never its title, so this does not
    touch deduplication.

    A ``sensitivity: security`` artifact gets
    ``{component}: security-sensitive {check type} finding {fingerprint[:12]}``
    instead: the failure class and the ``Where`` entry can carry row contents
    (FEAT-LOOP-2026-0269 decision 9).
    """
    artifact = redact_artifact(artifact)
    if artifact.sensitivity == SECURITY:
        title = (
            f"{artifact.component}: security-sensitive {artifact.check_type} "
            f"finding {fingerprint_artifact(artifact)[:12]}"
        )
        return title if len(title) <= _TITLE_MAX else title[: _TITLE_MAX - 1] + "…"
    head = f"{artifact.component}: "
    where = _where_type(artifact.context)
    tail = f" in {where}" if where else ""
    title = f"{head}{artifact.failure_class}{tail}"
    if len(title) <= _TITLE_MAX:
        return title
    if len(head) + len(tail) + 2 > _TITLE_MAX:
        tail = ""
    room = _TITLE_MAX - len(head) - len(tail) - 1
    if room < 1:
        return title[: _TITLE_MAX - 1] + "…"
    return f"{head}{artifact.failure_class[:room].rstrip()}…{tail}"


def _render_body(
    fingerprint: str,
    artifact: FailureArtifact,
    *,
    occurrences: int,
    last_seen: float,
    first_seen: Optional[float] = None,
    messages: Optional[tuple] = None,
    seen: Optional[SeenThisRun] = None,
) -> str:
    """Render an issue body for `artifact`, redacted at egress.

    Artifacts are expected to already be redacted at the adapter boundary
    (T03), but this is a public GitHub surface and the point of egress, so
    the property is re-asserted here rather than trusted from upstream.
    """
    artifact = redact_artifact(artifact)
    first_seen = last_seen if first_seen is None else first_seen
    if artifact.sensitivity == SECURITY:
        return _render_sensitive_body(
            fingerprint, artifact, occurrences=occurrences, last_seen=last_seen,
            first_seen=first_seen, messages=messages, seen=seen,
        )
    lines = [
        _marker(fingerprint),
        _render_meta(occurrences=occurrences, last_seen=last_seen, first_seen=first_seen, messages=messages),
        "",
        f"**Component:** {artifact.component}",
        f"**Check type:** {artifact.check_type}",
        f"**Failure class:** {artifact.failure_class}",
        f"**Failure signature:** {artifact.failure_signature}",
    ]
    if artifact.target_coordinates:
        coords = ", ".join(f"{k}={v}" for k, v in sorted(artifact.target_coordinates.items()))
        lines.append(f"**Target:** {coords}")
    lines.append("")
    lines.append(f"**Occurrences:** {occurrences}")
    lines.append(f"**First seen:** {_iso(first_seen)}")
    lines.append(f"**Last updated:** {_iso(last_seen)}")
    if seen is not None:
        span = f", first {seen.first}, last {seen.last}" if seen.first and seen.last else ""
        lines.append(f"**Seen this run:** {seen.count}{span} (UTC)")
        if seen.instances:
            lines.append(f"**Instances:** {', '.join(seen.instances)}")
    lines.append("")
    lines.append("**Observed:**")
    lines.append("```")
    lines.append(artifact.observed_text)
    lines.append("```")
    for label, value in (artifact.context or {}).items():
        if "\n" in value:
            lines.extend(["", f"**{label}:**", "```", value, "```"])
        else:
            lines.append(f"**{label}:** {value}")
    return "\n".join(lines)


def _reported_context(artifact: FailureArtifact) -> list:
    """The ``(label, value)`` context entries a sensitive check's
    ``report_fields`` names, in that order; a name the artifact lacks is left
    out. ``artifact`` is already redacted, so the values are too."""
    context = artifact.context or {}
    return [
        (name, context[name]) for name in dict.fromkeys(artifact.report_fields or ())
        if name in context
    ]


def _render_sensitive_body(
    fingerprint: str,
    artifact: FailureArtifact,
    *,
    occurrences: int,
    last_seen: float,
    first_seen: float,
    messages: Optional[tuple],
    seen: Optional[SeenThisRun],
) -> str:
    """The body of a ``sensitivity: security`` finding (decisions 2, 9).

    Names the component, the check (type and position), the fingerprint and
    the target coordinates; leaves out the observed text, the failure class
    and signature, ``Instances`` and every context entry.
    """
    where = (
        f"checks[{artifact.check_index}]"
        if artifact.check_index is not None else "its `checks` entry"
    )
    lines = [
        _marker(fingerprint),
        _render_meta(occurrences=occurrences, last_seen=last_seen, first_seen=first_seen, messages=messages),
        SENSITIVITY_MARKER,
        "",
        f"**Component:** {artifact.component}",
        f"**Check type:** {artifact.check_type}",
        f"**Check:** {where} of this component in `.specfuse/monitoring.yml`",
        f"**Fingerprint:** {fingerprint}",
    ]
    if artifact.target_coordinates:
        coords = ", ".join(f"{k}={v}" for k, v in sorted(artifact.target_coordinates.items()))
        lines.append(f"**Target:** {coords}")
    reported = _reported_context(artifact)
    for label, value in reported:
        if "\n" in value:
            lines.extend(["", f"**{label}:**", "```", value, "```"])
        else:
            lines.append(f"**{label}:** {value}")
    lines.append("")
    lines.append(
        "This check is marked `sensitivity: security`: the observed rows are "
        "left out of this issue. Run the check's query to see them."
    )
    lines.append("")
    lines.append(f"**Occurrences:** {occurrences}")
    lines.append(f"**First seen:** {_iso(first_seen)}")
    lines.append(f"**Last updated:** {_iso(last_seen)}")
    if seen is not None:
        span = f", first {seen.first}, last {seen.last}" if seen.first and seen.last else ""
        lines.append(f"**Seen this run:** {seen.count}{span} (UTC)")
    return "\n".join(lines)


def _utc(ts: float) -> datetime:
    return datetime.fromtimestamp(ts, tz=timezone.utc)


def _closed_bound(now: float) -> datetime:
    return _utc(now - CLOSED_LOOKUP_DAYS * 86400)


def _closed_within(issue: dict, bound: datetime) -> bool:
    """True for an open row, or a closed row whose ``closedAt`` is inside the window."""
    if str(issue.get("state", "OPEN")).upper() != "CLOSED":
        return True
    closed_at = issue.get("closedAt")
    if not closed_at:
        return False
    try:
        return datetime.fromisoformat(str(closed_at).replace("Z", "+00:00")) >= bound
    except ValueError:
        return False


def _list_findings(runner: Callable, repo: str, *, limit: int, now: float) -> list:
    bound = _closed_bound(now)
    # One listing: open issues plus issues closed inside the window. The
    # negated ``closed:<`` qualifier is a date filter, not a search over the
    # marker; the client-side ``closedAt`` check below does not rely on it.
    result = runner(
        [
            "gh", "issue", "list",
            "--repo", repo,
            "--label", FINDING_LABEL,
            "--state", "all",
            "--search", f"-closed:<{bound.strftime('%Y-%m-%d')}",
            "--limit", str(limit),
            "--json", "number,body,title,state,closedAt",
        ],
        check=False,
    )
    stderr = (getattr(result, "stderr", "") or "").strip()
    if result.returncode != 0 or not result.stdout:
        raise FindingListingError(
            f"gh issue list exited {result.returncode} with "
            f"{'no output' if not result.stdout else 'output'}: {stderr or '(no stderr)'}"
        )
    try:
        rows = json.loads(result.stdout)
    except ValueError as exc:
        raise FindingListingError(f"gh issue list printed output that is not JSON: {exc}") from exc
    if not isinstance(rows, list):
        raise FindingListingError(
            f"gh issue list printed JSON that is not a list of issues: {type(rows).__name__}"
        )
    return [r for r in rows if isinstance(r, dict) and _closed_within(r, bound)]


def _match_rank(issue: dict) -> tuple:
    closed = str(issue.get("state", "OPEN")).upper() == "CLOSED"
    number = _to_int(str(issue.get("number", "")))
    return (closed, number if number is not None else math.inf)


def find_finding_issue(
    runner: Callable,
    repo: str,
    fingerprint: str,
    *,
    limit: int = FINDING_LIST_LIMIT,
    now: Optional[float] = None,
) -> Optional[dict]:
    """Return the listing row carrying `fingerprint`'s marker, or None.

    Rows are open issues plus issues closed within `CLOSED_LOOKUP_DAYS` of
    `now`; each carries its `state`.

    Filters client-side over `gh issue list`'s output rather than passing the
    marker to `--search` (see the module docstring). Raises
    `TruncatedListingError` when the returned row count equals `limit` and
    none of them matched, since that page is not proof of absence, and
    `FindingListingError` when the listing itself failed (#3661). When
    several rows carry the marker, an open one wins, then the oldest.
    """
    now = time.time() if now is None else now
    issues = _list_findings(runner, repo, limit=limit, now=now)
    marker = _marker(fingerprint)
    matches = [issue for issue in issues if marker in issue.get("body", "")]
    if matches:
        # #3661: duplicates can exist. `gh issue list` orders newest first,
        # so the first match was whichever copy was filed last. Prefer an
        # open issue, then the oldest, so the choice does not follow that order.
        return min(matches, key=_match_rank)
    if len(issues) >= limit:
        raise TruncatedListingError(
            f"gh issue list returned {len(issues)} rows (--limit {limit}) with no "
            f"match for fingerprint {fingerprint!r}; a full page is not proof that "
            "no existing issue carries this fingerprint"
        )
    return None


def _seen_epoch(text: Optional[str]) -> Optional[float]:
    """Epoch seconds for a `SeenThisRun` timestamp, or None when absent or
    unreadable (never raises)."""
    if not text:
        return None
    try:
        return float(calendar.timegm(time.strptime(text, "%Y-%m-%dT%H:%M:%SZ")))
    except ValueError:
        return None


def _closed_epoch(closed_at: Optional[str]) -> Optional[float]:
    """Epoch seconds for a listing row's `closedAt`, or None (never raises)."""
    if not closed_at:
        return None
    try:
        return datetime.fromisoformat(
            str(closed_at).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def _first_error_line(exc: BaseException) -> str:
    """The first line of what went wrong: `gh`'s stderr when the failure
    carries it, otherwise the exception's own message."""
    text = getattr(exc, "stderr", None) or str(exc) or type(exc).__name__
    if isinstance(text, bytes):
        text = text.decode("utf-8", "replace")
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    return lines[0] if lines else type(exc).__name__


def record_finding(
    fingerprint: str,
    artifact: FailureArtifact,
    repo: str,
    *,
    runner: Optional[Callable] = None,
    now: Optional[float] = None,
    limit: int = FINDING_LIST_LIMIT,
    throttle_seconds: float = DEFAULT_THROTTLE_SECONDS,
    message_ids: Sequence[str] = (),
    seen: Optional[SeenThisRun] = None,
    ensure_label: Optional[Callable[[str], None]] = None,
    allow_create: bool = True,
) -> Optional[str]:
    """Find-or-create the one issue for `fingerprint` and return its number.

    On the first sighting, files a new issue carrying the marker and an
    occurrence record of 1. On a repeat sighting, bumps the occurrence record
    — this module's chosen form is a body edit carrying an updated
    `finding-meta` marker, not a comment, so the throttle state is always
    derivable from the same `gh issue list` read this function already does,
    with no second API call needed to inspect comment history. A repeat
    sighting inside `throttle_seconds` of the last recorded update returns the
    existing issue number and makes no further `gh` call at all. A match whose
    issue is closed (inside the lookup window) is reopened with one comment
    instead of being refiled. Never closes an issue.

    A ``dlq`` artifact's message ids (`message_ids`, defaulting to the
    artifact's own) are recorded in the meta's ``messages``. A closed ``dlq``
    issue whose recorded messages already cover every id stays closed with no
    ``gh`` write; an unseen id reopens it with a comment naming that id.

    With ``allow_create=False`` a fingerprint that has no issue makes no ``gh``
    write and returns ``None``; an existing issue is handled as usual.
    """
    runner = runner if runner is not None else _default_runner
    now = time.time() if now is None else now
    ids: tuple = ()
    if artifact.check_type == "dlq":
        ids = tuple(dict.fromkeys(i for i in (*message_ids, artifact.message_id) if i))

    existing = find_finding_issue(runner, repo, fingerprint, limit=limit, now=now)

    if existing is None and not allow_create:
        return None

    if existing is None:
        # The first occurrence the rows show, not the harvest time: a cycle can
        # read hours of rows (live finding, 2026-10-17).
        first = _seen_epoch(seen.first) if seen is not None else None
        body = _render_body(
            fingerprint, artifact, occurrences=1, last_seen=now,
            first_seen=first if first is not None else now,
            messages=ids or None, seen=seen,
        )
        title = _render_title(artifact)
        labels = [FINDING_LABEL]
        if artifact.sensitivity == SECURITY:
            # The bug lane's refusal reads this label, so it is not cosmetic:
            # a failure to create it propagates and the finding is not filed.
            if ensure_label is not None:
                ensure_label(SECURITY_LABEL)
            labels.append(SECURITY_LABEL)
        cosmetic = [_label("component", artifact.component), _label("check", artifact.check_type)]
        if artifact.known_exploited:
            cosmetic.append(KNOWN_EXPLOITED_LABEL)
        for label in cosmetic:
            if ensure_label is not None:
                # #3656: these labels only help a person sort issues. One that
                # cannot be created is left off, so the finding is still filed
                # and the environment's watermark is not held back for it.
                try:
                    ensure_label(label)
                except Exception as exc:  # noqa: BLE001 — a cosmetic label never blocks filing
                    # #3668: say so, or a person filtering by label misses it.
                    print(
                        f"specfuse monitor: finding {fingerprint[:12]} filed "
                        f"without label {label!r}: {_first_error_line(exc)}",
                        file=sys.stderr,
                    )
                    continue
            labels.append(label)
        label_args = [arg for label in labels for arg in ("--label", label)]
        result = runner(
            [
                "gh", "issue", "create",
                "--repo", repo,
                "--title", title,
                "--body", body,
                *label_args,
            ],
            check=True,
        )
        return _extract_issue_number(result.stdout)

    number = str(existing["number"])
    meta = _parse_meta(existing.get("body", ""))
    first_seen = (meta.first_seen if meta.first_seen is not None else meta.last_seen) if meta is not None else now
    messages = meta.messages if meta is not None else None
    unseen = tuple(i for i in ids if i not in (messages or ()))
    if unseen:
        messages = (*(messages or ()), *unseen)
    if str(existing.get("state", "OPEN")).upper() == "CLOSED":
        if ids and not unseen:
            return number
        # Reopen only for an occurrence after the close (#3615). A harvest
        # window can reach back before it; rows with no timestamp keep the
        # old behaviour, and a new dead-lettered message id always reopens.
        latest = _seen_epoch(seen.last) if seen is not None else None
        closed_at = _closed_epoch(existing.get("closedAt"))
        if (not unseen and latest is not None and closed_at is not None
                and latest <= closed_at):
            return number
        occurrences = meta.occurrences + 1 if meta is not None else 1
        runner(["gh", "issue", "reopen", number, "--repo", repo], check=True)
        runner(
            [
                "gh", "issue", "comment", number,
                "--repo", repo,
                "--body",
                f"{REOPENED_MARKER}\n"
                f"Recurred after close: occurrence {occurrences}, "
                f"first seen {_iso(first_seen)}, "
                f"last seen {_iso(latest if latest is not None else now)}."
                + (f" New dead-lettered message: {', '.join(unseen)}." if unseen else ""),
            ],
            check=True,
        )
        runner(
            [
                "gh", "issue", "edit", number, "--repo", repo, "--body",
                _render_body(
                    fingerprint, artifact, occurrences=occurrences, last_seen=now,
                    first_seen=first_seen, messages=messages, seen=seen,
                ),
                *_security_label_args(artifact),
                *_known_exploited_label_args(artifact, fingerprint, ensure_label, "edited"),
            ],
            check=True,
        )
        return number
    if meta is not None and (now - meta.last_seen) < throttle_seconds:
        return number

    occurrences = meta.occurrences + 1 if meta is not None else 1
    new_body = _render_body(
        fingerprint, artifact, occurrences=occurrences, last_seen=now,
        first_seen=first_seen, messages=messages, seen=seen,
    )
    runner(
        ["gh", "issue", "edit", number, "--repo", repo, "--body", new_body,
         *_security_label_args(artifact),
         *_known_exploited_label_args(artifact, fingerprint, ensure_label, "edited")],
        check=True,
    )
    return number


_FINGERPRINT_IN_BODY = re.compile(r"<!-- specfuse:finding fingerprint=(\S+) -->")
_COMPONENT_IN_BODY = re.compile(r"^\*\*Component:\*\* (.+?)\s*$", re.M)


def finding_fingerprint(body: str) -> Optional[str]:
    """The fingerprint a finding issue's marker carries, or None."""
    match = _FINGERPRINT_IN_BODY.search(body or "")
    return match.group(1) if match else None


def finding_component(body: str) -> Optional[str]:
    """The component a finding issue's body names, or None."""
    match = _COMPONENT_IN_BODY.search(body or "")
    return match.group(1) if match else None


def list_finding_issues(runner: Callable, repo: str, *, now: float, limit: int = FINDING_LIST_LIMIT) -> list:
    """Open finding issues plus those closed inside the lookup window, each
    carrying its `state` — the same single listing `find_finding_issue` reads."""
    return _list_findings(runner, repo, limit=limit, now=now)


def quiet_for(row: dict, now: float) -> Optional[float]:
    """Seconds since an issue's fingerprint was last seen, or None when its
    meta cannot be read (fail closed: an unreadable meta is never quiet)."""
    meta = _parse_meta(row.get("body", "") or "")
    if meta is None:
        return None
    return now - meta.last_seen


def annotate_if_quiet(
    fingerprint: str,
    repo: str,
    *,
    now: float,
    quiet_after_seconds: float = DEFAULT_QUIET_AFTER_SECONDS,
    runner: Optional[Callable] = None,
    limit: int = FINDING_LIST_LIMIT,
    existing: Optional[dict] = None,
) -> Optional[str]:
    """Annotate an open finding issue as a close candidate once its fingerprint
    has gone unseen for `quiet_after_seconds`. Annotates and stops — never
    closes, reopens, or otherwise transitions the issue's state.

    Idempotent per quiet period: the comment is posted once, guarded by
    `_QUIET_MARKER` recorded into the issue body. A later sighting re-renders
    the body without the marker (`record_finding`), so the next quiet period
    is annotated again. Pass `existing` (a listing row) to skip the lookup when
    the caller already holds the listing.
    """
    runner = runner if runner is not None else _default_runner
    if existing is None:
        existing = find_finding_issue(runner, repo, fingerprint, limit=limit, now=now)
    if existing is None or str(existing.get("state", "OPEN")).upper() == "CLOSED":
        return None
    elapsed = quiet_for(existing, now)
    if elapsed is None or elapsed < quiet_after_seconds:
        return None

    number = str(existing["number"])
    body = existing.get("body", "")
    if _QUIET_MARKER in body:
        return number

    days = int(elapsed // (24 * 60 * 60))
    runner(
        [
            "gh", "issue", "comment", number,
            "--repo", repo,
            "--body",
            f"No sighting for {days} day(s) (last seen {_iso(now - elapsed)}) — "
            "candidate for close. This annotation does not close the issue; a human decides.",
        ],
        check=True,
    )
    runner(
        [
            "gh", "issue", "edit", number,
            "--repo", repo,
            "--body", body + f"\n\n{_QUIET_MARKER}\n",
        ],
        check=True,
    )
    return number

_ROLLUP_MARKER_TEMPLATE = "<!-- specfuse:finding-rollup component={component} -->"


def _rollup_marker(component: str) -> str:
    return _ROLLUP_MARKER_TEMPLATE.format(component=component)


def _cell(text: object) -> str:
    return str(text).replace("|", "\\|").replace("\n", " ")


#: GitHub rejects an issue body past this many characters.
ROLLUP_BODY_LIMIT = 65536
_ROLLUP_TABLE_BUDGET = 60000
_ROLLUP_META_TITLE = 120
_ROLLUP_META_PREFIX = "<!-- specfuse:finding-rollup-meta "


def _meta_entry(value: object, fingerprint: str) -> Optional[dict]:
    """One parsed meta entry: ``[title, occurrences, first_seen, last_seen]``."""
    if isinstance(value, list) and len(value) == 4:
        try:
            return {"title": str(value[0] or fingerprint), "occurrences": int(value[1]),
                    "first_seen": value[2], "last_seen": value[3]}
        except (TypeError, ValueError):
            return None
    return None


def _parse_rollup_meta(body: str) -> dict:
    """The held fingerprints of a summary body, fingerprint -> entry; never raises."""
    body = body or ""
    start = body.find(_ROLLUP_META_PREFIX)
    if start == -1:
        return {}
    start += len(_ROLLUP_META_PREFIX)
    end = body.find("-->", start)
    if end == -1:
        return {}
    try:
        raw = json.loads(body[start:end])
    except ValueError:
        return {}
    if not isinstance(raw, dict):
        return {}
    out: dict = {}
    for fingerprint, value in raw.items():
        entry = _meta_entry(value, fingerprint)
        if entry is not None:
            out[fingerprint] = entry
    return out


def find_rollup_issue(component: str, repo: str, *, runner: Optional[Callable] = None):
    """The component's open summary pages as ``[(number, entries), ...]``.

    Lists open issues labelled ``ROLLUP_LABEL`` once and keeps the ones carrying
    the component's marker, ordered by issue number (page 1 first). ``entries``
    maps each fingerprint a page holds to its title, occurrences, first and last
    seen. No page gives ``[]``. A failed or unreadable listing raises
    ``FindingListingError``: not-found is not an error.
    """
    runner = runner if runner is not None else _default_runner
    result = runner(
        [
            "gh", "issue", "list",
            "--repo", repo,
            "--label", ROLLUP_LABEL,
            "--state", "open",
            "--limit", str(FINDING_LIST_LIMIT),
            "--json", "number,body,title,state",
        ],
        check=False,
    )
    stderr = (getattr(result, "stderr", "") or "").strip()
    if result.returncode != 0 or not result.stdout:
        raise FindingListingError(
            f"gh issue list (summary) exited {result.returncode} with "
            f"{'no output' if not result.stdout else 'output'}: {stderr or '(no stderr)'}"
        )
    try:
        rows = json.loads(result.stdout)
    except ValueError as exc:
        raise FindingListingError(f"gh issue list (summary) printed output that is not JSON: {exc}") from exc
    if not isinstance(rows, list):
        raise FindingListingError(
            f"gh issue list (summary) printed JSON that is not a list of issues: {type(rows).__name__}"
        )
    marker = _rollup_marker(component)
    matches = [
        r for r in rows
        if isinstance(r, dict) and marker in (r.get("body") or "")
        and str(r.get("state") or "OPEN").upper() == "OPEN"
    ]

    def _num(row: dict) -> int:
        try:
            return int(row.get("number"))
        except (TypeError, ValueError):
            return 1 << 60

    matches.sort(key=_num)
    return [(str(r.get("number")), _parse_rollup_meta(r.get("body") or "")) for r in matches]


def merge_rollup_entries(held: Optional[dict], entries: Sequence[dict], now: float) -> dict:
    """The summary's entries after this run: a held fingerprint's occurrences
    add up and its last seen moves to `now`; a new one is appended."""
    merged = {fp: dict(entry) for fp, entry in (held or {}).items()}
    for e in entries:
        fp = e["fingerprint"]
        if fp in merged:
            merged[fp]["occurrences"] = int(merged[fp]["occurrences"]) + int(e["occurrences"])
            merged[fp]["last_seen"] = _iso(now)
        else:
            merged[fp] = {
                "title": e["title"],
                "occurrences": int(e["occurrences"]),
                "first_seen": e.get("first_seen") or _iso(now),
                "last_seen": _iso(now),
            }
    return merged


#: Room kept under ROLLUP_BODY_LIMIT for the rendered table and the page header.
_ROLLUP_MARGIN = 1000


def _rollup_head(component: str, merged: dict, now: float, page: int) -> list:
    # "--" is escaped in the meta so the HTML comment holds.
    compact = {
        fp: [e["title"][:_ROLLUP_META_TITLE], e["occurrences"], e.get("first_seen"), e.get("last_seen")]
        for fp, e in merged.items()
    }
    meta = json.dumps(compact, sort_keys=True, separators=(",", ":")).replace("--", "-\\u002d")
    return [
        _rollup_marker(component),
        f"{_ROLLUP_META_PREFIX}{meta} -->",
        "",
        f"**Component:** {component} (page {page})",
        f"**Rolled-up findings:** {len(merged)}",
        f"**Last updated:** {_iso(now)}",
        "",
        "| Fingerprint | Title | Occurrences | First seen | Last seen |",
        "| --- | --- | --- | --- | --- |",
    ]


def _rollup_head_size(head: list) -> int:
    return sum(len(line) + 1 for line in head)


def _render_rollup_body(component: str, merged: dict, now: float, page: int = 1) -> str:
    # The full list lives in the meta; only the rendered table is capped so the
    # body stays under GitHub's limit.
    head = _rollup_head(component, merged, now, page)
    used = _rollup_head_size(head)
    if used > ROLLUP_BODY_LIMIT - _ROLLUP_MARGIN:
        raise RuntimeError(
            f"summary meta for {component} is {used} characters, too large for one "
            f"GitHub issue body ({ROLLUP_BODY_LIMIT})"
        )
    budget = min(_ROLLUP_TABLE_BUDGET, ROLLUP_BODY_LIMIT - _ROLLUP_MARGIN - used)
    rows: list = []
    shown = 0
    for fp, e in merged.items():
        row = (
            f"| {_cell(fp)} | {_cell(e['title'])} | {e['occurrences']} "
            f"| {_cell(e.get('first_seen') or '')} | {_cell(e.get('last_seen') or '')} |"
        )
        if budget - len(row) - 1 < 0:
            break
        budget -= len(row) + 1
        rows.append(row)
        shown += 1
    if shown < len(merged):
        rows.append("")
        rows.append(f"_{len(merged) - shown} more finding(s) are listed in the meta block only._")
    return "\n".join(head + rows)


def record_rollup(
    component: str,
    entries: Sequence[dict],
    repo: str,
    *,
    runner: Optional[Callable] = None,
    now: Optional[float] = None,
    ensure_label: Optional[Callable[[str], None]] = None,
    existing=None,
):
    """Write the component's summary pages; return ``(written, pages)``.

    Each entry is a dict with ``fingerprint``, ``title``, ``occurrences`` and
    ``first_seen`` (ISO text or None). `existing` is the ``find_rollup_issue``
    result. A held fingerprint is updated in the page that holds it; new ones
    fill the last page while its body stays under the limit, the rest open new
    pages. Each touched page is written once (``gh issue edit`` or ``gh issue
    create``); an untouched page is not edited. `written` lists the page issue
    numbers written, in page order; `pages` is the component's pages after the run.
    """
    runner = runner if runner is not None else _default_runner
    now = time.time() if now is None else now
    pages: list = [[number, dict(held)] for number, held in (existing or [])]
    touched: set = set()
    owner = {fp: i for i, page in enumerate(pages) for fp in page[1]}

    def fits(index: int) -> bool:
        head = _rollup_head(component, pages[index][1], now, index + 1)
        return _rollup_head_size(head) <= ROLLUP_BODY_LIMIT - _ROLLUP_MARGIN

    for entry in entries:
        fp = entry["fingerprint"]
        if fp in owner:
            index = owner[fp]
            pages[index][1] = merge_rollup_entries(pages[index][1], [entry], now)
            touched.add(index)
            continue
        if not pages:
            pages.append([None, {}])
        index = len(pages) - 1
        for _ in range(2):
            before = pages[index][1]
            pages[index][1] = merge_rollup_entries(before, [entry], now)
            if fits(index):
                break
            if not before:
                raise RuntimeError(
                    f"summary entry {fp} for {component} is too large for an empty "
                    f"GitHub issue body ({ROLLUP_BODY_LIMIT})"
                )
            pages[index][1] = before
            pages.append([None, {}])
            index = len(pages) - 1
        owner[fp] = index
        touched.add(index)

    written: list = []
    labelled = False
    for index in sorted(touched):
        number, merged = pages[index]
        body = _render_rollup_body(component, merged, now, index + 1)
        if number is not None:
            runner(["gh", "issue", "edit", str(number), "--repo", repo, "--body", body], check=True)
        else:
            if ensure_label is not None and not labelled:
                ensure_label(ROLLUP_LABEL)
                labelled = True
            result = runner(
                [
                    "gh", "issue", "create",
                    "--repo", repo,
                    "--title", f"{component}: {len(merged)} more finding(s) past the issue cap (page {index + 1})",
                    "--body", body,
                    "--label", ROLLUP_LABEL,
                ],
                check=True,
            )
            pages[index][0] = _extract_issue_number(result.stdout)
        written.append(str(pages[index][0]))
    return written, [(str(n), m) for n, m in pages if n is not None]
