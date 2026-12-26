"""Regression tests for #3862: the ``memory-regression`` query.

1. A previous release older than the 7-day version lookback was never
   measured: ``Perf`` was read over the same 7 days, so the at-age slice of a
   pod created more than about a week ago lay outside it.
2. A matched pod with no sample in its at-age slice disappeared from the
   result (``where isnull(sampled_at) or <in slice>`` drops every row of a pod
   whose samples all lie outside the slice), so the adapter could read "no pod
   matches any role instance" and print a skip line naming the wrong cause.

The stub transport never evaluates KQL, so these tests read the query text
for the property each case depends on, and feed the adapter the rows the
fixed query returns.
"""

from __future__ import annotations

import re
import unittest
from datetime import datetime, timedelta, timezone

from specfuse.monitor.providers import azure_app_insights as aai


_ENVIRONMENT = {
    "telemetry": {"provider": "azure-app-insights", "workspace_id": "ws"},
}
_REFERENCE = datetime(2026, 12, 20, 12, 0, tzinfo=timezone.utc)


class _StubTransport:
    def __init__(self, rows):
        self.rows = rows
        self.queries = []

    def run_query(self, query):
        self.queries.append(query)
        return list(self.rows)


def _perf_clause(query: str) -> str:
    start = query.index("Perf ")
    return query[start:query.index(") on PodUid", start)]


class PerfLookbackTest(unittest.TestCase):
    def test_perf_is_read_beyond_the_version_lookback(self):
        query = aai._memory_regression_query("api", 7200)
        perf = _perf_clause(query)
        self.assertNotIn(f"ago({aai._REGRESSION_LOOKBACK})", perf)
        self.assertIn(f"ago({aai._MEMORY_SAMPLE_LOOKBACK})", perf)

    def test_the_sample_lookback_is_longer_than_the_version_lookback(self):
        def seconds(text):
            return aai.parse_duration_seconds(text, "lookback")

        self.assertGreater(
            seconds(aai._MEMORY_SAMPLE_LOOKBACK), seconds(aai._REGRESSION_LOOKBACK)
        )


class MatchedPodKeepsARowTest(unittest.TestCase):
    def test_the_slice_does_not_filter_rows_out(self):
        query = aai._memory_regression_query("api", 7200)
        self.assertIsNone(
            re.search(r"\|\s*where\s+isnull\(sampled_at\)", query),
            "a where-filter on the slice drops pods whose samples are all outside it",
        )

    def test_a_pod_without_an_in_slice_sample_is_not_a_missing_pod(self):
        # What the fixed query returns for a version whose only pod matched
        # but has no sample in its slice, beside a version seen from a
        # non-Kubernetes instance (no pod at all).
        first_seen = _REFERENCE - timedelta(days=2)
        rows = [
            {
                "version": "2.0.0", "first_seen": first_seen,
                "created": first_seen + timedelta(minutes=5),
                "pod": "api-abc-1", "container": "api",
                "sampled_at": None, "value": None,
            },
            {
                "version": "2.0.0-local", "first_seen": first_seen,
                "created": None, "pod": "dev-laptop", "container": None,
                "sampled_at": None, "value": None,
            },
        ]
        adapter = aai.MemoryRegressionAdapter(
            component="api",
            environment=_ENVIRONMENT,
            transport=_StubTransport(rows),
            deploy_signal={"kind": "app-version"},
            window_after_deploy="6h",
            reference_time=_REFERENCE,
        )
        self.assertEqual(list(adapter.fetch_failures()), [])
        self.assertEqual(adapter.skipped_targets, [])


class OldPreviousReleaseIsComparedTest(unittest.TestCase):
    def test_a_previous_release_deployed_twelve_days_ago_is_measured(self):
        old_seen = _REFERENCE - timedelta(days=12)
        new_seen = _REFERENCE - timedelta(hours=8)

        def rows_for(version, seen, pod, value):
            created = seen + timedelta(minutes=1)
            return [
                {
                    "version": version, "first_seen": seen, "created": created,
                    "pod": pod, "container": "api",
                    "sampled_at": created + timedelta(hours=2, minutes=m),
                    "value": value * 1024 * 1024,
                }
                for m in (1, 5, 9)
            ]

        rows = rows_for("1.0.0", old_seen, "api-old-1", 300) + rows_for(
            "2.0.0", new_seen, "api-new-1", 500
        )
        adapter = aai.MemoryRegressionAdapter(
            component="api",
            environment=_ENVIRONMENT,
            transport=_StubTransport(rows),
            deploy_signal={"kind": "app-version"},
            window_after_deploy="6h",
            reference_time=_REFERENCE,
        )
        findings = list(adapter.fetch_failures())
        self.assertEqual(len(findings), 1)
        self.assertIn("1.0.0", findings[0].context["Previous version"])


if __name__ == "__main__":
    unittest.main()
