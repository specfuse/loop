#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0266 clause 5 (#3956) — a refused close gate and the
printed brief.

Criterion (verbatim): "A gate the environment refused takes the
`could_not_run` path." and "prints a message carrying the six headings of
`escalation._PART_HEADINGS`."

`RedCloseSuiteTest` reads the event's `message` and
`FormatCloseSuiteFailureTest` the formatter, so neither the refused-gate
branch of the close suite nor the printing of the brief was pinned. These
tests drive the real driver over a real `tier: close` gate and read stdout.
The last test pins decision 10: a close gate whose `needs:` names a gate
outside the close set is a configuration error, and the gate never runs.
"""

from __future__ import annotations

import contextlib
import io
import os
import tempfile
import unittest
from pathlib import Path

from specfuse.loop import escalation
from tests._loop_loader import load_loop
from tests._workspace import integration_workspace
from tests.test_close_suite_oracle import _close_unit_and_gate, _count
from tests.test_gate_broad_run import (
    _BroadRunTestCase,
    _fake_dispatch,
    _read_events,
    _read_frontmatter,
    scaffold_feature,
)

loop = load_loop()


def _verification(close_gate: str) -> str:
    """A `code` set with a passing `tests` gate and *close_gate* (the YAML
    lines of one `tier: close` gate)."""
    return (
        "code:\n  - name: tests\n    command: \"true\"\n"
        + close_gate
        + "doc:\n  - name: noop\n    command: \"true\"\n"
        "plannext:\n  - name: noop\n    command: \"true\"\n")


def _close_gate(counter: Path, tail: str, extra: str = "") -> str:
    """A `functional` close gate that counts its runs in *counter* (outside
    the repository), then runs *tail*."""
    return (
        "  - name: functional\n"
        f"    command: \"echo run >> '{counter}'; {tail}\"\n"
        "    tier: close\n"
        + extra)


class _Recorder:
    """The one backend call the red path makes."""

    def __init__(self):
        self.calls = []

    def set_gate(self, gate, status):
        self.calls.append((gate.number, status))


class RefusedCloseGateTest(_BroadRunTestCase):

    def _run(self, feature_id: str, slug: str, tail: str):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(_close_gate(counter, tail)))
            fdir = scaffold_feature(root, feature_id, slug, f"feat/{slug}")
            self._patch("dispatch", _fake_dispatch)
            self._patch(
                "run_judge_session",
                lambda prompt, *, timeout=None: (
                    "```result\nverdict: met\n```", None))
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = loop.run(None, dry_run=False)
            return (rc, out.getvalue(), _count(counter),
                    _read_events(fdir / "events.jsonl"),
                    _read_frontmatter(fdir / "GATE-01.md"),
                    _read_frontmatter(fdir / "WU-G1-CLOSE.md"))

    def test_refused_close_gate_escalates_as_could_not_run(self):
        rc, out, runs, events, gate_fm, close_fm = self._run(
            "FEAT-2026-8521", "cnr-close",
            "echo 'Error: listen EPERM: operation not permitted "
            "127.0.0.1'; false")
        self.assertEqual(rc, 1)
        self.assertEqual(runs, 1)
        self.assertEqual(gate_fm.get("status"), "awaiting_review")
        self.assertNotEqual(close_fm.get("status"), "done")
        escalations = [e["payload"] for e in events
                       if e["event_type"] == "human_escalation"]
        self.assertEqual(
            [p["reason"] for p in escalations], ["could_not_run"],
            escalations)
        payload = escalations[0]
        self.assertEqual(payload["gate"], 1)
        self.assertEqual(payload["failing_gate"], "functional")
        self.assertEqual(payload["marker"], "listen EPERM")
        self.assertEqual(payload["failure_class"], "sandbox")
        self.assertEqual(
            [g["gate"] for g in payload["failing_gates"]], ["functional"])
        self.assertIn("could not run: functional, listen EPERM",
                      payload["message"])
        # The refusal brief is printed, not only logged.
        self.assertIn("could not run: functional, listen EPERM", out)
        self.assertIn("listen EPERM: operation not permitted", out)

    def test_red_close_gate_prints_the_six_part_brief(self):
        rc, out, runs, events, gate_fm, _close_fm = self._run(
            "FEAT-2026-8522", "red-close-print", "false")
        self.assertEqual(rc, 1)
        self.assertEqual(runs, 1)
        self.assertEqual(gate_fm.get("status"), "awaiting_review")
        reasons = [e["payload"]["reason"] for e in events
                   if e["event_type"] == "human_escalation"]
        self.assertEqual(reasons, ["close_suite_gate_failure"])
        for heading in escalation._PART_HEADINGS:
            self.assertIn(f"## {heading}", out)
        self.assertIn("functional", out)
        self.assertNotIn("could not run", out)


class CloseGateNeedsOutsideTheSetTest(_BroadRunTestCase):
    """Decision 10: the close set is filtered before ordering, so a close
    gate needing a gate outside it is a configuration error, not a run."""

    def test_needs_outside_the_close_set_is_a_configuration_error(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        counter = Path(tmp.name) / "counter.txt"
        feature_id = "FEAT-2026-8523"
        with integration_workspace() as root:
            os.chdir(root)
            (root / ".specfuse/verification.yml").write_text(
                _verification(_close_gate(
                    counter, "true", "    needs: [tests]\n")))
            fdir = scaffold_feature(
                root, feature_id, "close-needs", "feat/close-needs")
            cfg = loop._miniyaml.parse(
                (root / ".specfuse/verification.yml").read_text())
            wu, gate = _close_unit_and_gate(fdir)
            backend = _Recorder()
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = loop.pre_close_verification(
                    wu, gate, fdir, feature_id, fdir / "events.jsonl",
                    backend, cfg)
            events = _read_events(fdir / "events.jsonl")

        self.assertEqual(rc, 1)
        self.assertEqual(_count(counter), 0)
        self.assertEqual(backend.calls, [(1, "awaiting_review")])
        escalations = [e["payload"] for e in events
                       if e["event_type"] == "human_escalation"]
        self.assertEqual(
            [p["reason"] for p in escalations], ["close_suite_gate_failure"])
        [failing] = escalations[0]["failing_gates"]
        self.assertEqual(failing["gate"], "configuration")
        self.assertEqual(failing["failure_class"], "configuration_error")
        self.assertIn("no 'tests' gate is configured in this set",
                      failing["failure_signature"])
        self.assertIn("configuration", out.getvalue())


if __name__ == "__main__":
    unittest.main()
