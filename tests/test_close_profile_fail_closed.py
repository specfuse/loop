#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3953 — the fail-closed paths of `effective_close_profile` (FEAT-LOOP-2026-0272).

Criterion (clause 1, rule §1b): a declared `light` resolves to `full` when
`loop.reflection_required` is true for the gate, and also "when PLAN.md is
unreadable, or when the gate cannot be identified". These tests pin the two
fail-closed paths: a missing or unparseable PLAN.md, and `gate_n=None`, each
resolving to `full` with a reason that names the cause.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests._workspace import integration_workspace
from tests.test_close_profile_oracle import _Fixture

from specfuse.loop import close_profile

_PLAN_UNREADABLE = "PLAN.md unreadable"
_GATE_UNKNOWN = "gate not identified"

# Each PLAN.md asks for `light` before the point where it stops parsing, so a
# resolver that salvaged what it could read would lean light, not full.
_UNPARSEABLE_PLANS = {
    "frontmatter never closed": (
        "---\nfeature_id: FEAT-9999-0001\nclose_profile: light\n\n# Plan\n"
    ),
    "malformed flow list": (
        "---\nclose_profile: light\ninitiative: [unclosed\n---\n\n# Plan\n"
    ),
    "tab indentation": (
        "---\nclose_profile: light\n\tstatus: active\n---\n\n# Plan\n"
    ),
}


def _write_plan(fdir: Path, declaration: str) -> None:
    fdir.mkdir(parents=True, exist_ok=True)
    (fdir / "PLAN.md").write_text(
        f"---\nfeature_id: FEAT-9999-0001\nstatus: active\n{declaration}\n---\n\n# Plan\n"
    )


class UnreadablePlanFailsClosedTest(unittest.TestCase):

    def _assert_unreadable_full(self, got: close_profile.EffectiveProfile, label: str):
        self.assertEqual(got.profile, close_profile.FULL, label)
        self.assertIn(_PLAN_UNREADABLE, got.reason, label)

    def test_missing_plan_resolves_to_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp)
            for gate_n in (1, None):
                got = close_profile.effective_close_profile(fdir, gate_n)
                self._assert_unreadable_full(got, f"gate_n={gate_n}")

    def test_missing_feature_dir_resolves_to_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            got = close_profile.effective_close_profile(Path(tmp) / "absent", 1)
            self._assert_unreadable_full(got, "absent feature dir")

    def test_unparseable_plan_resolves_to_full(self):
        for label, text in _UNPARSEABLE_PLANS.items():
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                fdir = Path(tmp)
                (fdir / "PLAN.md").write_text(text)
                got = close_profile.effective_close_profile(fdir, 1)
                self._assert_unreadable_full(got, label)

    def test_undecodable_plan_resolves_to_full(self):
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp)
            (fdir / "PLAN.md").write_bytes(b"---\nclose_profile: light\n---\n\xff\xfe\x80\n")
            got = close_profile.effective_close_profile(fdir, 1)
            self._assert_unreadable_full(got, "non-UTF-8 PLAN.md")


class UnidentifiedGateFailsClosedTest(unittest.TestCase):

    def test_declared_light_without_gate_resolves_to_full(self):
        for label, declaration in (
            ("explicit light", "close_profile: light"),
            ("initiative default", "initiative: INIT-2026-0001"),
        ):
            with self.subTest(label), tempfile.TemporaryDirectory() as tmp:
                fdir = Path(tmp)
                _write_plan(fdir, declaration)
                got = close_profile.effective_close_profile(fdir, None)
                self.assertEqual(got.profile, close_profile.FULL, label)
                self.assertIn(_GATE_UNKNOWN, got.reason, label)

    def test_same_on_plan_feature_keeps_light_once_gate_is_known(self):
        # The control: the only difference between the two calls is gate_n, so
        # the `full` above comes from the unidentified gate, not the fixture.
        with integration_workspace() as root:
            fx = _Fixture(root, initiative="INIT-2026-0001").build()
            known = close_profile.effective_close_profile(fx.fdir, 1)
            self.assertEqual(known.profile, close_profile.LIGHT, known.reason)
            unknown = close_profile.effective_close_profile(fx.fdir, None)
            self.assertEqual(unknown.profile, close_profile.FULL)
            self.assertIn(_GATE_UNKNOWN, unknown.reason)

    def test_declared_full_without_gate_keeps_its_own_reason(self):
        # gate_n=None only matters for a declared light; a full PLAN keeps the
        # reason its declaration gave, so the gate reason names only that path.
        with tempfile.TemporaryDirectory() as tmp:
            fdir = Path(tmp)
            _write_plan(fdir, "close_profile: full")
            got = close_profile.effective_close_profile(fdir, None)
            self.assertEqual(got.profile, close_profile.FULL)
            self.assertNotIn(_GATE_UNKNOWN, got.reason)
            self.assertIn("close_profile: full", got.reason)


if __name__ == "__main__":
    unittest.main()
