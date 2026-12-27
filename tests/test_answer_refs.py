#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Tests for answer references on human-only fields (FEAT-LOOP-2026-0268).

The lint resolves references through a fake `specfuse` executable put first on
PATH. The fake reads its answers from a JSON file named by an environment
variable and exits 2 for an unknown reference. No real orchestrator is needed.
"""

from __future__ import annotations

import json
import os
import stat
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import load_lint

lint_plan = load_lint()

REF = "INIT-2026-0001#needs_human/rearm-1"
TEXT = "Operator approved: the gh auth needs an unsandboxed run."

_FAKE = """\
#!{python}
import json, os, sys
argv = sys.argv[1:]
if argv[:3] != ["pm", "answer", "show"] or "--ref" not in argv or "--json" not in argv \\
        or "--state-root" not in argv:
    sys.exit(64)
ref = argv[argv.index("--ref") + 1]
root = argv[argv.index("--state-root") + 1]
if root != os.environ["FAKE_EXPECT_STATE"]:
    sys.exit(64)
with open(os.environ["FAKE_ANSWERS"]) as fh:
    answers = json.load(fh)
if ref not in answers:
    sys.exit(2)
print(json.dumps(answers[ref]))
"""

_PLAN = """\
---
feature_id: {fid}
title: answer refs fixture
branch: feat/answer-refs-fixture
roadmap_goal: exercise the answer-reference lint
status: active
---

# Plan

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: {fid}/T01
        file: WU-01-impl.md
        depends_on: []
```
"""

_BODY = """\
**Context.**
Fixture.

**Acceptance criteria.**
The code works.

**Do not touch.**
Nothing.

**Verification.**
code gates.

**Escalation triggers.**
Emit blocked if anything is wrong.
"""


def _answer(text: str) -> dict:
    return {
        "kind": "needs_human", "ref": REF, "initiative": "INIT-2026-0001",
        "id": "rearm-1", "what": "re-arm T01",
        "answer": {"text": text, "at": "2026-12-01T10:00:00+00:00", "via": "cli"},
    }


class _Base(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.root = Path(self._tmp.name)
        bindir = self.root / "bin"
        bindir.mkdir()
        fake = bindir / "specfuse"
        fake.write_text(_FAKE.format(python=sys.executable))
        fake.chmod(fake.stat().st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)
        self.state = str(self.root / "orch-state")
        self.answers = self.root / "answers.json"
        self.answers.write_text(json.dumps({REF: _answer(TEXT)}))
        env = {
            "PATH": f"{bindir}{os.pathsep}{os.environ.get('PATH', '')}",
            "FAKE_ANSWERS": str(self.answers),
            "FAKE_EXPECT_STATE": self.state,
            "SPECFUSE_ORCH_STATE": self.state,
        }
        patcher = mock.patch.dict(os.environ, env)
        patcher.start()
        self.addCleanup(patcher.stop)

    def feature(self, fid: str, reason: str, ref: str) -> Path:
        feature = self.root / "feature"
        feature.mkdir(exist_ok=True)
        (feature / "PLAN.md").write_text(_PLAN.format(fid=fid))
        (feature / "GATE-01.md").write_text("---\ngate: 1\nstatus: open\n---\n\n# Gate 1\n")
        (feature / "WU-01-impl.md").write_text(
            "---\n"
            f"id: {fid}/T01\n"
            "type: implementation\n"
            "status: draft\n"
            "attempts: 0\n"
            "planned_cost_usd: 0.50\n"
            "re_arm_count: 1\n"
            "re_arm_history:\n"
            "  -\n"
            "    timestamp: 2026-12-02T10:00:00+00:00\n"
            "    prior_status: blocked_human\n"
            "    prior_attempts: 1\n"
            f"    reason: {json.dumps(reason)}\n"
            f"    answer_ref: {ref}\n"
            "---\n\n" + _BODY
        )
        return feature

    def ref_errors(self, feature: Path) -> list[str]:
        return [e for e in lint_plan.lint(feature) if "answer_ref" in e or "re_arm_history" in e]


class ScopeTest(_Base):
    def test_standalone_feature_is_exempt(self):
        feature = self.feature("FEAT-2026-9999", TEXT, "INIT-2026-0001#needs_human/nope")
        self.assertEqual(self.ref_errors(feature), [])

    def test_orchestrated_feature_checks_unresolved_ref(self):
        missing = "INIT-2026-0001#needs_human/nope"
        feature = self.feature("INIT-2026-0001/F01", TEXT, missing)
        errs = self.ref_errors(feature)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("WU-01-impl.md", errs[0])
        self.assertIn("re_arm_history[0].answer_ref", errs[0])
        self.assertIn(missing, errs[0])


class NeedsHumanTest(_Base):
    def test_equal_text_passes(self):
        feature = self.feature("INIT-2026-0001/F01", TEXT, REF)
        self.assertEqual(self.ref_errors(feature), [])

    def test_one_character_changed_is_an_error(self):
        feature = self.feature("INIT-2026-0001/F01", TEXT.replace("gh", "gx"), REF)
        errs = self.ref_errors(feature)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("re_arm_history[0].reason", errs[0])
        self.assertIn(REF, errs[0])

    def test_malformed_reference_is_an_error(self):
        bad = "INIT-2026-0001#needs_human/Bad Slug"
        feature = self.feature("INIT-2026-0001/F01", TEXT, json.dumps(bad))
        errs = self.ref_errors(feature)
        self.assertEqual(len(errs), 1, errs)
        self.assertIn("re_arm_history[0].answer_ref", errs[0])


if __name__ == "__main__":
    unittest.main()
