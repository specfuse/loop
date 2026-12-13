# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Heartbeat outcome findings (FEAT-LOOP-2026-0258, #3754): the outcome values
on the ``ScheduleHeartbeat`` event, read from the latest event per schedule.

Every row here comes from a stub transport; no test reaches Azure.
"""

from __future__ import annotations

import unittest
from dataclasses import dataclass, field
from datetime import datetime, timezone

from specfuse.monitor.fingerprint import fingerprint_artifact
from specfuse.monitor.providers import azure_app_insights as aai

_ENVIRONMENT = {"telemetry": {"provider": "app-insights"}}
_REFERENCE = datetime(2026, 7, 28, 10, 15, 0, tzinfo=timezone.utc)
_VALUES = ("consecutiveFailures", "lastSucceededAt", "lastFinishedAt", "lastStartedAt")


@dataclass
class StubTransport:
    rows: list
    queries: list = field(default_factory=list)

    def run_query(self, query):
        self.queries.append(query)
        return list(self.rows)


def _target(name="hourly-cache-warm", **extra):
    return {
        "name": name,
        "cron": "0 * * * *",
        "dialect": "standard-5",
        "timezone": "Etc/UTC",
        **extra,
    }


def _row(name="hourly-cache-warm", last="2026-07-28T10:00:00Z", **values):
    return {
        "name": name,
        "first_heartbeat": "2026-07-01T00:00:00Z",
        "last_heartbeat": last,
        **values,
    }


def _findings(rows, targets):
    adapter = aai.HeartbeatAdapter(
        component="acme-functions-host",
        environment=_ENVIRONMENT,
        transport=StubTransport(rows=rows),
        targets=targets,
        reference_time=_REFERENCE,
    )
    return list(adapter.fetch_failures())


def _identity(artifacts):
    return [(a.failure_class, a.failure_signature) for a in artifacts]


class NoOutcomeValuesTest(unittest.TestCase):
    def test_silent_and_healthy_targets_give_only_the_silent_finding(self):
        targets = [_target("silent-job"), _target("healthy-job")]
        for label, values in (
            ("absent", {}),
            ("empty", {key: "" for key in _VALUES}),
            ("null", {key: None for key in _VALUES}),
        ):
            with self.subTest(values=label):
                rows = [
                    _row("silent-job", last="2026-07-26T10:00:00Z", **values),
                    _row("healthy-job", **values),
                ]
                self.assertEqual(
                    _identity(_findings(rows, targets)),
                    [("silent-schedule", "heartbeat:silent-job")],
                )


class FailingScheduleTest(unittest.TestCase):
    def test_failures_at_default_threshold_file_one_finding(self):
        artifacts = _findings([_row(consecutiveFailures="2")], [_target()])
        self.assertEqual(
            _identity(artifacts),
            [("failing-schedule", "heartbeat:hourly-cache-warm")],
        )
        self.assertEqual(artifacts[0].target_coordinates["name"], "hourly-cache-warm")

    def test_failures_equal_to_the_threshold_file(self):
        artifacts = _findings(
            [_row(consecutiveFailures="3")], [_target(max_consecutive_failures=3)]
        )
        self.assertEqual(len(artifacts), 1)

    def test_threshold_above_the_count_files_nothing(self):
        self.assertEqual(
            _findings(
                [_row(consecutiveFailures="2")], [_target(max_consecutive_failures=3)]
            ),
            [],
        )

    def test_zero_threshold_turns_the_finding_off(self):
        self.assertEqual(
            _findings(
                [_row(consecutiveFailures="2")], [_target(max_consecutive_failures=0)]
            ),
            [],
        )

    def test_unknown_count_files_nothing(self):
        for label, row in (
            ("empty", _row(consecutiveFailures="")),
            ("missing", _row()),
            ("unparseable", _row(consecutiveFailures="abc")),
            ("zero", _row(consecutiveFailures="0")),
        ):
            with self.subTest(value=label):
                self.assertEqual(_findings([row], [_target()]), [])

    def test_cron_less_target_is_still_judged(self):
        artifacts = _findings(
            [_row(consecutiveFailures="1")], [{"name": "hourly-cache-warm"}]
        )
        self.assertEqual([a.failure_class for a in artifacts], ["failing-schedule"])

    def test_context_carries_values_event_time_thresholds_and_lag(self):
        row = _row(
            consecutiveFailures="2",
            lastSucceededAt="2026-07-27T10:00:00Z",
            lastFinishedAt="2026-07-28T09:00:05Z",
            lastStartedAt="",
        )
        context = _findings([row], [_target()])[0].context
        text = "\n".join(context.values())
        for expected in (
            "consecutiveFailures: 2",
            "lastSucceededAt: 2026-07-27T10:00:00Z",
            "lastFinishedAt: 2026-07-28T09:00:05Z",
            "lastStartedAt: (empty)",
            "2026-07-28T10:00:00Z",
            "max_consecutive_failures: 1",
            "lag the job by one tick",
        ):
            with self.subTest(expected=expected):
                self.assertIn(expected, text)

    def test_failing_and_silent_targets_fingerprint_apart(self):
        artifacts = _findings(
            [
                _row("failing-job", consecutiveFailures="2"),
                _row("silent-job", last="2026-07-26T10:00:00Z"),
            ],
            [_target("failing-job"), _target("silent-job")],
        )
        self.assertEqual(
            sorted(a.failure_class for a in artifacts),
            ["failing-schedule", "silent-schedule"],
        )
        self.assertNotEqual(*[fingerprint_artifact(a) for a in artifacts])

    def test_failing_and_silent_on_one_target_fingerprint_apart(self):
        artifacts = _findings(
            [_row(last="2026-07-26T10:00:00Z", consecutiveFailures="2")], [_target()]
        )
        self.assertEqual(len(artifacts), 2)
        self.assertNotEqual(*[fingerprint_artifact(a) for a in artifacts])


class HeartbeatQueryTest(unittest.TestCase):
    def test_one_query_reads_the_latest_event_and_projects_the_values(self):
        transport = StubTransport(rows=[])
        adapter = aai.HeartbeatAdapter(
            component="acme-functions-host",
            environment=_ENVIRONMENT,
            transport=transport,
            targets=[_target()],
            reference_time=_REFERENCE,
        )
        list(adapter.fetch_failures())
        self.assertEqual(len(transport.queries), 1)
        query = transport.queries[0]
        self.assertIn("arg_max(TimeGenerated, Properties)", query)
        self.assertIn("first_heartbeat = min(TimeGenerated)", query)
        self.assertIn("last_heartbeat = max(TimeGenerated)", query)
        for key in _VALUES:
            with self.subTest(value=key):
                self.assertIn(f"{key} = tostring(Properties.{key})", query)


if __name__ == "__main__":
    unittest.main()
