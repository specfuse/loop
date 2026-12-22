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
    controller_kind=None,
):
    return {
        "TimeGenerated": _iso(timedelta(minutes=1)),
        "namespace": namespace,
        "controller": controller,
        **({"controller_kind": controller_kind} if controller_kind else {}),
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


class DeploymentTargetTest(unittest.TestCase):
    """Container Insights reports a Deployment's pods under their ReplicaSet,
    ``<deployment>-<pod-template-hash>``, which changes on every rollout."""

    _API = [{"namespace": "prod", "name": "api"}]

    def _files(self, rows, targets=None):
        artifacts, _ = _artifacts(rows, targets or self._API)
        return artifacts

    def test_replicaset_of_the_deployment_files_one_oom_killed(self):
        artifacts = self._files([_row(
            namespace="prod", controller="api-7d9f8c6b5",
            controller_kind="ReplicaSet", pod="api-7d9f8c6b5-xk2lp",
        )])
        self.assertEqual([a.failure_class for a in artifacts], ["oom-killed"])
        self.assertEqual(
            dict(artifacts[0].target_coordinates), {"namespace": "prod", "name": "api"}
        )

    def test_controller_named_exactly_still_matches(self):
        artifacts = self._files([_row(
            namespace="prod", controller="api", controller_kind="StatefulSet",
        )])
        self.assertEqual(len(artifacts), 1)

    def test_a_longer_name_is_another_workload(self):
        rows = [_row(
            namespace="prod", controller="api-worker-5c4b3a2d1",
            controller_kind="ReplicaSet", pod="api-worker-5c4b3a2d1-q",
        )]
        self.assertEqual(self._files(rows), [])
        worker = self._files(rows, [{"namespace": "prod", "name": "api-worker"}])
        self.assertEqual(len(worker), 1)
        self.assertEqual(dict(worker[0].target_coordinates)["name"], "api-worker")

    def test_hash_suffix_needs_a_replicaset(self):
        rows = [_row(
            namespace="prod", controller="api-7d9f8c6b5", controller_kind="StatefulSet",
        )]
        self.assertEqual(self._files(rows), [])

    def test_another_namespace_does_not_match(self):
        rows = [_row(
            namespace="staging", controller="api-7d9f8c6b5", controller_kind="ReplicaSet",
        )]
        self.assertEqual(self._files(rows), [])

    def test_query_has_the_replicaset_rule_and_no_exact_only_filter(self):
        _, transport = _artifacts([], self._API)
        query = transport.queries[0]
        self.assertIn("ControllerKind == 'ReplicaSet'", query)
        self.assertIn("matches regex '^api-[a-z0-9]+$'", query)
        self.assertNotIn("ControllerName in (", query)
        self.assertIn("ControllerKind", query.split("| project", 1)[1])

    def test_regex_metacharacters_in_a_name_are_escaped(self):
        query = aai._resource_pressure_query(["prod"], 3600, ["a.b"])
        self.assertIn("^a\\\\.b-[a-z0-9]+$", query)

    def test_every_reproduce_query_uses_the_same_rule(self):
        for build in (
            aai._oom_reproduce_query,
            aai._memory_reproduce_query,
            aai._restart_reproduce_query,
        ):
            query = build("prod", "api", 3600)
            self.assertIn("ControllerKind == 'ReplicaSet'", query, build.__name__)
            self.assertIn("matches regex '^api-[a-z0-9]+$'", query, build.__name__)
            self.assertNotIn("ControllerName == 'api'\n", query, build.__name__)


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


_MIB = 1024 * 1024
_LIMIT_MIB = 1000
_WORKING_SET = "memoryWorkingSetBytes"
_LIMIT = "memoryLimitBytes"


def _sample(ago, counter, value):
    return {"t": _iso(ago), "counter": counter, "value": value}


def _usage(ratio, span=timedelta(minutes=30), step=timedelta(minutes=5), limit_mib=_LIMIT_MIB):
    """Working-set samples at *ratio* x limit every *step* back over *span*,
    plus one limit sample."""
    limit = limit_mib * _MIB
    samples = [_sample(timedelta(minutes=1), _LIMIT, limit)]
    ago = timedelta(0)
    while ago <= span:
        samples.append(_sample(ago, _WORKING_SET, ratio * limit))
        ago += step
    return samples


def _pod_row(
    pod="orders-api-6d4f-aaaaa",
    seen=timedelta(minutes=1),
    restarts=None,
    status_reason="",
    samples=None,
    controller="orders-api",
    container="api",
):
    """A KubePodInventory snapshot with no OOM kill, carrying what the joined
    Perf samples and the restart columns add."""
    return {
        "TimeGenerated": _iso(seen),
        "namespace": "acme-widget",
        "controller": controller,
        "pod": pod,
        "container": container,
        "reason": "",
        "finished_at": None,
        "restarts": restarts,
        "status_reason": status_reason,
        "samples": samples,
    }


def _classes(artifacts):
    return sorted(a.failure_class for a in artifacts)


class MemoryNearLimitTest(unittest.TestCase):
    def test_sustained_use_near_the_limit_files_one_finding(self):
        artifacts, _ = _artifacts([_pod_row(samples=_usage(0.90))])
        self.assertEqual(_classes(artifacts), ["memory-near-limit"])
        artifact = artifacts[0]
        self.assertEqual(artifact.failure_signature, "resource-pressure:acme-widget/orders-api")
        self.assertEqual(
            dict(artifact.target_coordinates),
            {"namespace": "acme-widget", "name": "orders-api"},
        )

    def test_context_gives_peak_and_limit_in_mib_pod_and_container(self):
        samples = _usage(0.90) + [_sample(timedelta(minutes=7), _WORKING_SET, 0.93 * _LIMIT_MIB * _MIB)]
        artifact = _artifacts([_pod_row(samples=samples)])[0][0]
        context = artifact.context
        self.assertEqual(context["Peak working set"], "930 MiB")
        self.assertEqual(context["Memory limit"], "1000 MiB")
        self.assertIn("orders-api-6d4f-aaaaa", context["Pods"])
        self.assertIn("api", context["Containers"])
        self.assertEqual(context["Thresholds"], "sustain: 30m, memory_ratio: 0.85")
        reproduce = context["Investigate"]
        self.assertIn("Perf", reproduce)
        self.assertIn("memoryWorkingSetBytes", reproduce)
        self.assertIn("'orders-api'", reproduce)

    def test_one_sample_below_the_ratio_inside_the_span_files_nothing(self):
        samples = _usage(0.90) + [_sample(timedelta(minutes=12), _WORKING_SET, 0.80 * _LIMIT_MIB * _MIB)]
        self.assertEqual(_artifacts([_pod_row(samples=samples)])[0], [])

    def test_a_low_sample_before_the_span_does_not_block(self):
        samples = _usage(0.90) + [_sample(timedelta(minutes=45), _WORKING_SET, 0.10 * _LIMIT_MIB * _MIB)]
        self.assertEqual(_classes(_artifacts([_pod_row(samples=samples)])[0]), ["memory-near-limit"])

    def test_a_sample_exactly_at_the_ratio_counts(self):
        artifacts, _ = _artifacts([_pod_row(samples=_usage(0.5))], memory_ratio=0.5)
        self.assertEqual(_classes(artifacts), ["memory-near-limit"])

    def test_no_limit_sample_files_nothing(self):
        samples = [s for s in _usage(0.90) if s["counter"] != _LIMIT]
        self.assertEqual(_artifacts([_pod_row(samples=samples)])[0], [])

    def test_a_zero_limit_means_no_limit(self):
        samples = [s for s in _usage(0.90) if s["counter"] != _LIMIT]
        samples.append(_sample(timedelta(minutes=1), _LIMIT, 0))
        self.assertEqual(_artifacts([_pod_row(samples=samples)])[0], [])

    def test_no_working_set_sample_in_the_span_files_nothing(self):
        samples = [_sample(timedelta(minutes=1), _LIMIT, _LIMIT_MIB * _MIB)] + [
            _sample(timedelta(minutes=40), _WORKING_SET, 0.99 * _LIMIT_MIB * _MIB)
        ]
        self.assertEqual(_artifacts([_pod_row(samples=samples)])[0], [])

    def test_no_samples_at_all_files_nothing(self):
        self.assertEqual(_artifacts([_pod_row(samples=None)])[0], [])
        self.assertEqual(_artifacts([_pod_row(samples=[])])[0], [])

    def test_samples_as_a_json_string_are_read(self):
        import json

        row = _pod_row(samples=json.dumps(_usage(0.90)))
        self.assertEqual(_classes(_artifacts([row])[0]), ["memory-near-limit"])

    def test_another_workload_samples_file_nothing(self):
        row = _pod_row(samples=_usage(0.90), controller="billing-api")
        self.assertEqual(_artifacts([row])[0], [])

    def test_the_same_samples_on_repeated_snapshots_are_one_finding(self):
        rows = [
            _pod_row(samples=_usage(0.90), seen=timedelta(minutes=m)) for m in (1, 2, 3)
        ]
        artifacts, _ = _artifacts(rows)
        self.assertEqual(_classes(artifacts), ["memory-near-limit"])

    def test_query_joins_perf_to_the_pod_inventory_in_one_query(self):
        artifacts, transport = _artifacts([_pod_row(samples=_usage(0.90))])
        self.assertEqual(len(transport.queries), 1)
        query = transport.queries[0]
        self.assertTrue(query.startswith("KubePodInventory"))
        for token in ("join", "Perf", "K8SContainer", "memoryWorkingSetBytes",
                      "memoryLimitBytes", "InstanceName", "PodUid"):
            self.assertIn(token, query)


class RestartLoopTest(unittest.TestCase):
    @staticmethod
    def _rising(first, last, **kwargs):
        return [
            _pod_row(restarts=first, seen=timedelta(minutes=50), **kwargs),
            _pod_row(restarts=last, seen=timedelta(minutes=2), **kwargs),
        ]

    def test_restarts_at_the_threshold_file_one_finding_with_the_count(self):
        artifacts, _ = _artifacts(self._rising(2, 5))
        self.assertEqual(_classes(artifacts), ["restart-loop"])
        context = artifacts[0].context
        self.assertEqual(context["Restart count"], "3")
        self.assertIn("orders-api-6d4f-aaaaa", context["Pods"])
        self.assertIn("api", context["Containers"])
        self.assertEqual(context["Thresholds"], "window: 1h, max_restarts: 3")
        self.assertIn("ContainerRestartCount", context["Investigate"])
        self.assertIn("'orders-api'", context["Investigate"])

    def test_fewer_restarts_file_nothing(self):
        self.assertEqual(_artifacts(self._rising(2, 4))[0], [])

    def test_a_count_that_does_not_move_files_nothing(self):
        self.assertEqual(_artifacts(self._rising(40, 40))[0], [])

    def test_restarts_before_the_window_do_not_count(self):
        rows = [
            _pod_row(restarts=2, seen=timedelta(hours=2)),
            _pod_row(restarts=5, seen=timedelta(minutes=10)),
        ]
        self.assertEqual(_artifacts(rows)[0], [])

    def test_a_wider_window_counts_them(self):
        rows = [
            _pod_row(restarts=2, seen=timedelta(hours=2)),
            _pod_row(restarts=5, seen=timedelta(minutes=10)),
        ]
        self.assertEqual(_classes(_artifacts(rows, window="3h")[0]), ["restart-loop"])

    def test_restarts_are_counted_per_pod_not_across_replacements(self):
        rows = [
            _pod_row(pod="orders-api-1-a", restarts=0, seen=timedelta(minutes=50)),
            _pod_row(pod="orders-api-1-a", restarts=2, seen=timedelta(minutes=30)),
            _pod_row(pod="orders-api-2-b", restarts=0, seen=timedelta(minutes=20)),
            _pod_row(pod="orders-api-2-b", restarts=2, seen=timedelta(minutes=2)),
        ]
        self.assertEqual(_artifacts(rows)[0], [])

    def test_crash_loop_back_off_files_one_regardless_of_count(self):
        rows = [_pod_row(restarts=1, status_reason="CrashLoopBackOff")]
        artifacts, _ = _artifacts(rows)
        self.assertEqual(_classes(artifacts), ["restart-loop"])
        self.assertIn("CrashLoopBackOff", artifacts[0].observed_text)

    def test_crash_loop_back_off_without_a_restart_count_files_one(self):
        rows = [_pod_row(restarts=None, status_reason="CrashLoopBackOff")]
        self.assertEqual(_classes(_artifacts(rows)[0]), ["restart-loop"])

    def test_a_container_that_recovered_is_not_in_crash_loop(self):
        rows = [
            _pod_row(status_reason="CrashLoopBackOff", seen=timedelta(minutes=30)),
            _pod_row(status_reason="", seen=timedelta(minutes=3)),
        ]
        self.assertEqual(_artifacts(rows)[0], [])

    def test_a_crash_loop_snapshot_before_the_window_files_nothing(self):
        rows = [_pod_row(status_reason="CrashLoopBackOff", seen=timedelta(hours=2))]
        self.assertEqual(_artifacts(rows)[0], [])

    def test_another_workload_files_nothing(self):
        rows = self._rising(0, 9, controller="billing-api")
        self.assertEqual(_artifacts(rows)[0], [])

    def test_two_containers_are_one_finding_with_their_total(self):
        rows = self._rising(0, 2) + self._rising(1, 4, container="sidecar")
        artifacts, _ = _artifacts(rows, max_restarts=2)
        self.assertEqual(_classes(artifacts), ["restart-loop"])
        self.assertEqual(artifacts[0].context["Restart count"], "5")
        self.assertIn("sidecar", artifacts[0].context["Containers"])


class ThresholdOverrideTest(unittest.TestCase):
    def test_check_level_memory_ratio_stops_the_case(self):
        rows = [_pod_row(samples=_usage(0.90))]
        self.assertEqual(_artifacts(rows, memory_ratio=0.95)[0], [])

    def test_target_level_memory_ratio_wins_over_the_check(self):
        rows = [_pod_row(samples=_usage(0.90))]
        target = dict(_TARGET, memory_ratio=0.85)
        artifacts, _ = _artifacts(rows, [target], memory_ratio=0.95)
        self.assertEqual(_classes(artifacts), ["memory-near-limit"])
        self.assertEqual(artifacts[0].context["Thresholds"], "sustain: 30m, memory_ratio: 0.85")

    def test_target_level_memory_ratio_can_be_stricter(self):
        rows = [_pod_row(samples=_usage(0.90))]
        target = dict(_TARGET, memory_ratio=0.95)
        self.assertEqual(_artifacts(rows, [target], memory_ratio=0.5)[0], [])

    def test_max_restarts_at_check_level_and_per_target(self):
        rows = RestartLoopTest._rising(2, 5)
        self.assertEqual(_artifacts(rows, max_restarts=4)[0], [])
        target = dict(_TARGET, max_restarts=3)
        self.assertEqual(_classes(_artifacts(rows, [target], max_restarts=4)[0]), ["restart-loop"])
        self.assertEqual(_classes(_artifacts(RestartLoopTest._rising(2, 4), max_restarts=2)[0]), ["restart-loop"])
        target = dict(_TARGET, max_restarts=10)
        self.assertEqual(_artifacts(rows, [target], max_restarts=1)[0], [])

    def test_sustain_at_check_level_and_per_target(self):
        # 0.80 for the older 20 minutes, 0.90 over the latest 10.
        samples = [_sample(timedelta(minutes=1), _LIMIT, _LIMIT_MIB * _MIB)]
        for minute in range(0, 30, 2):
            ratio = 0.90 if minute <= 10 else 0.80
            samples.append(_sample(timedelta(minutes=minute), _WORKING_SET, ratio * _LIMIT_MIB * _MIB))
        rows = [_pod_row(samples=samples)]
        self.assertEqual(_artifacts(rows)[0], [])
        self.assertEqual(_classes(_artifacts(rows, sustain="10m")[0]), ["memory-near-limit"])
        target = dict(_TARGET, sustain="30m")
        self.assertEqual(_artifacts(rows, [target], sustain="10m")[0], [])
        target = dict(_TARGET, sustain="10m")
        self.assertEqual(_classes(_artifacts(rows, [target])[0]), ["memory-near-limit"])

    def test_the_query_spans_the_longest_of_window_and_sustain(self):
        _, transport = _artifacts([], sustain="3h")
        self.assertIn("ago(10800s)", transport.queries[0])
        _, transport = _artifacts([], window="4h", sustain="3h")
        self.assertIn("ago(14400s)", transport.queries[0])
        _, transport = _artifacts([], [dict(_TARGET, sustain="5h")])
        self.assertIn("ago(18000s)", transport.queries[0])

    def test_invalid_thresholds_are_refused_naming_the_key(self):
        for kwargs, key in (
            ({"sustain": "soon"}, "sustain"),
            ({"memory_ratio": 1.5}, "memory_ratio"),
            ({"memory_ratio": "high"}, "memory_ratio"),
            ({"max_restarts": 0}, "max_restarts"),
        ):
            with self.subTest(key=key):
                with self.assertRaises(ValueError) as caught:
                    _artifacts([_pod_row()], **kwargs)
                self.assertIn(key, str(caught.exception))

    def test_the_three_classes_on_one_workload_are_three_fingerprints(self):
        oom = _row(ago=timedelta(minutes=10))
        loop = _pod_row(restarts=0, seen=timedelta(minutes=50))
        loop_end = _pod_row(restarts=4, seen=timedelta(minutes=2), samples=_usage(0.90))
        artifacts, _ = _artifacts([oom, loop, loop_end])
        self.assertEqual(_classes(artifacts), ["memory-near-limit", "oom-killed", "restart-loop"])
        self.assertEqual(len({a.failure_signature for a in artifacts}), 1)
        self.assertEqual(len({fingerprint_artifact(a) for a in artifacts}), 3)
        for artifact in artifacts:
            self.assertNotIn("severity", " ".join(artifact.context).lower())


if __name__ == "__main__":
    unittest.main()
