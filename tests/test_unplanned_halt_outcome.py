#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The unplanned-contract-change halt records its attempt — #3990.

A `light` terminal close whose retrospective names an unplanned,
unacknowledged contract change halts before the judge (FEAT-LOOP-2026-0272).
The attempt is given back, not charged, but its session still cost money:
the halt emits an `attempt_outcome` with outcome `unplanned_contract_change`
carrying that cost, so the FEAT-LOOP-2026-0271 invariant (a unit's recorded
`cost_usd` is the sum of its `attempt_outcome` costs) holds across the halt.

Drives the halt end to end with the close-p halt fixture; no agent session
is spawned.
"""

from __future__ import annotations

import os
import unittest

from tests import test_close_profile_contract_check as halt
from tests._workspace import integration_workspace
from tests.test_lifecycle_integration import _read_events, _read_frontmatter

loop = halt.loop

CLOSE_COST = 0.83


class UnplannedHaltOutcomeTest(halt.UnplannedHaltTest):
    """Reuses the halt fixture; its own tests are not re-run here."""

    def _stub_costed_agent(self) -> None:
        self._stub_agent(halt.SECTION_UNPLANNED)
        uncosted = loop.dispatch

        def _dispatch(wu, failure_note, cost_tracking=True):
            text = uncosted(wu, failure_note, cost_tracking)
            if wu.type != "close":
                return text
            return (text, {"cost_usd": CLOSE_COST, "input_tokens": 120,
                           "output_tokens": 40})

        self._patch("dispatch", _dispatch)

    def test_halt_records_the_attempt_cost_without_charging_it(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = halt._scaffold_light(root)
            self._stub_costed_agent()

            rc = loop.run(None, dry_run=False)

            self.assertNotEqual(rc, 0)
            fm = _read_frontmatter(fdir / "WU-G1-CLOSE.md")
            self.assertEqual(fm.get("status"), "blocked_human")
            self.assertEqual(fm.get("attempts"), "0", "the attempt is not charged")

            events = _read_events(fdir / "events.jsonl")
            escalations = [
                e for e in events if e["event_type"] == "human_escalation"
                and e["payload"].get("reason") == "unplanned_contract_change"]
            self.assertEqual(len(escalations), 1)
            wu_id = escalations[0]["correlation_id"]
            mine = [e for e in events if e["correlation_id"] == wu_id]
            outcomes = [e for e in mine if e["event_type"] == "attempt_outcome"]
            self.assertEqual(len(outcomes), 1, outcomes)
            payload = outcomes[0]["payload"]
            self.assertEqual(payload["outcome"], "unplanned_contract_change")
            self.assertEqual(payload["attempt"], 1)
            self.assertAlmostEqual(payload["cost_usd"], CLOSE_COST, places=6)

            kinds = [e["event_type"] for e in mine]
            self.assertLess(kinds.index("attempt_outcome"),
                            mine.index(escalations[0]),
                            "the outcome precedes the escalation")

            # FEAT-LOOP-2026-0271: recorded cost == sum over attempt_outcome.
            spent = sum(float(e["payload"].get("cost_usd", 0.0))
                        for e in outcomes)
            self.assertAlmostEqual(float(fm["cost_usd"]), spent, places=6)
            # The outcome is settled: a restart must not recover it again.
            settled = fm.get("cost_settled_through")
            self.assertTrue(settled, "the halt stamps cost_settled_through")
            self.assertLessEqual(outcomes[0]["timestamp"], settled,
                                 "the outcome falls before the settled marker")


# The inherited halt tests already run from their own module.
for _name in [n for n in dir(halt.UnplannedHaltTest) if n.startswith("test_")]:
    setattr(UnplannedHaltOutcomeTest, _name, None)


if __name__ == "__main__":
    unittest.main()
