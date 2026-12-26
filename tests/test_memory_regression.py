# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""Tests for the `memory-regression` check (#3729, FEAT-LOOP-2026-0257).

The adapter joins a component's role instances and versions (App Insights) to
Container Insights pods and their working-set samples with one query per check
run, and files one finding when the newest evaluable release's pods hold
clearly more memory at the same age than the previous release's. All tests run
against a stub transport; none reaches Azure.
"""

from __future__ import annotations

import unittest
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone

import specfuse.monitor.cli as cli
from specfuse.loop.lint_monitoring import CHECK_TYPES
from specfuse.monitor.fingerprint import fingerprint_artifact
from specfuse.monitor.providers.azure_app_insights import MemoryRegressionAdapter

_NOW = datetime(2026, 12, 22, 12, 0, 0, tzinfo=timezone.utc)
_ENVIRONMENT = {"telemetry": {"provider": "azure_app_insights"}}
_MIB = 1024 * 1024
_DEPLOY = {"kind": "app-version"}


@dataclass
class StubTransport:
    rows: list
    queries: list = field(default_factory=list)

    def run_query(self, query):
        self.queries.append(query)
        return list(self.rows)


def _iso(moment):
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


_OLD_SEEN = _NOW - timedelta(days=3)
_NEW_SEEN = _NOW - timedelta(hours=5)


def _row(version, first_seen, pod, mib, container="api"):
    return {
        "version": version,
        "first_seen": _iso(first_seen),
        "created": _iso(first_seen + timedelta(minutes=1)),
        "pod": pod,
        "container": container,
        "value": mib * _MIB,
    }


def _release(version, first_seen, mibs, prefix=None):
    prefix = prefix or f"orders-api-{version}"
    return [_row(version, first_seen, f"{prefix}-{i}", mib) for i, mib in enumerate(mibs)]


def _rows(new_mib):
    return _release("1.4.0", _OLD_SEEN, [300, 300, 300]) + _release(
        "1.5.0", _NEW_SEEN, [new_mib, new_mib]
    )


def _adapter(rows, component="acme-orders", **kwargs):
    transport = StubTransport(rows=rows)
    options = dict(deploy_signal=_DEPLOY, window_after_deploy="150m")
    options.update(kwargs)
    adapter = MemoryRegressionAdapter(
        component=component,
        environment=_ENVIRONMENT,
        transport=transport,
        reference_time=_NOW,
        **options,
    )
    return adapter, transport


def _artifacts(rows, component="acme-orders", **kwargs):
    adapter, transport = _adapter(rows, component, **kwargs)
    return list(adapter.fetch_failures()), transport


class DispatchTest(unittest.TestCase):
    def test_check_type_is_registered(self):
        self.assertIn("memory-regression", CHECK_TYPES)

    def test_cli_resolves_the_adapter_for_the_azure_provider(self):
        module = cli._load_provider_module("azure_app_insights")
        self.assertIs(cli._find_adapter_class(module, "memory-regression"), MemoryRegressionAdapter)

    def test_a_check_run_makes_exactly_one_query_built_from_configuration(self):
        transport = StubTransport(rows=_rows(500))
        check = {
            "type": "memory-regression",
            "deploy_signal": dict(_DEPLOY),
            "window_after_deploy": "150m",
        }
        artifacts, skipped = cli._process_check(
            check=check,
            component={"name": "acme-orders", "checks": [check]},
            environment=_ENVIRONMENT,
            transport_resolver=lambda module, check_type, binding: transport,
            now=_NOW,
        )
        self.assertEqual(len(transport.queries), 1)
        query = transport.queries[0]
        self.assertIn("AppRoleName == 'acme-orders'", query)
        for table in ("AppRequests", "AppDependencies", "AppTraces", "KubePodInventory", "Perf"):
            self.assertIn(table, query)
        for row in transport.rows:
            self.assertNotIn(row["pod"], query)
            self.assertNotIn(row["version"], query)
        self.assertEqual([a.failure_class for a in artifacts], ["memory-regression"])
        self.assertEqual(skipped, [])

    def test_check_level_keys_reach_the_adapter(self):
        transport = StubTransport(rows=_rows(310))
        check = {
            "type": "memory-regression",
            "deploy_signal": dict(_DEPLOY),
            "window_after_deploy": "150m",
            "ratio": 1.01,
            "min_delta": "1Mi",
            "at_age": "1h",
        }
        artifacts, _ = cli._process_check(
            check=check,
            component={"name": "acme-orders", "checks": [check]},
            environment=_ENVIRONMENT,
            transport_resolver=lambda module, check_type, binding: transport,
            now=_NOW,
        )
        self.assertEqual(len(artifacts), 1)
        self.assertIn("3600s", transport.queries[0])


class RegressionFiresTest(unittest.TestCase):
    def test_a_clear_rise_at_equal_age_files_one_finding(self):
        artifacts, _ = _artifacts(_rows(500))
        self.assertEqual(len(artifacts), 1)

    def test_a_small_rise_files_nothing(self):
        artifacts, _ = _artifacts(_rows(310))
        self.assertEqual(artifacts, [])

    def test_a_release_still_inside_its_window_is_not_evaluated(self):
        rows = _release("1.4.0", _OLD_SEEN, [300]) + _release("1.5.0", _NOW - timedelta(hours=1), [500])
        artifacts, _ = _artifacts(rows)
        self.assertEqual(artifacts, [])

    def test_a_pod_value_is_summed_over_its_containers(self):
        rows = _release("1.4.0", _OLD_SEEN, [300])
        rows += [
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 250, "api"),
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 250, "sidecar"),
        ]
        artifacts, _ = _artifacts(rows)
        self.assertEqual(len(artifacts), 1)

    def test_a_configured_container_selects_that_container_only(self):
        rows = _release("1.4.0", _OLD_SEEN, [300])
        rows += [
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 300, "api"),
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 300, "sidecar"),
        ]
        self.assertEqual(len(_artifacts(rows)[0]), 1)
        self.assertEqual(_artifacts(rows, container="api")[0], [])

    def test_no_rows_file_nothing(self):
        self.assertEqual(_artifacts([])[0], [])


class ArtifactShapeTest(unittest.TestCase):
    def _one(self, rows=None, component="acme-orders"):
        return _artifacts(rows or _rows(500), component)[0][0]

    def test_check_type_and_failure_class(self):
        artifact = self._one()
        self.assertEqual(artifact.check_type, "memory-regression")
        self.assertEqual(artifact.failure_class, "memory-regression")
        self.assertEqual(artifact.component, "acme-orders")

    def test_signature_carries_no_version(self):
        artifact = self._one()
        self.assertNotIn("1.5.0", artifact.failure_signature)
        self.assertNotIn("1.4.0", artifact.failure_signature)
        later = _release("1.5.0", _NEW_SEEN, [500]) + _release(
            "1.6.0", _NOW - timedelta(hours=4), [800]
        )
        again = self._one(_release("1.4.0", _OLD_SEEN, [300]) + later)
        self.assertEqual(fingerprint_artifact(artifact), fingerprint_artifact(again))

    def test_two_components_fingerprint_apart(self):
        self.assertNotEqual(
            fingerprint_artifact(self._one(component="acme-orders")),
            fingerprint_artifact(self._one(component="acme-billing")),
        )

    def test_context_names_versions_medians_pod_counts_and_a_reproduce_query(self):
        context = self._one().context
        self.assertEqual(context["Previous version"], "1.4.0 (300 MiB median, 3 pods)")
        self.assertEqual(context["New version"], "1.5.0 (500 MiB median, 2 pods)")
        self.assertEqual(context["New version first seen (UTC)"], _iso(_NEW_SEEN))
        self.assertEqual(context["Pod age compared"], "2h")
        self.assertIn("orders-api-1.5.0-0: 500 MiB", context["Pods"])
        reproduce = context["Investigate"]
        self.assertIn("Perf", reproduce)
        self.assertIn("AppRoleName == 'acme-orders'", reproduce)
        self.assertIn("'1.4.0'", reproduce)
        self.assertIn("'1.5.0'", reproduce)

    def test_at_most_five_pods_are_listed(self):
        rows = _release("1.4.0", _OLD_SEEN, [300]) + _release("1.5.0", _NEW_SEEN, [500] * 8)
        self.assertEqual(len(self._one(rows).context["Pods"].splitlines()), 5)

    def test_the_check_assigns_no_severity(self):
        artifact = self._one()
        self.assertNotIn("severity", " ".join(artifact.context).lower())
        self.assertNotIn("severity", artifact.observed_text.lower())


if __name__ == "__main__":
    unittest.main()
