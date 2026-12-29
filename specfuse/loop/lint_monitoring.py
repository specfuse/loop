#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""
Specfuse monitoring-schema linter.

Validates a project's ``.specfuse/monitoring.yml`` structurally:

  - top-level ``environments:`` and ``components:`` keys parse,
  - each environment's ``telemetry``/``broker`` provider bindings are present
    and carry a ``provider`` name (an opaque string; this module does not
    interpret it — see FEAT-2026-0040 for provider adapters),
  - credential-shaped values are environment-variable references, never
    inline literals,
  - each component carries its required fields and its ``runner``/
    ``diagnose``/``autofix`` dials are one of the neutral enum values,
  - each check's ``type`` is one of the neutral set.

Sibling of ``lint_plan.py`` (unrelated artifact, not an extension of it) and,
like it, parses only with ``_miniyaml`` — the package has zero runtime
dependencies.

Monitoring is opt-in: an absent ``monitoring.yml`` is a correct final state,
not an error. ``validate_monitoring`` returns ``[]`` in that case.

Exit 0 = clean (including "file absent"), 1 = findings printed.

Usage:  lint_monitoring.py [path/to/monitoring.yml]
"""

from __future__ import annotations

import re
from pathlib import Path

from specfuse.monitor.durations import DURATION_GRAMMAR, parse_duration_seconds
from specfuse.monitor.sensitivity import SENSITIVITY_VALUES, check_is_sensitive
from specfuse.monitor.vulnerability import SEVERITY_ORDER

from . import _miniyaml

__all__ = ("validate_monitoring", "main", "CRON_DIALECTS")

RUNNER_VALUES = frozenset({"local", "gh-actions", "in-cluster"})
DIAGNOSE_VALUES = frozenset({"manual", "auto"})
AUTOFIX_VALUES = frozenset({"off", "on"})
CHECK_TYPES = frozenset(
    {
        "backlog-stalled",
        "dependency-regression",
        "dlq",
        "error-logs",
        "http-5xx",
        "http-status-regression",
        "heartbeat",
        "invariant",
        "memory-regression",
        "queue-stalled",
        "resource-pressure",
        "vulnerability",
    }
)
HARVEST_MODE_VALUES = frozenset({"peek", "quarantine"})

# A `heartbeat` target's `cron` dialect, declared rather than inferred: a
# 5-field standard cron and a 6-field seconds-first cron (Azure Functions
# timer triggers) are both well-formed and mean different things, and field
# count alone cannot disambiguate a new dialect arriving later. The value is
# the expression's required whitespace-separated field count.
CRON_DIALECTS = {
    "standard-5": 5,
    "seconds-first-6": 6,
}

REQUIRED_COMPONENT_FIELDS = ("name", "type", "runner", "diagnose", "autofix", "checks")
REQUIRED_PROVIDER_BINDINGS = ("telemetry", "broker")

# Keys whose value is a credential reference, wherever they appear nested
# under `environments:`. Matched case-insensitively against the trailing
# name segment (e.g. `api_key`, `connection_string`, `token`).
_CREDENTIAL_KEY_RE = re.compile(
    r"(?i)(^|_)(key|token|secret|password|credential|connection[_-]?string)s?$"
)
# An environment-variable-NAME reference: the schema admits credentials by
# env-var name only, e.g. `TELEMETRY_API_KEY` or `Section__Key`.
#
# The property enforced is "this is a variable NAME, not a secret VALUE" — which
# does not require upper case. `UPPER_SNAKE_CASE` is a convention; POSIX permits
# lowercase, and `Section__Key` (case preserved, double-underscore separator) is
# the canonical spelling for hierarchical configuration in .NET, Spring, and
# other stacks. Requiring upper case rejected the true name of a variable the
# application actually reads and taught the operator nothing (#246).
#
# This is a structural shape check, NOT a secret detector: a value that happens
# to be name-shaped (`hunter2`) cannot be distinguished from a name here, and
# never could — the old pattern accepted `ABC123DEF456` just as readily. Secret
# detection is the `leak-scan` gate's job (gitleaks over the tree); this check
# exists to catch the common authoring slip of pasting a connection string where
# a variable name belongs, which every marker a literal carries (whitespace,
# `=`, `;`, `://`, `.`, `,`, quotes) still trips.
_ENV_VAR_NAME_RE = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")

_DEFAULT_PATH = Path(".specfuse/monitoring.yml")


def validate_monitoring(path: str | Path | None = None) -> list[str]:
    """Validate *path* (default ``.specfuse/monitoring.yml``); return findings.

    Empty list means valid (including "file does not exist" — monitoring is
    opt-in). A parse failure is reported as a one-element finding list, never
    a silent ``[]``.
    """
    p = Path(path) if path is not None else _DEFAULT_PATH
    if not p.is_file():
        return []

    try:
        parsed = _miniyaml.parse(p.read_text())
    except _miniyaml.MiniYAMLError as exc:
        return [f"{p}: could not parse as YAML: {exc}"]

    if not isinstance(parsed, dict):
        return [f"{p}: top level must be a mapping with 'environments' and "
                f"'components' keys"]

    findings: list[str] = []
    findings.extend(_check_environments(parsed.get("environments")))
    findings.extend(_check_components(parsed.get("components"), str(p)))
    return findings


def _check_environments(environments: object) -> list[str]:
    findings: list[str] = []
    if environments is None:
        findings.append("missing top-level 'environments' key")
        return findings
    if not isinstance(environments, dict):
        findings.append("'environments' must be a mapping of environment "
                         "name to its bindings")
        return findings

    for env_name, env_body in environments.items():
        if not isinstance(env_body, dict):
            findings.append(f"environment '{env_name}': must be a mapping")
            continue
        for binding in REQUIRED_PROVIDER_BINDINGS:
            value = env_body.get(binding)
            if value is None:
                findings.append(
                    f"environment '{env_name}': missing '{binding}' binding"
                )
            elif not isinstance(value, dict) or not str(value.get("provider") or "").strip():
                findings.append(
                    f"environment '{env_name}': '{binding}' binding missing "
                    f"a 'provider' name"
                )
        findings.extend(
            _check_credentials(env_body, f"environment '{env_name}'")
        )
    return findings


def _check_credentials(node: object, where: str) -> list[str]:
    """Recursively find credential-shaped keys and reject inline literals."""
    findings: list[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if _CREDENTIAL_KEY_RE.search(str(key)) and isinstance(value, str):
                if not _ENV_VAR_NAME_RE.match(value):
                    findings.append(
                        f"{where}: credential '{key}' must be an "
                        f"environment-variable NAME (e.g. ACME_API_KEY or "
                        f"Section__Key), not a value"
                    )
            findings.extend(_check_credentials(value, where))
    elif isinstance(node, list):
        for item in node:
            findings.extend(_check_credentials(item, where))
    return findings


def _check_components(components: object, source: str) -> list[str]:
    findings: list[str] = []
    if components is None:
        findings.append("missing top-level 'components' key")
        return findings
    if not isinstance(components, list):
        findings.append("'components' must be a list of component mappings")
        return findings

    for index, component in enumerate(components):
        if not isinstance(component, dict):
            findings.append(f"component[{index}]: must be a mapping")
            continue
        label = str(component.get("name") or f"component[{index}]")

        for field in REQUIRED_COMPONENT_FIELDS:
            if component.get(field) is None:
                findings.append(f"component '{label}': missing '{field}' field")

        runner = component.get("runner")
        if runner is not None and runner not in RUNNER_VALUES:
            findings.append(
                f"component '{label}': 'runner' has unknown value {runner!r} "
                f"— must be one of {sorted(RUNNER_VALUES)}"
            )
        diagnose = component.get("diagnose")
        if diagnose is not None and diagnose not in DIAGNOSE_VALUES:
            findings.append(
                f"component '{label}': 'diagnose' has unknown value "
                f"{diagnose!r} — must be one of {sorted(DIAGNOSE_VALUES)}"
            )
        autofix = component.get("autofix")
        if autofix is not None and autofix not in AUTOFIX_VALUES:
            findings.append(
                f"component '{label}': 'autofix' has unknown value "
                f"{autofix!r} — must be one of {sorted(AUTOFIX_VALUES)}"
            )

        if "issue_cap" in component:
            issue_cap = component["issue_cap"]
            if (
                not isinstance(issue_cap, int)
                or isinstance(issue_cap, bool)
                or issue_cap < 1
            ):
                findings.append(
                    f"component '{label}': 'issue_cap' must be an integer >= 1, "
                    f"got {issue_cap!r}"
                )

        checks = component.get("checks")
        if checks is not None:
            findings.extend(_check_checks(checks, label, source))

    return findings


#: Keys that only mean something on a sensitive check.
_COMPANION_KEYS = ("report_fields", "allow_diagnosis", "allow_public_repo")


def _check_companion_keys(check: dict, component_label: str, index: int) -> list[str]:
    """Lint ``report_fields`` / ``allow_diagnosis`` / ``allow_public_repo``
    (FEAT-LOOP-2026-0269): each needs an effectively sensitive check
    (``sensitivity: security``, or a ``vulnerability`` check not set to ``none``);
    ``report_fields`` is a list of non-empty strings, the others booleans."""
    findings: list[str] = []
    where = f"component '{component_label}': checks[{index}]"
    for key in _COMPANION_KEYS:
        if key not in check:
            continue
        if not check_is_sensitive(check):
            findings.append(
                f"{where}: '{key}' requires a sensitive check — "
                f"'sensitivity: security', or a 'vulnerability' check that "
                f"does not set 'sensitivity: none'"
            )
        value = check[key]
        if key == "report_fields":
            if not isinstance(value, list) or not all(
                isinstance(item, str) and item.strip() for item in value
            ):
                findings.append(
                    f"{where}: 'report_fields' must be a list of non-empty "
                    f"strings, got {value!r}"
                )
        elif not isinstance(value, bool):
            findings.append(f"{where}: '{key}' must be true or false, got {value!r}")
    return findings


def _check_vulnerability(
    check: dict, component_label: str, index: int
) -> list[str]:
    """Field rules for one `vulnerability` check. `targets` is rejected by
    `_check_targets`."""
    where = f"component '{component_label}': checks[{index}]"
    findings: list[str] = []

    command = check.get("report_command")
    if not isinstance(command, str) or not command.strip():
        findings.append(
            f"{where}: 'vulnerability' check requires 'report_command' — a "
            f"non-empty string containing '{{version}}', got {command!r}"
        )
    elif "{version}" not in command:
        findings.append(
            f"{where}: 'report_command' {command!r} must contain '{{version}}'"
        )

    for key in ("version_window", "report_timeout", "kev_max_age"):
        if key not in check:
            continue
        value = check[key]
        try:
            if not isinstance(value, str):
                raise TypeError(value)
            parse_duration_seconds(value)
        except (TypeError, ValueError):
            findings.append(
                f"{where}: '{key}' value {value!r} is not a valid duration — "
                f"expected {DURATION_GRAMMAR}"
            )

    if "min_severity" in check:
        value = check["min_severity"]
        if not isinstance(value, str) or value.strip().lower() not in SEVERITY_ORDER:
            findings.append(
                f"{where}: 'min_severity' {value!r} must be one of "
                f"{', '.join(SEVERITY_ORDER)}"
            )

    if "include_unfixed" in check and not isinstance(check["include_unfixed"], bool):
        findings.append(
            f"{where}: 'include_unfixed' must be true or false, "
            f"got {check['include_unfixed']!r}"
        )

    if "kev_file" in check:
        value = check["kev_file"]
        if not isinstance(value, str) or not value.strip():
            findings.append(
                f"{where}: 'kev_file' must be a non-empty path string, got {value!r}"
            )
    if "kev_max_age" in check and "kev_file" not in check:
        findings.append(f"{where}: 'kev_max_age' requires 'kev_file' on the same check")
    return findings


def _check_checks(
    checks: object, component_label: str, source: str
) -> list[str]:
    findings: list[str] = []
    if not isinstance(checks, list):
        findings.append(f"component '{component_label}': 'checks' must be a list")
        return findings

    for index, check in enumerate(checks):
        if not isinstance(check, dict):
            findings.append(
                f"component '{component_label}': checks[{index}]: must be a mapping"
            )
            continue
        check_type = check.get("type")
        if check_type not in CHECK_TYPES:
            findings.append(
                f"component '{component_label}': checks[{index}]: unknown "
                f"check type {check_type!r} — must be one of "
                f"{sorted(CHECK_TYPES)}"
            )
            continue
        if "sensitivity" in check:
            sensitivity = check["sensitivity"]
            if not isinstance(sensitivity, str) or sensitivity not in SENSITIVITY_VALUES:
                findings.append(
                    f"component '{component_label}': checks[{index}]: unknown "
                    f"'sensitivity' {sensitivity!r} — must be one of "
                    f"{sorted(SENSITIVITY_VALUES)}"
                )
        findings.extend(_check_companion_keys(check, component_label, index))
        if check_type == "dlq":
            harvest_mode = check.get("harvest_mode")
            if harvest_mode not in HARVEST_MODE_VALUES:
                findings.append(
                    f"component '{component_label}': checks[{index}]: 'dlq' "
                    f"check has unknown 'harvest_mode' {harvest_mode!r} — "
                    f"must be one of {sorted(HARVEST_MODE_VALUES)}"
                )
            if check.get("targets") is None:
                findings.append(
                    f"component '{component_label}': checks[{index}]: 'dlq' "
                    f"check requires 'targets' — each target needs "
                    f"'subscription' and 'function'"
                )
        elif check_type == "queue-stalled":
            if check.get("targets") is None:
                findings.append(
                    f"component '{component_label}': checks[{index}]: "
                    f"'queue-stalled' check requires 'targets' — each target "
                    f"needs 'subscription' and 'function'"
                )
        elif check_type == "http-status-regression":
            findings.extend(_check_http_status_regression(check, component_label, index))
        elif check_type == "backlog-stalled":
            if check.get("targets") is None:
                findings.append(
                    f"component '{component_label}': checks[{index}]: "
                    f"'backlog-stalled' check requires 'targets' — each target "
                    f"needs 'name' and 'stall_after'"
                )
        elif check_type == "resource-pressure":
            findings.extend(
                _check_resource_pressure_keys(
                    check, f"{source}: component '{component_label}': checks[{index}]"
                )
            )
            if check.get("targets") is None:
                findings.append(
                    f"component '{component_label}': checks[{index}]: "
                    f"'resource-pressure' check requires 'targets' — each target "
                    f"needs 'namespace' and 'name'"
                )
        elif check_type == "dependency-regression":
            findings.extend(_check_dependency_regression(check, component_label, index))
        elif check_type == "memory-regression":
            findings.extend(_check_memory_regression(check, component_label, index))
        elif check_type == "vulnerability":
            findings.extend(_check_vulnerability(check, component_label, index))
        elif check_type == "invariant":
            for field in ("query", "fingerprint_by"):
                if not check.get(field):
                    findings.append(
                        f"component '{component_label}': checks[{index}]: "
                        f"'invariant' check missing '{field}'"
                    )

        findings.extend(
            _check_targets(
                check.get("targets"), check_type, component_label, index, source
            )
        )

    return findings


# Per check-type target coordinates: the fields a `targets[]` entry must
# carry. `error-logs` and `http-5xx` are absent from this map on purpose —
# they are role-name keyed and therefore genuinely component-scoped; see
# `_TARGETLESS_CHECK_TYPES` below.
_TARGET_REQUIRED_FIELDS = {
    "backlog-stalled": ("name", "stall_after"),
    "dlq": ("subscription", "function"),
    "heartbeat": ("name",),
    "queue-stalled": ("subscription", "function"),
    "resource-pressure": ("namespace", "name"),
}
DEPLOY_SIGNAL_KINDS = frozenset({"app-version"})


def _check_deploy_window(check: dict, prefix: str) -> list[str]:
    """The deploy-correlated block every deployment-windowed check type shares
    (`http-status-regression`, `dependency-regression`): a `deploy_signal`
    mapping with a known `kind`, and a `window_after_deploy` duration."""
    findings: list[str] = []

    signal = check.get("deploy_signal")
    if not isinstance(signal, dict) or not signal.get("kind"):
        findings.append(
            f"{prefix} requires 'deploy_signal' — a mapping with a 'kind'"
        )
    elif signal["kind"] not in DEPLOY_SIGNAL_KINDS:
        findings.append(
            f"{prefix} has unknown 'deploy_signal' kind {signal['kind']!r} — "
            f"must be one of {sorted(DEPLOY_SIGNAL_KINDS)}"
        )

    window = check.get("window_after_deploy")
    if window is None:
        findings.append(f"{prefix} requires 'window_after_deploy'")
    else:
        try:
            parse_duration_seconds(str(window))
        except ValueError:
            findings.append(
                f"{prefix} 'window_after_deploy' value {window!r} is not a "
                f"valid duration — expected {DURATION_GRAMMAR}"
            )
    return findings


def _check_http_status_regression(
    check: dict, component_label: str, check_index: int
) -> list[str]:
    """Field rules for one `http-status-regression` check (`targets` is
    rejected by `_check_targets`)."""
    where = f"component '{component_label}': checks[{check_index}]"
    prefix = f"{where}: 'http-status-regression' check"
    findings = _check_deploy_window(check, prefix)

    codes = check.get("codes")
    if codes is not None:
        if (
            not isinstance(codes, list)
            or not codes
            or not all(
                isinstance(c, int) and not isinstance(c, bool) and 400 <= c <= 499
                for c in codes
            )
        ):
            findings.append(
                f"{prefix} 'codes' must be a non-empty list of integers in 400–499"
            )
        elif len(set(codes)) != len(codes):
            findings.append(f"{prefix} 'codes' must not contain duplicates")
    return findings


def _check_dependency_regression(
    check: dict, component_label: str, check_index: int
) -> list[str]:
    """Field rules for one `dependency-regression` check (#3577): the shared
    deploy block, an optional `dependency_types` list (default: every type
    the component records) and an optional `min_failures` floor (default 5).
    `targets` is rejected by `_check_targets`."""
    where = f"component '{component_label}': checks[{check_index}]"
    prefix = f"{where}: 'dependency-regression' check"
    findings = _check_deploy_window(check, prefix)

    types = check.get("dependency_types")
    if types is not None:
        if (
            not isinstance(types, list)
            or not types
            or not all(isinstance(t, str) and t.strip() for t in types)
        ):
            findings.append(
                f"{prefix} 'dependency_types' must be a non-empty list of "
                f"dependency type names (e.g. [SQL]) — omit it for every type"
            )
        elif len({t.lower() for t in types}) != len(types):
            findings.append(f"{prefix} 'dependency_types' must not contain duplicates")

    min_failures = check.get("min_failures")
    if min_failures is not None and (
        not isinstance(min_failures, int)
        or isinstance(min_failures, bool)
        or min_failures < 1
    ):
        findings.append(
            f"{prefix} 'min_failures' must be an integer of at least 1, "
            f"got {min_failures!r}"
        )
    return findings


_MEMORY_BYTES_RE = re.compile(r"^\d+(Ki|Mi|Gi)$")


def _check_memory_regression(
    check: dict, component_label: str, check_index: int
) -> list[str]:
    """Field rules for one `memory-regression` check: the shared deploy block
    plus optional `at_age`, `ratio`, `min_delta` and `container`. `targets` is
    rejected by `_check_targets`."""
    where = f"component '{component_label}': checks[{check_index}]"
    prefix = f"{where}: 'memory-regression' check"
    findings = _check_deploy_window(check, prefix)

    window_seconds = None
    window = check.get("window_after_deploy")
    if window is not None:
        try:
            window_seconds = parse_duration_seconds(str(window))
        except ValueError:
            pass

    at_age = check.get("at_age")
    if at_age is not None:
        try:
            age_seconds = parse_duration_seconds(at_age)
        except ValueError:
            findings.append(
                f"{prefix} 'at_age' value {at_age!r} is not a valid duration — "
                f"expected {DURATION_GRAMMAR}"
            )
        else:
            if window_seconds is not None and age_seconds > window_seconds:
                findings.append(
                    f"{prefix} 'at_age' {at_age!r} is longer than "
                    f"'window_after_deploy' {window!r}"
                )

    ratio = check.get("ratio")
    if ratio is not None and (
        isinstance(ratio, bool)
        or not isinstance(ratio, (int, float))
        or not ratio > 1
    ):
        findings.append(f"{prefix} 'ratio' must be a number greater than 1, got {ratio!r}")

    delta = check.get("min_delta")
    if delta is not None:
        is_bytes = isinstance(delta, int) and not isinstance(delta, bool) and delta >= 0
        is_quantity = isinstance(delta, str) and _MEMORY_BYTES_RE.match(delta)
        if not (is_bytes or is_quantity):
            findings.append(
                f"{prefix} 'min_delta' must be a non-negative integer of bytes or "
                f"<integer>Ki|Mi|Gi, got {delta!r}"
            )

    container = check.get("container")
    if container is not None and (not isinstance(container, str) or not container.strip()):
        findings.append(f"{prefix} 'container' must be a non-empty string, got {container!r}")
    return findings


# Check types that must never carry `targets` at all.
_TARGETLESS_CHECK_TYPES = frozenset(
    {
        "dependency-regression",
        "error-logs",
        "http-5xx",
        "http-status-regression",
        "invariant",
        "memory-regression",
        "vulnerability",
    }
)


def _check_targets(
    targets: object,
    check_type: str,
    component_label: str,
    check_index: int,
    source: str,
) -> list[str]:
    """Validate an optional `checks[].targets` list.

    Structural only, per T01's scope: a target's required coordinates must
    be present, but coordinate *contents* are opaque — `timezone` and
    `invariant.query` are never parsed here. FEAT-2026-0040/T04 moved one
    line of that opacity: a `heartbeat` target's `cron` *field count* is now
    checked against its declared `dialect` (see `CRON_DIALECTS`), because a
    heartbeat check computing "should this have fired?" must interpret the
    expression's arity to do its job — the one coordinate whose contents a
    check type is required to interpret. `cron`'s field *values* stay
    opaque; only the field *count* is checked. `timezone` and
    `invariant.query` are untouched by this and remain fully opaque.
    `targets` itself is required for `dlq`, `queue-stalled` and
    `backlog-stalled` (enforced in
    `_check_checks`, since a missing key and an empty/malformed one are
    different findings). `error-logs`, `http-5xx`, and `invariant` must not
    carry `targets` at all; every other check type treats `targets` as
    optional.
    """
    if targets is None:
        return []

    where = f"component '{component_label}': checks[{check_index}]"

    if check_type in _TARGETLESS_CHECK_TYPES:
        return [f"{where}: '{check_type}' check must not carry 'targets'"]

    if not isinstance(targets, list):
        return [f"{where}: 'targets' must be a list"]

    if not targets:
        return [f"{where}: 'targets' must not be empty — omit the key for \"none\""]

    required_fields = _TARGET_REQUIRED_FIELDS.get(check_type, ())
    findings: list[str] = []
    for t_index, target in enumerate(targets):
        if not isinstance(target, dict):
            findings.append(
                f"{where}: targets[{t_index}]: must be a mapping"
            )
            continue
        for field in required_fields:
            if not target.get(field):
                findings.append(
                    f"{where}: targets[{t_index}]: '{check_type}' target "
                    f"missing '{field}'"
                )
        if check_type == "heartbeat":
            findings.extend(_check_cron_dialect(target, where, t_index))
            findings.extend(
                _check_heartbeat_keys(target, f"{source}: {where}", t_index)
            )
        if check_type == "resource-pressure":
            findings.extend(
                _check_resource_pressure_keys(
                    target, f"{source}: {where}: targets[{t_index}]"
                )
            )
        if check_type == "queue-stalled" and target.get("stall_after") is not None:
            try:
                parse_duration_seconds(str(target["stall_after"]))
            except ValueError:
                findings.append(
                    f"{where}: targets[{t_index}]: 'queue-stalled' target "
                    f"'stall_after' value {target['stall_after']!r} is not a "
                    f"valid duration — expected {DURATION_GRAMMAR}"
                )
        if check_type == "backlog-stalled":
            findings.extend(_check_backlog_durations(target, where, t_index))
    return findings


def _check_backlog_durations(target: dict, where: str, t_index: int) -> list[str]:
    """`stall_after` and the optional `silent_after` of one `backlog-stalled`
    target must parse with the shared duration grammar (#3576). A missing
    `stall_after` is already reported by the required-fields pass."""
    findings: list[str] = []
    for field in ("stall_after", "silent_after"):
        value = target.get(field)
        if value is None or (field == "stall_after" and not value):
            continue
        try:
            parse_duration_seconds(str(value), field)
        except ValueError:
            findings.append(
                f"{where}: targets[{t_index}]: 'backlog-stalled' target "
                f"'{field}' value {value!r} is not a valid duration — "
                f"expected {DURATION_GRAMMAR}"
            )
    return findings


def _check_resource_pressure_keys(node: dict, where: str) -> list[str]:
    """The optional `window`, `sustain`, `memory_ratio` and `max_restarts` of a
    `resource-pressure` check or one of its targets. *where* names the file and
    location."""
    prefix = f"{where}: 'resource-pressure'"
    findings: list[str] = []
    for field in ("window", "sustain"):
        value = node.get(field)
        if value is None:
            continue
        try:
            parse_duration_seconds(str(value), field)
        except ValueError:
            findings.append(
                f"{prefix} '{field}' value {value!r} is not a valid duration — "
                f"expected {DURATION_GRAMMAR}"
            )

    ratio = node.get("memory_ratio")
    if ratio is not None and (
        isinstance(ratio, bool)
        or not isinstance(ratio, (int, float))
        or not 0 < ratio <= 1
    ):
        findings.append(
            f"{prefix} 'memory_ratio' must be a number above 0 and at most 1, "
            f"got {ratio!r}"
        )

    limit = node.get("max_restarts")
    if limit is not None and (
        not isinstance(limit, int) or isinstance(limit, bool) or limit < 1
    ):
        findings.append(
            f"{prefix} 'max_restarts' must be an integer of at least 1, "
            f"got {limit!r}"
        )
    return findings


def _check_heartbeat_keys(target: dict, where: str, t_index: int) -> list[str]:
    """The optional `ingestion_lag`, `success_within` and
    `max_consecutive_failures` of one `heartbeat` target. *where* names the
    file, component and check."""
    prefix = f"{where}: targets[{t_index}]: 'heartbeat' target"
    findings: list[str] = []
    for field in ("ingestion_lag", "success_within"):
        value = target.get(field)
        if value is None:
            continue
        try:
            parse_duration_seconds(str(value), field)
        except ValueError:
            findings.append(
                f"{prefix} '{field}' value {value!r} is not a valid duration — "
                f"expected {DURATION_GRAMMAR}"
            )

    limit = target.get("max_consecutive_failures")
    if limit is not None and (
        not isinstance(limit, int) or isinstance(limit, bool) or limit < 0
    ):
        findings.append(
            f"{prefix} 'max_consecutive_failures' must be an integer of at "
            f"least 0, got {limit!r}"
        )
    return findings


def _check_cron_dialect(target: dict, where: str, t_index: int) -> list[str]:
    """Enforce the four cron-dialect rules on one `heartbeat` target.

    1. `cron` without `dialect` is a finding.
    2. `dialect` outside `CRON_DIALECTS` is a finding.
    3. Given a valid `dialect` and a `cron`, the expression's
       whitespace-separated field count must equal the dialect's arity.
    4. `dialect` without `cron` is a finding — a declared dialect for no
       expression means the expression was dropped, not that dialect means
       nothing.
    """
    cron = target.get("cron")
    dialect = target.get("dialect")
    findings: list[str] = []

    if cron and not dialect:
        findings.append(
            f"{where}: targets[{t_index}]: 'heartbeat' target carries 'cron' "
            f"but no 'dialect' — must be one of {sorted(CRON_DIALECTS)}"
        )
    elif dialect and not cron:
        findings.append(
            f"{where}: targets[{t_index}]: 'dialect' declared without 'cron' "
            f"— a dialect with no expression is not valid"
        )

    if dialect:
        if dialect not in CRON_DIALECTS:
            findings.append(
                f"{where}: targets[{t_index}]: 'dialect' has unknown value "
                f"{dialect!r} — must be one of {sorted(CRON_DIALECTS)}"
            )
        elif cron:
            arity = CRON_DIALECTS[dialect]
            field_count = len(str(cron).split())
            if field_count != arity:
                findings.append(
                    f"{where}: targets[{t_index}]: 'cron' expression has "
                    f"{field_count} field(s), dialect {dialect!r} requires "
                    f"{arity}"
                )

    return findings


def main() -> int:
    import argparse

    from specfuse.loop.build_provenance import warn_if_out_of_tree
    warn_if_out_of_tree()

    parser = argparse.ArgumentParser(
        description="Specfuse monitoring-schema linter.",
        usage="lint_monitoring.py [path/to/monitoring.yml]",
    )
    parser.add_argument(
        "path", nargs="?", default=None,
        help="Path to monitoring.yml (default .specfuse/monitoring.yml). "
             "An absent file is not an error.",
    )
    args = parser.parse_args()
    findings = validate_monitoring(args.path)
    if findings:
        print(f"FAIL — {len(findings)} finding(s):")
        for f in findings:
            print(f"  - {f}")
        return 1
    print("OK — monitoring config is structurally valid (or absent).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
