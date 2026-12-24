# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0260 gate clauses 1 and 2: a run caps the issues it creates
per component, files the overflow into one summary issue, reports it, exits 1
and still advances the watermark."""

from __future__ import annotations

import io
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

import specfuse.monitor.cli as cli
from specfuse.monitor.issues import ROLLUP_LABEL

_NOW = datetime(2026, 10, 17, 1, 0, 0, tzinfo=timezone.utc)
_REPO = "acme-widget/repo"


def _component(name, **extra):
    return {
        "name": name, "type": "api", "runner": "local", "diagnose": "manual",
        "autofix": "off", "checks": [{"type": "error-logs"}], **extra,
    }


def _config(*components):
    return {
        "environments": {
            "production": {
                "telemetry": {"provider": "azure_app_insights", "credentials": {"api_key": "ACME_API_KEY"}},
            },
        },
        "components": list(components),
    }


class _Transport:
    def __init__(self, rows):
        self._rows = rows

    def run_query(self, query):
        return list(self._rows)


def _rows(n, prefix="Acme.Error"):
    return [{"type": f"{prefix}{i}", "outerMessage": f"boom {i}"} for i in range(n)]


class _Gh:
    """Recording stub: `gh issue list` serves `listing`; creates are numbered."""

    def __init__(self, listing=()):
        self.listing = list(listing)
        self.calls = []
        self.next = 100

    def __call__(self, args, check=True):
        self.calls.append(list(args))
        if args[:3] == ["gh", "issue", "list"]:
            return SimpleNamespace(returncode=0, stdout=json.dumps(self.listing), stderr="")
        if args[:3] == ["gh", "issue", "create"]:
            self.next += 1
            return SimpleNamespace(
                returncode=0, stdout=f"https://github.com/{_REPO}/issues/{self.next}\n", stderr="")
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def creates(self):
        return [c for c in self.calls if c[:3] == ["gh", "issue", "create"]]

    def finding_creates(self):
        return [c for c in self.creates() if ROLLUP_LABEL not in c]

    def rollup_creates(self):
        return [c for c in self.creates() if ROLLUP_LABEL in c]


def _body(call):
    return call[call.index("--body") + 1]


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def run_cycle(self, config, rows_by_component, gh=None):
        gh = gh if gh is not None else _Gh()
        out = io.StringIO()

        def resolver(module, check_type, binding):
            return _Transport(rows_by_component)

        code = cli.run_cycle(
            config, dry_run=False, repo=_REPO, transport_resolver=resolver,
            gh_runner=gh, now=_NOW, watermark_dir=self.dir, out=out,
        )
        return code, out.getvalue(), gh


class CapHoldsTest(_Base):
    def test_default_cap_is_ten(self):
        _, _, gh = self.run_cycle(_config(_component("web-api")), _rows(25))
        self.assertEqual(len(gh.finding_creates()), 10)
        self.assertEqual(len(gh.rollup_creates()), 1)

    def test_summary_lists_the_other_fifteen(self):
        _, _, gh = self.run_cycle(_config(_component("web-api")), _rows(25))
        body = _body(gh.rollup_creates()[0])
        self.assertEqual(body.count("| Acme.Error") + body.count("| web-api: Acme.Error"), 15)
        self.assertIn("web-api: Acme.Error24", body)
        self.assertNotIn("web-api: Acme.Error0 ", body)
        self.assertIn("| 1 |", body)

    def test_configured_cap(self):
        _, _, gh = self.run_cycle(_config(_component("web-api", issue_cap=3)), _rows(25))
        self.assertEqual(len(gh.finding_creates()), 3)
        self.assertIn("22 more", gh.rollup_creates()[0][gh.rollup_creates()[0].index("--title") + 1])

    def test_second_component_has_its_own_cap(self):
        _, _, gh = self.run_cycle(
            _config(_component("web-api"), _component("worker")), _rows(12))
        self.assertEqual(len(gh.finding_creates()), 20)
        self.assertEqual(len(gh.rollup_creates()), 2)

    def test_existing_issue_is_updated_and_not_counted(self):
        rows = _rows(12)
        _, _, first = self.run_cycle(_config(_component("web-api")), rows)
        listing = []
        for n, call in enumerate(first.finding_creates()):
            listing.append({"number": n + 1, "body": _body(call), "title": "t", "state": "OPEN"})
        _, out, gh = self.run_cycle(
            _config(_component("web-api")), rows, gh=_Gh(listing))
        # ten existing issues: edited past the throttle, not counted toward the cap
        self.assertEqual(len(gh.finding_creates()), 2)
        self.assertEqual(gh.rollup_creates(), [])
        self.assertIn("created 2", out)


class ReportedAndNonZeroTest(_Base):
    def test_overflow_run_reports_exits_one_and_advances_watermark(self):
        code, out, _ = self.run_cycle(_config(_component("web-api")), _rows(25))
        self.assertEqual(code, 1)
        self.assertRegex(
            out, r"created 10, updated 0, throttled 0, rolled up 15 \(summary #\d+\)")
        self.assertTrue((self.dir / "production.json").exists())
        self.assertIn(_NOW.isoformat(), (self.dir / "production.json").read_text())

    def test_no_overflow_has_no_rolled_up_text_and_exits_zero(self):
        code, out, gh = self.run_cycle(_config(_component("web-api")), _rows(10))
        self.assertEqual(code, 0)
        self.assertNotIn("rolled up", out)
        self.assertEqual(gh.rollup_creates(), [])


if __name__ == "__main__":
    unittest.main()
