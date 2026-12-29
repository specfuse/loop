# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""The neutral failure artifact the harvester's core reasons about.

No provider type is reachable from this module (FEAT-2026-0040/T01 criterion
3) and no firing-time computation lives here (criterion 9) — both are gate
2's concern, once real adapters exist to need them.

0069 separated two axes: ``component`` is the unit of deployment and
attribution, ``targets`` is the unit of failure-artifact enumeration. A
``FailureArtifact`` therefore carries both — the component it belongs to,
and, when it came from a target, that target's coordinates — so T02 can
fingerprint on the coordinates the binding constraint requires.
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Mapping, Optional

# Which coordinate keys a target-derived artifact carries, per check type.
# Mirrors the shape of the monitoring schema's own per-check-type target
# requirements without importing from lint_monitoring.py — that module is
# gate 2's, and this WU only reads its shape (see the WU's "do not touch").
_TARGET_COORDINATE_FIELDS: Mapping[str, tuple[str, ...]] = {
    "backlog-stalled": ("name",),
    "dlq": ("subscription", "function"),
    "heartbeat": ("name",),
    "queue-stalled": ("subscription", "function"),
    "resource-pressure": ("namespace", "name"),
}

# Check types that must never carry target coordinates — 0069 rejected
# `targets` on these, so `fingerprint_by` stays their single enumeration key.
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


@dataclass(frozen=True)
class FailureArtifact:
    """A single observed failure, stripped of any provider-specific shape.

    ``target_coordinates`` is populated only for artifacts derived from a
    monitoring target (``dlq``, ``heartbeat``, ``queue-stalled``, ...); it is
    ``None`` for check types that enumerate on something other than a
    target, such as ``invariant``.
    """

    component: str
    check_type: str
    failure_class: str
    failure_signature: str
    observed_text: str
    target_coordinates: Optional[Mapping[str, str]] = None
    # Carried by ``dlq`` artifacts only; deliberately not part of the
    # fingerprint, so one issue covers a failure kind, not each message.
    message_id: Optional[str] = None
    # Diagnostic context (FEAT-2026-0204 decision 9): ordered section label ->
    # text, the row's own timestamp, and the instance that emitted it. None of
    # the three is part of the fingerprint.
    context: Optional[Mapping[str, str]] = None
    observed_at: Optional[str] = None
    instance: Optional[str] = None
    # Stamped by ``cli.run_cycle`` from the check that produced the artifact
    # (FEAT-LOOP-2026-0269): ``sensitivity`` is the check's ``sensitivity:``
    # value, ``check_index`` its position in the component's ``checks`` list.
    # Neither is part of the fingerprint.
    sensitivity: Optional[str] = None
    check_index: Optional[int] = None
    # Also stamped from the sensitive check: the context keys its issue may
    # carry (``report_fields``) and whether a public repository is accepted
    # (``allow_public_repo``). Not part of the fingerprint.
    report_fields: Optional[tuple] = None
    allow_public_repo: bool = False
    # The advisory is listed in CISA's KEV catalog (FEAT-LOOP-2026-0270). Not
    # part of the fingerprint.
    known_exploited: bool = False

    @classmethod
    def from_target(
        cls,
        *,
        component: str,
        check_type: str,
        target: Mapping[str, str],
        failure_class: str,
        failure_signature: str,
        observed_text: str,
        message_id: Optional[str] = None,
    ) -> "FailureArtifact":
        """Build an artifact from a monitoring target, extracting only the
        coordinate keys that check type is defined to carry."""
        if check_type in _TARGETLESS_CHECK_TYPES:
            raise ValueError(
                f"check type {check_type!r} does not carry target coordinates"
            )
        fields = _TARGET_COORDINATE_FIELDS.get(check_type, ())
        coordinates = MappingProxyType(
            {field: target[field] for field in fields if field in target}
        )
        return cls(
            component=component,
            check_type=check_type,
            failure_class=failure_class,
            failure_signature=failure_signature,
            observed_text=observed_text,
            target_coordinates=coordinates or None,
            message_id=message_id if check_type == "dlq" else None,
        )
