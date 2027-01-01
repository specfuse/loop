#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The `full` close profile is the registry as it stood before profiles — #3947.

FEAT-LOOP-2026-0272 criterion (clause 2): "For every closing type,
`requirements_for(t)` and `requirements_for(t, "full")` return the requirement
ids `requirements_for(t)` returns on HEAD, in the same order".

The id lists below are the ones `requirements_for(t)` returned before close
profiles existed (the parent of the FEAT-LOOP-2026-0272 merge). `light` is the
`full` list less close-b and close-intermediate-b, plus close-p.
"""

from __future__ import annotations

import unittest

from specfuse.loop import closing_requirements as creq

#: `requirements_for(t)` per closing type, before close profiles.
PRE_PROFILE_IDS = {
    "close": [
        "close-a", "close-b", "close-c", "close-d", "close-e", "close-f",
        "close-h", "close-i", "close-k", "close-m", "close-l", "close-n",
        "close-o",
    ],
    "close-intermediate": [
        "close-intermediate-a", "close-intermediate-b", "close-intermediate-c",
        "close-intermediate-d", "close-intermediate-e", "close-intermediate-f",
    ],
    "plan-next": ["plan-next-a", "plan-next-b"],
}

#: Requirements a `light` close does not owe, and the one only it owes.
FULL_ONLY_IDS = {"close-b", "close-intermediate-b"}
LIGHT_ONLY_IDS = {"close-p"}


def _ids(wu_type, *profile):
    return [r.id for r in creq.requirements_for(wu_type, *profile)]


class FullProfilePinTest(unittest.TestCase):

    def test_registry_has_exactly_the_pinned_closing_types(self):
        self.assertEqual(set(creq.CLOSING_REQUIREMENTS), set(PRE_PROFILE_IDS))

    def test_default_profile_returns_pre_profile_ids_in_order(self):
        for wu_type, expected in PRE_PROFILE_IDS.items():
            with self.subTest(wu_type=wu_type):
                self.assertEqual(_ids(wu_type), expected)

    def test_full_profile_returns_pre_profile_ids_in_order(self):
        for wu_type, expected in PRE_PROFILE_IDS.items():
            with self.subTest(wu_type=wu_type):
                self.assertEqual(_ids(wu_type, "full"), expected)


class LightProfilePinTest(unittest.TestCase):

    def test_light_is_full_less_the_lessons_plus_close_p(self):
        for wu_type, full in PRE_PROFILE_IDS.items():
            with self.subTest(wu_type=wu_type):
                light = _ids(wu_type, "light")
                expected_shared = [i for i in full if i not in FULL_ONLY_IDS]
                self.assertEqual(
                    [i for i in light if i not in LIGHT_ONLY_IDS],
                    expected_shared)
                expected_extra = (
                    LIGHT_ONLY_IDS if wu_type == "close" else set())
                self.assertEqual(
                    {i for i in light if i in LIGHT_ONLY_IDS}, expected_extra)

    def test_light_close_list_in_registry_order(self):
        self.assertEqual(_ids("close", "light"), [
            "close-a", "close-c", "close-d", "close-e", "close-f", "close-h",
            "close-i", "close-k", "close-p", "close-m", "close-l", "close-n",
            "close-o",
        ])


if __name__ == "__main__":
    unittest.main()
