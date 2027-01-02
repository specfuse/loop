#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3955 — FEAT-LOOP-2026-0266 clause 2: where the close suite runs, and what it
records.

Criterion (verbatim): "It does not run before a `close-intermediate`." and
"writes `close_suite:` (`tree`, `gate_set`, `ran_at`, `ok`, `failing`,
`duration_seconds`)".

`pre_close_verification` is the seat before every closing unit. A
`close-intermediate` gets the broad run there but never the `tier: close` suite:
the fixture's counter gate must not run, and neither a `close_suite:` block nor
a `close_suite_*` event may appear. A terminal `close` does run it, and its
record carries every field the criterion names, with the values the run
produced.
"""

from __future__ import annotations

import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests import test_close_suite_oracle as _oracle
from tests.test_close_suite_oracle import (
    _close_unit_and_gate,
    _count,
    _verification,
)
from tests.test_gate_broad_run import (
    _BroadRunTestCase,
    _CwdRestoringTestCase,
    _read_events,
    scaffold_feature,
)

loop = load_loop()

_CLOSE_SUITE_EVENTS = ("close_suite_result", "close_suite_reused")


def _retype_close_unit(fdir: Path, root: Path, new_type: str) -> None:
    """Rewrite the fixture's closing unit to *new_type* and commit it."""
    wu_file = fdir / "WU-G1-CLOSE.md"
    text = wu_file.read_text()
    wu_file.write_text(text.replace("\ntype: close\n", f"\ntype: {new_type}\n", 1))
    subprocess.run(["git", "-C", str(root), "add", "-A"], check=True,
                   capture_output=True)
    subprocess.run(["git", "-C", str(root), "commit", "-q", "-m",
                    f"closing unit is a {new_type}"], check=True,
                   capture_output=True)


def _frontmatter(text: str) -> dict:
    match = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    assert match, "gate file has no frontmatter"
    return loop._miniyaml.parse(match.group(1))


class CloseSuiteSeatScopeTest(_CwdRestoringTestCase):
    """The seat before a `close-intermediate` returns before the close suite."""

    def _seat(self, unit_type: str, feature_id: str):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter))
            fdir = scaffold_feature(
                root, feature_id, "seat-scope", "feat/seat-scope")
            if unit_type != "close":
                _retype_close_unit(fdir, root, unit_type)
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            self.assertEqual(wu.type, unit_type)
            events_path = fdir / "events.jsonl"
            rc = loop.pre_close_verification(
                wu, gate, fdir, feature_id, events_path, None, cfg)
            events = _read_events(events_path)
            gate_text = (fdir / "GATE-01.md").read_text()
            return rc, _count(counter), events, gate_text

    def test_close_intermediate_seat_runs_no_close_suite(self):
        rc, runs, events, gate_text = self._seat(
            "close-intermediate", "FEAT-2026-8511")
        self.assertIsNone(rc)
        self.assertEqual(
            runs, 0,
            "the tier: close gate must not run before a close-intermediate")
        self.assertNotIn("close_suite", gate_text)
        self.assertFalse(
            [e for e in events if e["event_type"] in _CLOSE_SUITE_EVENTS])
        # The seat still did its broad run: the unit was not skipped outright.
        self.assertTrue(
            [e for e in events if e["event_type"] == "broad_run_result"])

    def test_terminal_close_seat_runs_the_close_suite(self):
        # Control: the same fixture with a terminal close does run it, so the
        # close-intermediate case above is not vacuous.
        rc, runs, events, gate_text = self._seat("close", "FEAT-2026-8512")
        self.assertIsNone(rc)
        self.assertEqual(runs, 1)
        self.assertIn("\nclose_suite:\n", gate_text)
        self.assertEqual(
            len([e for e in events if e["event_type"] == "close_suite_result"]),
            1)


class CloseSuiteRecordTest(_BroadRunTestCase):
    """End to end, the `close_suite:` record carries all six fields."""

    # The oracle's own end-to-end fixture, imported via its module so this
    # file does not collect `CloseSuiteEndToEndTest`'s tests a second time.
    _run_fixture = _oracle.CloseSuiteEndToEndTest._run_fixture

    def test_record_carries_every_field_with_the_run_values(self):
        rc, counter, events, gate_text = self._run_fixture(True)
        self.assertEqual(rc, 0)
        record = _frontmatter(gate_text).get("close_suite")
        self.assertIsInstance(record, dict)
        for key in ("tree", "gate_set", "ran_at", "ok", "failing",
                    "duration_seconds"):
            self.assertIn(key, record, f"close_suite: record lacks {key}")
        self.assertIs(record["ok"], True)
        self.assertEqual(record["failing"], [])
        cfg = loop._miniyaml.parse(_verification(counter))
        self.assertEqual(
            record["gate_set"], loop._reuse_gate_set_digest(cfg, "close"))
        self.assertNotEqual(
            record["gate_set"], loop._reuse_gate_set_digest(cfg, "broad"))
        duration = record["duration_seconds"]
        self.assertIsInstance(duration, (int, float))
        self.assertNotIsInstance(duration, bool)
        self.assertGreaterEqual(duration, 0)
        self.assertTrue(str(record["tree"]))
        self.assertTrue(str(record["ran_at"]))

        result = next(e for e in events
                      if e["event_type"] == "close_suite_result")
        self.assertEqual(result["payload"]["gate_set"], record["gate_set"])

        # The driver's own reader sees the same complete record.
        with tempfile.TemporaryDirectory() as tmp:
            gate_file = Path(tmp) / "GATE-01.md"
            gate_file.write_text(gate_text)
            read = loop.read_gate_close_suite(gate_file)
        self.assertIsNotNone(read)
        self.assertEqual(read["gate_set"], record["gate_set"])
        self.assertEqual(read["duration_seconds"], duration)


if __name__ == "__main__":
    unittest.main()
