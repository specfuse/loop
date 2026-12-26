#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The judge and `lint --closing` read the closing gate's Measurements (#3841).

A multi-gate feature's RETROSPECTIVE.md carries one Measurements section per
gate, each under its `## Gate N` heading. Both readers sliced the first
"Measurements" heading in the file, which is gate 1's: the terminal close's
`feature_oracle` verdict was invisible to close-n, and the judge was handed
gate 1's measurements as the closing gate's evidence. Seen on
FEAT-LOOP-2026-0262's gate 3 close.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_lint

load_lint()

from specfuse.loop import judge  # noqa: E402
from specfuse.loop import lint_closing as lc  # noqa: E402

MULTI_GATE_RETRO = """# Retrospective

## Gate 1

### Measurements

Gate 1 numbers only.

## Gate 2

### Measurements

Gate 2 numbers only.

### feature_oracle: PASS

`python3 -m unittest tests.test_gate_two -v -b` exited 0.
"""

SINGLE_GATE_RETRO = """# Retrospective

## Measurements

Single gate numbers.

### feature_oracle: PASS

`python3 -m unittest tests.test_one` exited 0.

## Retrospective

Prose.
"""


class _Feature:
    def __init__(self, root: Path, retro: str, gates: int):
        self.dir = root / ".specfuse" / "features" / "FEAT-9999-test"
        self.dir.mkdir(parents=True)
        self.gates = []
        for n in range(1, gates + 1):
            name = f"GATE-{n:02d}.md"
            (self.dir / name).write_text(
                f'---\ngate: {n}\nstatus: open\nfeature_oracle: '
                f'"python3 -m unittest tests.test_gate"\n---\n\n# Gate {n}\n\n'
                f"## Definition of done\n\nGate {n} done.\n")
            self.gates.append({"gate": n, "file": name})
        (self.dir / "RETROSPECTIVE.md").write_text(retro)

    def ctx(self, gate_num: int) -> "lc.ClosingContext":
        return lc.ClosingContext(
            feature_dir=self.dir, repo_root=self.dir.parents[2], plan_fm={},
            gates=self.gates, wu_id=f"FEAT-9999/G{gate_num}-CLOSE",
            wu_type="close", gate_num=gate_num, wfm={}, wbody="")


class TestClosingGateMeasurements(unittest.TestCase):

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_close_n_finds_the_closing_gates_oracle_verdict(self):
        f = _Feature(self.root, MULTI_GATE_RETRO, gates=2)
        self.assertEqual(
            lc.check_feature_oracle_verdict_recorded(None, f.ctx(2)), (True, ""))

    def test_close_n_does_not_borrow_a_later_gates_verdict(self):
        f = _Feature(self.root, MULTI_GATE_RETRO, gates=2)
        ok, reason = lc.check_feature_oracle_verdict_recorded(None, f.ctx(1))
        self.assertFalse(ok)
        self.assertIn("gate 1", reason)

    def test_judge_gets_the_closing_gates_measurements(self):
        f = _Feature(self.root, MULTI_GATE_RETRO, gates=2)
        bundle = judge.build_judge_bundle(f.dir, 2, diff_text="")
        self.assertIn("Gate 2 numbers only.", bundle.measurements)
        self.assertNotIn("Gate 1 numbers only.", bundle.measurements)

    def test_single_gate_retrospective_is_read_as_before(self):
        f = _Feature(self.root, SINGLE_GATE_RETRO, gates=1)
        self.assertEqual(
            lc.check_feature_oracle_verdict_recorded(None, f.ctx(1)), (True, ""))
        bundle = judge.build_judge_bundle(f.dir, 1, diff_text="")
        self.assertIn("feature_oracle: PASS", bundle.measurements)
        self.assertNotIn("Prose.", bundle.measurements)


if __name__ == "__main__":
    unittest.main()
