#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3980: one failing operation files one `error-logs` finding, not several.

A Functions host logs its own wrapper exception around the handler's
exception, and a layered client can log one failure once per exception type,
all with the same message. Each `AppExceptions` row became its own finding,
so one failure filed two or three issues. Within one non-empty operation id,
rows now merge only when one row's normalized message equals or contains
another's: the contained (inner) message survives, and among identical
messages the earliest row survives. Surviving findings keep the fingerprint
they had before, so no open issue is stranded.
"""

from __future__ import annotations

import unittest

from specfuse.monitor.fingerprint import fingerprint_artifact
from specfuse.monitor.providers.azure_app_insights import ErrorLogsAdapter

_HANDLER_MESSAGE = "AcmeJobHandler exceeded its 60s deadline."
_WRAPPER_MESSAGE = (
    "Result: Cancelled Type: System.TimeoutException Exception: "
    "AcmeJobHandler exceeded its 60s deadline."
)
_WRAPPER_TYPE = "Microsoft.Azure.WebJobs.Script.Workers.Rpc.RpcException"
_LOGIN_MESSAGE = "Login failed for user 'acme-widget'."


class _Transport:
    def __init__(self, rows):
        self._rows = rows

    def run_query(self, query):
        return list(self._rows)


def _row(exception_type, message, operation_id, timestamp="2026-12-01T00:00:00Z"):
    return {"type": exception_type, "outerMessage": message,
            "operation_Id": operation_id, "timestamp": timestamp}


def _failures(*rows):
    adapter = ErrorLogsAdapter(
        component="acme-widget-jobs",
        environment={"telemetry": {"provider": "app-insights"}},
        transport=_Transport(rows),
    )
    return list(adapter.fetch_failures())


class OperationCollapseTest(unittest.TestCase):
    def test_a_wrapper_and_its_handler_exception_file_one_finding(self):
        failures = _failures(
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, "op1"),
        )

        self.assertEqual(len(failures), 1)
        self.assertEqual(failures[0].failure_class, "System.TimeoutException")

    def test_the_wrapper_row_first_still_keeps_the_handler_exception(self):
        failures = _failures(
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, "op1"),
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
        )

        self.assertEqual([f.failure_class for f in failures], ["System.TimeoutException"])

    def test_the_surviving_fingerprint_is_the_one_the_row_had_alone(self):
        (alone,) = _failures(_row("System.TimeoutException", _HANDLER_MESSAGE, "op1"))
        (merged,) = _failures(
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, "op1"),
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
        )

        self.assertEqual(fingerprint_artifact(merged), fingerprint_artifact(alone))

    def test_identical_messages_keep_the_earliest_row(self):
        failures = _failures(
            _row("System.ComponentModel.Win32Exception", _LOGIN_MESSAGE, "op1",
                 "2026-12-01T00:00:02Z"),
            _row("Microsoft.Data.SqlClient.SqlException", _LOGIN_MESSAGE, "op1",
                 "2026-12-01T00:00:00Z"),
            _row("System.Net.Sockets.SocketException", _LOGIN_MESSAGE, "op1",
                 "2026-12-01T00:00:01Z"),
        )

        self.assertEqual([f.failure_class for f in failures],
                         ["Microsoft.Data.SqlClient.SqlException"])

    def test_the_merged_types_are_named_in_the_finding(self):
        (failure,) = _failures(
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, "op1"),
        )

        self.assertEqual(failure.context.get("Also logged as"), _WRAPPER_TYPE)

    def test_different_messages_in_one_operation_both_file(self):
        failures = _failures(
            _row("System.InvalidOperationException", "Order total is negative.", "op1"),
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
        )

        self.assertEqual(len(failures), 2)

    def test_empty_operation_ids_never_merge(self):
        failures = _failures(
            _row("System.TimeoutException", _HANDLER_MESSAGE, ""),
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, ""),
            _row("System.TimeoutException", _HANDLER_MESSAGE, None),
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, None),
        )

        self.assertEqual(len(failures), 4)

    def test_rows_of_different_operations_never_merge(self):
        failures = _failures(
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
            _row(_WRAPPER_TYPE, _WRAPPER_MESSAGE, "op2"),
        )

        self.assertEqual(len(failures), 2)

    def test_an_empty_message_absorbs_nothing(self):
        failures = _failures(
            _row("System.NullReferenceException", "", "op1"),
            _row("System.TimeoutException", _HANDLER_MESSAGE, "op1"),
        )

        self.assertEqual(len(failures), 2)


if __name__ == "__main__":
    unittest.main()
