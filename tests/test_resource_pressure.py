# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Tests for the `resource-pressure` check (#3729, FEAT-LOOP-2026-0256).

The adapter reads Container Insights (`KubePodInventory`) through one query
per check run and files an `oom-killed` finding per target workload whose
containers were last terminated for `OOMKilled` inside `window`. All tests run
against a stub transport; none reaches Azure.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

import specfuse.monitor.cli as cli
from specfuse.monitor.fingerprint import fingerprint_artifact
from specfuse.monitor.providers import azure_app_insights as aai
from specfuse.monitor.providers.azure_app_insights import ResourcePressureAdapter

_NOW = datetime(2026, 12, 22, 12, 0, 0, tzinfo=timezone.utc)
_ENVIRONMENT = {"telemetry": {"provider": "azure_app_insights"}}
_TARGET = {"namespace": "acme-widget", "name": "orders-api"}


@dataclass
class StubTransport:
    rows: list
    queries: list = field(default_factory=list)

    def run_query(self, query):
        self.queries.append(query)
        return list(self.rows)


def _iso(delta):
    return (_NOW - delta).strftime("%Y-%m-%dT%H:%M:%SZ")


def _row(
    pod="orders-api-6d4f-aaaaa",
    ago=timedelta(minutes=10),
    reason="OOMKilled",
    namespace="acme-widget",
    controller="orders-api",
    container="api",
):
    return {
        "TimeGenerated": _iso(timedelta(minutes=1)),
        "namespace": namespace,
        "controller": controller,
        "pod": pod,
        "container": container,
        "reason": reason,
        "finished_at": _iso(ago),
    }


def _adapter(rows, targets=None, **kwargs):
    transport = StubTransport(rows=rows)
    adapter = ResourcePressureAdapter(
        component="acme-orders",
        environment=_ENVIRONMENT,
        transport=transport,
        targets=targets if targets is not None else [dict(_TARGET)],
        reference_time=_NOW,
        **kwargs,
    )
    return adapter, transport


def _artifacts(rows, targets=None, **kwargs):
    adapter, transport = _adapter(rows, targets, **kwargs)
    return list(adapter.fetch_failures()), transport


class DispatchTest(unittest.TestCase):
    def test_check_type_is_registered(self):
        from specfuse.loop.lint_monitoring import CHECK_TYPES

        self.assertIn("resource-pressure", CHECK_TYPES)

    def test_cli_resolves_the_adapter_for_the_azure_provider(self):
        module = cli._load_provider_module("azure_app_insights")
        self.assertIs(
            cli._find_adapter_class(module, "resource-pressure"), ResourcePressureAdapter
        )

    def test_a_check_run_makes_exactly_one_query(self):
        transport = StubTransport(rows=[_row()])
        check = {
            "type": "resource-pressure",
            "targets": [
                dict(_TARGET),
                {"namespace": "acme-widget", "name": "billing-api"},
                {"namespace": "acme-gadget", "name": "orders-api"},
            ],
        }
        artifacts, skipped = cli._process_check(
            check=check,
            component={"name": "acme-orders", "checks": [check]},
            environment=_ENVIRONMENT,
            transport_resolver=lambda module, check_type, binding: transport,
            now=_NOW,
        )
        self.assertEqual(len(transport.queries), 1)
        self.assertEqual([a.failure_class for a in artifacts], ["oom-killed"])
        self.assertEqual(skipped, [])
        self.assertIn("'acme-widget'", transport.queries[0])
        self.assertIn("'acme-gadget'", transport.queries[0])

    def test_run_cycle_reaches_the_adapter(self):
        config = {
            "environments": {"production": _ENVIRONMENT},
            "components": [{
                "name": "acme-orders",
                "type": "queue-consumer",
                "runner": "local",
                "diagnose": "manual",
                "autofix": "off",
                "checks": [{"type": "resource-pressure", "targets": [dict(_TARGET)]}],
            }],
        }
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as tmp:
            code = cli.run_cycle(
                config,
                dry_run=True,
                transport_resolver=lambda module, check_type, binding: StubTransport([_row()]),
                now=_NOW,
                watermark_dir=Path(tmp),
                out=out,
            )
        self.assertEqual(code, 0)
        self.assertIn("check_type=resource-pressure", out.getvalue())

    def test_query_reads_container_insights_for_the_window(self):
        query = aai._resource_pressure_query(["acme-widget", "acme-widget"], 7200)
        self.assertTrue(query.startswith("KubePodInventory"))
        self.assertIn("ago(7200s)", query)
        self.assertEqual(query.count("'acme-widget'"), 1)


class OomKilledTest(unittest.TestCase):
    def test_kill_inside_the_window_files_one_finding(self):
        artifacts, _ = _artifacts([_row(ago=timedelta(minutes=10))])
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].failure_class, "oom-killed")
        self.assertEqual(
            dict(artifacts[0].target_coordinates),
            {"namespace": "acme-widget", "name": "orders-api"},
        )

    def test_kill_before_the_window_files_nothing(self):
        artifacts, _ = _artifacts([_row(ago=timedelta(hours=2))])
        self.assertEqual(artifacts, [])

    def test_window_is_configurable_at_check_level(self):
        artifacts, _ = _artifacts([_row(ago=timedelta(hours=2))], window="3h")
        self.assertEqual(len(artifacts), 1)

    def test_target_window_wins_over_the_check_window(self):
        target = dict(_TARGET, window="5m")
        artifacts, _ = _artifacts([_row(ago=timedelta(minutes=10))], [target], window="3h")
        self.assertEqual(artifacts, [])

    def test_other_termination_reason_files_nothing(self):
        artifacts, _ = _artifacts([_row(reason="Error")])
        self.assertEqual(artifacts, [])

    def test_two_pods_of_one_workload_are_one_finding_naming_both(self):
        artifacts, _ = _artifacts([
            _row(pod="orders-api-6d4f-aaaaa", ago=timedelta(minutes=20)),
            _row(pod="orders-api-6d4f-bbbbb", ago=timedelta(minutes=5)),
        ])
        self.assertEqual(len(artifacts), 1)
        text = artifacts[0].observed_text + " ".join(artifacts[0].context.values())
        self.assertIn("orders-api-6d4f-aaaaa", text)
        self.assertIn("orders-api-6d4f-bbbbb", text)

    def test_another_namespace_or_controller_files_nothing(self):
        artifacts, _ = _artifacts([
            _row(namespace="acme-gadget"),
            _row(controller="billing-api"),
        ])
        self.assertEqual(artifacts, [])

    def test_a_repeated_snapshot_of_one_pod_is_not_two_pods(self):
        artifacts, _ = _artifacts([_row(), _row()])
        self.assertEqual(len(artifacts), 1)
        self.assertIn("1 pod(s)", artifacts[0].observed_text)

    def test_row_without_a_finish_time_files_nothing(self):
        row = _row()
        row["finished_at"] = None
        artifacts, _ = _artifacts([row])
        self.assertEqual(artifacts, [])

    def test_no_rows_and_no_targets_file_nothing(self):
        self.assertEqual(_artifacts([])[0], [])
        artifacts, transport = _artifacts([_row()], targets=[])
        self.assertEqual(artifacts, [])
        self.assertEqual(transport.queries, [])


class ArtifactShapeTest(unittest.TestCase):
    def test_signature_class_and_check_type(self):
        artifact = _artifacts([_row()])[0][0]
        self.assertEqual(artifact.check_type, "resource-pressure")
        self.assertEqual(artifact.component, "acme-orders")
        self.assertEqual(artifact.failure_class, "oom-killed")
        self.assertEqual(artifact.failure_signature, "resource-pressure:acme-widget/orders-api")

    def test_context_names_pods_last_kill_and_a_reproduce_query(self):
        artifact = _artifacts([
            _row(pod="orders-api-6d4f-aaaaa", ago=timedelta(minutes=20)),
            _row(pod="orders-api-6d4f-bbbbb", ago=timedelta(minutes=5)),
        ])[0][0]
        context = artifact.context
        self.assertIn("orders-api-6d4f-aaaaa", context["Pods"])
        self.assertIn("orders-api-6d4f-bbbbb", context["Pods"])
        self.assertEqual(context["Last kill (UTC)"], _iso(timedelta(minutes=5)))
        self.assertEqual(context["Thresholds"], "window: 1h")
        reproduce = context["Investigate"]
        self.assertTrue(reproduce.startswith("KubePodInventory"))
        self.assertIn("'acme-widget'", reproduce)
        self.assertIn("'orders-api'", reproduce)
        self.assertIn("OOMKilled", reproduce)

    def test_the_check_assigns_no_severity(self):
        artifact = _artifacts([_row()])[0][0]
        self.assertNotIn("severity", " ".join(artifact.context).lower())

    def test_two_workloads_fingerprint_apart(self):
        targets = [dict(_TARGET), {"namespace": "acme-widget", "name": "billing-api"}]
        artifacts, _ = _artifacts(
            [_row(), _row(controller="billing-api", pod="billing-api-1-x")], targets
        )
        self.assertEqual(len(artifacts), 2)
        self.assertNotEqual(
            fingerprint_artifact(artifacts[0]), fingerprint_artifact(artifacts[1])
        )

    def test_same_workload_keeps_one_fingerprint_across_runs(self):
        first = _artifacts([_row(pod="orders-api-1-a", ago=timedelta(minutes=30))])[0][0]
        later = _artifacts([_row(pod="orders-api-2-b", ago=timedelta(minutes=2))])[0][0]
        self.assertEqual(fingerprint_artifact(first), fingerprint_artifact(later))


if __name__ == "__main__":
    unittest.main()
