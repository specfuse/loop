# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3690: a firing is not judged before its heartbeat can have been ingested.

The heartbeat check compared each schedule's last heartbeat against its most
recent firing at or before *now*. A monitor run seconds after a firing judged
that firing before its heartbeat reached App Insights, and filed
`silent-schedule` for healthy jobs: ten at once on a consumer whose monitor
cron landed on the same boundary as its timers, every such cycle.

A firing is now judged only once `HEARTBEAT_INGESTION_LAG` has passed since
it; until then the firing before it is the one checked.
"""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from specfuse.monitor.providers.azure_app_insights import (
    HEARTBEAT_INGESTION_LAG,
    HeartbeatAdapter,
)

_ENVIRONMENT = {"telemetry": {"provider": "app-insights"}}
_FIRING = datetime(2026, 12, 2, 13, 30, 0, tzinfo=timezone.utc)
_TARGETS = [
    {
        "name": "detect-late-jobs",
        "cron": "0 */5 * * * *",
        "dialect": "seconds-first-6",
        "timezone": "Etc/UTC",
    }
]


class _Transport:
    def __init__(self, last_heartbeat: str):
        self._rows = [{
            "name": "detect-late-jobs",
            "last_heartbeat": last_heartbeat,
            "first_heartbeat": "2026-11-01T00:00:00Z",
        }]

    def run_query(self, query):
        return list(self._rows)


def _artifacts(reference: datetime, last_heartbeat: str):
    return list(HeartbeatAdapter(
        component="acme-functions-host",
        environment=_ENVIRONMENT,
        transport=_Transport(last_heartbeat),
        targets=_TARGETS,
        reference_time=reference,
    ).fetch_failures())


class FiringIsJudgedOnlyAfterIngestion(unittest.TestCase):

    def test_the_allowance_is_minutes_not_seconds(self):
        self.assertGreaterEqual(HEARTBEAT_INGESTION_LAG, timedelta(minutes=3))

    def test_a_run_seconds_after_a_firing_does_not_judge_it(self):
        # The reported case: run at 13:30:17, healthy job's 13:30 heartbeat
        # not ingested yet; its 13:25 heartbeat is the last one visible.
        reference = _FIRING + timedelta(seconds=17)
        self.assertEqual(_artifacts(reference, "2026-12-02T13:25:00.052461Z"), [])

    def test_a_firing_older_than_the_allowance_is_judged(self):
        reference = _FIRING + HEARTBEAT_INGESTION_LAG + timedelta(seconds=1)
        artifacts = _artifacts(reference, "2026-12-02T13:25:00.052461Z")
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].failure_class, "silent-schedule")

    def test_a_schedule_that_missed_the_previous_firing_is_still_caught(self):
        reference = _FIRING + timedelta(seconds=17)
        self.assertEqual(len(_artifacts(reference, "2026-12-02T13:20:00Z")), 1)


if __name__ == "__main__":
    unittest.main()
