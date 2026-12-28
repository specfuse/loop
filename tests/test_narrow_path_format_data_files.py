#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Narrow selection with `format: path` skips data files (#3855).

#3539 made `format: python_module` keep only `.py` entries. `format: path`
still passed every `produces:` entry under `test_roots` to the runner, so a
unit producing a golden test plus its baseline PNGs ran
`flutter test ... test/goldens/ci/x_fr.png`. The loader crashed reading the
PNG as source, no test failed, and every retry repeated the crash until the
unit was parked as spinning. The same holds for `format: class_name`, where a
data file's stem becomes a test class name that matches nothing.
"""

from __future__ import annotations

import unittest
from pathlib import Path

from tests._loop_loader import load_loop

loop = load_loop()


def _gate(fmt):
    return {
        "name": "tests",
        "command": "FULLCMD",
        "narrow_command": "runner {selected_test_modules}",
        "narrow_selection": {"test_roots": ["test/"], "format": fmt,
                             "separator": " "},
    }


def _wu(produces):
    return loop.WorkUnit(
        wu_id="X/T1", file=Path("WU-1.md"), depends_on=[],
        type="implementation", model="m", status="pending", attempts=0,
        title="t", body="", produces=produces,
    )


GOLDEN_UNIT = [
    "test/goldens/screens/attention_golden_test.dart",
    "test/goldens/screens/goldens/ci/attention_two_fr.png",
    "test/goldens/screens/goldens/ci/attention_two_en.png",
    "test/fixtures/attention.json",
    "test/fixtures/README.md",
]


class PathFormatSkipsDataFiles(unittest.TestCase):
    def test_golden_pngs_do_not_reach_the_runner(self):
        self.assertEqual(
            loop.resolve_narrow_command(_gate("path"), _wu(GOLDEN_UNIT)),
            "runner test/goldens/screens/attention_golden_test.dart",
        )

    def test_only_data_files_fall_back_to_full_command(self):
        wu = _wu(["test/goldens/ci/a.png", "test/fixtures/a.json"])
        self.assertEqual(
            loop.resolve_narrow_command(_gate("path"), wu), "FULLCMD")

    def test_a_directory_entry_is_kept(self):
        wu = _wu(["test/integration/"])
        self.assertEqual(
            loop.resolve_narrow_command(_gate("path"), wu),
            "runner test/integration/",
        )

    def test_source_files_in_common_languages_are_kept(self):
        tests = [
            "test/a_test.dart", "test/b.test.ts", "test/c.spec.tsx",
            "test/d_test.go", "test/E2ETest.java", "test/FTest.kt",
            "test/GTests.cs", "test/h_spec.rb", "test/test_i.py",
        ]
        command = loop.resolve_narrow_command(_gate("path"), _wu(tests))
        self.assertEqual(command, "runner " + " ".join(tests))

    def test_class_name_format_skips_data_files_too(self):
        wu = _wu(["test/FooTest.java", "test/resources/foo.json"])
        self.assertEqual(
            loop.resolve_narrow_command(_gate("class_name"), wu),
            "runner FooTest",
        )


if __name__ == "__main__":
    unittest.main()
