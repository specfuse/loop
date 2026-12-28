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

from typing import Optional

#: The only value of a check's optional ``sensitivity:`` key.
SECURITY = "security"

#: Every value ``sensitivity:`` may take (lint names this set).
SENSITIVITY_VALUES = (SECURITY,)

#: Hidden marker a sensitive finding's issue body carries.
SENSITIVITY_MARKER = f"<!-- specfuse:finding-sensitivity={SECURITY} -->"

#: Label added to a sensitive finding's issue, besides the usual ones.
SECURITY_LABEL = "security"


def is_security_sensitive(body: Optional[str]) -> bool:
    """True iff an issue body carries the sensitivity marker. Never raises."""
    return isinstance(body, str) and SENSITIVITY_MARKER in body


def check_is_sensitive(check: object) -> bool:
    """True iff a ``checks[]`` mapping sets ``sensitivity: security``."""
    return isinstance(check, dict) and check.get("sensitivity") == SECURITY
