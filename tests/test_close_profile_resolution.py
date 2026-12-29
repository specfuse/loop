#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0272/T02 — the declared `close_profile:` key, its lint, the CLI line."""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from tests._loop_loader import load_lint
from tests._workspace import integration_workspace
from tests.test_close_profile_oracle import _Fixture
from tests.test_lint_plan_errors import _build_minimal_feature

from specfuse.loop import close_profile

lint_plan = load_lint()

REPO_ROOT = Path(__file__).resolve().parent.parent
OWN_FEATURE = REPO_ROOT / ".specfuse/features/FEAT-LOOP-2026-0272-close-profiles"


class DeclaredProfileTest(unittest.TestCase):

    def test_initiative_defaults_to_light(self):
        got = close_profile.declared_close_profile({"initiative": "INIT-2026-0001"})
        self.assertEqual((got.profile, got.source), ("light", "initiative"))

    def test_no_key_defaults_to_full(self):
        got = close_profile.declared_close_profile({})
        self.assertEqual((got.profile, got.source), ("full", "default"))

    def test_empty_initiative_defaults_to_full(self):
        for empty in ("", "   ", None):
            got = close_profile.declared_close_profile({"initiative": empty})
            self.assertEqual((got.profile, got.source), ("full", "default"), empty)

    def test_explicit_full_overrides_initiative(self):
        got = close_profile.declared_close_profile(
            {"initiative": "INIT-2026-0001", "close_profile": "full"},
        )
        self.assertEqual((got.profile, got.source), ("full", "explicit"))

    def test_explicit_light_without_initiative(self):
        got = close_profile.declared_close_profile({"close_profile": "light"})
        self.assertEqual((got.profile, got.source), ("light", "explicit"))

    def test_unknown_explicit_value_resolves_to_full(self):
        for bad in ("medium", 1):
            got = close_profile.declared_close_profile(
                {"initiative": "INIT-2026-0001", "close_profile": bad},
            )
            self.assertEqual(got.profile, "full", bad)

    def test_constants(self):
        self.assertEqual(close_profile.CLOSE_PROFILES, ("full", "light"))
        self.assertEqual(close_profile.CLOSE_PROFILE_KEY, "close_profile")


class LintKeyTest(unittest.TestCase):

    def _lint(self, value: str | None) -> list[str]:
        with tempfile.TemporaryDirectory() as tmp:
            feat = _build_minimal_feature(Path(tmp))
            if value is not None:
                plan = feat / "PLAN.md"
                plan.write_text(plan.read_text().replace(
                    "status: active\n", f"status: active\nclose_profile: {value}\n", 1,
                ))
            return lint_plan.lint(feat)

    def test_valid_values_lint_clean(self):
        base = self._lint(None)
        for value in ("full", "light"):
            self.assertEqual(self._lint(value), base, value)

    def test_unknown_values_are_one_error_naming_the_set(self):
        base = self._lint(None)
        for value in ("medium", "1"):
            errs = [e for e in self._lint(value) if e not in base]
            self.assertEqual(len(errs), 1, (value, errs))
            self.assertIn("['full', 'light']", errs[0])
            self.assertIn("close_profile", errs[0])

    def test_own_feature_folder_lints_clean(self):
        self.assertEqual(
            [e for e in lint_plan.lint(OWN_FEATURE) if not e.startswith("WARN")], [],
        )


class CliTest(unittest.TestCase):

    def _run(self, fdir: Path, *extra: str) -> tuple[int, str]:
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = close_profile.main([str(fdir), *extra])
        return rc, buf.getvalue()

    def test_names_profile_and_source(self):
        with integration_workspace() as root:
            fx = _Fixture(root, initiative="INIT-2026-0001").build()
            rc, out = self._run(fx.fdir)
            self.assertEqual(rc, 0)
            self.assertEqual(len(out.strip().splitlines()), 1)
            self.assertIn("close profile: light", out)
            self.assertIn("initiative INIT-2026-0001", out)
            self.assertIn("gate 1 on plan", out)

    def test_explicit_gate_and_explicit_source(self):
        with integration_workspace() as root:
            fx = _Fixture(root, initiative="INIT-2026-0001", close_profile_key="full").build()
            rc, out = self._run(fx.fdir, "--gate", "1")
            self.assertEqual(rc, 0)
            self.assertIn("close profile: full", out)
            self.assertIn("close_profile", out)

    def test_off_plan_reason_is_named(self):
        with integration_workspace() as root:
            fx = _Fixture(root, initiative="INIT-2026-0001", replan=True).build()
            rc, out = self._run(fx.fdir)
            self.assertEqual(rc, 0)
            self.assertIn("close profile: full", out)
            self.assertIn("off plan", out)
            self.assertIn("reflection_required", out)

    def test_missing_plan_exits_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                rc, _ = self._run(Path(tmp))
            self.assertEqual(rc, 2)


if __name__ == "__main__":
    unittest.main()
