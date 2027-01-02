#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""#3951: each `plan-next` refusal dispatches on its own (FEAT-LOOP-2026-0272, clause 6).

Criterion: "It is dispatched when the gate is off plan, when the next gate has
nothing drafted, for a standalone feature, and for an adopted feature with
`close_profile: full`".

`tests/test_close_profile_plan_next.py` leaves two refusals in
`loop.maybe_auto_close_plan_next` masked: every standalone fixture there also
resolves to `full`, so `close_profile_not_light` fires even without
`not_adopted`; and every off-plan fixture is refused by the profile before the
auto-close predicate and the deliverable check run. Each fixture here leaves
exactly one refusal standing, and asserts the others pass, so removing that
refusal auto-closes the unit and the test goes red:

* a standalone feature with an explicit `close_profile: light` (only
  `not_adopted` refuses);
* an adopted, on-plan gate (`reflection_required` is False, so the profile is
  `light`) whose substantive unit never recorded a passing attempt (only the
  predicate refuses);
* the same on-plan gate whose unit declares a `produces:` file that is not on
  disk (only the deliverable check refuses).
"""

from __future__ import annotations

import unittest

from tests import test_close_profile_plan_next as base
from tests.test_gate_eval import _write_event

FEATURE = base.FEATURE
loop = base.loop


class PlanNextRefusalIsolationTest(unittest.TestCase):

    # Borrow the fixture and assertions. Reached through the module, never
    # bound to a name here, so this module does not re-run that class's tests.
    setUp = base.AdoptedPlanNextTest.setUp
    _build = base.AdoptedPlanNextTest._build
    _call = base.AdoptedPlanNextTest._call
    _assert_dispatched = base.AdoptedPlanNextTest._assert_dispatched

    def _profile(self) -> str:
        from specfuse.loop.close_profile import effective_close_profile
        return effective_close_profile(self.fdir, self.gate1.number).profile

    def _assert_next_gate_drafted(self) -> None:
        """The next-gate refusal is not the one that fires."""
        self.assertTrue(
            loop._next_gate_already_drafted(self.fdir, self.gate1, self.gates))

    def test_standalone_with_explicit_light_dispatches(self):
        self._build(initiative=None, close_profile="light")
        # Only `not_adopted` stands between this fixture and an auto-close.
        self.assertIsNone(loop._initiative_without_roadmap_row(self.fdir))
        self.assertFalse(loop.reflection_required(self.fdir, self.gate1.number))
        self.assertEqual(self._profile(), "light")
        self._assert_next_gate_drafted()
        self.assertTrue(loop.evaluate_auto_close(self.fdir, self.gate1.number).auto)
        self.assertEqual(
            loop._gate_impl_deliverables_present(self.fdir, self.gate1), (True, ""))

        fired, decision = self._call()
        self._assert_dispatched(fired)
        self.assertEqual(decision.reasons, ["not_adopted"])

    def test_on_plan_predicate_refusal_dispatches(self):
        self._build()
        # T01 never recorded a passing attempt: the predicate refuses
        # (`final_attempt_not_passed`), which is not an off-plan signal.
        self.events_path.write_text("")
        _write_event(self.fdir, f"{FEATURE}/T01", "task_started")
        self.assertFalse(loop.reflection_required(self.fdir, self.gate1.number))
        self.assertEqual(self._profile(), "light")
        self._assert_next_gate_drafted()
        self.assertEqual(
            loop._gate_impl_deliverables_present(self.fdir, self.gate1), (True, ""))

        fired, decision = self._call()
        self._assert_dispatched(fired)
        self.assertFalse(decision.auto)
        self.assertTrue(
            any(r.startswith("final_attempt_not_passed:") for r in decision.reasons),
            decision.reasons,
        )

    def test_on_plan_missing_declared_deliverable_dispatches(self):
        self._build()
        missing = self.fdir / "acme_widget" / "never_written.py"
        wu01 = self.fdir / "WU-01.md"
        wu01.write_text(wu01.read_text().replace(
            "planned_cost_usd: 0.5\n",
            f"planned_cost_usd: 0.5\nproduces:\n  - {missing}\n",
        ))
        self.assertIn("produces:", wu01.read_text())
        self.assertFalse(loop.reflection_required(self.fdir, self.gate1.number))
        self.assertEqual(self._profile(), "light")
        self._assert_next_gate_drafted()
        self.assertTrue(loop.evaluate_auto_close(self.fdir, self.gate1.number).auto)

        fired, decision = self._call()
        self._assert_dispatched(fired)
        self.assertEqual(len(decision.reasons), 1, decision.reasons)
        self.assertTrue(
            decision.reasons[0].startswith("declared_deliverable_missing:"),
            decision.reasons,
        )


if __name__ == "__main__":
    unittest.main()
