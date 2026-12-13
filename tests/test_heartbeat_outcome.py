# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Heartbeat outcome findings (FEAT-LOOP-2026-0258, #3754): the outcome values
on the ``ScheduleHeartbeat`` event, read from the latest event per schedule.

Every row here comes from a stub transport; no test reaches Azure.
"""

from __future__ import annotations

import unittest
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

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


def _findings(rows, targets, reference=_REFERENCE):
    adapter = aai.HeartbeatAdapter(
        component="acme-functions-host",
        environment=_ENVIRONMENT,
        transport=StubTransport(rows=rows),
        targets=targets,
        reference_time=reference,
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
            "lastStartedAt: unknown",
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


def _at(clock, day=28):
    return f"2026-07-{day}T{clock}:00Z"


# Late enough that a heartbeat logged at 11:00 or 11:30 is not itself silent.
_LATE_REFERENCE = datetime(2026, 7, 28, 11, 45, 0, tzinfo=timezone.utc)


def _outcome_findings(event, targets=None, **values):
    return _findings(
        [_row(last=event, **values)], targets or [_target()], _LATE_REFERENCE
    )


class StuckTickTest(unittest.TestCase):
    def test_unfinished_tick_with_a_firing_since_files_one_finding(self):
        for label, finished in (
            ("finished before the start", _at("09:05")),
            ("never finished", ""),
        ):
            with self.subTest(finished=label):
                artifacts = _outcome_findings(
                    _at("11:00"),
                    lastStartedAt=_at("10:00"),
                    lastFinishedAt=finished,
                )
                self.assertEqual(
                    _identity(artifacts),
                    [("stuck-tick", "heartbeat:hourly-cache-warm")],
                )

    def test_no_expected_firing_since_the_start_files_nothing(self):
        # The monitor's clock is past 11:00; only the event's time counts.
        artifacts = _outcome_findings(
            _at("10:30"),
            lastStartedAt=_at("10:00"),
            lastFinishedAt=_at("09:05"),
        )
        self.assertEqual([a.failure_class for a in artifacts], ["silent-schedule"])

    def test_finished_after_the_start_files_nothing(self):
        self.assertEqual(
            _outcome_findings(
                _at("11:00"),
                lastStartedAt=_at("10:00"),
                lastFinishedAt=_at("10:20"),
            ),
            [],
        )

    def test_finished_at_the_start_instant_counts_as_finished(self):
        # #3759: a tick whose finish equals its start finished; it is not stuck.
        self.assertEqual(
            _outcome_findings(
                _at("11:00"),
                lastStartedAt=_at("10:00"),
                lastFinishedAt=_at("10:00"),
            ),
            [],
        )

    def test_unknown_or_unparseable_time_files_nothing(self):
        for label, started, finished in (
            ("unparseable start", "soon", _at("09:05")),
            ("empty start", "", _at("09:05")),
            ("unparseable finish", _at("10:00"), "soon"),
        ):
            with self.subTest(value=label):
                self.assertEqual(
                    _outcome_findings(
                        _at("11:00"),
                        lastStartedAt=started,
                        lastFinishedAt=finished,
                    ),
                    [],
                )

    def test_seven_digit_fractions_are_read(self):
        artifacts = _outcome_findings(
            _at("11:00"),
            lastStartedAt="2026-07-28T10:00:00.1234567Z",
            lastFinishedAt="2026-07-28T09:00:05.7654321+00:00",
        )
        self.assertEqual([a.failure_class for a in artifacts], ["stuck-tick"])

    def test_expected_firing_follows_the_dialect_and_timezone(self):
        # Noon in Paris is 10:00 UTC in July.
        target = _target(
            cron="0 0 12 * * *", dialect="seconds-first-6", timezone="Europe/Paris"
        )
        artifacts = _outcome_findings(
            _at("11:30"), [target], lastStartedAt=_at("09:30"), lastFinishedAt=""
        )
        self.assertEqual([a.failure_class for a in artifacts], ["stuck-tick"])

    def test_target_without_cron_is_not_evaluated(self):
        self.assertEqual(
            _outcome_findings(
                _at("11:00"),
                [{"name": "hourly-cache-warm"}],
                lastStartedAt=_at("10:00"),
                lastFinishedAt="",
            ),
            [],
        )


class NoRecentSuccessTest(unittest.TestCase):
    def test_without_success_within_an_old_success_files_nothing(self):
        self.assertEqual(
            _outcome_findings(_at("11:00"), lastSucceededAt=_at("11:00", day=1)), []
        )

    def test_success_older_than_the_window_files_one_finding(self):
        artifacts = _outcome_findings(
            _at("11:00"),
            [_target(success_within="6h")],
            lastSucceededAt=_at("04:00"),
        )
        self.assertEqual(
            _identity(artifacts),
            [("no-recent-success", "heartbeat:hourly-cache-warm")],
        )

    def test_success_exactly_the_window_old_files_nothing(self):
        # #3760: "older than success_within" is strict; exactly 6h old is not older.
        self.assertEqual(
            _outcome_findings(
                _at("11:00"),
                [_target(success_within="6h")],
                lastSucceededAt=_at("05:00"),
            ),
            [],
        )

    def test_success_inside_the_window_or_unknown_files_nothing(self):
        for label, succeeded in (
            ("five hours", _at("06:00")),
            ("empty", ""),
            ("unparseable", "yesterday"),
        ):
            with self.subTest(value=label):
                self.assertEqual(
                    _outcome_findings(
                        _at("11:00"),
                        [_target(success_within="6h")],
                        lastSucceededAt=succeeded,
                    ),
                    [],
                )


def _all_outcomes(target):
    """One row that trips all three outcome conditions, logged long enough
    ago that the schedule is also silent."""
    return _findings(
        [
            _row(
                last=_at("08:00"),
                consecutiveFailures="2",
                lastSucceededAt=_at("00:00", day=27),
                lastStartedAt=_at("07:00"),
                lastFinishedAt="",
            )
        ],
        [target],
        _LATE_REFERENCE,
    )


class OutcomeContextTest(unittest.TestCase):
    def _outcomes(self, target):
        return [
            a for a in _all_outcomes(target) if a.failure_class != "silent-schedule"
        ]

    def test_all_classes_on_one_target_fingerprint_apart(self):
        artifacts = _all_outcomes(_target(success_within="6h"))
        self.assertEqual(
            sorted(a.failure_class for a in artifacts),
            [
                "failing-schedule",
                "no-recent-success",
                "silent-schedule",
                "stuck-tick",
            ],
        )
        self.assertEqual(len({fingerprint_artifact(a) for a in artifacts}), 4)

    def test_each_finding_carries_values_time_thresholds_and_lag(self):
        artifacts = self._outcomes(
            _target(success_within="6h", max_consecutive_failures=2)
        )
        self.assertEqual(len(artifacts), 3)
        for artifact in artifacts:
            text = "\n".join(artifact.context.values())
            for expected in (
                "consecutiveFailures: 2",
                f"lastSucceededAt: {_at('00:00', day=27)}",
                "lastFinishedAt: unknown",
                f"lastStartedAt: {_at('07:00')}",
                _at("08:00"),
                "max_consecutive_failures: 2",
                "success_within: 6h",
                "lag the job by one tick",
            ):
                with self.subTest(finding=artifact.failure_class, expected=expected):
                    self.assertIn(expected, text)
            self.assertNotIn("severity", text.lower())

    def test_unset_thresholds_show_their_defaults(self):
        for artifact in self._outcomes(_target()):
            with self.subTest(finding=artifact.failure_class):
                thresholds = artifact.context["Thresholds"]
                self.assertIn("max_consecutive_failures: 1", thresholds)
                self.assertIn("success_within: not set", thresholds)


class IngestionLagTest(unittest.TestCase):
    """The 10:00 firing was missed; the 09:00 one was reported."""

    def _missed(self, age, **extra):
        firing = datetime(2026, 7, 28, 10, 0, 0, tzinfo=timezone.utc)
        return _identity(
            _findings(
                [_row(last=_at("09:00"))], [_target(**extra)], firing + age
            )
        )

    def test_declared_lag_judges_a_firing_once_it_has_passed(self):
        self.assertEqual(
            self._missed(timedelta(seconds=61), ingestion_lag="1m"),
            [("silent-schedule", "heartbeat:hourly-cache-warm")],
        )

    def test_without_the_key_the_five_minute_default_holds(self):
        self.assertEqual(self._missed(timedelta(seconds=61)), [])
        self.assertEqual(
            self._missed(timedelta(minutes=6)),
            [("silent-schedule", "heartbeat:hourly-cache-warm")],
        )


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
