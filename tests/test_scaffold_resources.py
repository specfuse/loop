# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.

import unittest

from specfuse.loop.scaffold import (
    iter_scaffold_files,
    read_scaffold,
    scaffold_version,
)

_EXPECTED_RELPATHS = {
    "VERSION",
    "gitignore.snippet",
    "verification.yml.example",
    "agent-settings.json.example",
    "monitoring.yml.example",
    "monitoring.overrides.yml.example",
    "monitoring-secrets-checklist.md",
    "roadmap.template.md",
    "CHANGELOG.seed.md",
    "LEARNINGS.template.md",
    "templates/GATE.template.md",
    "templates/DECISIONS.template.md",
    "templates/PLAN.template.md",
    "templates/WU.template.md",
    "templates/LEARNINGS-pending.template.md",
    "rules/close-discipline.md",
    "rules/correlation-ids.md",
    "rules/design-for-diagnosis.md",
    "rules/never-touch.md",
    "rules/planning-discipline.md",
    "rules-local/README.md",
    "rules/result-contract.md",
    "rules/security-boundaries.md",
    "rules/verification-discipline.md",
    "rules/operator-escalation.md",
    "rules/human-output.md",
    "schemas/event.schema.json",
    "schemas/driver-event.schema.json",
    "schemas/events/initiative_created.schema.json",
    "schemas/events/spec_validated.schema.json",
    "schemas/events/spec_issue_resolved.schema.json",
    "schemas/events/spec_issue_routed.schema.json",
    "docs/glossary.md",
    "docs/getting-started.md",
    "docs/methodology.md",
    "docs/skills.md",
    "docs/status-file.md",
    "docs/concepts/ralph-lineage.md",
    "docs/concepts/architecture-addendum-gates-and-iterative-planning.md",
    "docs/concepts/autonomy-stop-classes.md",
    "docs/concepts/adopting-auto-mode.md",
    "docs/concepts/monitoring-to-fix.md",
    "docs/concepts/monitoring-schema.md",
    "docs/concepts/monitoring-runners.md",
    "docs/concepts/running-under-herdr.md",
    "docs/lifecycles.md",
    "docs/flows.html",
    "workflows/specfuse-monitor.yml",
}


class TestScaffoldResources(unittest.TestCase):
    def test_iter_scaffold_files_lists_all_seed(self):
        result = iter_scaffold_files()
        self.assertIsInstance(result, list)
        relpaths = {relpath for relpath, _ in result}
        self.assertEqual(relpaths, _EXPECTED_RELPATHS)
        for relpath, content in result:
            self.assertIsInstance(content, bytes)
            self.assertGreater(len(content), 0, f"{relpath} is empty")

    def test_scaffold_version_matches_canonical(self):
        import pathlib

        canonical = (
            pathlib.Path(__file__).parent.parent / ".specfuse" / "VERSION"
        ).read_text(encoding="utf-8").strip()
        self.assertEqual(scaffold_version(), canonical)

    def test_read_scaffold_returns_bytes(self):
        content = read_scaffold("VERSION")
        self.assertIsInstance(content, bytes)
        self.assertGreater(len(content), 0)

    def test_read_scaffold_nested(self):
        content = read_scaffold("templates/PLAN.template.md")
        self.assertIsInstance(content, bytes)
        self.assertGreater(len(content), 0)

    def test_no_filesystem_path_in_module(self):
        import inspect

        import specfuse.loop.scaffold as mod

        src = inspect.getsource(mod)
        self.assertNotIn("__file__", src)


if __name__ == "__main__":
    unittest.main()
