#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3697: a JSON error payload's `error` field is the error-logs failure class.

A Flutter web app reports browser errors to App Insights as a `window.onerror`
payload serialized as JSON, and that whole blob arrives as the exception type.
It became the failure class, so the issue title (capped since #3689) and the
signature carried the payload's line, column and URL instead of the error.
"""

from __future__ import annotations

import json
import unittest

from specfuse.monitor.providers.azure_app_insights import ErrorLogsAdapter

_PAYLOAD = {"message": "", "url": "https://example.com/main.dart.js",
            "lineNumber": 7541, "columnNumber": 12, "error": "TypeError: x is null"}


class _Transport:
    def __init__(self, rows):
        self._rows = rows

    def run_query(self, query):
        return list(self._rows)


def _artifacts(*types):
    rows = [{"type": t, "outerMessage": "", "timestamp": "2026-12-01T00:00:00Z"}
            for t in types]
    adapter = ErrorLogsAdapter(
        component="acme-web",
        environment={"telemetry": {"provider": "app-insights"}},
        transport=_Transport(rows),
    )
    return list(adapter.fetch_failures())


class JsonFailureClassTest(unittest.TestCase):
    def test_the_error_field_is_the_failure_class(self):
        (artifact,) = _artifacts(json.dumps(_PAYLOAD))

        self.assertEqual(artifact.failure_class, "TypeError: x is null")
        self.assertTrue(artifact.failure_signature.startswith("TypeError: x is null:"))

    def test_the_message_field_is_used_when_there_is_no_error(self):
        payload = dict(_PAYLOAD, error="", message="Uncaught RangeError")
        (artifact,) = _artifacts(json.dumps(payload))

        self.assertEqual(artifact.failure_class, "Uncaught RangeError")

    def test_line_and_url_no_longer_split_one_error(self):
        first, second = _artifacts(
            json.dumps(_PAYLOAD),
            json.dumps(dict(_PAYLOAD, lineNumber=9120, url="https://example.com/b.js")),
        )

        self.assertEqual(first.failure_signature, second.failure_signature)

    def test_a_plain_exception_type_is_unchanged(self):
        (artifact,) = _artifacts("System.InvalidOperationException")

        self.assertEqual(artifact.failure_class, "System.InvalidOperationException")

    def test_json_without_a_usable_field_is_unchanged(self):
        blob = json.dumps({"message": "", "lineNumber": 7})
        not_an_object = json.dumps(["TypeError"])

        self.assertEqual(_artifacts(blob)[0].failure_class, blob)
        self.assertEqual(_artifacts(not_an_object)[0].failure_class, not_an_object)


if __name__ == "__main__":
    unittest.main()
