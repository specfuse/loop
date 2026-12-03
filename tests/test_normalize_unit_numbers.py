# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3691: a number glued to its unit ("16s ago") is normalized like a bare one.

`_NUMBER_RE` is `\\b\\d+\\b`, and there is no word boundary between `16` and `s`,
so `16s`, `250ms` and `10MB` survived normalization. A message embedding an
elapsed time fingerprinted differently per occurrence: one Redis restart filed
four issues whose signatures differed only in `last-write: 16s ago` versus
`56s ago`. The unit is kept, so `16s` and `16MB` still read differently.
"""

from __future__ import annotations

import unittest

from specfuse.monitor.providers._azure_normalize import normalize_message

_REDIS = (
    "No connection is active/available to service this operation: GET k; "
    "UnableToConnect on cache:6380/Interactive, Idle/Faulted, last: GET, "
    "origin: ReadFromPipe, outstanding: 0, last-read: {read} ago, "
    "last-write: {write} ago, keep-alive: 60s, state: ConnectedEstablished"
)


class NumbersGluedToUnits(unittest.TestCase):

    def test_two_occurrences_differing_only_in_elapsed_time_collapse(self):
        a = normalize_message(_REDIS.format(read="0s", write="16s"))
        b = normalize_message(_REDIS.format(read="0s", write="56s"))
        self.assertEqual(a, b)

    def test_the_unit_is_kept(self):
        self.assertEqual(normalize_message("took 250ms"), "took <num>ms")
        self.assertEqual(normalize_message("payload 10MB over"), "payload <num>MB over")
        self.assertEqual(normalize_message("waited 1.5s"), "waited <num>s")

    def test_different_units_stay_apart(self):
        self.assertNotEqual(normalize_message("timeout 30s"),
                            normalize_message("timeout 30MB"))

    def test_a_word_ending_in_digits_is_untouched(self):
        self.assertEqual(normalize_message("IPv4 http2"), "IPv4 http2")


if __name__ == "__main__":
    unittest.main()
