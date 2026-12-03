# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3692: a deploy regression is one issue per pattern, checked once per deployment.

`http-status-regression` and `dependency-regression` fingerprinted per
deployment (`<version>:<code>`) and re-evaluated every deployment inside the
7-day lookback on every cycle. A consumer releasing daily got one new issue
per release for the same recurring pattern, and each old deployment's issue
kept being updated for a week, its occurrence count counting monitor cycles.

Decision recorded on #3692 (both suggestions):

* A -- a deployment is evaluated once: only when its after-window ended since
  the environment's watermark (`since`). Without a watermark, as before.
* B -- the signature drops the version: one finding per (component, check,
  code) for http-status, per (type, target, top code) for dependency. When
  several deployments in one read regress the same way, the newest is the one
  reported.
"""

from __future__ import annotations

import unittest
from datetime import datetime, timedelta, timezone

from specfuse.monitor.providers.azure_app_insights import (
    DependencyRegressionAdapter,
    HttpStatusRegressionAdapter,
)

_DAY1 = datetime(2026, 10, 14, 6, 0, 0, tzinfo=timezone.utc)
_DAY2 = _DAY1 + timedelta(days=1)
_NOW = _DAY2 + timedelta(hours=1, minutes=1)
_TARGET = "sqlsrv.example.net | orders"


def _http_row(version, first_seen, code="403"):
    return {"version": version, "code": code, "first_seen": first_seen.isoformat(),
            "after": 40, "after_total": 100, "before": 0, "before_total": 100}


def _dep_row(version, first_seen):
    return {"version": version, "dependency_type": "SQL", "target": _TARGET,
            "first_seen": first_seen.isoformat(), "after": 20, "after_total": 100,
            "before": 0, "before_total": 100,
            "codes": [{"code": "-2", "after": 20, "before": 0}]}


class _Transport:
    def __init__(self, rows):
        self._rows = rows

    def run_query(self, query):
        return list(self._rows)


def _http(rows, since=None):
    return list(HttpStatusRegressionAdapter(
        component="order-api",
        environment={"telemetry": {"provider": "azure_app_insights"}},
        transport=_Transport(rows), deploy_signal={"kind": "app-version"},
        window_after_deploy="1h", codes=["403"], reference_time=_NOW, since=since,
    ).fetch_failures())


def _dep(rows, since=None):
    return list(DependencyRegressionAdapter(
        component="order-api",
        environment={"telemetry": {"provider": "azure_app_insights"}},
        transport=_Transport(rows), deploy_signal={"kind": "app-version"},
        window_after_deploy="1h", reference_time=_NOW, since=since,
    ).fetch_failures())


class OnePatternOneFinding(unittest.TestCase):

    def test_http_same_code_on_two_releases_is_one_finding_naming_the_newest(self):
        out = _http([_http_row("1.0.0+aaa", _DAY1), _http_row("1.0.1+bbb", _DAY2)])

        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].failure_signature, "403")
        self.assertIn("1.0.1+bbb", out[0].observed_text)

    def test_http_signature_is_the_same_whatever_the_release(self):
        a = _http([_http_row("1.0.0+aaa", _DAY2)])[0]
        b = _http([_http_row("1.0.1+bbb", _DAY2)])[0]
        self.assertEqual(a.failure_signature, b.failure_signature)

    def test_dependency_same_pair_on_two_releases_is_one_finding(self):
        out = _dep([_dep_row("1.0.0+aaa", _DAY1), _dep_row("1.0.1+bbb", _DAY2)])

        self.assertEqual(len(out), 1)
        self.assertEqual(out[0].failure_signature, f"SQL:{_TARGET}:-2")
        self.assertIn("1.0.1+bbb", out[0].observed_text)


class EachDeploymentIsEvaluatedOnce(unittest.TestCase):

    def test_a_deployment_whose_window_ended_before_the_watermark_is_skipped(self):
        since = _DAY1 + timedelta(hours=2)  # day-1 window ended at 07:00, before it

        self.assertEqual(_http([_http_row("1.0.0+aaa", _DAY1)], since=since), [])
        self.assertEqual(_dep([_dep_row("1.0.0+aaa", _DAY1)], since=since), [])

    def test_a_deployment_whose_window_ended_since_the_watermark_is_evaluated(self):
        since = _DAY2 + timedelta(minutes=50)  # day-2 window ends at 07:00, after it

        self.assertEqual(len(_http([_http_row("1.0.1+bbb", _DAY2)], since=since)), 1)
        self.assertEqual(len(_dep([_dep_row("1.0.1+bbb", _DAY2)], since=since)), 1)

    def test_only_the_newly_ended_deployment_counts_when_both_are_read(self):
        since = _DAY2 + timedelta(minutes=50)
        out = _http([_http_row("1.0.0+aaa", _DAY1), _http_row("1.0.1+bbb", _DAY2)],
                    since=since)

        self.assertEqual(len(out), 1)
        self.assertIn("1.0.1+bbb", out[0].observed_text)
        self.assertNotIn("1.0.0+aaa", out[0].observed_text)


class TheCliPassesTheWatermark(unittest.TestCase):
    """Evaluate-once rests on the CLI handing each adapter the environment's
    watermark; `_build_adapter` passes only the keywords a signature accepts."""

    def test_both_regression_adapters_receive_since(self):
        from specfuse.monitor.cli import _build_adapter

        since = _DAY1 + timedelta(hours=2)  # after the day-1 window ended
        for cls, row in ((HttpStatusRegressionAdapter, _http_row("1.0.0+aaa", _DAY1)),
                         (DependencyRegressionAdapter, _dep_row("1.0.0+aaa", _DAY1))):
            with self.subTest(adapter=cls.__name__):
                # Without the watermark the deployment is a finding ...
                self.assertEqual(len(_http([row]) if cls is HttpStatusRegressionAdapter
                                     else _dep([row])), 1)
                adapter = _build_adapter(
                    cls, component="order-api",
                    environment={"telemetry": {"provider": "azure_app_insights"}},
                    check={"window_after_deploy": "1h",
                           "deploy_signal": {"kind": "app-version"}},
                    transport=_Transport([row]),
                    now=_NOW, since=since,
                )
                # ... and through the CLI's builder, with it, it is skipped.
                self.assertEqual(list(adapter.fetch_failures()), [])


if __name__ == "__main__":
    unittest.main()
