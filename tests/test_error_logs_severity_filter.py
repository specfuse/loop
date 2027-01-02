#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3976: `error-logs` reads only Error and Critical exceptions.

OpenTelemetry and `ILogger` put every log call that carries an exception in
`AppExceptions`, whatever its level, so an expected 4xx business error logged
at Warning became an `error-logs` finding. The query now keeps a row only when
its `SeverityLevel` is Error (3) or Critical (4), or is not set at all (an SDK
that reports no level is not assumed to mean Warning).
"""

from __future__ import annotations

import re
import unittest
from datetime import datetime, timezone

from specfuse.monitor.providers import azure_app_insights as aai
from specfuse.monitor.providers.azure_app_insights import ErrorLogsAdapter

_CLAUSE = "| where isnull(SeverityLevel) or SeverityLevel >= 3 "

_WARNING, _ERROR, _CRITICAL = 2, 3, 4


class _SeverityAwareTransport:
    """Applies the query's own severity clause to its rows, the one part of
    the KQL this test is about; with no clause every row comes back, as
    Application Insights would return them."""

    def __init__(self, rows):
        self._rows = rows
        self.queries = []

    def run_query(self, query):
        self.queries.append(query)
        floor = re.search(r"SeverityLevel >= (\d)", query)
        if floor is None:
            return list(self._rows)
        keep_unset = "isnull(SeverityLevel)" in query
        threshold = int(floor.group(1))
        return [
            row for row in self._rows
            if (row["SeverityLevel"] is None and keep_unset)
            or (row["SeverityLevel"] is not None and row["SeverityLevel"] >= threshold)
        ]


def _row(severity, message):
    return {"type": "System.InvalidOperationException", "outerMessage": message,
            "timestamp": "2026-12-01T00:00:00Z", "SeverityLevel": severity}


def _failures(*rows):
    adapter = ErrorLogsAdapter(
        component="acme-widget-api",
        environment={"telemetry": {"provider": "app-insights"}},
        transport=_SeverityAwareTransport(rows),
    )
    return list(adapter.fetch_failures())


class ErrorLogsSeverityClauseTest(unittest.TestCase):
    def test_the_query_filters_app_exceptions_by_severity(self):
        query = aai._error_logs_query("acme-widget-api")

        self.assertIn(_CLAUSE, query)

    def test_the_clause_sits_on_app_exceptions_not_the_joined_requests(self):
        query = aai._error_logs_query("acme-widget-api")

        exceptions_part, _, _ = query.partition("| join kind=leftouter (")
        self.assertIn(_CLAUSE, exceptions_part)

    def test_the_clause_is_kept_inside_a_harvest_window(self):
        since = datetime(2026, 12, 1, tzinfo=timezone.utc)
        until = datetime(2026, 12, 2, tzinfo=timezone.utc)

        query = aai._error_logs_query("acme-widget-api", since, until)

        exceptions_part, _, _ = query.partition("| join kind=leftouter (")
        self.assertIn(_CLAUSE, exceptions_part)


class ErrorLogsSeverityFindingsTest(unittest.TestCase):
    def test_an_exception_logged_at_warning_files_no_finding(self):
        failures = _failures(_row(_WARNING, "Widget 42 not found"))

        self.assertEqual(failures, [])

    def test_an_exception_logged_at_error_still_files_one(self):
        (failure,) = _failures(_row(_ERROR, "Widget store unreachable"))

        self.assertEqual(failure.check_type, "error-logs")
        self.assertEqual(failure.observed_text, "Widget store unreachable")

    def test_critical_and_unset_levels_still_file_findings(self):
        failures = _failures(
            _row(_CRITICAL, "Widget store corrupted"),
            _row(None, "Uncaught TypeError"),
            _row(_WARNING, "Widget 42 already exists"),
        )

        self.assertEqual(
            sorted(f.observed_text for f in failures),
            ["Uncaught TypeError", "Widget store corrupted"],
        )


if __name__ == "__main__":
    unittest.main()
