#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""FEAT-LOOP-2026-0262 gate 2 oracle skeleton. T06 fills `TestPlanAndHaltAt`,
T07 fills `TestEta`. Gate 2's `feature_oracle` imports this module."""

from __future__ import annotations

import unittest


class TestPlanAndHaltAt(unittest.TestCase):
    """Definition-of-done clause 1: STATUS.json carries `plan` and `halt_at`."""

    @unittest.skip("filled by FEAT-LOOP-2026-0262/T06")
    def test_placeholder(self):
        self.fail("placeholder")


class TestEta(unittest.TestCase):
    """Definition-of-done clause 2: STATUS.json carries an ETA."""

    @unittest.skip("filled by FEAT-LOOP-2026-0262/T07")
    def test_placeholder(self):
        self.fail("placeholder")


if __name__ == "__main__":
    unittest.main()
