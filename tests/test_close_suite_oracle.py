#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0266 gate-1 oracle — a driver-run `tier: close` suite.

A `tier: close` gate runs once per tree, immediately before a gate's terminal
`close`, and is recorded in the gate file's `close_suite:` block. The fixture's
close gate appends a line to a counter file OUTSIDE the repository each time it
runs, so a run is countable without reading any driver internals.

No test dispatches a real agent session; `_run_gate_set` is the real one, so the
counter gate really executes as a subprocess.
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_gate_broad_run import (
    _BroadRunTestCase,
    _CwdRestoringTestCase,
    _fake_dispatch,
    _read_events,
    _read_frontmatter,
    scaffold_feature,
)

loop = load_loop()


def _verification(counter: "Path | None") -> str:
    """`code` set with `tests` and, when *counter* is given, a `tier: close`
    gate that appends one line to *counter* each time it runs."""
    text = "code:\n  - name: tests\n    command: \"true\"\n"
    if counter is not None:
        text += (
            "  - name: functional\n"
            f"    command: \"echo run >> '{counter}'\"\n"
            "    tier: close\n"
        )
    text += (
        "doc:\n  - name: noop\n    command: \"true\"\n"
        "plannext:\n  - name: noop\n    command: \"true\"\n"
    )
    return text


def _git(root: Path, *args: str) -> None:
    subprocess.run(["git", "-C", str(root), *args], check=True,
                   capture_output=True)


def _count(counter: Path) -> int:
    return len(counter.read_text().splitlines()) if counter.exists() else 0


class CloseSuiteEndToEndTest(_BroadRunTestCase):

    def _run_fixture(self, with_close_gate: bool):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter if with_close_gate else None))
            fdir = scaffold_feature(
                root, "FEAT-2026-8501", "close-suite", "feat/close-suite")
            # The real gate runner: the counter gate must really execute.
            self._patch("dispatch", _fake_dispatch)
            self._patch(
                "run_judge_session",
                lambda prompt, *, timeout=None: (
                    "```result\nverdict: met\n```", None),
            )
            rc = loop.run(None, dry_run=False)
            events = _read_events(fdir / "events.jsonl")
            gate_text = (fdir / "GATE-01.md").read_text()
            return rc, counter, events, gate_text

    def test_first_terminal_close_runs_close_suite_once(self):
        rc, counter, events, gate_text = self._run_fixture(True)
        self.assertEqual(rc, 0)
        self.assertEqual(
            _count(counter), 1,
            "the tier: close gate must run exactly once: not per attempt, "
            "not in the broad run, only before the terminal close")
        results = [e for e in events if e["event_type"] == "close_suite_result"]
        self.assertEqual(len(results), 1)
        self.assertIs(results[0]["payload"]["ok"], True)
        self.assertEqual(results[0]["payload"]["failing"], [])
        self.assertIn("\nclose_suite:\n", gate_text)
        self.assertRegex(gate_text, r"close_suite:\n  tree: \S+\n  ran_at: ")

    def test_fixture_with_no_close_gate_gets_no_block_and_no_event(self):
        rc, counter, events, gate_text = self._run_fixture(False)
        self.assertEqual(rc, 0)
        self.assertEqual(_count(counter), 0)
        self.assertNotIn("close_suite", gate_text)
        self.assertFalse(
            [e for e in events if e["event_type"] == "close_suite_result"])


class TierResolutionTest(_CwdRestoringTestCase):

    GATES = [
        {"name": "a", "command": "true"},
        {"name": "b", "command": "true", "tier": "broad"},
        {"name": "c", "command": "true", "tier": "close"},
    ]

    def test_close_returns_only_close_gates(self):
        names = [g["name"] for g in loop.resolve_gate_tiers(self.GATES, "close")]
        self.assertEqual(names, ["c"])

    def test_narrow_and_broad_never_return_a_close_gate(self):
        for tier in ("narrow", "broad"):
            names = [g["name"] for g in loop.resolve_gate_tiers(self.GATES, tier)]
            self.assertNotIn("c", names, tier)
        self.assertEqual(
            [g["name"] for g in loop.resolve_gate_tiers(self.GATES, "narrow")],
            ["a"])
        self.assertEqual(
            [g["name"] for g in loop.resolve_gate_tiers(self.GATES, "broad")],
            ["a", "b"])

    def test_gate_tiers_constant(self):
        self.assertEqual(loop.GATE_TIERS, ("narrow", "broad", "close"))

    def test_probe_baseline_does_not_run_a_close_gate(self):
        with integration_workspace() as root:
            os.chdir(root)
            counter = root.parent / "baseline-counter.txt"
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter))
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            self.assertEqual(loop.probe_baseline(root, cfg), [])
            self.assertEqual(_count(counter), 0)


class ReCloseTest(_CwdRestoringTestCase):

    def test_reclose_reuses_across_specfuse_only_and_reruns_on_code_change(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter))
            fdir = scaffold_feature(
                root, "FEAT-2026-8502", "re-close", "feat/re-close")
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            events_path = fdir / "events.jsonl"

            def call():
                return loop.pre_close_verification(
                    wu, gate, fdir, "FEAT-2026-8502", events_path, None, cfg)

            self.assertIsNone(call())
            self.assertEqual(_count(counter), 1)

            # A `.specfuse/`-only commit leaves the key where it was.
            (root / ".specfuse" / "note.md").write_text("bookkeeping\n")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "specfuse only")
            self.assertIsNone(call())
            self.assertEqual(_count(counter), 1)
            reused = [e for e in _read_events(events_path)
                      if e["event_type"] == "close_suite_reused"]
            self.assertEqual(len(reused), 1)

            # A commit adding code moves it.
            (root / "src").mkdir(exist_ok=True)
            (root / "src" / "x.py").write_text("X = 1\n")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "code")
            self.assertIsNone(call())
            self.assertEqual(_count(counter), 2)
            fm = _read_frontmatter(fdir / "GATE-01.md")
            self.assertEqual(fm.get("status"), "open")


class ChangelogOnlyReCloseTest(_CwdRestoringTestCase):

    def test_changelog_commit_leaves_the_counter_unchanged(self):
        from unittest import mock

        from specfuse.loop import changelog_fragments

        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root, \
                mock.patch.object(loop, "REPO_ROOT", root):
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(counter))
            fdir = scaffold_feature(
                root, "FEAT-2026-8503", "changelog-re-close", "feat/cl-re-close")
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            events_path = fdir / "events.jsonl"

            def call():
                return loop.pre_close_verification(
                    wu, gate, fdir, "FEAT-2026-8503", events_path, None, cfg)

            self.assertIsNone(call())
            self.assertEqual(_count(counter), 1)

            changelog_fragments.add(
                root, entry_class="added", trace="FEAT-2026-8503",
                summary="the close's own entry")
            _git(root, "add", "-A")
            _git(root, "commit", "-q", "-m", "changelog")
            self.assertIsNone(call())
            self.assertEqual(_count(counter), 1)


def _close_unit_and_gate(fdir):
    """The fixture's close unit and its gate, via the driver's own loaders."""
    _fm, gates = loop.load_graph(fdir)
    gate = gates[0]
    ref = next(r for r in gate.refs if r["id"].endswith("/G1-CLOSE"))
    return loop.load_wu(fdir, ref), gate


if __name__ == "__main__":
    unittest.main()
