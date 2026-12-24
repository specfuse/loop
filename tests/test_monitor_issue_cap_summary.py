# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0260 gate clauses 3, 4 and 5: one summary issue per
component, updated by later runs, holding its fingerprints until closed; a
summary failure holds the watermark."""

from __future__ import annotations

import io
import json
import tempfile
import subprocess
import unittest
from datetime import timedelta
from pathlib import Path
from types import SimpleNamespace

import specfuse.monitor.cli as cli
from specfuse.monitor.issues import ROLLUP_LABEL

from tests.test_monitor_issue_cap import _NOW, _REPO, _component, _config, _rows, _Transport

_LATER = _NOW + timedelta(hours=1)


class _Gh:
    """Recording stub. Finding listings serve `findings`; summary listings
    serve `summaries`; `fail` names a call kind ("list", "create", "edit")
    that exits 1 for the summary."""

    def __init__(self, findings=(), summaries=(), fail=None):
        self.findings = list(findings)
        self.summaries = list(summaries)
        self.fail = fail
        self.calls = []
        self.next = 100

    def __call__(self, args, check=True):
        args = list(args)
        self.calls.append(args)
        bad = SimpleNamespace(returncode=1, stdout="", stderr="gh: boom")

        def fails():
            if check:
                raise subprocess.CalledProcessError(1, args, output="", stderr="gh: boom")
            return bad

        if args[:3] == ["gh", "issue", "list"]:
            if ROLLUP_LABEL in args:
                if self.fail == "list":
                    return fails()
                return SimpleNamespace(returncode=0, stdout=json.dumps(self.summaries), stderr="")
            return SimpleNamespace(returncode=0, stdout=json.dumps(self.findings), stderr="")
        if args[:3] == ["gh", "issue", "create"]:
            if ROLLUP_LABEL in args and self.fail == "create":
                return fails()
            self.next += 1
            return SimpleNamespace(
                returncode=0, stdout=f"https://github.com/{_REPO}/issues/{self.next}\n", stderr="")
        if args[:3] == ["gh", "issue", "edit"] and self.fail == "edit":
            return fails()
        return SimpleNamespace(returncode=0, stdout="", stderr="")

    def of(self, kind):
        return [c for c in self.calls if c[:3] == ["gh", "issue", kind]]

    def finding_creates(self):
        return [c for c in self.of("create") if ROLLUP_LABEL not in c]

    def rollup_creates(self):
        return [c for c in self.of("create") if ROLLUP_LABEL in c]


def _body(call):
    return call[call.index("--body") + 1]


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.dir = Path(self._tmp.name)

    def run_cycle(self, config, rows, gh, now=_NOW):
        out = io.StringIO()
        code = cli.run_cycle(
            config, dry_run=False, repo=_REPO,
            transport_resolver=lambda m, c, b: _Transport(rows),
            gh_runner=gh, now=now, watermark_dir=self.dir, out=out,
        )
        return code, out.getvalue()

    def first_run(self, n=25, component="web-api", **extra):
        """A first overflow run; returns the stub's summary as an open issue row."""
        gh = _Gh()
        self.run_cycle(_config(_component(component, **extra)), _rows(n), gh)
        row = {"number": 101 + len(gh.finding_creates()), "state": "OPEN",
               "title": "summary", "body": _body(gh.rollup_creates()[0])}
        return gh, row


def _summary_row(gh_first):
    return gh_first[1]


class SummaryUpdatedTest(_Base):
    def test_second_run_edits_the_summary_once(self):
        first, row = self.first_run()
        gh = _Gh(findings=[
            {"number": n, "body": _body(c), "title": "t", "state": "OPEN"}
            for n, c in enumerate(first.finding_creates(), 1)
        ], summaries=[row])
        code, out = self.run_cycle(_config(_component("web-api")), _rows(25), gh, now=_LATER)
        edits = [c for c in gh.of("edit") if str(row["number"]) in c]
        self.assertEqual(len(edits), 1)
        self.assertEqual(gh.rollup_creates(), [])
        self.assertEqual(gh.finding_creates(), [])
        body = _body(edits[0])
        self.assertIn("| 2 |", body)
        self.assertIn(_LATER.strftime("%Y-%m-%dT%H:%M:%SZ"), body)
        self.assertEqual(code, 0)
        self.assertIn("rolled up 15", out)


class HeldWhileOpenTest(_Base):
    def test_held_fingerprint_under_cap_is_not_filed_on_its_own(self):
        _, row = self.first_run()
        gh = _Gh(summaries=[row])
        # only the 5 lowest-numbered rows recur; they are held (Error10..24)? use held ones
        held_rows = _rows(25)[20:]
        code, out = self.run_cycle(_config(_component("web-api")), held_rows, gh, now=_LATER)
        self.assertEqual(gh.finding_creates(), [])
        self.assertEqual(len(gh.of("edit")), 1)
        self.assertEqual(code, 0)


class ReleasedWhenClosedTest(_Base):
    def test_closed_summary_releases_fingerprints(self):
        gh = _Gh(summaries=[])
        code, out = self.run_cycle(_config(_component("web-api")), _rows(25), gh, now=_LATER)
        self.assertEqual(len(gh.rollup_creates()), 1)
        self.assertEqual(gh.of("edit"), [])
        self.assertEqual(code, 1)

    def test_released_fingerprint_under_cap_gets_its_own_issue(self):
        gh = _Gh(summaries=[])
        self.run_cycle(_config(_component("web-api")), _rows(25)[20:], gh, now=_LATER)
        self.assertEqual(len(gh.finding_creates()), 5)
        self.assertEqual(gh.rollup_creates(), [])


class OwnIssueWinsTest(_Base):
    def test_existing_issue_past_cap_is_updated_not_rolled_up(self):
        rows = _rows(12)
        own = _Gh()
        self.run_cycle(_config(_component("web-api")), rows[10:], own)
        listing = [
            {"number": n, "body": _body(c), "title": "t", "state": "OPEN"}
            for n, c in enumerate(own.finding_creates(), 1)
        ]
        gh = _Gh(findings=listing)
        self.run_cycle(_config(_component("web-api", issue_cap=1)), rows, gh)
        self.assertEqual(len(gh.finding_creates()), 1)
        body = _body(gh.rollup_creates()[0])
        self.assertEqual(body.count("| web-api: Acme.Error"), 9)
        self.assertNotIn("Acme.Error10", body)
        self.assertNotIn("Acme.Error11", body)


class SummaryErrorHoldsWatermarkTest(_Base):
    def _check(self, fail, first_row=False):
        summaries = []
        if first_row:
            summaries = [self.first_run()[1]]
        gh = _Gh(summaries=summaries, fail=fail)
        config = _config(_component("web-api"), _component("worker"))

        def rows_for(module, check_type, binding):
            return _Transport(_rows(25))

        out = io.StringIO()
        marker = self.dir / "production.json"
        marker.write_text(json.dumps({"since": "2026-10-16T00:00:00+00:00"}))
        before = marker.read_text()
        code = cli.run_cycle(
            config, dry_run=False, repo=_REPO, transport_resolver=rows_for,
            gh_runner=gh, now=_NOW, watermark_dir=self.dir, out=out,
        )
        text = out.getvalue()
        self.assertEqual(code, 1)
        self.assertIn("web-api: summary issue errored", text)
        self.assertEqual(marker.read_text(), before)
        return gh, text

    def test_listing_failure(self):
        gh, text = self._check("list")
        self.assertEqual(gh.finding_creates(), [])

    def test_create_failure_other_component_still_files(self):
        gh, text = self._check("create")
        self.assertGreaterEqual(len(gh.finding_creates()), 10)

    def test_edit_failure(self):
        gh, text = self._check("edit", first_row=True)
        self.assertIn("summary issue errored", text)


if __name__ == "__main__":
    unittest.main()
