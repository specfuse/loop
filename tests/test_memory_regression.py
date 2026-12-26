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

import io
import tempfile
import unittest
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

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


def _row(version, first_seen, pod, mib, container="api", age=timedelta(hours=2, minutes=5),
         created=None):
    """One working-set sample of a pod's container, ``age`` after its creation
    (``created`` defaults to a minute after the version's first sighting)."""
    created = created or first_seen + timedelta(minutes=1)
    return {
        "version": version,
        "first_seen": _iso(first_seen),
        "created": _iso(created),
        "pod": pod,
        "container": container,
        "sampled_at": _iso(created + age),
        "value": mib * _MIB,
    }


def _release(version, first_seen, mibs, prefix=None, **kwargs):
    prefix = prefix or f"orders-api-{version}"
    return [_row(version, first_seen, f"{prefix}-{i}", mib, **kwargs) for i, mib in enumerate(mibs)]


def _rows(new_mib, **kwargs):
    return _release("1.4.0", _OLD_SEEN, [300, 300, 300], **kwargs) + _release(
        "1.5.0", _NEW_SEEN, [new_mib, new_mib], **kwargs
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
        transport = StubTransport(rows=_rows(310, age=timedelta(hours=1, minutes=5)))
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


def _slice_rows(version, first_seen, pod, samples):
    """Samples of one pod: ``[(age, mib), ...]`` after its creation."""
    return [_row(version, first_seen, pod, mib, age=age) for age, mib in samples]


_AT = timedelta(hours=2)


class EqualAgeTest(unittest.TestCase):
    def test_a_pod_value_is_the_median_of_its_samples_in_the_slice(self):
        new = _slice_rows("1.5.0", _NEW_SEEN, "orders-api-new-0", [
            (_AT + timedelta(minutes=1), 400),
            (_AT + timedelta(minutes=5), 500),
            (_AT + timedelta(minutes=9), 900),
        ])
        artifacts, _ = _artifacts(_release("1.4.0", _OLD_SEEN, [300]) + new)
        self.assertEqual(len(artifacts), 1)
        self.assertEqual(artifacts[0].context["New version"], "1.5.0 (500 MiB median, 1 pods)")

    def test_samples_outside_the_slice_are_ignored(self):
        new = _slice_rows("1.5.0", _NEW_SEEN, "orders-api-new-0", [
            (_AT - timedelta(minutes=1), 900),
            (_AT + timedelta(minutes=15), 900),
            (timedelta(minutes=10), 900),
            (_AT, 310),
        ])
        self.assertEqual(_artifacts(_release("1.4.0", _OLD_SEEN, [300]) + new)[0], [])

    def test_the_slice_is_half_open_and_follows_at_age(self):
        hour = timedelta(hours=1)
        old = _release("1.4.0", _OLD_SEEN, [300], age=hour)
        start = _slice_rows("1.5.0", _NEW_SEEN, "orders-api-new-0", [(hour, 500)])
        end = _slice_rows("1.5.0", _NEW_SEEN, "orders-api-new-0",
                          [(hour + timedelta(minutes=15), 500)])
        self.assertEqual(len(_artifacts(old + start, at_age="1h")[0]), 1)
        self.assertEqual(_artifacts(old + end, at_age="1h")[0], [])

    def test_containers_are_summed_or_only_the_configured_one(self):
        new = [
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 200, "api"),
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 200, "sidecar"),
        ]
        rows = _release("1.4.0", _OLD_SEEN, [300]) + new
        artifacts, _ = _artifacts(rows)
        self.assertEqual(artifacts[0].context["New version"], "1.5.0 (400 MiB median, 1 pods)")
        self.assertEqual(_artifacts(rows, container="api")[0], [])

    def test_a_pod_with_no_sample_in_the_slice_is_left_out(self):
        new = [
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 500),
            _row("1.5.0", _NEW_SEEN, "orders-api-new-1", 900, age=timedelta(minutes=10)),
            {**_row("1.5.0", _NEW_SEEN, "orders-api-new-2", 0), "sampled_at": None, "value": None},
        ]
        context = _artifacts(_release("1.4.0", _OLD_SEEN, [300]) + new)[0][0].context
        self.assertEqual(context["New version"], "1.5.0 (500 MiB median, 1 pods)")

    def test_a_release_higher_early_but_equal_at_age_files_nothing(self):
        new = []
        for pod in ("orders-api-new-0", "orders-api-new-1"):
            new += _slice_rows("1.5.0", _NEW_SEEN, pod, [(timedelta(minutes=10), 540), (_AT, 300)])
        self.assertEqual(_artifacts(_release("1.4.0", _OLD_SEEN, [300, 300]) + new)[0], [])


class ReleaseSelectionTest(unittest.TestCase):
    def test_a_release_whose_window_has_not_elapsed_files_nothing(self):
        seen = _NOW - timedelta(minutes=149)
        rows = _release("1.4.0", _OLD_SEEN, [300]) + _release("1.5.0", seen, [500])
        self.assertEqual(_artifacts(rows)[0], [])

    def test_a_release_whose_window_ends_exactly_at_the_reference_is_evaluated(self):
        seen = _NOW - timedelta(minutes=150)
        rows = _release("1.4.0", _OLD_SEEN, [300]) + _release("1.5.0", seen, [500])
        self.assertEqual(len(_artifacts(rows)[0]), 1)

    def test_a_release_whose_window_ended_by_the_watermark_files_nothing(self):
        window_end = _NEW_SEEN + timedelta(minutes=150)
        for since, expected in (
            (window_end - timedelta(seconds=1), 1),
            (window_end, 0),
            (window_end + timedelta(minutes=5), 0),
        ):
            with self.subTest(since=since):
                self.assertEqual(len(_artifacts(_rows(500), since=since)[0]), expected)

    def test_pods_created_before_the_first_sighting_do_not_count(self):
        old = _release("1.4.0", _OLD_SEEN, [300])
        stale = _row("1.5.0", _NEW_SEEN, "orders-api-stale-0", 900,
                     created=_NEW_SEEN - timedelta(hours=1))
        fresh = _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 500)
        context = _artifacts(old + [stale, fresh])[0][0].context
        self.assertEqual(context["New version"], "1.5.0 (500 MiB median, 1 pods)")
        self.assertEqual(_artifacts(old + [stale])[0], [])

    def test_the_previous_version_is_the_latest_earlier_one_with_a_measured_pod(self):
        unmeasured = {
            "version": "1.4.5", "first_seen": _iso(_OLD_SEEN + timedelta(days=1)),
            "created": None, "pod": "orders-api-x", "container": None,
            "sampled_at": None, "value": None,
        }
        rows = (
            _release("1.3.0", _OLD_SEEN - timedelta(days=1), [200])
            + _release("1.4.0", _OLD_SEEN, [300])
            + [unmeasured]
            + _release("1.5.0", _NEW_SEEN, [500])
        )
        artifacts, _ = _artifacts(rows)
        self.assertEqual(len(artifacts), 1)
        self.assertTrue(artifacts[0].context["Previous version"].startswith("1.4.0 "))

    def test_a_pod_reporting_two_versions_is_left_out(self):
        new_created = _NEW_SEEN + timedelta(minutes=1)
        rows = _release("1.4.0", _OLD_SEEN, [300]) + _release("1.5.0", _NEW_SEEN, [500])
        straddler = [
            _row(version, seen, "orders-api-straddler", 900, created=new_created)
            for version, seen in (("1.4.0", _OLD_SEEN), ("1.5.0", _NEW_SEEN))
        ]
        context = _artifacts(rows + straddler)[0][0].context
        self.assertEqual(context["New version"], "1.5.0 (500 MiB median, 1 pods)")
        self.assertEqual(context["Previous version"], "1.4.0 (300 MiB median, 1 pods)")
        self.assertEqual(
            _artifacts(_release("1.4.0", _OLD_SEEN, [300]) + straddler)[0], []
        )

    def test_the_newest_of_two_regressing_releases_is_named(self):
        rows = (
            _release("1.4.0", _OLD_SEEN, [300])
            + _release("1.5.0", _NEW_SEEN - timedelta(hours=10), [500])
            + _release("1.6.0", _NEW_SEEN, [900])
        )
        artifacts, _ = _artifacts(rows)
        self.assertEqual(len(artifacts), 1)
        self.assertTrue(artifacts[0].context["New version"].startswith("1.6.0 "))
        self.assertTrue(artifacts[0].context["Previous version"].startswith("1.5.0 "))


class ThresholdTest(unittest.TestCase):
    def _fires(self, new_mib, old_mib=300, **kwargs):
        rows = _release("1.4.0", _OLD_SEEN, [old_mib]) + _release("1.5.0", _NEW_SEEN, [new_mib])
        return len(_artifacts(rows, **kwargs)[0]) == 1

    def test_exactly_ratio_and_exactly_min_delta_fires(self):
        self.assertTrue(self._fires(390, ratio=1.3, min_delta="90Mi"))

    def test_just_under_the_ratio_does_not_fire(self):
        self.assertFalse(self._fires(389, ratio=1.3, min_delta="64Mi"))

    def test_just_under_min_delta_does_not_fire(self):
        self.assertFalse(self._fires(389, ratio=1.1, min_delta="90Mi"))
        self.assertTrue(self._fires(390, ratio=1.1, min_delta="90Mi"))

    def test_a_ratio_met_with_a_delta_under_min_delta_does_not_fire(self):
        self.assertFalse(self._fires(40, old_mib=20))
        self.assertTrue(self._fires(40, old_mib=20, min_delta="10Mi"))

    def test_defaults_are_two_hours_1_3_and_64_mebibytes(self):
        self.assertTrue(self._fires(390))
        self.assertFalse(self._fires(389))
        self.assertTrue(self._fires(364, old_mib=280))
        self.assertFalse(self._fires(343, old_mib=280))  # 1.225x, 63 MiB
        self.assertEqual(_artifacts(_rows(500))[0][0].context["Pod age compared"], "2h")

    def test_ratio_is_configurable(self):
        self.assertFalse(self._fires(400, ratio=2.0))
        self.assertTrue(self._fires(600, ratio=2.0))

    def test_min_delta_accepts_mi_gi_and_bytes(self):
        self.assertFalse(self._fires(400, min_delta="101Mi"))
        self.assertTrue(self._fires(400, min_delta="100Mi"))
        self.assertTrue(self._fires(400, min_delta=100 * _MIB))
        self.assertFalse(self._fires(400, min_delta=100 * _MIB + 1))
        self.assertTrue(self._fires(400, min_delta="102400Ki"))
        self.assertFalse(self._fires(400, min_delta="1Gi"))
        self.assertTrue(self._fires(1324, old_mib=300, min_delta="1Gi"))

    def test_at_age_and_container_change_the_result(self):
        hour = timedelta(hours=1)
        old = _release("1.4.0", _OLD_SEEN, [300], age=hour)
        new = [
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 500, age=hour),
            _row("1.5.0", _NEW_SEEN, "orders-api-new-0", 500, "sidecar", age=hour),
        ]
        self.assertEqual(_artifacts(old + new)[0], [])
        self.assertEqual(len(_artifacts(old + new, at_age="1h")[0]), 1)
        self.assertEqual(len(_artifacts(old + new, at_age="1h", container="api")[0]), 1)
        self.assertEqual(_artifacts(old + new, at_age="1h", container="api", ratio=1.8)[0], [])


class NoMatchingPodTest(unittest.TestCase):
    # What the one query returns for versions whose role instances joined no pod.
    _NO_POD = [
        {"version": version, "first_seen": _iso(seen), "created": None,
         "pod": f"orders-api-{version}", "container": None, "sampled_at": None, "value": None}
        for version, seen in (("1.4.0", _OLD_SEEN), ("1.5.0", _NEW_SEEN))
    ]

    @staticmethod
    def _config(rows):
        check = {
            "type": "memory-regression",
            "deploy_signal": dict(_DEPLOY),
            "window_after_deploy": "150m",
        }
        return check, {
            "environments": {"production": _ENVIRONMENT},
            "components": [{
                "name": "acme-orders", "type": "service", "runner": "local",
                "diagnose": "manual", "autofix": "off", "checks": [check],
            }],
        }

    def _summary(self, rows):
        _, config = self._config(rows)
        out = io.StringIO()
        with tempfile.TemporaryDirectory() as watermark_dir:
            cli.run_cycle(
                config,
                dry_run=True,
                transport_resolver=lambda module, check_type, binding: StubTransport(rows=rows),
                now=_NOW,
                watermark_dir=Path(watermark_dir),
                out=out,
            )
        return out.getvalue()

    def _skipped(self, rows):
        check, _ = self._config(rows)
        return cli._process_check(
            check=check,
            component={"name": "acme-orders", "checks": [check]},
            environment=_ENVIRONMENT,
            transport_resolver=lambda module, check_type, binding: StubTransport(rows=rows),
            now=_NOW,
        )

    def test_versions_but_no_joined_pod_yield_no_finding_and_one_skip_record(self):
        artifacts, skipped = self._skipped(self._NO_POD)
        self.assertEqual(artifacts, [])
        self.assertEqual(len(skipped), 1)
        self.assertEqual(skipped[0].check_type, "memory-regression")
        self.assertIn("no Container Insights pod", skipped[0].reason)

    def test_the_run_summary_prints_the_skip_line(self):
        lines = [
            line for line in self._summary(self._NO_POD).splitlines() if "skipped" in line
        ]
        self.assertEqual(len(lines), 1)
        self.assertTrue(
            lines[0].startswith("production/acme-orders: skipped memory-regression — "), lines[0]
        )
        self.assertIn("no Container Insights pod matches", lines[0])

    def test_a_run_whose_pods_match_prints_no_skip_line(self):
        for rows in (_rows(500), _rows(310)):
            self.assertEqual(self._skipped(rows)[1], [])
            self.assertNotIn("skipped", self._summary(rows))

    def test_matched_pods_without_a_sample_in_the_slice_are_not_a_skip(self):
        rows = [{**row, "created": _iso(_NEW_SEEN), "sampled_at": None} for row in self._NO_POD]
        self.assertEqual(self._skipped(rows)[1], [])

    def test_no_rows_at_all_is_not_a_skip(self):
        self.assertEqual(self._skipped([])[1], [])


if __name__ == "__main__":
    unittest.main()
