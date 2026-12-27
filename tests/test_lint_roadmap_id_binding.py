#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""lint_roadmap: one feature ID, one slug (FEAT-LOOP-2026-0081/WU-01)."""

import tempfile
import unittest
from pathlib import Path

from specfuse.loop import lint_roadmap as lr

ID = "FEAT-LOOP-2026-0007"
KEY = "claimed by more than one slug"


def _repo(tmp, roadmap_slug="widget", archive_slug=None, folder_slug=None, plan_slug=None):
    spec = Path(tmp) / ".specfuse"
    spec.mkdir()
    (spec / "layout.yml").write_text("ids:\n  key: LOOP\n")
    row_folder = f"`.specfuse/features/{ID}-{roadmap_slug}/`" if roadmap_slug else "—"
    (spec / "roadmap.md").write_text(
        "# Roadmap\n\n| Feature ID | Title | Status | Folder | Detail |\n|---|---|---|---|---|\n"
        f"| {ID} | T | planned | {row_folder} | — |\n"
    )
    if archive_slug:
        (spec / "roadmap-archive.md").write_text(
            f"# Archive\n\nSee features/{ID}-{archive_slug}/RETROSPECTIVE.md\n"
        )
    if folder_slug:
        d = spec / "features" / f"{ID}-{folder_slug}"
        d.mkdir(parents=True)
        if plan_slug:
            (d / "PLAN.md").write_text(
                f"---\nfeature_id: {ID}\nslug: {plan_slug}\n---\n# Plan\n"
            )
    return Path(tmp)


def _hits(root):
    return [f for f in lr.lint_roadmap(root) if KEY in f.message]


class IdSlugBinding(unittest.TestCase):
    def _assert_conflict(self, found, *needles):
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].severity, lr.SEVERITY_ERROR)
        for n in needles:
            self.assertIn(n, found[0].message)

    def test_same_id_two_slugs_is_an_error(self):
        with tempfile.TemporaryDirectory() as tmp:
            found = _hits(_repo(tmp, "widget", archive_slug="gadget"))
            self._assert_conflict(found, "widget", "gadget", "roadmap.md", "roadmap-archive.md")

    def test_consistent_id_binding_is_clean(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = _repo(tmp, "widget", "widget", "widget", "widget")
            self.assertEqual(_hits(root), [])

    def test_roadmap_vs_archive(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_conflict(
                _hits(_repo(tmp, "widget", archive_slug="other")), "widget", "other"
            )

    def test_roadmap_vs_folder_name(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_conflict(
                _hits(_repo(tmp, "widget", folder_slug="other")),
                "widget", "other", "roadmap.md", f"folder {ID}-other",
            )

    def test_folder_name_vs_plan_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_conflict(
                _hits(_repo(tmp, None, folder_slug="widget", plan_slug="other")),
                "widget", "other", "PLAN.md frontmatter", f"folder {ID}-widget",
            )

    def test_roadmap_vs_plan_frontmatter(self):
        with tempfile.TemporaryDirectory() as tmp:
            self._assert_conflict(
                _hits(_repo(tmp, "widget", folder_slug="widget", plan_slug="other")),
                "widget", "other", "roadmap.md", "PLAN.md frontmatter",
            )

    def test_unreadable_roadmap_returns_finding_not_exception(self):
        with tempfile.TemporaryDirectory() as tmp:
            spec = Path(tmp) / ".specfuse"
            (spec / "roadmap.md").mkdir(parents=True)  # a directory: read fails
            found = lr.lint_roadmap(Path(tmp))
            self.assertTrue(found)
            self.assertEqual(found[0].severity, lr.SEVERITY_ERROR)

    def test_this_repository_has_no_id_slug_divergence(self):
        root = Path(__file__).resolve().parent.parent
        self.assertEqual([f.message for f in _hits(root)], [])


if __name__ == "__main__":
    unittest.main()
