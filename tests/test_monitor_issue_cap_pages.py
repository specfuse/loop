# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""FEAT-LOOP-2026-0260 gate clause 7: a summary that outgrows one issue body
continues on further pages (#3827)."""

from __future__ import annotations

import json
import re
import unittest
from datetime import timedelta

from specfuse.monitor.issues import ROLLUP_LABEL, _parse_rollup_meta

from tests.test_monitor_issue_cap import _NOW, _component, _config, _rows as _rows_base
from tests.test_monitor_issue_cap_summary import _Base, _Gh, _body

_LATER = _NOW + timedelta(hours=1)
_N = 410
_PREFIX = "Acme.Services.Orders.Handlers.UnexpectedFailureWhileProcessingTheOrderQueue.Error"


def _rows(n):
    return _rows_base(n, prefix=_PREFIX)


def _page_rows(gh):
    """The run's created summary pages as open issue rows, numbered by creation."""
    out = []
    for call in gh.rollup_creates():
        number = 500 + len(out)
        out.append({"number": number, "state": "OPEN", "title": "page", "body": _body(call)})
    return out


def _held(rows):
    return [set(_parse_rollup_meta(r["body"])) for r in rows]


class LargeOverflowFitsTest(_Base):
    def test_four_hundred_overflow_fingerprints_fit_on_pages(self):
        gh = _Gh()
        code, out = self.run_cycle(_config(_component("web-api")), _rows(_N), gh)
        self.assertEqual(len(gh.finding_creates()), 10)
        self.assertGreaterEqual(len(gh.rollup_creates()), 2)
        bodies = [_body(c) for c in gh.of("create") if ROLLUP_LABEL in c]
        for body in bodies:
            # GitHub's own limit, written out: raising the constant must not raise the bound.
            self.assertLessEqual(len(body), 65536)
        sets = _held(_page_rows(gh))
        union = set().union(*sets)
        self.assertEqual(sum(len(s) for s in sets), len(union))
        self.assertEqual(len(union), 400)
        self.assertEqual(code, 1)
        self.assertIn("(page 2)", bodies[1])
        self.assertTrue(re.search(r"summary #\d+, #\d+", out))
        stamp = json.loads((self.dir / "production.json").read_text())
        self.assertIn(_NOW.strftime("%Y-%m-%dT%H:%M:%S"), json.dumps(stamp))


class PagesUpdatedTest(_Base):
    def _first(self):
        gh = _Gh()
        self.run_cycle(_config(_component("web-api")), _rows(_N), gh)
        return gh, _page_rows(gh)

    def test_second_run_edits_each_page_at_most_once(self):
        _, pages = self._first()
        gh = _Gh(summaries=pages)
        code, _ = self.run_cycle(_config(_component("web-api")), _rows(_N), gh, now=_LATER)
        self.assertEqual(gh.rollup_creates(), [])
        numbers = [c[3] for c in gh.of("edit")]
        self.assertEqual(len(numbers), len(set(numbers)))
        self.assertGreaterEqual(len(numbers), 2)
        for call in gh.of("edit"):
            for meta in _parse_rollup_meta(_body(call)).values():
                self.assertEqual(meta["occurrences"], 2)
        self.assertEqual(code, 0)

    def test_only_page_one_recurring_edits_page_one_only(self):
        _, pages = self._first()
        first = _held(pages)[0]
        rows = _rows(_N)
        titles = {e["title"] for e in _parse_rollup_meta(pages[0]["body"]).values()}
        rows = [r for r in rows if f"web-api: {r['type']}" in titles]
        self.assertTrue(rows)
        gh = _Gh(summaries=pages)
        self.run_cycle(_config(_component("web-api")), rows, gh, now=_LATER)
        self.assertEqual([c[3] for c in gh.of("edit")], [str(pages[0]["number"])])
        self.assertEqual(gh.of("create"), [])
        self.assertTrue(first)


class ClosedPageReleasesOnlyItsOwnTest(_Base):
    def test_closed_page_releases_only_its_fingerprints(self):
        gh0 = _Gh()
        self.run_cycle(_config(_component("web-api")), _rows(_N), gh0)
        pages = _page_rows(gh0)
        titles1 = {e["title"] for e in _parse_rollup_meta(pages[0]["body"]).values()}
        titles2 = {e["title"] for e in _parse_rollup_meta(pages[1]["body"]).values()}
        row1 = next(r for r in _rows(_N) if f"web-api: {r['type']}" in titles1)
        row2 = next(r for r in _rows(_N) if f"web-api: {r['type']}" in titles2)
        gh = _Gh(summaries=pages[1:])
        self.run_cycle(_config(_component("web-api")), [row1, row2], gh, now=_LATER)
        creates = gh.finding_creates()
        self.assertEqual(len(creates), 1)
        self.assertIn(row1["type"], " ".join(creates[0]))
        self.assertEqual([c[3] for c in gh.of("edit")], [str(pages[1]["number"])])


if __name__ == "__main__":
    unittest.main()
