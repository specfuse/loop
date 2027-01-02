# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Application Insights KQL adapters for the three telemetry-keyed check
types that carry no schedule (FEAT-2026-0040/T06): ``error-logs``,
``http-5xx``, and ``invariant``. The fourth telemetry-keyed type,
``heartbeat``, is T07's — it consumes T04's cron dialect and computes an
expected firing time, a different failure mode from these three.

Every adapter resolves its telemetry binding through T01's seam,
``resolve_telemetry(component, environment)`` — never by reading
``environment["telemetry"]`` directly (the recorded decision against #262).

The transport is injected at construction: each adapter takes any object
exposing ``run_query``, so every test in this module runs against a stub
with no Azure SDK on the path. ``build_app_insights_transport`` is the only
function that touches the real SDK, and it imports it lazily inside the
function body so importing this module never requires
``azure-monitor-query`` to be installed (the package has zero runtime
dependencies).

Queries are built only from configuration — the component name and, for
``invariant``, the operator-authored ``query`` string from the repository's
own ``monitoring.yml``. No value returned by a telemetry query is ever
folded back into a subsequent query; that is the direction
``security-boundaries.md`` forbids.
"""

from __future__ import annotations

import json
import re
import statistics
from dataclasses import dataclass, replace
from fractions import Fraction
from datetime import datetime, timedelta, timezone
from typing import Iterable, Iterator, Mapping, Optional, Protocol, Sequence

from specfuse.monitor.adapters import resolve_telemetry
from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.durations import parse_duration_seconds
from specfuse.monitor.redaction import redact_artifact, redact_text
from specfuse.monitor.kev import DEFAULT_MAX_AGE as KEV_DEFAULT_MAX_AGE
from specfuse.monitor.kev import KevStale, KevUnavailable, load_catalog
from specfuse.monitor.vulnerability import (
    check_min_severity,
    merge_records,
    operational_artifact,
    records_to_artifacts,
    scan_version,
)

# Credential construction is shared with the other Azure provider and looked up
# reflectively by the core as `build_credential` (#302).
from specfuse.monitor.providers._azure_auth import build_credential  # noqa: F401
from specfuse.monitor.providers._azure_normalize import normalize_message
from specfuse.monitor.schedule import most_recent_firing

class AppInsightsTransport(Protocol):
    """The single operation these adapters need from a transport: run a KQL
    query and hand back the result rows."""

    def run_query(self, query: str) -> Iterable[Mapping[str, object]]:
        ...


def _clean_id(value: object) -> str:
    """An operation id kept to id characters: it is echoed into reproduction
    text, and a returned value must never alter that text's shape."""
    return re.sub(r"[^A-Za-z0-9_.-]", "", str(value or ""))


def _kql_datetime(moment: datetime) -> str:
    """A KQL ``datetime()`` literal at full precision. ``moment`` comes from
    the harvester's own clock or watermark file, never from a returned row."""
    text = moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
    return f"datetime({text})"


def _harvest_window(since: Optional[datetime], until: Optional[datetime]) -> str:
    """The harvest-window predicate (#3480), or nothing when no window was
    given. Bounded on ``ingestion_time()`` rather than ``TimeGenerated`` so a
    row stamped before the previous run but ingested after it is read by the
    next run instead of falling between two windows."""
    if since is None or until is None:
        return ""
    return (
        f"| where ingestion_time() >= {_kql_datetime(since)} "
        f"and ingestion_time() < {_kql_datetime(until)} "
    )


# Assembly prefixes whose frames are framework, not application, code.
_FRAMEWORK_PREFIXES = ("System.", "Microsoft.")
_FRAMEWORK_FRAME_RE = "|".join(re.escape(p.rstrip(".")) for p in _FRAMEWORK_PREFIXES)

# Exception types that mean the caller went away, not that the service failed.
_CANCELLATION_TYPES = ("TaskCanceledException", "OperationCanceledException")

_SAMPLE_OPERATION_IDS = 3

# Application Insights SeverityLevel for Error; Critical is 4 (#3976).
_ERROR_SEVERITY = 3


def _top_frame_stages() -> str:
    """KQL stages that add ``frameMethod`` and ``frameAssembly`` to an
    ``AppExceptions`` row: the first in-app frame of ``Details[0].parsedStack``,
    framework frames dropped with ``replace_regex``."""
    framework = _FRAMEWORK_FRAME_RE
    return (
        "| extend stack = tostring(Details[0].parsedStack) "
        f"| extend appStack = replace_regex(stack, @'\\{{[^{{}}]*\"assembly\":\"({framework})\\.[^{{}}]*\\}}', '') "
        "| extend frameMethod = extract('\"method\":\"([^\"]*)\"', 1, appStack), "
        "frameAssembly = extract('\"assembly\":\"([^\"]*)\"', 1, appStack) "
    )


def _error_logs_query(
    component: str, since: Optional[datetime] = None, until: Optional[datetime] = None
) -> str:
    """Built only from *component*, an operator-configured name — never from
    a telemetry query's returned rows.

    Every query here runs through ``query_workspace``, so it uses the Log
    Analytics workspace schema (``AppExceptions``, ``AppRoleName``,
    ``TimeGenerated``), not the classic App Insights names, which a workspace
    does not resolve (#3468). Columns are aliased back to the keys the
    adapters read from each row.

    One query carries the diagnostic context too (FEAT-2026-0204/T05): the
    request is a left join on ``OperationId`` (one row per operation), and the
    top in-app frame is read from ``Details[0].parsedStack`` by dropping
    framework frames with ``replace_regex`` and extracting the first frame
    left — string work per row, no ``mv-expand`` over every exception.

    Only Error (3) and Critical (4) rows are read (#3976): OpenTelemetry and
    ``ILogger`` put any log call carrying an exception in ``AppExceptions``
    whatever its level, so an expected 4xx logged at Warning was a finding.
    A row with no level set is kept; no level is not evidence of Warning."""
    cancelled = " or ".join(f"ExceptionType endswith '{t}'" for t in _CANCELLATION_TYPES)
    request_floor = (
        f"| where TimeGenerated >= {_kql_datetime(since - timedelta(hours=1))} "
        if since is not None
        else ""
    )
    return (
        "AppExceptions "
        f"| where AppRoleName == '{component}' "
        f"{_harvest_window(since, until)}"
        f"| where isnull(SeverityLevel) or SeverityLevel >= {_ERROR_SEVERITY} "
        f"{_top_frame_stages()}"
        "| join kind=leftouter ("
        "AppRequests "
        f"| where AppRoleName == '{component}' "
        f"{request_floor}"
        "| project OperationId = OperationId, Name = Name, ResultCode = ResultCode "
        "| summarize requestName = take_any(Name), requestResult = take_any(ResultCode) by OperationId"
        ") on OperationId "
        f"| extend clientAbort = iff(({cancelled}) and requestResult startswith '2', true, false) "
        "| project timestamp = TimeGenerated, operation_Id = OperationId, "
        "operation_ParentId = ParentId, type = ExceptionType, "
        "outerMessage = OuterMessage, instance = AppRoleInstance, "
        "loggerCategory = tostring(Properties.CategoryName), "
        "loggerTemplate = tostring(Properties.OriginalFormat), "
        "requestName, requestResult, frameMethod, frameAssembly, clientAbort"
    )


def _reproduce_query(component: str, operation_ids: Sequence[str]) -> str:
    """Text for a human to paste into Log Analytics; never executed here."""
    quoted = ", ".join(f"'{i}'" for i in operation_ids)
    return (
        "AppExceptions\n"
        f"| where AppRoleName == '{component}'\n"
        f"| where OperationId in ({quoted})\n"
        "| project TimeGenerated, ExceptionType, OuterMessage, OperationId, Details"
    )


def _http_5xx_query(
    component: str, since: Optional[datetime] = None, until: Optional[datetime] = None
) -> str:
    """One query carries the diagnostic context (FEAT-2026-0204/T06). The
    exception and the dependency are each reduced to one row per
    ``OperationId`` before the left joins, so a request with several
    exceptions or dependencies still yields one row: the first exception, and
    the failed dependency, else the slowest."""
    context_floor = (
        f"| where TimeGenerated >= {_kql_datetime(since - timedelta(hours=1))} "
        if since is not None
        else ""
    )
    return (
        "AppRequests "
        f"| where AppRoleName == '{component}' and ResultCode startswith '5' "
        f"{_harvest_window(since, until)}"
        "| join kind=leftouter ("
        "AppExceptions "
        f"| where AppRoleName == '{component}' "
        f"{context_floor}"
        f"{_top_frame_stages()}"
        "| summarize arg_min(TimeGenerated, ExceptionType, OuterMessage, frameMethod, frameAssembly) "
        "by OperationId "
        "| project OperationId, exceptionType = ExceptionType, "
        "exceptionMessage = OuterMessage, frameMethod, frameAssembly"
        ") on OperationId "
        "| join kind=leftouter ("
        "AppDependencies "
        f"| where AppRoleName == '{component}' "
        f"{context_floor}"
        "| extend depRank = iff(Success == false, 1000000000, 0) + DurationMs "
        "| summarize arg_max(depRank, Target, DependencyType, ResultCode, DurationMs, Success) "
        "by OperationId "
        "| project OperationId, dependencyTarget = Target, dependencyType = DependencyType, "
        "dependencyResult = ResultCode, dependencyDurationMs = DurationMs, "
        "dependencyFailed = Success == false"
        ") on OperationId "
        "| project timestamp = TimeGenerated, operation_Id = OperationId, "
        "name = Name, resultCode = ResultCode, durationMs = DurationMs, "
        "instance = AppRoleInstance, exceptionType, exceptionMessage, "
        "frameMethod, frameAssembly, dependencyTarget, dependencyType, "
        "dependencyResult, dependencyDurationMs, dependencyFailed"
    )


def _reproduce_5xx_query(component: str, operation_ids: Sequence[str]) -> str:
    """Text for a human to paste into Log Analytics; never executed here."""
    quoted = ", ".join(f"'{i}'" for i in operation_ids)
    return (
        "AppRequests\n"
        f"| where AppRoleName == '{component}'\n"
        f"| where OperationId in ({quoted})\n"
        "| project TimeGenerated, Name, ResultCode, DurationMs, OperationId"
    )


def _exception_class(row: Mapping[str, object]) -> str:
    """The row's failure class: its exception type, or the error a JSON payload names.

    A Flutter web app reports browser errors as a `window.onerror` payload
    serialized as JSON, and that whole blob arrives as the exception type, so
    the class, the issue title and the signature carried its URL, line and
    column instead of the error (#3697). A type that parses as a JSON object
    with a non-empty `error` (else `message`) string uses that string. Any
    other type is returned unchanged.
    """
    exception_type = str(row.get("type") or "UnknownException")
    if not exception_type.lstrip().startswith("{"):
        return exception_type
    try:
        payload = json.loads(exception_type)
    except ValueError:
        return exception_type
    if isinstance(payload, dict):
        for key in ("error", "message"):
            value = payload.get(key)
            if isinstance(value, str) and value.strip():
                return value.strip()
    return exception_type


def _collapse_operation_rows(
    rows: Sequence[Mapping[str, object]],
) -> tuple[list, dict]:
    """Drop the rows that repeat another row of the same failure (#3980).

    One failing operation can log several ``AppExceptions`` rows: a Functions
    host wraps the handler's exception and embeds its message, and a layered
    client logs one failure once per exception type with the same message.
    Within one non-empty operation id, a row is dropped when another row's
    non-empty normalized message is strictly contained in its own (the
    contained, inner message survives), or equals it and that row is earlier
    (by timestamp, then row order; a row does not say which exception wrapped
    which). Rows with different messages, with no operation id, or in
    different operations are all kept, so a distinct failure is never hidden,
    and a kept row's signature is unchanged.

    Returns the kept rows in their original order, and for each kept row's
    index in that list the exception types of the rows it absorbed."""
    groups: dict = {}
    for index, row in enumerate(rows):
        operation_id = _clean_id(row.get("operation_Id"))
        message = normalize_message(str(row.get("outerMessage") or ""))
        if operation_id and message:
            groups.setdefault(operation_id, []).append(index)

    def order(index: int) -> tuple:
        timestamp = rows[index].get("timestamp")
        return (timestamp is None, str(timestamp or ""), index)

    absorbed_by: dict = {}
    for members in groups.values():
        messages = {i: normalize_message(str(rows[i].get("outerMessage") or "")) for i in members}
        for index in members:
            inner = [
                other for other in members
                if other != index
                and messages[other] in messages[index]
                and (messages[other] != messages[index] or order(other) < order(index))
            ]
            if inner:
                absorbed_by[index] = min(inner, key=lambda i: (len(messages[i]), order(i)))

    def survivor(index: int) -> int:
        while index in absorbed_by:
            index = absorbed_by[index]
        return index

    merged: dict = {}
    for index in sorted(absorbed_by):
        kept_index = survivor(index)
        types = merged.setdefault(kept_index, [])
        exception_type = _exception_class(rows[index])
        if exception_type != _exception_class(rows[kept_index]) and exception_type not in types:
            types.append(exception_type)
    kept = [i for i in range(len(rows)) if i not in absorbed_by]
    return (
        [rows[i] for i in kept],
        {position: merged[i] for position, i in enumerate(kept) if i in merged},
    )


class ErrorLogsAdapter:
    """``TelemetryAdapter`` for the ``error-logs`` check type."""

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._since = since
        self._until = until

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        query = _error_logs_query(self._component, self._since, self._until)
        rows, merged = _collapse_operation_rows(list(self._transport.run_query(query)))
        samples: dict = {}
        for row in rows:
            ids = samples.setdefault(self._signature(row), [])
            operation_id = _clean_id(row.get("operation_Id"))
            if operation_id and operation_id not in ids and len(ids) < _SAMPLE_OPERATION_IDS:
                ids.append(operation_id)
        for index, row in enumerate(rows):
            yield self._build_artifact(row, samples[self._signature(row)], merged.get(index, ()))

    @staticmethod
    def _signature(row: Mapping[str, object]) -> str:
        exception_type = _exception_class(row)
        return f"{exception_type}:{normalize_message(str(row.get('outerMessage') or ''))}"

    def _build_artifact(
        self,
        row: Mapping[str, object],
        sample_ids: Sequence[str] = (),
        merged_types: Sequence[str] = (),
    ) -> FailureArtifact:
        exception_type = _exception_class(row)
        raw_message = str(row.get("outerMessage") or "")
        failure_signature = f"{exception_type}:{normalize_message(raw_message)}"
        context = self._context(row, exception_type, sample_ids)
        if merged_types:
            context = dict(context or {}, **{"Also logged as": ", ".join(merged_types)})
        artifact = FailureArtifact(
            component=self._component,
            check_type="error-logs",
            failure_class=exception_type,
            failure_signature=failure_signature,
            observed_text=raw_message,
            target_coordinates=None,
            context=context,
            observed_at=str(row["timestamp"]) if row.get("timestamp") else None,
            instance=str(row["instance"]) if row.get("instance") else None,
        )
        return redact_artifact(artifact)

    def _context(
        self, row: Mapping[str, object], exception_type: str, sample_ids: Sequence[str]
    ) -> Optional[dict]:
        context: dict = {}
        method = str(row.get("frameMethod") or "")
        if method:
            assembly = str(row.get("frameAssembly") or "")
            context["Where"] = f"{method} ({assembly})" if assembly else method
        route = str(row.get("requestName") or "")
        result = str(row.get("requestResult") or "")
        if route or result:
            context["Request"] = " ".join(
                part for part in (route, f"returned {result}" if result else "") if part
            )
        category = str(row.get("loggerCategory") or "")
        template = str(row.get("loggerTemplate") or "")
        if category or template:
            context["Logger"] = category + (f" (template: {template})" if template else "")
        if str(row.get("clientAbort")).lower() == "true":
            context["Likely client abort"] = (
                f"{exception_type} on a request that returned {result}: "
                "the client disconnected after the service answered."
            )
        if sample_ids:
            context["Samples"] = ", ".join(sample_ids)
            context["Reproduce"] = _reproduce_query(self._component, sample_ids)
        return context or None


class Http5xxAdapter:
    """``TelemetryAdapter`` for the ``http-5xx`` check type."""

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        since: Optional[datetime] = None,
        until: Optional[datetime] = None,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._since = since
        self._until = until

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        query = _http_5xx_query(self._component, self._since, self._until)
        rows = list(self._transport.run_query(query))
        samples: dict = {}
        for row in rows:
            ids = samples.setdefault(self._signature(row), [])
            operation_id = _clean_id(row.get("operation_Id"))
            if operation_id and operation_id not in ids and len(ids) < _SAMPLE_OPERATION_IDS:
                ids.append(operation_id)
        for row in rows:
            yield self._build_artifact(row, samples[self._signature(row)])

    @staticmethod
    def _signature(row: Mapping[str, object]) -> str:
        route = str(row.get("name") or "unknown-route")
        status_code = str(row.get("resultCode") or "5xx")
        return f"{route}:{status_code}"

    def _build_artifact(
        self, row: Mapping[str, object], sample_ids: Sequence[str] = ()
    ) -> FailureArtifact:
        route = str(row.get("name") or "unknown-route")
        status_code = str(row.get("resultCode") or "5xx")
        failure_signature = f"{route}:{status_code}"
        observed_text = f"{route} returned {status_code}"
        artifact = FailureArtifact(
            component=self._component,
            check_type="http-5xx",
            failure_class=status_code,
            failure_signature=failure_signature,
            observed_text=observed_text,
            target_coordinates=None,
            context=self._context(row, sample_ids),
            observed_at=str(row["timestamp"]) if row.get("timestamp") else None,
            instance=str(row["instance"]) if row.get("instance") else None,
        )
        return redact_artifact(artifact)

    def _context(
        self, row: Mapping[str, object], sample_ids: Sequence[str]
    ) -> Optional[dict]:
        context: dict = {}
        exception_type = str(row.get("exceptionType") or "")
        if exception_type:
            message = str(row.get("exceptionMessage") or "")
            context["Exception"] = f"{exception_type}: {message}" if message else exception_type
        method = str(row.get("frameMethod") or "")
        if method:
            assembly = str(row.get("frameAssembly") or "")
            context["Where"] = f"{method} ({assembly})" if assembly else method
        target = str(row.get("dependencyTarget") or "")
        if target:
            kind = str(row.get("dependencyType") or "")
            result = str(row.get("dependencyResult") or "")
            parts = [target]
            if kind:
                parts.append(f"type {kind}")
            if result:
                parts.append(f"returned {result}")
            if str(row.get("dependencyFailed")).lower() != "true":
                parts.append("slowest dependency, not failed")
            duration = _milliseconds(row.get("dependencyDurationMs"))
            if duration:
                parts.append(duration)
            context["Dependency"] = ", ".join(parts)
        duration = _milliseconds(row.get("durationMs"))
        if duration:
            context["Duration"] = duration
        if sample_ids:
            context["Samples"] = ", ".join(sample_ids)
            context["Reproduce"] = _reproduce_5xx_query(self._component, sample_ids)
        return context or None


def _milliseconds(value: object) -> str:
    try:
        return f"{float(value):.0f} ms"  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return ""


# The regression rule (PLAN.md decision 2): a code fires when its share of the
# after-window's requests is at least REGRESSION_FACTOR times its share of the
# equal-length before-window and it occurs at least REGRESSION_MIN_COUNT times
# after the deployment. Documented constants in v1, not monitoring.yml fields.
REGRESSION_FACTOR = 3
REGRESSION_MIN_COUNT = 10

# The codes evaluated when `monitoring.yml` names none: forbidden, method not
# allowed, unsupported media type — the 4xx a deployment produces when it breaks
# authorization mapping, routing or content negotiation. 401 is deliberately
# opt-in: a 401 wave is as often expired client tokens as a broken deployment.
DEFAULT_REGRESSION_CODES = ("403", "405", "415")

# How many operations, and how many sample operation ids, a finding names.
_TOP_OPERATIONS = 5
_SAMPLE_OPERATIONS = 3

# How far back the one query looks for each version's first-seen time. A
# deployment is only evaluated when its before-window also lies inside it.
_REGRESSION_LOOKBACK = "7d"


def _deployment_windows(
    versions_scope: str, rows_scope: str, columns: str, window: str
) -> str:
    """The stage every deploy-correlated query shares (``http-status-regression``,
    ``dependency-regression``): each version's first-seen time in
    ``versions_scope`` is a deployment; deployments whose after-window has fully
    elapsed, and whose before-window lies inside the lookback, are kept; and
    each row of ``rows_scope`` (projected to ``columns``) falling in either
    window is joined to its deployment. Callers summarize the result."""
    return (
        f"{versions_scope} "
        "| summarize first_seen = min(TimeGenerated) by AppVersion "
        f"| where first_seen + {window} <= now() "
        f"and first_seen - {window} >= ago({_REGRESSION_LOOKBACK}) "
        "| project AppVersion, first_seen, k = 1 "
        f"| join kind=inner ({rows_scope} "
        f"| project {columns}, k = 1) on k "
        f"| where TimeGenerated >= first_seen - {window} "
        f"and TimeGenerated < first_seen + {window} "
    )


def _version_scope(table: str, component: str) -> str:
    return (
        f"{table} | where AppRoleName == '{component}' "
        f"and TimeGenerated > ago({_REGRESSION_LOOKBACK}) "
        "and isnotempty(AppVersion)"
    )


def _http_status_regression_query(
    component: str, window_seconds: int, codes: Sequence[object]
) -> str:
    """One query, built only from operator configuration (the component, the
    configured ``codes``, ``window_after_deploy`` and a fixed lookback) —
    never from returned rows or the watermark. Each version's first-seen time
    is found, deployments whose after-window has fully elapsed are kept, and
    per (version, code) the after- and before-window counts come back with
    each window's total request count, the code's top operations by
    after-window count, and a few after-window operation ids. The ratio
    arithmetic is the adapter's.
    """
    window = f"{int(window_seconds)}s"
    code_list = ", ".join(f"'{c}'" for c in codes)
    scope = _version_scope("AppRequests", component)
    return (
        _deployment_windows(scope, scope, "TimeGenerated, ResultCode, Name, OperationId", window)
        + "| summarize after = countif(TimeGenerated >= first_seen), "
        "before = countif(TimeGenerated < first_seen), "
        "sampleOp = take_anyif(OperationId, TimeGenerated >= first_seen) "
        "by AppVersion, first_seen, ResultCode, Name "
        "| sort by AppVersion asc, ResultCode asc, after desc "
        "| extend rn = row_number(1, prev(AppVersion) != AppVersion "
        "or prev(ResultCode) != ResultCode) "
        "| summarize after = sum(after), before = sum(before), "
        "endpoints = make_list_if(pack('name', Name, 'after', after, "
        f"'before', before), rn <= {_TOP_OPERATIONS}), "
        f"samples = make_list_if(sampleOp, rn <= {_SAMPLE_OPERATIONS} "
        "and isnotempty(sampleOp)) "
        "by AppVersion, first_seen, ResultCode "
        "| summarize per_code = make_list(pack('code', ResultCode, "
        "'after', after, 'before', before, 'endpoints', endpoints, "
        "'samples', samples)), "
        "after_total = sum(after), before_total = sum(before) "
        "by AppVersion, first_seen "
        "| mv-expand per_code "
        "| project version = AppVersion, first_seen, "
        "code = tostring(per_code.code), after = tolong(per_code.after), "
        "before = tolong(per_code.before), endpoints = per_code.endpoints, "
        "samples = per_code.samples, after_total, before_total "
        f"| where code in ({code_list})"
    )


def _dynamic_list(value: object) -> list:
    """A ``dynamic`` column arrives parsed or as JSON text, depending on the
    client; anything else reads as empty rather than failing the finding."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return []
    return list(value) if isinstance(value, (list, tuple)) else []


def _share(count: int, total: int) -> str:
    return f"{100 * count / total:.2f}%" if total > 0 else "n/a (no requests)"


def _iso(moment: datetime) -> str:
    return moment.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _kql_literal(value: str) -> str:
    return value.replace("\\", "\\\\").replace("'", "\\'")


def _as_utc(value: object) -> Optional[datetime]:
    if isinstance(value, datetime):
        parsed = value
    else:
        try:
            parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
        except ValueError:
            return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _count(value: object) -> Optional[int]:
    try:
        return int(float(value))  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


class HttpStatusRegressionAdapter:
    """``TelemetryAdapter`` for the ``http-status-regression`` check type.

    One finding per status code, for the newest deployment whose after-window has
    fully elapsed at ``reference_time`` and whose share of requests regressed
    by ``REGRESSION_FACTOR`` with at least ``REGRESSION_MIN_COUNT`` after-window
    occurrences. The signature is the code alone, so a code that regresses on
    every release stays one issue, updated once per regressing release; given
    the watermark, each deployment is evaluated once (#3692).
    """

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        deploy_signal: object = None,
        window_after_deploy: object = None,
        codes: Optional[Sequence[object]] = None,
        reference_time: Optional[datetime] = None,
        since: Optional[datetime] = None,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._deploy_signal = deploy_signal
        self._window_after_deploy = window_after_deploy
        self._codes = [str(c) for c in codes] if codes else list(DEFAULT_REGRESSION_CODES)
        self._reference_time = reference_time
        self._since = since

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        window_seconds = parse_duration_seconds(
            self._window_after_deploy, "window_after_deploy"  # type: ignore[arg-type]
        )
        reference = _as_utc(self._reference_time) or datetime.now(timezone.utc)
        query = _http_status_regression_query(self._component, window_seconds, self._codes)
        # One finding per code (#3692): the newest regressing deployment speaks
        # for the pattern, so a code that regresses every release stays one issue.
        newest: dict = {}
        for row in self._transport.run_query(query):
            code = str(row.get("code") or "")
            version = str(row.get("version") or "unknown-version")
            if code not in self._codes:
                continue
            evaluated = _evaluable_deployment(row, window_seconds, reference, self._since)
            if evaluated is None:
                continue
            first_seen, (after, before, after_total, before_total) = evaluated
            if not _regressed(after, before, after_total, before_total):
                continue
            if code in newest and newest[code][0] >= first_seen:
                continue
            newest[code] = (first_seen, version, row, evaluated[1])
        for code in sorted(newest):
            first_seen, version, row, (after, before, after_total, before_total) = newest[code]
            yield self._build_artifact(
                code, version, first_seen, window_seconds,
                after, before, after_total, before_total,
                _dynamic_list(row.get("endpoints")), _dynamic_list(row.get("samples")),
            )

    def _build_artifact(
        self,
        code: str,
        version: str,
        first_seen: datetime,
        window_seconds: int,
        after: int,
        before: int,
        after_total: int,
        before_total: int,
        endpoints: list,
        samples: list,
    ) -> FailureArtifact:
        window = self._window_after_deploy
        lines = [
            f"{code} rose after deployment {version} "
            f"(first seen {_iso(first_seen)}).",
            f"Share of requests: {_share(before, before_total)} in the {window} "
            f"before ({before} of {before_total}), {_share(after, after_total)} "
            f"in the {window} after ({after} of {after_total}). Fires at "
            f"{REGRESSION_FACTOR}x the before-share with at least "
            f"{REGRESSION_MIN_COUNT} occurrences after.",
        ]
        operations = sorted(
            (e for e in endpoints if isinstance(e, Mapping)),
            key=lambda e: _count(e.get("after")) or 0,
            reverse=True,
        )[:_TOP_OPERATIONS]
        if operations:
            lines += ["", f"Top operations returning {code}:"]
            lines += [
                f"  {e.get('name') or '(unnamed)'}: {_count(e.get('after')) or 0} "
                f"after, {_count(e.get('before')) or 0} before"
                for e in operations
            ]
        sample_ids = [str(s) for s in samples if s][:_SAMPLE_OPERATIONS]
        if sample_ids:
            lines += ["", f"Sample operation ids after the deployment: {', '.join(sample_ids)}"]
        span = timedelta(seconds=window_seconds)
        lines += [
            "",
            "Investigate in Log Analytics:",
            "AppRequests",
            f"| where AppRoleName == '{_kql_literal(self._component)}' "
            f"and ResultCode == '{_kql_literal(code)}'",
            f"| where TimeGenerated between (datetime({_iso(first_seen - span)}) "
            f".. datetime({_iso(first_seen + span)}))",
            "| summarize count() by AppVersion, Name, bin(TimeGenerated, 5m)",
        ]
        artifact = FailureArtifact(
            component=self._component,
            check_type="http-status-regression",
            failure_class=code,
            # No version (#3692): one issue per (component, check, code).
            failure_signature=code,
            observed_text="\n".join(lines),
            target_coordinates=None,
        )
        return redact_artifact(artifact)


def _evaluable_deployment(
    row: Mapping[str, object],
    window_seconds: int,
    reference: datetime,
    since: Optional[datetime] = None,
) -> Optional[tuple]:
    """``(first_seen, (after, before, after_total, before_total))`` for a
    deploy-correlated row whose after-window has fully elapsed at
    ``reference``; ``None`` for a malformed row, a deployment still inside its
    window, or -- given the environment's watermark ``since`` -- one whose
    after-window had already ended by it. That deployment was evaluated by an
    earlier cycle, and re-evaluating it every cycle for the whole lookback
    kept its issue updating for a week (#3692). Shared by every
    deploy-correlated adapter."""
    first_seen = _as_utc(row.get("first_seen"))
    counts = [_count(row.get(key)) for key in ("after", "before", "after_total", "before_total")]
    if first_seen is None or None in counts:
        return None
    window_end = first_seen + timedelta(seconds=window_seconds)
    if window_end > reference:
        return None
    if since is not None and window_end <= _as_utc(since):
        return None
    return first_seen, tuple(counts)


def _regressed(
    after: int,
    before: int,
    after_total: int,
    before_total: int,
    min_count: int = REGRESSION_MIN_COUNT,
) -> bool:
    """``after/after_total >= FACTOR * before/before_total``, in integers; a
    before-window with no traffic, or none of the counted outcome, has a share
    of 0."""
    if after_total <= 0 or after < min_count:
        return False
    if before_total <= 0 or before <= 0:
        return True
    return after * before_total >= REGRESSION_FACTOR * before * after_total


# `dependency-regression` (#3577). Failures only, by recorded decision: a
# failed call is discrete, while latency is a distribution comparison closer
# to metrics. A latency regression surfaces once it becomes a timeout, which
# is a failed call; an opt-in `latency_ratio` remains a possible later decision.
DEFAULT_MIN_FAILURES = 5
_TOP_RESULT_CODES = 5
_NO_RESULT_CODE = "none"


def _dependency_regression_query(
    component: str,
    window_seconds: int,
    dependency_types: Optional[Sequence[object]],
    min_failures: int,
) -> str:
    """One query over ``AppDependencies``, built only from operator
    configuration (the component, ``dependency_types``, ``min_failures``,
    ``window_after_deploy`` and the fixed lookback). Deployments are each
    version's first dependency call under the component's role name; per
    (version, dependency type, target) the after- and before-window failed
    and total call counts come back, with the pair's failing result codes
    ranked by after-window failures and a few failed-call operation ids.
    The ratio arithmetic is the adapter's."""
    window = f"{int(window_seconds)}s"
    versions = _version_scope("AppDependencies", component)
    rows = versions
    if dependency_types:
        type_list = ", ".join(f"'{_kql_literal(str(t))}'" for t in dependency_types)
        rows = f"{versions} and DependencyType in~ ({type_list})"
    return (
        _deployment_windows(
            versions, rows,
            "TimeGenerated, DependencyType, Target, ResultCode, Success, OperationId",
            window,
        )
        + "| summarize failedAfter = countif(TimeGenerated >= first_seen and Success == false), "
        "failedBefore = countif(TimeGenerated < first_seen and Success == false), "
        "callsAfter = countif(TimeGenerated >= first_seen), "
        "callsBefore = countif(TimeGenerated < first_seen), "
        "sampleOp = take_anyif(OperationId, TimeGenerated >= first_seen and Success == false) "
        "by AppVersion, first_seen, DependencyType, Target, ResultCode "
        "| sort by AppVersion asc, DependencyType asc, Target asc, failedAfter desc "
        "| extend rn = row_number(1, prev(AppVersion) != AppVersion "
        "or prev(DependencyType) != DependencyType or prev(Target) != Target) "
        "| summarize after = sum(failedAfter), before = sum(failedBefore), "
        "after_total = sum(callsAfter), before_total = sum(callsBefore), "
        "codes = make_list_if(pack('code', ResultCode, 'after', failedAfter, "
        f"'before', failedBefore), failedAfter > 0 and rn <= {_TOP_RESULT_CODES}), "
        f"samples = make_list_if(sampleOp, rn <= {_SAMPLE_OPERATIONS} "
        "and isnotempty(sampleOp)) "
        "by AppVersion, first_seen, DependencyType, Target "
        f"| where after >= {int(min_failures)} "
        "| project version = AppVersion, first_seen, dependency_type = DependencyType, "
        "target = Target, after, before, after_total, before_total, codes, samples"
    )


def _rate(count: int, total: int) -> str:
    return f"{100 * count / total:.2f}%" if total > 0 else "n/a (no calls)"


class DependencyRegressionAdapter:
    """``TelemetryAdapter`` for the ``dependency-regression`` check type (#3577).

    One finding per (dependency type, target), for the newest deployment whose
    after-window has fully elapsed at ``reference_time``, with at least
    ``min_failures`` failed calls in the after-window and a failure rate
    (failed / all calls to that pair) at least ``REGRESSION_FACTOR`` times the
    equal-length before-window's. A pair with no calls or no failures before
    the deployment has a before-rate of 0 and fires on the floor alone. The
    signature is ``<type>:<target>:<top result code>``, without the version,
    so a pattern that recurs every release stays one issue; given the
    watermark, each deployment is evaluated once (#3692).
    """

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        deploy_signal: object = None,
        window_after_deploy: object = None,
        dependency_types: Optional[Sequence[object]] = None,
        min_failures: Optional[int] = None,
        reference_time: Optional[datetime] = None,
        since: Optional[datetime] = None,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._deploy_signal = deploy_signal
        self._window_after_deploy = window_after_deploy
        self._types = [str(t) for t in dependency_types] if dependency_types else None
        self._min_failures = int(min_failures) if min_failures else DEFAULT_MIN_FAILURES
        self._reference_time = reference_time
        self._since = since

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        window_seconds = parse_duration_seconds(
            self._window_after_deploy, "window_after_deploy"  # type: ignore[arg-type]
        )
        reference = _as_utc(self._reference_time) or datetime.now(timezone.utc)
        query = _dependency_regression_query(
            self._component, window_seconds, self._types, self._min_failures
        )
        wanted = {t.lower() for t in self._types} if self._types else None
        # One finding per (type, target) pattern (#3692); the newest
        # regressing deployment speaks for it.
        newest: dict = {}
        for row in self._transport.run_query(query):
            dep_type = str(row.get("dependency_type") or "")
            target = str(row.get("target") or "")
            version = str(row.get("version") or "unknown-version")
            if wanted is not None and dep_type.lower() not in wanted:
                continue
            evaluated = _evaluable_deployment(row, window_seconds, reference, self._since)
            if evaluated is None:
                continue
            first_seen, (after, before, after_total, before_total) = evaluated
            if not _regressed(after, before, after_total, before_total, self._min_failures):
                continue
            key = (dep_type, target)
            if key in newest and newest[key][0] >= first_seen:
                continue
            newest[key] = (first_seen, version, row, evaluated[1])
        for key in sorted(newest):
            first_seen, version, row, (after, before, after_total, before_total) = newest[key]
            dep_type, target = key
            yield self._build_artifact(
                version, dep_type, target, first_seen, window_seconds,
                after, before, after_total, before_total,
                _ranked_codes(_dynamic_list(row.get("codes"))),
                _dynamic_list(row.get("samples")),
            )

    def _build_artifact(
        self,
        version: str,
        dep_type: str,
        target: str,
        first_seen: datetime,
        window_seconds: int,
        after: int,
        before: int,
        after_total: int,
        before_total: int,
        codes: list,
        samples: list,
    ) -> FailureArtifact:
        window = self._window_after_deploy
        top_code = codes[0][0] if codes else _NO_RESULT_CODE
        lines = [
            f"{dep_type} calls to {target} started failing after deployment "
            f"{version} (first seen {_iso(first_seen)}).",
            f"Failure rate: {_rate(before, before_total)} in the {window} before "
            f"({before} of {before_total}), {_rate(after, after_total)} in the "
            f"{window} after ({after} of {after_total}). Fires at "
            f"{REGRESSION_FACTOR}x the before-rate with at least "
            f"{self._min_failures} failed calls after.",
        ]
        if codes:
            lines += ["", "Failing result codes:"]
            lines += [f"  {code}: {a} after, {b} before" for code, a, b in codes]
        sample_ids = [str(s) for s in samples if s][:_SAMPLE_OPERATIONS]
        if sample_ids:
            lines += ["", f"Sample failed operation ids after the deployment: {', '.join(sample_ids)}"]
        span = timedelta(seconds=window_seconds)
        lines += [
            "",
            "Investigate in Log Analytics:",
            "AppDependencies",
            f"| where AppRoleName == '{_kql_literal(self._component)}' "
            f"and DependencyType == '{_kql_literal(dep_type)}' "
            f"and Target == '{_kql_literal(target)}'",
            f"| where TimeGenerated between (datetime({_iso(first_seen - span)}) "
            f".. datetime({_iso(first_seen + span)}))",
            "| summarize calls = count(), failed = countif(Success == false) "
            "by AppVersion, ResultCode, bin(TimeGenerated, 5m)",
        ]
        artifact = FailureArtifact(
            component=self._component,
            check_type="dependency-regression",
            failure_class=dep_type,
            # Redacted on its own: redact_artifact leaves the signature alone,
            # and a target can carry a connection-string-shaped value.
            # No version (#3692): one issue per (type, target, top code).
            failure_signature=redact_text(f"{dep_type}:{target}:{top_code}"),
            observed_text="\n".join(lines),
            target_coordinates=None,
        )
        return redact_artifact(artifact)


def _ranked_codes(entries: list) -> list:
    """``[(code, after, before)]`` ordered by after-window failures, ties on
    the code's text, so the top code (part of the signature) is stable."""
    ranked = []
    for entry in entries:
        if not isinstance(entry, Mapping):
            continue
        code = str(entry.get("code") or "").strip() or _NO_RESULT_CODE
        ranked.append((code, _count(entry.get("after")) or 0, _count(entry.get("before")) or 0))
    ranked.sort(key=lambda c: (-c[1], c[0]))
    return ranked[:_TOP_RESULT_CODES]


class InvariantAdapter:
    """``TelemetryAdapter`` for the ``invariant`` check type.

    ``failure_signature`` is the violating row's value in the
    ``fingerprint_by`` column — never the query text, the row index, or a
    hash of the whole row (FEAT-2026-0040/T06 criterion 6). ``query`` is the
    operator-authored, opaque KQL string from ``monitoring.yml``, executed
    as written.
    """

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        query: str,
        fingerprint_by: str,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._query = query
        self._fingerprint_by = fingerprint_by

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        rows = self._transport.run_query(self._query)
        for row in rows:
            yield self._build_artifact(row)

    def _build_artifact(self, row: Mapping[str, object]) -> FailureArtifact:
        signature = str(row[self._fingerprint_by])
        artifact = FailureArtifact(
            component=self._component,
            check_type="invariant",
            failure_class="invariant",
            failure_signature=signature,
            observed_text=str(dict(row)),
            target_coordinates=None,
        )
        return redact_artifact(artifact)


# The heartbeat emission contract (#3470): a component signals one firing of a
# schedule by emitting one custom event with this name, under its own role name,
# carrying the schedule's name in this property. Documented for target
# applications in `.specfuse/rules/design-for-diagnosis.md`;
# tests/test_heartbeat_emission_contract.py holds the two in step.
HEARTBEAT_EVENT_NAME = "ScheduleHeartbeat"
HEARTBEAT_SCHEDULE_PROPERTY = "scheduleName"
# The outcome values the same event may also carry (#3754): each is the value
# from before the tick that logs the event, empty when unknown.
HEARTBEAT_CONSECUTIVE_FAILURES_PROPERTY = "consecutiveFailures"
HEARTBEAT_LAST_SUCCEEDED_PROPERTY = "lastSucceededAt"
HEARTBEAT_LAST_FINISHED_PROPERTY = "lastFinishedAt"
HEARTBEAT_LAST_STARTED_PROPERTY = "lastStartedAt"
_HEARTBEAT_OUTCOME_PROPERTIES = (
    HEARTBEAT_CONSECUTIVE_FAILURES_PROPERTY,
    HEARTBEAT_LAST_SUCCEEDED_PROPERTY,
    HEARTBEAT_LAST_FINISHED_PROPERTY,
    HEARTBEAT_LAST_STARTED_PROPERTY,
)
# A target without `max_consecutive_failures` alerts on the first failure.
DEFAULT_MAX_CONSECUTIVE_FAILURES = 1


def _heartbeat_query(
    component: str,
    functions: Optional[Mapping[str, str]] = None,
    since: Optional[datetime] = None,
) -> str:
    """Built only from *component*, *functions* and *since* — operator
    configuration, never a telemetry query's returned rows. Groups the
    component's heartbeat signal by schedule name, since one component may
    carry several heartbeat targets (T04's `acme-functions-host` shape). Also
    carries each schedule's earliest heartbeat, whose minimum across rows is
    the component's earliest heartbeat — the instant before which no firing is
    evaluated (FEAT-2026-0204/T04) — and the outcome values of each schedule's
    latest event, as columns named like the properties (#3754).

    Still one query (FEAT-2026-0204/T08): *functions* maps a schedule name to
    the function it triggers, and adds that function's last `AppRequests`
    execution (`last_run`, `last_result`); `host_last_seen` is the component's
    latest `AppRequests` row of any kind. Both `AppRequests` reads are bounded
    to *since* — the oldest expected firing across the targets — so neither
    scans the component's whole request history; absent *since*, a 30-day
    lookback bounds them."""
    bound = f"datetime({_iso(since)})" if since is not None else "ago(30d)"
    outcomes = ", ".join(
        f"{key} = tostring(Properties.{key})" for key in _HEARTBEAT_OUTCOME_PROPERTIES
    )
    query = (
        "AppEvents "
        f"| where AppRoleName == '{component}' "
        f"and Name == '{HEARTBEAT_EVENT_NAME}' "
        "| summarize last_heartbeat = max(TimeGenerated), "
        "first_heartbeat = min(TimeGenerated), "
        "arg_max(TimeGenerated, Properties) by "
        f"name = tostring(Properties.{HEARTBEAT_SCHEDULE_PROPERTY}) "
        f"| project name, last_heartbeat, first_heartbeat, {outcomes}"
    )
    if functions:
        cases = ", ".join(
            f"Name == '{_kql_literal(function)}', '{_kql_literal(schedule)}'"
            for schedule, function in functions.items()
        )
        query += (
            " | join kind=leftouter (AppRequests "
            f"| where AppRoleName == '{component}' and TimeGenerated >= {bound} "
            f"| extend name = case({cases}, '') "
            "| where name != '' "
            "| summarize arg_max(TimeGenerated, ResultCode) by name "
            "| project name, last_run = TimeGenerated, last_result = ResultCode) "
            "on name"
        )
    query += (
        " | extend host_last_seen = toscalar(AppRequests "
        f"| where AppRoleName == '{component}' and TimeGenerated >= {bound} "
        "| summarize max(TimeGenerated))"
    )
    return query


def _parse_heartbeat_timestamp(value: object) -> Optional[datetime]:
    if not value:
        return None
    text = str(value)
    if text.endswith("Z"):
        text = text[:-1] + "+00:00"
    return datetime.fromisoformat(text)


# A timer host can fire a hair before its scheduled instant (#3564: an Azure
# Functions `0 */5 * * * *` timer logged 03:59:59.999 for a 04:00:00 firing).
# A heartbeat this close before the expected firing counts as that firing. Kept
# to seconds, not minutes, so a missed firing on a one-minute or sub-minute
# schedule is still caught.
HEARTBEAT_EARLY_FIRING_TOLERANCE = timedelta(seconds=5)

# A heartbeat reaches App Insights minutes after it is emitted (ingestion is
# usually under three). A firing younger than this is not judged yet -- its
# heartbeat may simply not have arrived -- and the firing before it is checked
# instead (#3690). A monitor run landing seconds after a timer's boundary
# otherwise filed `silent-schedule` for every healthy job on it. The cost is
# that a genuinely missed firing is reported this much later.
HEARTBEAT_INGESTION_LAG = timedelta(minutes=5)


class HeartbeatAdapter:
    """``TelemetryAdapter`` for the ``heartbeat`` check type
    (FEAT-2026-0040/T07).

    Unlike the three adapters above, a silent schedule is not a row a query
    returns — it is the *absence* of one. This adapter computes, per
    configured target, the most recent time its declared cron expression
    under its declared dialect (``specfuse.monitor.schedule``, reading T04's
    dialect rather than inferring it) was expected to fire, and compares
    that against the target's last observed heartbeat row. A firing younger
    than `HEARTBEAT_INGESTION_LAG` -- or the target's own `ingestion_lag`, when
    set (#3698) -- is not judged yet (#3690). A target that
    reported in at or after its most recent expected firing (less
    `HEARTBEAT_EARLY_FIRING_TOLERANCE`) yields nothing;
    only a target that has gone silent yields a `silent-schedule`
    `FailureArtifact`, built through `FailureArtifact.from_target` so its
    `name` round-trips into `target_coordinates` and keeps distinct silent
    schedules on one component individually fingerprinted (T02).

    Independently of silence, the outcome values on a schedule's latest event
    yield, each under its own failure class (#3754):

    - `failing-schedule` when its `consecutiveFailures` reaches the target's
      `max_consecutive_failures`;
    - `stuck-tick` when the last tick started and did not finish, and the
      target's cron expected a firing between that start and the event;
    - `no-recent-success` when the target sets `success_within` and
      `lastSucceededAt` is older than that at the event's time.

    Times are judged against the event's own time, never the monitor's clock.
    Only `stuck-tick` needs a cron.
    """

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        targets: Sequence[Mapping[str, str]],
        reference_time: datetime,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._targets = targets
        self._reference_time = reference_time

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        evaluated = []
        for target in self._targets:
            cron, dialect = target.get("cron"), target.get("dialect")
            if not cron or not dialect:
                continue
            lag = HEARTBEAT_INGESTION_LAG
            if target.get("ingestion_lag"):
                lag = timedelta(seconds=parse_duration_seconds(
                    str(target["ingestion_lag"]), "ingestion_lag"
                ))
            expected = most_recent_firing(
                cron, dialect, target.get("timezone", "Etc/UTC"),
                self._reference_time - lag,
            )
            evaluated.append((target, expected))
        functions = {
            t["name"]: t["function"] for t, _ in evaluated if t.get("function")
        }
        since = min((e for _, e in evaluated), default=None)
        query = _heartbeat_query(self._component, functions or None, since)
        rows = self._transport.run_query(query)
        last_seen: dict[str, datetime] = {}
        details: dict[str, Mapping[str, object]] = {}
        host_last_seen: Optional[datetime] = None
        earliest: Optional[datetime] = None
        for row in rows:
            name = row.get("name")
            host = _parse_heartbeat_timestamp(row.get("host_last_seen"))
            if host is not None and (host_last_seen is None or host > host_last_seen):
                host_last_seen = host
            if name:
                details[str(name)] = row
            observed = _parse_heartbeat_timestamp(row.get("last_heartbeat"))
            first = _parse_heartbeat_timestamp(row.get("first_heartbeat")) or observed
            if first is not None and (earliest is None or first < earliest):
                earliest = first
            if name and observed is not None:
                last_seen[str(name)] = observed

        if earliest is None:
            # No liveness signal at all: "never deployed" and "silent" are
            # indistinguishable, so every target stays pending.
            return

        # A cron-less heartbeat target is valid per T04; `evaluated` omits it
        # as there is nothing to evaluate a firing expectation against.
        for target, expected in evaluated:
            name = target["name"]
            if expected < earliest:
                # Pending first firing: emission began after this firing.
                continue
            observed = last_seen.get(name)
            if (
                observed is not None
                and observed >= expected - HEARTBEAT_EARLY_FIRING_TOLERANCE
            ):
                continue
            yield self._build_artifact(
                target, expected, observed, details.get(name, {}), host_last_seen, earliest
            )

        for target in self._targets:
            name = target.get("name")
            observed = last_seen.get(name)
            if observed is None:
                continue
            yield from self._outcome_artifacts(target, observed, details[name])

    def _outcome_artifacts(
        self,
        target: Mapping[str, object],
        event_time: datetime,
        detail: Mapping[str, object],
    ) -> Iterator[FailureArtifact]:
        """Findings from the outcome values of the event logged at
        ``event_time``. An empty, missing or unparseable value is unknown and
        skips the condition that needs it."""
        name = target["name"]
        failures = _whole_number(detail.get(HEARTBEAT_CONSECUTIVE_FAILURES_PROPERTY))
        limit = _whole_number(target.get("max_consecutive_failures"))
        if limit is None:
            limit = DEFAULT_MAX_CONSECUTIVE_FAILURES
        success_within = target.get("success_within")
        context = _outcome_context(
            detail,
            event_time,
            {
                "max_consecutive_failures": limit,
                "success_within": success_within or "not set",
            },
        )

        def finding(failure_class: str, observed_text: str) -> FailureArtifact:
            return self._build_outcome_artifact(
                target, failure_class, observed_text, dict(context)
            )

        if failures is not None and limit > 0 and failures >= limit:
            yield finding(
                "failing-schedule",
                f"schedule '{name}' reports {failures} consecutive "
                f"failure(s) (heartbeat at {_iso(event_time)})",
            )

        started = _outcome_time(detail.get(HEARTBEAT_LAST_STARTED_PROPERTY))
        if _is_stuck(target, event_time, started, detail):
            yield finding(
                "stuck-tick",
                f"schedule '{name}': the tick started at {_iso(started)} had not "
                f"finished when a later firing was due (heartbeat at "
                f"{_iso(event_time)})",
            )

        succeeded = _outcome_time(detail.get(HEARTBEAT_LAST_SUCCEEDED_PROPERTY))
        if success_within and succeeded is not None:
            window = parse_duration_seconds(str(success_within), "success_within")
            if event_time - succeeded > timedelta(seconds=window):
                yield finding(
                    "no-recent-success",
                    f"schedule '{name}' last succeeded at {_iso(succeeded)}, "
                    f"longer than success_within {success_within} before the "
                    f"heartbeat at {_iso(event_time)}",
                )

    def _build_outcome_artifact(
        self,
        target: Mapping[str, object],
        failure_class: str,
        observed_text: str,
        context: dict,
    ) -> FailureArtifact:
        name = str(target["name"])
        artifact = FailureArtifact.from_target(
            component=self._component,
            check_type="heartbeat",
            target={"name": name},
            failure_class=failure_class,
            failure_signature=f"heartbeat:{name}",
            observed_text=observed_text,
        )
        return redact_artifact(replace(artifact, context=context))

    def _build_artifact(
        self,
        target: Mapping[str, str],
        expected: datetime,
        observed: Optional[datetime],
        detail: Mapping[str, object],
        host_last_seen: Optional[datetime],
        earliest: Optional[datetime] = None,
    ) -> FailureArtifact:
        name = target["name"]
        observed_text = (
            f"schedule '{name}' expected to fire at or before "
            f"{expected.isoformat()}, last observed heartbeat "
            f"{observed.isoformat() if observed is not None else 'never'}"
        )
        artifact = FailureArtifact.from_target(
            component=self._component,
            check_type="heartbeat",
            target={"name": name},
            failure_class="silent-schedule",
            failure_signature=f"heartbeat:{name}",
            observed_text=observed_text,
        )
        artifact = replace(
            artifact,
            context=_heartbeat_context(target, expected, detail, host_last_seen, earliest),
        )
        return redact_artifact(artifact)


def _heartbeat_context(
    target: Mapping[str, str],
    expected: datetime,
    detail: Mapping[str, object],
    host_last_seen: Optional[datetime],
    earliest: Optional[datetime] = None,
) -> dict:
    context = {
        "Schedule": (
            f"cron: {target['cron']}\ndialect: {target['dialect']}\n"
            f"timezone: {target.get('timezone', 'Etc/UTC')}\n"
            f"expected firing (UTC): {_iso(expected)}"
        )
    }
    function = target.get("function")
    if function:
        last_run = _parse_heartbeat_timestamp(detail.get("last_run"))
        if last_run is not None:
            result = detail.get("last_result")
            context["Last run"] = (
                f"{function} at {_iso(last_run)}"
                + (f", result {result}" if result not in (None, "") else "")
            )
        else:
            context["Last run"] = f"{function}: no execution in the lookback window"
    context["Host last seen"] = (
        _iso(host_last_seen)
        if host_last_seen is not None
        else "no request in the lookback window"
    )
    if host_last_seen is None or host_last_seen < expected:
        gap = (
            f"no AppRequests row since {_iso(expected)}"
            if host_last_seen is None
            else f"{_duration_text(expected - host_last_seen)} before the expected firing"
        )
        context["Host silent"] = (
            f"component sent no request telemetry at or after the expected firing "
            f"(last sign of life {gap})"
        )
    if earliest is not None:
        # #3504: the instant the grace rule measures from. A schedule is only
        # called silent for firings after the component's first heartbeat.
        context["Earliest heartbeat"] = (
            f"{_iso(earliest)} (component-wide; firings before it are not evaluated)"
        )
    return context


def _whole_number(value: object) -> Optional[int]:
    try:
        return int(str(value).strip())
    except ValueError:
        return None


def _outcome_time(value: object) -> Optional[datetime]:
    """A time among the outcome values, or ``None`` when unknown. Fractions are
    cut or padded to microseconds: .NET writes seven digits, which Python 3.10
    refuses."""
    text = re.sub(r"\.(\d+)", lambda m: "." + m[1][:6].ljust(6, "0"), str(value))
    return _as_utc(text)


def _is_stuck(
    target: Mapping[str, object],
    event_time: datetime,
    started: Optional[datetime],
    detail: Mapping[str, object],
) -> bool:
    cron, dialect = target.get("cron"), target.get("dialect")
    if not cron or not dialect or started is None:
        return False
    finished_value = detail.get(HEARTBEAT_LAST_FINISHED_PROPERTY)
    if finished_value not in (None, ""):
        finished = _outcome_time(finished_value)
        if finished is None or finished >= started:
            return False
    expected = most_recent_firing(
        str(cron), str(dialect), str(target.get("timezone", "Etc/UTC")), event_time
    )
    return expected > started


def _outcome_context(
    detail: Mapping[str, object],
    event_time: datetime,
    thresholds: Mapping[str, object],
) -> dict:
    values = []
    for key in _HEARTBEAT_OUTCOME_PROPERTIES:
        value = detail.get(key)
        values.append(f"{key}: {'unknown' if value in (None, '') else value}")
    return {
        "Outcome values": "\n".join(values),
        "Event time (UTC)": _iso(event_time),
        "Thresholds": "\n".join(f"{k}: {v}" for k, v in thresholds.items()),
        "Lag": (
            "these values are from before the tick that logged the event, so "
            "they lag the job by one tick"
        ),
    }


def _duration_text(delta: timedelta) -> str:
    seconds = max(int(delta.total_seconds()), 0)
    days, rem = divmod(seconds, 86400)
    hours, rem = divmod(rem, 3600)
    minutes = rem // 60
    parts = [f"{n}{u}" for n, u in ((days, "d"), (hours, "h"), (minutes, "m")) if n]
    return " ".join(parts) or "0m"


# The backlog-snapshot emission contract (#3576): a component that keeps a work
# queue in its own data store (an outbox or job table) periodically emits one
# custom event with this name per backlog, under its own role name, carrying
# the backlog's stable name, the age in seconds of its oldest unprocessed item
# (0 when empty) and, optionally, its pending count. Documented for target
# applications in `.specfuse/rules/design-for-diagnosis.md`;
# tests/test_backlog_snapshot_emission_contract.py holds the two in step.
BACKLOG_EVENT_NAME = "BacklogSnapshot"
BACKLOG_NAME_PROPERTY = "backlogName"
BACKLOG_AGE_PROPERTY = "oldestPendingAgeSeconds"
BACKLOG_COUNT_PROPERTY = "pendingCount"

# How far back the one query looks for each backlog's latest snapshot. A
# component with no snapshot at all in this span is pending, not silent.
_BACKLOG_LOOKBACK = "7d"


def _backlog_stalled_query(component: str) -> str:
    """Built only from *component*, an operator-configured name — never from
    a telemetry query's returned rows. One row per backlog name: its latest
    snapshot's time, oldest pending age and pending count. Not bounded by the
    harvest window: a stall is a state, read from the latest snapshot however
    old it is (within a fixed lookback)."""
    return (
        "AppEvents "
        f"| where AppRoleName == '{component}' "
        f"and Name == '{BACKLOG_EVENT_NAME}' "
        f"and TimeGenerated > ago({_BACKLOG_LOOKBACK}) "
        f"| extend backlog = tostring(Properties.{BACKLOG_NAME_PROPERTY}) "
        "| summarize arg_max(TimeGenerated, Properties) by backlog "
        "| project name = backlog, last_snapshot = TimeGenerated, "
        "oldest_pending_age_seconds = "
        f"todouble(Properties.{BACKLOG_AGE_PROPERTY}), "
        f"pending_count = tolong(Properties.{BACKLOG_COUNT_PROPERTY})"
    )


def _seconds(value: object) -> Optional[float]:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


class BacklogStalledAdapter:
    """``TelemetryAdapter`` for the ``backlog-stalled`` check type (#3576).

    Per configured target, reads the latest ``BacklogSnapshot`` for that
    backlog name and yields:

    - a ``stalled-backlog`` finding when its oldest pending item is older than
      the target's ``stall_after``;
    - a ``silent-backlog`` finding when the target sets ``silent_after`` and
      no snapshot for that backlog arrived within it — the reporter itself
      died, which would otherwise read as healthy.

    Both carry the backlog name as ``failure_signature`` and as the target
    coordinate, so a stall lasting many harvests stays one issue per
    (component, backlog), and the two failure classes stay two. The pending
    count is reported, never compared against a threshold: this is a "work
    is waiting and not moving" check, not volume alerting.

    A component that has emitted no snapshot at all in the lookback yields
    nothing: "never deployed" and "reporter dead" are indistinguishable then,
    the same grace rule ``heartbeat`` applies.
    """

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        targets: Sequence[Mapping[str, str]],
        reference_time: datetime,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._targets = targets
        self._reference_time = reference_time

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        rows = self._transport.run_query(_backlog_stalled_query(self._component))
        latest: dict[str, tuple[datetime, Mapping[str, object]]] = {}
        for row in rows:
            name = str(row.get("name") or "")
            at = _as_utc(row.get("last_snapshot")) if row.get("last_snapshot") else None
            if not name or at is None:
                continue
            if name not in latest or at > latest[name][0]:
                latest[name] = (at, row)
        if not latest:
            return
        reference = _as_utc(self._reference_time) or datetime.now(timezone.utc)
        for target in self._targets:
            name = str(target.get("name") or "")
            if not name or not target.get("stall_after"):
                continue
            stall_after = parse_duration_seconds(str(target["stall_after"]), "stall_after")
            last, row = latest.get(name, (None, None))
            if row is not None:
                age = _seconds(row.get("oldest_pending_age_seconds"))
                if age is not None and age > stall_after:
                    yield self._stalled(target, last, row, age)
            silent_after = target.get("silent_after")
            if silent_after:
                window = parse_duration_seconds(str(silent_after), "silent_after")
                if last is None or last < reference - timedelta(seconds=window):
                    yield self._silent(target, last, row, reference)

    def _artifact(
        self, name: str, failure_class: str, observed_text: str, context: dict
    ) -> FailureArtifact:
        artifact = FailureArtifact.from_target(
            component=self._component,
            check_type="backlog-stalled",
            target={"name": name},
            failure_class=failure_class,
            failure_signature=name,
            observed_text=observed_text,
        )
        return redact_artifact(replace(artifact, context=context))

    def _stalled(
        self,
        target: Mapping[str, str],
        last: datetime,
        row: Mapping[str, object],
        age: float,
    ) -> FailureArtifact:
        name = str(target["name"])
        observed_text = (
            f"backlog '{name}': oldest pending item is "
            f"{_duration_text(timedelta(seconds=age))} old, past stall_after "
            f"{target['stall_after']} (snapshot at {_iso(last)})"
        )
        return self._artifact(
            name, "stalled-backlog", observed_text, self._context(target, last, row)
        )

    def _silent(
        self,
        target: Mapping[str, str],
        last: Optional[datetime],
        row: Optional[Mapping[str, object]],
        reference: datetime,
    ) -> FailureArtifact:
        name = str(target["name"])
        seen = (
            f"last snapshot {_iso(last)}, {_duration_text(reference - last)} ago"
            if last is not None
            else f"never reported in the last {_BACKLOG_LOOKBACK}"
        )
        observed_text = (
            f"backlog '{name}': no {BACKLOG_EVENT_NAME} within silent_after "
            f"{target['silent_after']} ({seen}); the reporter may have stopped"
        )
        return self._artifact(
            name, "silent-backlog", observed_text, self._context(target, last, row)
        )

    def _context(
        self,
        target: Mapping[str, str],
        last: Optional[datetime],
        row: Optional[Mapping[str, object]],
    ) -> dict:
        thresholds = f"stall_after: {target['stall_after']}"
        if target.get("silent_after"):
            thresholds += f"\nsilent_after: {target['silent_after']}"
        context = {"Thresholds": thresholds}
        if last is not None and row is not None:
            lines = [f"snapshot at (UTC): {_iso(last)}"]
            age = _seconds(row.get("oldest_pending_age_seconds"))
            if age is not None:
                lines.append(
                    f"oldest pending age: {_duration_text(timedelta(seconds=age))} "
                    f"({int(age)}s)"
                )
            count = _count(row.get("pending_count"))
            if count is not None:
                lines.append(f"pending count: {count}")
            context["Latest snapshot"] = "\n".join(lines)
        context["Investigate"] = (
            "AppEvents\n"
            f"| where AppRoleName == '{_kql_literal(self._component)}' "
            f"and Name == '{BACKLOG_EVENT_NAME}'\n"
            f"| where tostring(Properties.{BACKLOG_NAME_PROPERTY}) == "
            f"'{_kql_literal(str(target['name']))}'\n"
            f"| project TimeGenerated, Properties.{BACKLOG_AGE_PROPERTY}, "
            f"Properties.{BACKLOG_COUNT_PROPERTY}\n"
            "| order by TimeGenerated desc"
        )
        return context


# The `resource-pressure` check (#3729) reads Container Insights, not the
# Application Insights tables: a container killed for memory leaves no
# application telemetry, only the platform's own pod inventory and counters.
_RESOURCE_PRESSURE_WINDOW = "1h"
_RESOURCE_PRESSURE_SUSTAIN = "30m"
_RESOURCE_PRESSURE_MEMORY_RATIO = 0.85
_RESOURCE_PRESSURE_MAX_RESTARTS = 3
_OOM_REASON = "OOMKilled"
_CRASH_LOOP_REASON = "CrashLoopBackOff"
_WORKING_SET_COUNTER = "memoryWorkingSetBytes"
_MEMORY_LIMIT_COUNTER = "memoryLimitBytes"
_MIB = 1024 * 1024


def _controller_clause(names: Sequence[str]) -> str:
    """KQL predicate: a pod belongs to workload *name* when its controller is
    *name* itself, or is a ReplicaSet ``<name>-<pod-template-hash>`` (what
    Container Insights reports for a Deployment's pods; the ReplicaSet name
    changes on every rollout). ``matches regex`` is a partial match, so the
    pattern is anchored. Names come from configuration only."""
    clauses = []
    for name in sorted(set(names)):
        pattern = _kql_literal(f"^{re.escape(name)}-[a-z0-9]+$")
        clauses.append(
            f"ControllerName == '{_kql_literal(name)}' "
            f"or (ControllerKind == 'ReplicaSet' "
            f"and ControllerName matches regex '{pattern}')"
        )
    return "(" + " or ".join(clauses) + ")"


def _is_workload_controller(name: str, kind: str, controller: str) -> bool:
    """Python twin of :func:`_controller_clause` for one workload name."""
    if controller == name:
        return True
    return kind == "ReplicaSet" and re.fullmatch(
        re.escape(name) + r"-[a-z0-9]+", controller
    ) is not None


def _resource_pressure_query(
    namespaces: Sequence[str],
    window_seconds: int,
    names: Sequence[str] = (),
) -> str:
    """One query for every target over *window_seconds* (the longest of the
    targets' ``window`` and ``sustain``). Built only from operator-configured
    namespaces, workload names and durations — never from a returned row.

    One row per pod-container snapshot in the window. Each carries what the
    inventory knows (last termination, restart count, current status reason)
    and, joined on pod UID and container, that container's ``Perf`` working-set
    and limit samples as one dynamic list, so the adapter decides each target's
    own thresholds in Python from a single round trip. ``Perf`` names a
    container by an ``InstanceName`` ending ``/<PodUid>/<ContainerName>``."""
    scope = ", ".join(f"'{_kql_literal(ns)}'" for ns in sorted(set(namespaces)))
    controller_filter = f" and {_controller_clause(names)}" if names else ""
    return (
        "KubePodInventory "
        f"| where TimeGenerated > ago({window_seconds}s) and Namespace in ({scope})"
        f"{controller_filter} "
        "| extend lastStatus = todynamic(ContainerLastStatus) "
        "| extend lastReason = tostring(lastStatus.reason), "
        "finishedAt = todatetime(lastStatus.finishedAt), "
        "container = ContainerName "
        "| join kind=leftouter ("
        "Perf "
        f"| where TimeGenerated > ago({window_seconds}s) and ObjectName == 'K8SContainer' "
        f"and CounterName in ('{_WORKING_SET_COUNTER}', '{_MEMORY_LIMIT_COUNTER}') "
        "| extend instanceParts = split(InstanceName, '/') "
        "| extend PodUid = tostring(instanceParts[-2]), "
        "container = tostring(instanceParts[-1]) "
        "| summarize samples = make_list(pack('t', TimeGenerated, "
        "'counter', CounterName, 'value', CounterValue)) by PodUid, container"
        ") on PodUid, container "
        "| project TimeGenerated, namespace = Namespace, "
        "controller = ControllerName, controller_kind = ControllerKind, "
        "pod = Name, container, "
        "reason = lastReason, finished_at = finishedAt, "
        "restarts = ContainerRestartCount, status_reason = ContainerStatusReason, "
        "samples"
    )


def _oom_reproduce_query(namespace: str, name: str, window_seconds: int) -> str:
    return (
        "KubePodInventory\n"
        f"| where TimeGenerated > ago({window_seconds}s) "
        f"and Namespace == '{_kql_literal(namespace)}' "
        f"and {_controller_clause([name])}\n"
        "| extend lastStatus = todynamic(ContainerLastStatus)\n"
        f"| where tostring(lastStatus.reason) == '{_OOM_REASON}'\n"
        "| project TimeGenerated, Name, ContainerName, ContainerLastStatus, "
        "ContainerRestartCount\n"
        "| order by TimeGenerated desc"
    )


def _memory_reproduce_query(namespace: str, name: str, window_seconds: int) -> str:
    return (
        "KubePodInventory\n"
        f"| where TimeGenerated > ago({window_seconds}s) "
        f"and Namespace == '{_kql_literal(namespace)}' "
        f"and {_controller_clause([name])}\n"
        "| extend container = ContainerName\n"
        "| summarize by PodUid, container, Name\n"
        "| join kind=inner ("
        "Perf "
        f"| where TimeGenerated > ago({window_seconds}s) and ObjectName == 'K8SContainer' "
        f"and CounterName in ('{_WORKING_SET_COUNTER}', '{_MEMORY_LIMIT_COUNTER}') "
        "| extend instanceParts = split(InstanceName, '/') "
        "| extend PodUid = tostring(instanceParts[-2]), "
        "container = tostring(instanceParts[-1]) "
        "| project TimeGenerated, PodUid, container, CounterName, CounterValue"
        ") on PodUid, container\n"
        "| project TimeGenerated, Name, container, CounterName, CounterValue\n"
        "| order by TimeGenerated desc"
    )


def _restart_reproduce_query(namespace: str, name: str, window_seconds: int) -> str:
    return (
        "KubePodInventory\n"
        f"| where TimeGenerated > ago({window_seconds}s) "
        f"and Namespace == '{_kql_literal(namespace)}' "
        f"and {_controller_clause([name])}\n"
        "| project TimeGenerated, Name, ContainerName, ContainerRestartCount, "
        "ContainerStatusReason\n"
        "| order by TimeGenerated desc"
    )


def _threshold_number(value: object, key: str, *, integer: bool) -> float:
    """A numeric threshold from configuration, refused rather than coerced."""
    try:
        if isinstance(value, bool):
            raise TypeError(key)
        number = float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        raise ValueError(f"invalid {key} value {value!r} — expected a number") from None
    if integer:
        if number != int(number) or number < 1:
            raise ValueError(f"invalid {key} value {value!r} — expected an integer >= 1")
    elif not 0 < number <= 1:
        raise ValueError(f"invalid {key} value {value!r} — expected a number in (0, 1]")
    return number


def _dynamic_list(value: object) -> list:
    """A KQL ``dynamic`` array as the transport delivers it: a list, or its
    JSON text."""
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return []
    return value if isinstance(value, list) else []


def _mib(value: float) -> str:
    return f"{value / _MIB:.0f} MiB"


def _ratio_text(value: float) -> str:
    return f"{value:g}"


class ResourcePressureAdapter:
    """``TelemetryAdapter`` for the ``resource-pressure`` check type (#3729).

    Each target is a ``{namespace, name}`` workload (``name`` is the pod
    controller's name). One Container Insights query serves every target per
    run. For each target it yields up to three findings, one per failure class:

    - ``oom-killed``: a container of the workload last terminated with
      ``OOMKilled`` inside ``window``. Two pods killed in the run are one
      finding naming both.
    - ``memory-near-limit``: every working-set sample of a container over the
      last ``sustain`` is at or above ``memory_ratio`` x its memory limit.
      A container with no limit, or no sample in the span, is skipped.
    - ``restart-loop``: a container's ``ContainerRestartCount`` rose by at
      least ``max_restarts`` within ``window``, or its current status reason
      is ``CrashLoopBackOff``.

    ``window`` (default ``1h``), ``sustain`` (``30m``), ``memory_ratio``
    (``0.85``) and ``max_restarts`` (``3``) are set on the check; a target's
    own value wins. The check assigns no severity.
    """

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        targets: Sequence[Mapping[str, str]],
        reference_time: datetime,
        window: Optional[str] = None,
        sustain: Optional[str] = None,
        memory_ratio: Optional[float] = None,
        max_restarts: Optional[int] = None,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._targets = [
            t for t in targets if t.get("namespace") and t.get("name")
        ]
        self._reference_time = reference_time
        self._window = window
        self._sustain = sustain
        self._memory_ratio = memory_ratio
        self._max_restarts = max_restarts

    def _setting(self, target: Mapping[str, object], key: str, check_value: object, default: object):
        for value in (target.get(key), check_value):
            if value is not None and value != "":
                return value
        return default

    def _window_seconds(self, target: Mapping[str, str]) -> int:
        text = self._setting(target, "window", self._window, _RESOURCE_PRESSURE_WINDOW)
        return parse_duration_seconds(str(text), "window")

    def _sustain_seconds(self, target: Mapping[str, str]) -> int:
        text = self._setting(target, "sustain", self._sustain, _RESOURCE_PRESSURE_SUSTAIN)
        return parse_duration_seconds(str(text), "sustain")

    def _ratio(self, target: Mapping[str, str]) -> float:
        value = self._setting(
            target, "memory_ratio", self._memory_ratio, _RESOURCE_PRESSURE_MEMORY_RATIO
        )
        return _threshold_number(value, "memory_ratio", integer=False)

    def _restart_limit(self, target: Mapping[str, str]) -> int:
        value = self._setting(
            target, "max_restarts", self._max_restarts, _RESOURCE_PRESSURE_MAX_RESTARTS
        )
        return int(_threshold_number(value, "max_restarts", integer=True))

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        if not self._targets:
            return
        settings = [
            (
                self._window_seconds(t),
                self._sustain_seconds(t),
                self._ratio(t),
                self._restart_limit(t),
            )
            for t in self._targets
        ]
        query = _resource_pressure_query(
            [str(t["namespace"]) for t in self._targets],
            max(max(window, sustain) for window, sustain, _, _ in settings),
            [str(t["name"]) for t in self._targets],
        )
        rows = list(self._transport.run_query(query))
        reference = _as_utc(self._reference_time) or datetime.now(timezone.utc)
        for target, (window, sustain, ratio, max_restarts) in zip(
            self._targets, settings, strict=True
        ):
            mine = [r for r in rows if self._is_of(r, target)]
            window_start = reference - timedelta(seconds=window)
            kills = self._kills(mine, window_start)
            if kills:
                yield self._oom_killed(target, kills, window)
            near = self._near_limit(
                mine, reference - timedelta(seconds=sustain), ratio
            )
            if near:
                yield self._memory_near_limit(target, near, sustain, ratio)
            loops, crashing = self._restarts(mine, window_start, max_restarts)
            if loops or crashing:
                yield self._restart_loop(target, loops, crashing, window, max_restarts)

    @staticmethod
    def _is_of(row: Mapping[str, object], target: Mapping[str, str]) -> bool:
        return (
            str(row.get("namespace") or "") == target["namespace"]
            and _is_workload_controller(
                target["name"],
                str(row.get("controller_kind") or ""),
                str(row.get("controller") or ""),
            )
        )

    @staticmethod
    def _kills(
        rows: Sequence[Mapping[str, object]],
        since: datetime,
    ) -> dict[tuple[str, str], datetime]:
        """The (pod, container) -> latest kill time of the workload whose last
        termination was an OOM kill at or after *since*."""
        kills: dict[tuple[str, str], datetime] = {}
        for row in rows:
            if str(row.get("reason") or "") != _OOM_REASON:
                continue
            finished = _as_utc(row.get("finished_at")) if row.get("finished_at") else None
            pod = str(row.get("pod") or "")
            if finished is None or finished < since or not pod:
                continue
            key = (pod, str(row.get("container") or ""))
            if key not in kills or finished > kills[key]:
                kills[key] = finished
        return kills

    @staticmethod
    def _near_limit(
        rows: Sequence[Mapping[str, object]],
        since: datetime,
        ratio: float,
    ) -> dict[tuple[str, str], tuple[float, float]]:
        """The (pod, container) -> (peak, limit) bytes of every container whose
        working-set samples since *since* are all at or above *ratio* x its
        limit. A container with no usable limit or no sample is left out."""
        samples: dict[tuple[str, str], dict[str, dict[datetime, float]]] = {}
        for row in rows:
            pod = str(row.get("pod") or "")
            if not pod:
                continue
            per_counter = samples.setdefault((pod, str(row.get("container") or "")), {})
            for sample in _dynamic_list(row.get("samples")):
                if not isinstance(sample, Mapping):
                    continue
                moment = _as_utc(sample.get("t")) if sample.get("t") else None
                value = _threshold_value(sample.get("value"))
                counter = str(sample.get("counter") or "")
                if moment is None or value is None or counter not in (
                    _WORKING_SET_COUNTER,
                    _MEMORY_LIMIT_COUNTER,
                ):
                    continue
                per_counter.setdefault(counter, {})[moment] = value
        near: dict[tuple[str, str], tuple[float, float]] = {}
        for key, per_counter in samples.items():
            limits = per_counter.get(_MEMORY_LIMIT_COUNTER) or {}
            if not limits:
                continue
            limit = limits[max(limits)]
            if limit <= 0:
                continue
            used = [v for t, v in (per_counter.get(_WORKING_SET_COUNTER) or {}).items() if t >= since]
            if used and all(v >= ratio * limit for v in used):
                near[key] = (max(used), limit)
        return near

    @staticmethod
    def _restarts(
        rows: Sequence[Mapping[str, object]],
        since: datetime,
        max_restarts: int,
    ) -> tuple[dict[tuple[str, str], tuple[int, int]], dict[tuple[str, str], str]]:
        """Containers restarting at or above *max_restarts* inside the window,
        as (pod, container) -> (first, last) count, and those whose latest
        snapshot in the window reports ``CrashLoopBackOff``."""
        seen: dict[tuple[str, str], list[tuple[datetime, Optional[int], str]]] = {}
        for row in rows:
            pod = str(row.get("pod") or "")
            moment = _as_utc(row.get("TimeGenerated")) if row.get("TimeGenerated") else None
            if not pod or moment is None or moment < since:
                continue
            seen.setdefault((pod, str(row.get("container") or "")), []).append(
                (moment, _count(row.get("restarts")), str(row.get("status_reason") or ""))
            )
        loops: dict[tuple[str, str], tuple[int, int]] = {}
        crashing: dict[tuple[str, str], str] = {}
        for key, snapshots in seen.items():
            snapshots.sort(key=lambda item: item[0])
            counts = [c for _, c, _ in snapshots if c is not None]
            if counts and max(counts) - min(counts) >= max_restarts:
                loops[key] = (min(counts), max(counts))
            if snapshots[-1][2] == _CRASH_LOOP_REASON:
                crashing[key] = _CRASH_LOOP_REASON
        return loops, crashing

    def _artifact(
        self,
        target: Mapping[str, str],
        failure_class: str,
        observed_text: str,
        context: dict[str, str],
    ) -> FailureArtifact:
        namespace, name = str(target["namespace"]), str(target["name"])
        artifact = FailureArtifact.from_target(
            component=self._component,
            check_type="resource-pressure",
            target={"namespace": namespace, "name": name},
            failure_class=failure_class,
            failure_signature=f"resource-pressure:{namespace}/{name}",
            observed_text=observed_text,
        )
        return redact_artifact(replace(artifact, context=context))

    def _oom_killed(
        self,
        target: Mapping[str, str],
        kills: Mapping[tuple[str, str], datetime],
        window: int,
    ) -> FailureArtifact:
        namespace, name = str(target["namespace"]), str(target["name"])
        pods = sorted({pod for pod, _ in kills})
        containers = sorted({c for _, c in kills if c})
        last = max(kills.values())
        observed_text = (
            f"workload '{namespace}/{name}': {len(pods)} pod(s) OOMKilled within "
            f"the last {_duration_text(timedelta(seconds=window))} "
            f"({', '.join(pods)}); last kill at {_iso(last)}"
        )
        context = {
            "Pods": "\n".join(pods),
            "Last kill (UTC)": _iso(last),
            "Thresholds": f"window: {_duration_text(timedelta(seconds=window))}",
            "Investigate": _oom_reproduce_query(namespace, name, window),
        }
        if containers:
            context = {"Containers": "\n".join(containers), **context}
        return self._artifact(target, "oom-killed", observed_text, context)

    def _memory_near_limit(
        self,
        target: Mapping[str, str],
        near: Mapping[tuple[str, str], tuple[float, float]],
        sustain: int,
        ratio: float,
    ) -> FailureArtifact:
        namespace, name = str(target["namespace"]), str(target["name"])
        pods = sorted({pod for pod, _ in near})
        containers = sorted({c for _, c in near if c})
        # The container closest to its limit speaks for the workload.
        (worst_pod, worst_container), (peak, limit) = max(
            near.items(), key=lambda item: item[1][0] / item[1][1]
        )
        span = _duration_text(timedelta(seconds=sustain))
        observed_text = (
            f"workload '{namespace}/{name}': {len(pods)} pod(s) held their working "
            f"set at or above {_ratio_text(ratio)} of the memory limit for the last "
            f"{span}; peak {_mib(peak)} of {_mib(limit)} "
            f"({worst_pod}{'/' + worst_container if worst_container else ''})"
        )
        context = {
            "Pods": "\n".join(pods),
            "Peak working set": _mib(peak),
            "Memory limit": _mib(limit),
            "Thresholds": f"sustain: {span}, memory_ratio: {_ratio_text(ratio)}",
            "Investigate": _memory_reproduce_query(namespace, name, sustain),
        }
        if containers:
            context = {"Containers": "\n".join(containers), **context}
        return self._artifact(target, "memory-near-limit", observed_text, context)

    def _restart_loop(
        self,
        target: Mapping[str, str],
        loops: Mapping[tuple[str, str], tuple[int, int]],
        crashing: Mapping[tuple[str, str], str],
        window: int,
        max_restarts: int,
    ) -> FailureArtifact:
        namespace, name = str(target["namespace"]), str(target["name"])
        involved = sorted(set(loops) | set(crashing))
        pods = sorted({pod for pod, _ in involved})
        containers = sorted({c for _, c in involved if c})
        restarts = sum(last - first for first, last in loops.values())
        span = _duration_text(timedelta(seconds=window))
        parts = []
        if loops:
            parts.append(f"{restarts} restart(s) within the last {span}")
        if crashing:
            parts.append(f"{len(crashing)} container(s) in {_CRASH_LOOP_REASON}")
        observed_text = (
            f"workload '{namespace}/{name}': {'; '.join(parts)} ({', '.join(pods)})"
        )
        context = {
            "Pods": "\n".join(pods),
            "Restart count": str(restarts),
            "Thresholds": f"window: {span}, max_restarts: {max_restarts}",
            "Investigate": _restart_reproduce_query(namespace, name, window),
        }
        if crashing:
            context["Status reason"] = _CRASH_LOOP_REASON
        if containers:
            context = {"Containers": "\n".join(containers), **context}
        return self._artifact(target, "restart-loop", observed_text, context)


def _threshold_value(value: object) -> Optional[float]:
    try:
        return float(value)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return None


# The `memory-regression` check (#3729): a release's working set against the
# previous release's at the same pod age. A pod's version comes from the
# application's own telemetry — the component's role instances in the App
# tables — joined by name to Container Insights pods, then by pod UID to
# their `Perf` working-set samples.
MEMORY_DEFAULT_AT_AGE = "2h"
MEMORY_DEFAULT_RATIO = 1.3
MEMORY_DEFAULT_MIN_DELTA = "64Mi"
_MEMORY_SLICE_SECONDS = 15 * 60
# How far back a pod's working-set samples are read (#3862). Longer than the
# 7-day version lookback: the previous release's pods were created at its own
# deployment, and their at-age slice is that long ago. 30 days is Log
# Analytics' default retention; a slice older than the workspace keeps leaves
# that release unmeasured.
_MEMORY_SAMPLE_LOOKBACK = "30d"
_MEMORY_TABLES = ("AppRequests", "AppDependencies", "AppTraces")
_MEMORY_POD_SAMPLES = 5
_BYTE_UNITS = {"Ki": 1024, "Mi": 1024**2, "Gi": 1024**3}


def _memory_role_instances(table: str, component: str) -> str:
    return (
        f"{table} | where AppRoleName == '{_kql_literal(component)}' "
        f"and TimeGenerated > ago({_REGRESSION_LOOKBACK}) "
        "and isnotempty(AppVersion) and isnotempty(AppRoleInstance) "
        "| project AppVersion, AppRoleInstance, TimeGenerated"
    )


def _memory_regression_query(component: str, at_age_seconds: int) -> str:
    """One query, built only from operator configuration (the component,
    ``at_age`` and the fixed lookback and slice) — never from a returned row.

    Each version's first sighting and role instances come from the component's
    App rows; a role instance equal to a ``KubePodInventory`` pod name is that
    pod; ``Perf`` working-set samples join on pod UID (``InstanceName`` ends
    ``/<PodUid>/<ContainerName>``). Left joins, so a version with no matching
    pod still returns a row (no ``created``) and a pod with no sample in the
    slice returns a row with no ``sampled_at``. One row per (version, first
    sighting, pod, container, sample) in ``[created + at_age, created + at_age
    + 15m)``; the medians and the comparison are the adapter's."""
    start = f"created + {int(at_age_seconds)}s"
    end = f"created + {int(at_age_seconds) + _MEMORY_SLICE_SECONDS}s"
    return (
        _memory_role_instances(_MEMORY_TABLES[0], component)
        + "".join(
            f" | union ({_memory_role_instances(table, component)})"
            for table in _MEMORY_TABLES[1:]
        )
        + " | summarize first_seen = min(TimeGenerated), "
        "instances = make_set(AppRoleInstance) by AppVersion "
        "| mv-expand instances "
        "| extend AppRoleInstance = tostring(instances) "
        "| join kind=leftouter (KubePodInventory "
        f"| where TimeGenerated > ago({_REGRESSION_LOOKBACK}) "
        "| summarize created = min(PodCreationTimeStamp) by Name, PodUid "
        "| project AppRoleInstance = Name, PodUid, created) on AppRoleInstance "
        "| join kind=leftouter (Perf "
        f"| where TimeGenerated > ago({_MEMORY_SAMPLE_LOOKBACK}) "
        f"and ObjectName == 'K8SContainer' and CounterName == '{_WORKING_SET_COUNTER}' "
        "| extend instanceParts = split(InstanceName, '/') "
        "| extend PodUid = tostring(instanceParts[-2]), "
        "container = tostring(instanceParts[-1]) "
        "| project PodUid, container, sampled_at = TimeGenerated, CounterValue) "
        "on PodUid "
        # Out-of-slice samples are blanked, not filtered out (#3862): a matched
        # pod with no sample in its slice keeps one row, so it still reads as
        # matched rather than as a missing pod.
        f"| extend in_slice = sampled_at >= {start} and sampled_at < {end} "
        "| extend sampled_at = iff(in_slice, sampled_at, datetime(null)), "
        "CounterValue = iff(in_slice, CounterValue, real(null)) "
        "| project version = AppVersion, first_seen, created, "
        "pod = AppRoleInstance, container, sampled_at, value = CounterValue "
        "| distinct version, first_seen, created, pod, container, sampled_at, value"
    )


def _memory_regression_reproduce_query(
    component: str, at_age_seconds: int, versions: Sequence[str]
) -> str:
    listed = ", ".join(f"'{_kql_literal(v)}'" for v in versions)
    return (
        _memory_regression_query(component, at_age_seconds)
        + f" | where version in ({listed}) | sort by version asc, pod asc, container asc"
    )


def _byte_count(value: object, key: str) -> int:
    """A byte count from configuration: a non-negative integer, or an
    ``<integer>Ki|Mi|Gi`` quantity. Refused rather than coerced."""
    if isinstance(value, int) and not isinstance(value, bool) and value >= 0:
        return value
    match = re.fullmatch(r"(\d+)(Ki|Mi|Gi)", value) if isinstance(value, str) else None
    if match is None:
        raise ValueError(
            f"invalid {key} value {value!r} — expected bytes or <integer>Ki|Mi|Gi"
        )
    return int(match.group(1)) * _BYTE_UNITS[match.group(2)]


@dataclass(frozen=True)
class SkippedCheck:
    """A whole check the adapter could not evaluate, and why. The monitor's run
    summary prints it as ``<env>/<component>: skipped <check_type> — <reason>``."""

    check_type: str
    reason: str


class MemoryRegressionAdapter:
    """``TelemetryAdapter`` for the ``memory-regression`` check type (#3729).

    One finding per component: the newest release whose pods' median working
    set at ``at_age`` is at least ``ratio`` times, and at least ``min_delta``
    more than, the previous release's. The signature carries no version, so a
    component that regresses on several releases keeps one issue. A release is
    evaluated once, after ``window_after_deploy`` has elapsed since its first
    sighting and until the watermark passes that point."""

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        deploy_signal: object = None,
        window_after_deploy: object = None,
        at_age: object = None,
        ratio: object = None,
        min_delta: object = None,
        container: object = None,
        reference_time: Optional[datetime] = None,
        since: Optional[datetime] = None,
    ) -> None:
        self._component = component
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._deploy_signal = deploy_signal
        self._window_after_deploy = window_after_deploy
        self._at_age = MEMORY_DEFAULT_AT_AGE if at_age is None else at_age
        self._ratio = MEMORY_DEFAULT_RATIO if ratio is None else ratio
        self._min_delta = MEMORY_DEFAULT_MIN_DELTA if min_delta is None else min_delta
        self._container = str(container) if container else None
        self._reference_time = reference_time
        self._since = since
        self.skipped_targets: list = []

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        window_seconds = parse_duration_seconds(
            self._window_after_deploy, "window_after_deploy"  # type: ignore[arg-type]
        )
        at_age_seconds = parse_duration_seconds(self._at_age, "at_age")  # type: ignore[arg-type]
        ratio = _threshold_value(self._ratio)
        if ratio is None or isinstance(self._ratio, bool):
            raise ValueError(f"invalid ratio value {self._ratio!r} — expected a number")
        min_delta = _byte_count(self._min_delta, "min_delta")
        reference = _as_utc(self._reference_time) or datetime.now(timezone.utc)
        query = _memory_regression_query(self._component, at_age_seconds)
        rows = list(self._transport.run_query(query))
        releases = self._releases(rows, at_age_seconds)
        self.skipped_targets = []
        if self._no_pod_matched(rows):
            self.skipped_targets.append(
                SkippedCheck(
                    check_type="memory-regression",
                    reason=(
                        "the component has versions in its telemetry but no "
                        "Container Insights pod matches any of its role instances "
                        "(the SDK must report the pod name as AppRoleInstance)"
                    ),
                )
            )
            return
        # Oldest first: a release is compared with the one measured before it.
        ordered = sorted(releases.values(), key=lambda r: r["first_seen"])
        newest = None
        for index, release in enumerate(ordered):
            window_end = release["first_seen"] + timedelta(seconds=window_seconds)
            if window_end > reference:
                continue
            if self._since is not None and window_end <= _as_utc(self._since):
                continue
            previous = next(
                (p for p in reversed(ordered[:index]) if p["median"] is not None), None
            )
            if release["median"] is None or previous is None:
                continue
            if Fraction(release["median"]) < Fraction(str(ratio)) * Fraction(
                previous["median"]
            ):
                continue
            if release["median"] - previous["median"] < min_delta:
                continue
            newest = (previous, release)
        if newest is not None:
            yield self._build_artifact(*newest, at_age_seconds, ratio, min_delta)

    @staticmethod
    def _no_pod_matched(rows: Sequence[Mapping[str, object]]) -> bool:
        """The query returned versions but no row carries a joined pod (a pod
        row has a ``created`` time; a version with no matching pod has none)."""
        has_version = False
        for row in rows:
            if not row.get("version") or _as_utc(row.get("first_seen")) is None:
                continue
            has_version = True
            if _as_utc(row.get("created")) is not None:
                return False
        return has_version

    def _releases(
        self, rows: Iterable[Mapping[str, object]], at_age_seconds: int
    ) -> dict:
        """version -> ``{version, first_seen, pods: {pod: value}, median}``.

        A pod's value is the sum, over its containers (or only the configured
        one), of the median of that container's samples in ``[created + at_age,
        created + at_age + 15m)``; a pod with no sample in the slice is left
        out. A pod counts for a version only when created at or after that
        version's first sighting, and a pod whose telemetry reports two
        versions is left out of both."""
        first_seen: dict = {}
        pod_versions: dict = {}
        pod_created: dict = {}
        samples: dict = {}
        for row in rows:
            version = str(row.get("version") or "")
            seen = _as_utc(row.get("first_seen"))
            if not version or seen is None:
                continue
            first_seen[version] = min(first_seen.get(version, seen), seen)
            pod = str(row.get("pod") or "")
            created = _as_utc(row.get("created"))
            if not pod or created is None:
                continue
            pod_versions.setdefault(pod, set()).add(version)
            pod_created[(version, pod)] = created
            container = str(row.get("container") or "")
            if self._container and container != self._container:
                continue
            sampled_at = _as_utc(row.get("sampled_at"))
            try:
                value = float(row.get("value"))  # type: ignore[arg-type]
            except (TypeError, ValueError):
                continue
            slice_start = created + timedelta(seconds=at_age_seconds)
            slice_end = slice_start + timedelta(seconds=_MEMORY_SLICE_SECONDS)
            if sampled_at is None or not slice_start <= sampled_at < slice_end:
                continue
            samples.setdefault((version, pod), {}).setdefault(container, []).append(value)
        releases: dict = {}
        for version, seen in first_seen.items():
            releases[version] = {
                "version": version, "first_seen": seen, "pods": {}, "median": None,
            }
        for (version, pod), by_container in samples.items():
            if len(pod_versions[pod]) > 1:
                continue
            if pod_created[(version, pod)] < first_seen[version]:
                continue
            releases[version]["pods"][pod] = sum(
                statistics.median(values) for values in by_container.values()
            )
        for release in releases.values():
            if release["pods"]:
                release["median"] = statistics.median(release["pods"].values())
        return releases

    def _build_artifact(
        self,
        previous: Mapping[str, object],
        release: Mapping[str, object],
        at_age_seconds: int,
        ratio: float,
        min_delta: int,
    ) -> FailureArtifact:
        new_median, old_median = release["median"], previous["median"]
        new_pods, old_pods = release["pods"], previous["pods"]
        observed_text = (
            f"Memory rose with release {release['version']}: its pods' median working "
            f"set at {self._at_age} of age is {_mib(new_median)} against "
            f"{_mib(old_median)} for {previous['version']}."
        )
        largest = sorted(new_pods.items(), key=lambda item: (-item[1], item[0]))
        context = {
            "Previous version": f"{previous['version']} ({_mib(old_median)} median, "
            f"{len(old_pods)} pods)",
            "New version": f"{release['version']} ({_mib(new_median)} median, "
            f"{len(new_pods)} pods)",
            "New version first seen (UTC)": _iso(release["first_seen"]),
            "Pod age compared": str(self._at_age),
            "Increase": f"{new_median / old_median:.2f}x and "
            f"{_mib(new_median - old_median)} more (fires at {_ratio_text(ratio)}x "
            f"and {_mib(min_delta)})",
            "Pods": "\n".join(
                f"{pod}: {_mib(value)}" for pod, value in largest[:_MEMORY_POD_SAMPLES]
            ),
            "Investigate": _memory_regression_reproduce_query(
                self._component,
                at_age_seconds,
                [str(previous["version"]), str(release["version"])],
            ),
        }
        artifact = FailureArtifact(
            component=self._component,
            check_type="memory-regression",
            failure_class="memory-regression",
            # No version: one issue per component, updated per regressing release.
            failure_signature="memory-regression",
            observed_text=observed_text,
            target_coordinates=None,
            context=context,
        )
        return redact_artifact(artifact)


# The `vulnerability` check (FEAT-LOOP-2026-0270): the versions a component
# actually runs, from its own telemetry, scanned once each by the project's
# `report_command`. The command, the CycloneDX parse and the findings are the
# neutral module's; only the live-version lookup is here.
VULNERABILITY_DEFAULT_VERSION_WINDOW = "24h"
VULNERABILITY_DEFAULT_REPORT_TIMEOUT = "10m"


def _vulnerability_versions_query(component: str, window_seconds: int) -> str:
    """One query, built only from operator configuration (the component and
    ``version_window``): the distinct ``AppVersion`` values the component
    reported in the window."""
    literal = _kql_literal(component)

    def scope(table: str) -> str:
        return (
            f"{table} | where AppRoleName == '{literal}' "
            f"and TimeGenerated > ago({int(window_seconds)}s) "
            "and isnotempty(AppVersion) | project AppVersion"
        )

    return (
        scope(_MEMORY_TABLES[0])
        + "".join(f" | union ({scope(table)})" for table in _MEMORY_TABLES[1:])
        + " | summarize by AppVersion | sort by AppVersion asc"
    )


class VulnerabilityAdapter:
    """``TelemetryAdapter`` for the ``vulnerability`` check type."""

    def __init__(
        self,
        *,
        component: str,
        environment: Mapping[str, object],
        transport: AppInsightsTransport,
        report_command: object = None,
        version_window: object = None,
        report_timeout: object = None,
        min_severity: object = None,
        include_unfixed: object = None,
        kev_file: object = None,
        kev_max_age: object = None,
        kev_fetcher: Optional[object] = None,
        reference_time: Optional[datetime] = None,
    ) -> None:
        self._component = component
        self._kev_file = kev_file
        self._kev_max_age = KEV_DEFAULT_MAX_AGE if kev_max_age is None else kev_max_age
        self._kev_fetcher = kev_fetcher
        self._min_severity = min_severity
        self._include_unfixed = include_unfixed is True
        self._telemetry = resolve_telemetry(component, environment)
        self._transport = transport
        self._report_command = report_command
        self._version_window = (
            VULNERABILITY_DEFAULT_VERSION_WINDOW if version_window is None else version_window
        )
        self._report_timeout = (
            VULNERABILITY_DEFAULT_REPORT_TIMEOUT if report_timeout is None else report_timeout
        )
        self._reference_time = reference_time
        self.skipped_targets: list = []

    def fetch_failures(self) -> Iterator[FailureArtifact]:
        if not isinstance(self._report_command, str) or not self._report_command.strip():
            raise ValueError("vulnerability check needs a non-empty 'report_command'")
        window = parse_duration_seconds(self._version_window, "version_window")  # type: ignore[arg-type]
        timeout = parse_duration_seconds(self._report_timeout, "report_timeout")  # type: ignore[arg-type]
        rows = self._transport.run_query(_vulnerability_versions_query(self._component, window))
        versions = sorted({str(r.get("AppVersion")) for r in rows if r.get("AppVersion")})
        if not versions:
            yield operational_artifact(
                self._component, "version-unresolved", version_window=str(self._version_window),
                command=self._report_command,
            )
            return
        check_min_severity(self._min_severity)
        records: dict = {}
        operational_findings: list = []
        for version in versions:
            operational, found = scan_version(
                self._component, self._report_command, version, timeout
            )
            operational_findings.extend(operational)
            merge_records(records, found)
        kev_ids = None
        kev_finding = None
        if records:
            try:
                kev_ids = load_catalog(
                    self._kev_file if isinstance(self._kev_file, str) else None,
                    fetcher=self._kev_fetcher, now=self._reference_time,
                    max_age=str(self._kev_max_age),
                ).cve_ids
            except KevStale as exc:
                kev_finding = operational_artifact(
                    self._component, "kev-stale", detail=str(exc),
                )
            except KevUnavailable as exc:
                kev_finding = operational_artifact(
                    self._component, "kev-unavailable", detail=str(exc),
                )
        listed, others = records_to_artifacts(
            self._component, records,
            min_severity=self._min_severity, include_unfixed=self._include_unfixed,
            kev_ids=kev_ids,
        )
        yield from listed
        yield from operational_findings
        if kev_finding is not None:
            yield kev_finding
        yield from others


def build_app_insights_transport(
    *, workspace_id: str, credential: object
) -> AppInsightsTransport:
    """Build a transport backed by the real Azure Monitor Query SDK.

    Imported lazily so `azure-monitor-query` is never required to import
    this module — only to call this factory.
    """
    from azure.monitor.query import LogsQueryClient

    class _AzureAppInsightsTransport:
        def run_query(self, query: str) -> Iterable[Mapping[str, object]]:
            client = LogsQueryClient(credential)
            response = client.query_workspace(
                workspace_id=workspace_id, query=query, timespan=None
            )
            tables = getattr(response, "tables", None) or []
            rows: list[Mapping[str, object]] = []
            for table in tables:
                columns = list(getattr(table, "columns", []))
                for row in getattr(table, "rows", []):
                    rows.append(dict(zip(columns, row, strict=False)))
            return rows

    return _AzureAppInsightsTransport()
