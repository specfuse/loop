# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Per-check ``sensitivity: security`` (FEAT-LOOP-2026-0269).

One home for the value, the issue-body marker and the label that mark a
finding as security-sensitive, so ``issues.py``, ``cli.py``, ``autofix_run.py``
and the lint module share one spelling. The marker, not the label, is the
authority downstream code reads from an issue body, as the finding marker
already is.
"""

from __future__ import annotations

import re
from typing import Any, Optional

#: The only value of a check's optional ``sensitivity:`` key.
SECURITY = "security"

#: ``sensitivity: none`` switches a ``vulnerability`` check's sensitive default off.
NONE = "none"

#: Every value ``sensitivity:`` may take (lint names this set).
SENSITIVITY_VALUES = (SECURITY, NONE)

#: ``report_fields`` a sensitive ``vulnerability`` check shows when it sets none.
DEFAULT_VULNERABILITY_REPORT_FIELDS = ("Cause", "Known exploited")

#: Hidden marker a sensitive finding's issue body carries.
SENSITIVITY_MARKER = f"<!-- specfuse:finding-sensitivity={SECURITY} -->"

#: Reason string a refused fix path reports.
REASON_SECURITY_SENSITIVE = "security_sensitive"

#: Label added to a sensitive finding's issue, besides the usual ones.
SECURITY_LABEL = "security"


def is_security_sensitive(body: Optional[str]) -> bool:
    """True iff an issue body carries the sensitivity marker. Never raises."""
    return isinstance(body, str) and SENSITIVITY_MARKER in body


def check_is_sensitive(check: object) -> bool:
    """True iff a ``checks[]`` mapping is sensitive: it sets ``sensitivity:
    security``, or it is a ``vulnerability`` check without the key
    (FEAT-LOOP-2026-0270 decision 10)."""
    if not isinstance(check, dict):
        return False
    if check.get("type") == "vulnerability":
        # Only the exact string ``none`` opts out; the lint is not relied on.
        value = check.get("sensitivity")
        return not (isinstance(value, str) and value == NONE)
    return check.get("sensitivity") == SECURITY


_COMPONENT_LINE = re.compile(r"^\*\*Component:\*\* (.+?)\s*$", re.M)
_CHECK_TYPE_LINE = re.compile(r"^\*\*Check type:\*\* (.+?)\s*$", re.M)


def finding_identity(body: Optional[str]) -> tuple[Optional[str], Optional[str]]:
    """``(component, check type)`` read from a finding body's
    ``**Component:**`` and ``**Check type:**`` lines; ``None`` for an absent
    line or a non-string body. Never raises."""
    if not isinstance(body, str):
        return None, None
    component = _COMPONENT_LINE.search(body)
    check_type = _CHECK_TYPE_LINE.search(body)
    return (
        component.group(1) if component else None,
        check_type.group(1) if check_type else None,
    )


def matching_checks(
    monitoring_config: Any, component: Optional[str], check_type: Optional[str]
) -> list[tuple[int, dict]]:
    """``(index, check)`` for every ``checks[]`` entry of ``component`` whose
    ``type`` is ``check_type``, in config order. Empty on any config shape it
    cannot read. ``monitoring_config`` is the parsed file (``components:`` list)."""
    if not component or not check_type or not isinstance(monitoring_config, dict):
        return []
    components = monitoring_config.get("components")
    if not isinstance(components, list):
        return []
    found: list[tuple[int, dict]] = []
    for entry in components:
        if not isinstance(entry, dict) or entry.get("name") != component:
            continue
        checks = entry.get("checks")
        if not isinstance(checks, list):
            continue
        for index, check in enumerate(checks):
            if isinstance(check, dict) and check.get("type") == check_type:
                found.append((index, check))
    return found


def sensitive_checks(
    monitoring_config: Any, component: Optional[str], check_type: Optional[str]
) -> list[int]:
    """Indexes of the matching checks that set ``sensitivity: security``."""
    return [
        index for index, check in matching_checks(monitoring_config, component, check_type)
        if check_is_sensitive(check)
    ]


def resolve_finding_sensitivity(
    body: Optional[str],
    monitoring_config: Any,
    component: Optional[str] = None,
) -> tuple[bool, Optional[list[int]]]:
    """Is the finding behind ``body`` security-sensitive, and which checks?

    Sensitive when the body carries the marker, or when any check matching the
    body's component and check type is sensitive in ``monitoring_config``
    (``component`` is the fallback when the body has no ``**Component:**``
    line). An unreadable config or body resolves to sensitive only when the
    marker is present; a finding with neither is not sensitive. Returns
    ``(sensitive, indexes)``; ``indexes`` lists the matching sensitive checks
    (``[]`` when only the marker says so). Never raises.
    """
    marker = is_security_sensitive(body)
    try:
        body_component, check_type = finding_identity(body)
        indexes = sensitive_checks(monitoring_config, body_component or component, check_type)
    except Exception:  # noqa: BLE001 - a fail-open resolver is worse than none
        indexes = []
    return (marker or bool(indexes)), indexes


def finding_is_sensitive(
    body: Optional[str], monitoring_config: Any, component: Optional[str] = None
) -> bool:
    """``resolve_finding_sensitivity(...)[0]``."""
    return resolve_finding_sensitivity(body, monitoring_config, component)[0]


def diagnosis_allowed(
    body: Optional[str],
    monitoring_config: Any,
    component: Optional[str] = None,
) -> bool:
    """May a sensitive finding be diagnosed automatically? True only when at
    least one matching check is sensitive and every matching sensitive check
    sets ``allow_diagnosis: true`` (a YAML boolean, not the string). A finding
    that is sensitive by marker alone has no check to grant permission, so it
    is not allowed. Never raises."""
    try:
        body_component, check_type = finding_identity(body)
        checks = [
            check for _, check in matching_checks(
                monitoring_config, body_component or component, check_type)
            if check_is_sensitive(check)
        ]
    except Exception:  # noqa: BLE001
        return False
    return bool(checks) and all(check.get("allow_diagnosis") is True for check in checks)


def refusal_line(
    issue_number: int,
    body: Optional[str],
    indexes: Optional[list[int]],
    *,
    what: str = "autofix",
) -> str:
    """One operator-facing line naming the issue, the check and the reason."""
    _, check_type = finding_identity(body)
    if indexes:
        where = ", ".join(f"checks[{i}]" for i in indexes)
    else:
        where = f"check type {check_type}" if check_type else "its check"
    return f"finding #{issue_number} ({where}): {what} skipped — {REASON_SECURITY_SENSITIVE}"
