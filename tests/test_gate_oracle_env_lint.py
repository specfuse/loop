#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Gate-level `oracle_env` lint and docs (FEAT-LOOP-2026-0261/T04)."""

from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from tests._loop_loader import load_lint

lint_plan = load_lint()
ROOT = Path(__file__).resolve().parent.parent


def _feature(tmpdir: str, gate_lines: str) -> Path:
    feature = Path(tmpdir) / "feature"
    feature.mkdir()
    (feature / "PLAN.md").write_text(
        "---\nfeature_id: FEAT-2026-9996\ntitle: t\nbranch: feat/x\n"
        "roadmap_goal: g\nstatus: active\n---\n\n# Plan\n\n```yaml\n"
        "gates:\n  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
        "      - id: FEAT-2026-9996/T01\n        file: WU-01-x.md\n"
        "        depends_on: []\n```\n"
    )
    (feature / "GATE-01.md").write_text(
        f"---\ngate: 1\nstatus: open\n{gate_lines}---\n\n# Gate 1\n"
    )
    return feature


def _run(gate_lines: str) -> tuple[list[str], str]:
    with tempfile.TemporaryDirectory() as tmpdir:
        feature = _feature(tmpdir, gate_lines)
        buf = io.StringIO()
        with redirect_stdout(buf):
            fm, _ = lint_plan.read_frontmatter(feature / "PLAN.md")
            errs = lint_plan.lint_gate_oracle_env(feature, fm)
        return errs, buf.getvalue()


class OracleEnvTypeTest(unittest.TestCase):
    def test_valid_values_clean(self):
        for v in ("macos_local", "github_actions_ci"):
            errs, out = _run(f"oracle_env: {v}\n")
            self.assertEqual(errs, [])
            self.assertEqual(out, "")

    def test_bad_values_error(self):
        for line in ("oracle_env: 3\n", 'oracle_env: ""\n'):
            errs, _ = _run(line)
            self.assertEqual(len(errs), 1, line)
            self.assertTrue(errs[0].startswith("ERROR:"))
            self.assertIn("oracle_env", errs[0])


class LiveOracleWarnTest(unittest.TestCase):
    ORACLE = 'feature_oracle: "curl -s localhost:8080/health"\n'

    def test_warns_without_env(self):
        errs, out = _run(self.ORACLE)
        self.assertEqual(errs, [])
        self.assertIn("WARN:", out)
        self.assertIn("oracle_env", out)

    def test_quiet_with_env(self):
        errs, out = _run(self.ORACLE + "oracle_env: macos_local\n")
        self.assertEqual(errs, [])
        self.assertEqual(out, "")

    def test_plain_oracle_quiet(self):
        _, out = _run('feature_oracle: "pytest -q"\n')
        self.assertEqual(out, "")


class DocsTest(unittest.TestCase):
    def test_template_copies(self):
        a = (ROOT / ".specfuse/templates/GATE.template.md").read_bytes()
        b = (ROOT / "specfuse/loop/data/templates/GATE.template.md").read_bytes()
        self.assertIn(b"oracle_env", a)
        self.assertEqual(a, b)

    def test_methodology_copies(self):
        a = (ROOT / "docs/methodology.md").read_text()
        b = (ROOT / "specfuse/loop/data/docs/methodology.md").read_text()
        self.assertEqual(a, b)
        start = a.index("- `feature_oracle`")
        entry = a[start:a.index("- `produces`", start)]
        for tok in ("oracle_env", "settled_by_driver_record", "judged"):
            self.assertIn(tok, entry)


if __name__ == "__main__":
    unittest.main()
