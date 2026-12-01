"""#3656: a finding's labels fit GitHub's 50-character limit.

GitHub rejects a label name over 50 characters (HTTP 422), so a component
whose name is longer than 40 characters could never be filed: the
`gh label create component:<name>` call failed, the filing errored, and the
environment's watermark was held back every cycle. The component name cannot
be shortened by the operator, because it must equal the runtime role name the
telemetry queries filter on.
"""

from __future__ import annotations

import json
import unittest
from types import SimpleNamespace

from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.issues import FINDING_LABEL, record_finding

_REPO = "acme-widget/repo"
_LONG = "on-staffing-plan-roster-generation-requested"  # 44 characters
_GITHUB_LABEL_LIMIT = 50


def _artifact(component):
    return FailureArtifact(
        component=component,
        check_type="error-logs",
        failure_class="exception",
        failure_signature="System.InvalidOperationException",
        observed_text="boom",
        target_coordinates={},
    )


class _Runner:
    """An empty listing, then a successful `gh issue create`."""

    def __init__(self):
        self.calls = []

    def __call__(self, args, check=True):
        self.calls.append(args)
        if args[:3] == ["gh", "issue", "list"]:
            return SimpleNamespace(returncode=0, stdout=json.dumps([]), stderr="")
        return SimpleNamespace(
            returncode=0, stdout=f"https://github.com/{_REPO}/issues/7\n", stderr="")

    def created_labels(self):
        create = next(c for c in self.calls if c[:3] == ["gh", "issue", "create"])
        return [create[i + 1] for i, arg in enumerate(create) if arg == "--label"]


def _file(component, ensure_label=None):
    runner = _Runner()
    ensured = []

    def default_ensure(name):
        if len(name) > _GITHUB_LABEL_LIMIT:
            raise RuntimeError(f"name is too long (maximum is 50 characters): {name}")
        ensured.append(name)

    number = record_finding(
        "f" * 64, _artifact(component), _REPO, runner=runner, now=1000.0,
        ensure_label=ensure_label or default_ensure,
    )
    return number, runner, ensured


class TestComponentLabelLength(unittest.TestCase):

    def test_a_long_component_is_filed_with_labels_github_accepts(self):
        number, runner, ensured = _file(_LONG)
        self.assertEqual(number, "7")
        labels = runner.created_labels()
        for label in labels:
            self.assertLessEqual(len(label), _GITHUB_LABEL_LIMIT, label)
        component = [label for label in labels if label.startswith("component:")]
        self.assertEqual(len(component), 1)
        self.assertTrue(component[0].startswith("component:on-staffing-plan"), component)
        self.assertIn(component[0], ensured)

    def test_the_shortened_label_is_deterministic_and_distinct(self):
        twin = _LONG[:-1] + "x"
        first = [lb for lb in _file(_LONG)[1].created_labels() if lb.startswith("component:")]
        again = [lb for lb in _file(_LONG)[1].created_labels() if lb.startswith("component:")]
        other = [lb for lb in _file(twin)[1].created_labels() if lb.startswith("component:")]
        self.assertEqual(first, again)
        self.assertNotEqual(first, other)

    def test_a_name_that_fits_keeps_its_label_unchanged(self):
        _number, runner, _ensured = _file("orders-worker")
        self.assertEqual(
            runner.created_labels(),
            [FINDING_LABEL, "component:orders-worker", "check:error-logs"])

    def test_a_label_that_cannot_be_created_does_not_stop_the_filing(self):
        def failing_ensure(name):
            if name.startswith("component:"):
                raise RuntimeError("HTTP 422: Validation Failed")

        number, runner, _ensured = _file("orders-worker", ensure_label=failing_ensure)
        self.assertEqual(number, "7")
        self.assertEqual(runner.created_labels(), [FINDING_LABEL, "check:error-logs"])


if __name__ == "__main__":
    unittest.main()
