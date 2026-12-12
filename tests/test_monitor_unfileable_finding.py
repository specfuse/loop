# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3696: one finding that cannot be filed no longer holds the environment's
watermark back forever.

A filing error holds the watermark (#3579) so the window is retried. When the
same fingerprint fails on every retry (#3689's oversized title, #3656's labels),
the window never advances and the environment is stuck: 35 cycles in a row on
one consumer. After `FILING_HOLD_LIMIT` consecutive failures of one fingerprint
the monitor stops holding the watermark for it: the window advances, the
fingerprint is still tried each cycle, and each failure is named. A success
clears its count.
"""

from __future__ import annotations

import io
import tempfile
import unittest
from pathlib import Path

import specfuse.monitor.cli as cli
from tests.test_monitor_finding_listing_limit import (
    _ENVIRONMENT,
    _NOW,
    _REPO,
    _component,
    _GhRepo,
    _resolver,
)


class UnfileableFindingStopsHoldingTheWatermark(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.watermark_dir = Path(tmp.name)
        self.watermark = self.watermark_dir / "production.json"

    def _cycle(self, gh):
        out = io.StringIO()
        code = cli.run_cycle(
            {"environments": {"production": _ENVIRONMENT},
             "components": [_component("order-worker"), _component("web-api")]},
            dry_run=False, repo=_REPO, transport_resolver=_resolver, gh_runner=gh,
            now=_NOW, watermark_dir=self.watermark_dir, out=out,
        )
        return code, out.getvalue()

    def test_watermark_held_until_the_limit_then_advances(self):
        gh = _GhRepo([], fail_create_for=("order-worker",))

        for cycle in range(1, cli.FILING_HOLD_LIMIT):
            code, output = self._cycle(gh)
            self.assertEqual(code, 1, f"cycle {cycle}")
            self.assertFalse(self.watermark.exists(), f"held on cycle {cycle}")
            self.assertIn("filing errored", output)

        code, output = self._cycle(gh)

        self.assertTrue(self.watermark.exists(), "the window must advance at the limit")
        self.assertIn("production/order-worker: filing failed", output)
        self.assertIn(f"{cli.FILING_HOLD_LIMIT} cycles in a row", output)
        self.assertIn("HTTP 502", output)
        self.assertEqual(code, 1, "an unfiled finding still fails the cycle")
        self.assertIn("production/web-api: 1 finding(s) — created 1", output)

    def test_it_is_still_tried_and_named_on_later_cycles(self):
        gh = _GhRepo([], fail_create_for=("order-worker",))
        for _ in range(cli.FILING_HOLD_LIMIT):
            self._cycle(gh)
        self.watermark.unlink()

        code, output = self._cycle(gh)

        self.assertIn("production/order-worker: filing failed", output)
        self.assertTrue(self.watermark.exists())

    def test_a_success_clears_the_count(self):
        gh = _GhRepo([], fail_create_for=("order-worker",))
        for _ in range(cli.FILING_HOLD_LIMIT - 1):
            self._cycle(gh)

        code, _ = self._cycle(_GhRepo([]))
        self.assertEqual(code, 0)
        self.watermark.unlink()

        code, output = self._cycle(gh)

        self.assertEqual(code, 1)
        self.assertFalse(self.watermark.exists(), "the count restarted at one")
        self.assertIn("filing errored", output)

    def test_a_fingerprint_not_tried_this_cycle_loses_its_count(self):
        gh = _GhRepo([], fail_create_for=("order-worker",))
        for _ in range(cli.FILING_HOLD_LIMIT - 1):
            self._cycle(gh)
        failures = self.watermark_dir / "production.filing-failures.json"
        self.assertTrue(failures.exists())

        out = io.StringIO()
        cli.run_cycle(
            {"environments": {"production": _ENVIRONMENT},
             "components": [_component("web-api")]},
            dry_run=False, repo=_REPO, transport_resolver=_resolver, gh_runner=gh,
            now=_NOW, watermark_dir=self.watermark_dir, out=out,
        )

        self.assertFalse(failures.exists())


if __name__ == "__main__":
    unittest.main()
