#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""The close's prompt section names the profile's reason — #3949.

FEAT-LOOP-2026-0272 clause 4: "the prompt section names the profile, its
reason and the optional sections". `PromptSectionTest` pins the profile and
the optional sections; these tests pin the reason: the sentence
`effective_close_profile` returns (the initiative sentence under `light`, the
default sentence under `full`) occurs in the `## Close profile` section.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests import test_close_profile_readers as readers

from specfuse.loop.close_profile import (
    FULL,
    LIGHT,
    SOURCE_DEFAULT,
    SOURCE_INITIATIVE,
    declared_close_profile,
    effective_close_profile,
)

SECTION = "## Close profile"


class PromptSectionReasonTest(unittest.TestCase):

    _prepare = readers.PromptSectionTest._prepare

    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self._tmp.cleanup)
        self.fdir = Path(self._tmp.name) / "feature"

    def _section(self, close_type: str = "close") -> str:
        body = self._prepare(readers._close_wu(self.fdir, close_type))
        self.assertIn(SECTION, body)
        return body.split(SECTION, 1)[1].split("\n## ", 1)[0]

    def test_light_section_names_the_initiative_reason(self):
        readers._write_feature(self.fdir, initiative="INIT-2026-0001")
        resolved = effective_close_profile(self.fdir, 1)
        declared = declared_close_profile({"initiative": "INIT-2026-0001"})
        self.assertEqual(declared.source, SOURCE_INITIATIVE)
        self.assertEqual(resolved, (LIGHT, declared.reason))
        self.assertTrue(resolved.reason.strip())
        self.assertIn(resolved.reason, self._section())

    def test_light_close_intermediate_section_names_the_reason(self):
        readers._write_feature(self.fdir, initiative="INIT-2026-0001",
                               close_type="close-intermediate")
        resolved = effective_close_profile(self.fdir, 1)
        self.assertEqual(resolved.profile, LIGHT)
        self.assertIn(resolved.reason, self._section("close-intermediate"))

    def test_full_section_names_the_default_reason(self):
        readers._write_feature(self.fdir, initiative=None)
        resolved = effective_close_profile(self.fdir, 1)
        declared = declared_close_profile({})
        self.assertEqual(declared.source, SOURCE_DEFAULT)
        self.assertEqual(resolved, (FULL, declared.reason))
        self.assertTrue(resolved.reason.strip())
        self.assertIn(resolved.reason, self._section())


if __name__ == "__main__":
    unittest.main()
