#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""`--show-narrow` resolves an initiative-keyed work-unit id (#3884).

`specfuse run --show-narrow INIT-2026-0036/F12/T07` took the id's first
segment as the feature and failed with "No PLAN.md under
.specfuse/features/INIT-2026-0036", although `INIT-2026-0036/F12` names
exactly one folder, `INIT-2026-0036-F12-*`.
"""

from __future__ import annotations

import contextlib
import io
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import load_loop

loop = load_loop()

PLAN = (
    "---\nfeature_id: {fid}\ntitle: t\nbranch: feat/t\nroadmap_goal: t\n"
    "status: active\n---\n\n# Plan\n\n```yaml\ngates:\n"
    "  - gate: 1\n    file: GATE-01.md\n    work_units:\n"
    "      - id: {fid}/T01\n        file: WU-01.md\n        depends_on: []\n"
    "```\n"
)


class ShowNarrowResolvesInitiativeIds(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.features = Path(tmp.name) / ".specfuse" / "features"
        for folder, fid in (
            ("INIT-2026-0036-F12-qa-fixes", "INIT-2026-0036/F12"),
            ("INIT-2026-0036-F15-triggered-visibility", "INIT-2026-0036/F15"),
        ):
            d = self.features / folder
            d.mkdir(parents=True)
            (d / "PLAN.md").write_text(PLAN.format(fid=fid))
        patcher = mock.patch.object(loop, "FEATURES_DIR", self.features)
        patcher.start()
        self.addCleanup(patcher.stop)

    def test_feature_folder_is_resolved_from_the_initiative_id(self):
        self.assertEqual(
            loop._resolve_feature_dir(
                loop._feature_arg_for_wu_id("INIT-2026-0036/F12/T07")),
            self.features / "INIT-2026-0036-F12-qa-fixes",
        )

    def test_show_narrow_reaches_the_right_feature_graph(self):
        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            code = loop.show_narrow("INIT-2026-0036/F12/T07")
        self.assertEqual(code, 1)
        self.assertIn("no work unit 'INIT-2026-0036/F12/T07' in "
                      "INIT-2026-0036-F12-qa-fixes", err.getvalue())

    def test_a_feat_id_still_resolves_by_its_first_segment(self):
        self.assertEqual(
            loop._feature_arg_for_wu_id("FEAT-2026-0039/T02"), "FEAT-2026-0039")


if __name__ == "__main__":
    unittest.main()
