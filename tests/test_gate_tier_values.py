# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""An unknown gate `tier:` is a configuration error (FEAT-LOOP-2026-0266/T05)."""
import unittest
from pathlib import Path

import yaml

from tests._loop_loader import load_loop

loop = load_loop()
ROOT = Path(__file__).resolve().parent.parent


def _gate(**extra):
    return {"name": "g1", "command": "true", **extra}


class GateTierValuesTest(unittest.TestCase):
    def test_unknown_tier_is_a_configuration_error(self):
        for bad in ("closed", 3, None, ["close"]):
            with self.subTest(tier=bad):
                with self.assertRaises(ValueError) as ctx:
                    loop.order_gate_set([_gate(tier=bad)])
                msg = str(ctx.exception)
                self.assertIn("g1", msg)
                self.assertIn("narrow, broad, close", msg)

    def test_known_tiers_and_no_key_are_accepted(self):
        for extra in ({}, {"tier": "narrow"}, {"tier": "broad"},
                      {"tier": "close"}):
            with self.subTest(extra=extra):
                self.assertEqual(len(loop.order_gate_set([_gate(**extra)])), 1)

    def test_shipped_verification_files_pass_unchanged(self):
        for rel in (".specfuse/verification.yml",
                    "specfuse/loop/data/verification.yml.example"):
            cfg = yaml.safe_load((ROOT / rel).read_text())
            gates = cfg["code"]
            with self.subTest(file=rel):
                loop.order_gate_set(gates, cfg)


class PreambleTest(unittest.TestCase):
    def test_preamble_forbids_running_close_tier(self):
        text = " ".join(loop.PROMPT_PREAMBLE.split())
        sentence = next(s for s in text.split(". ") if "Do NOT run the full" in s)
        self.assertIn("`tier: broad`", sentence)
        self.assertIn("`tier: close`", sentence)


if __name__ == "__main__":
    unittest.main()
