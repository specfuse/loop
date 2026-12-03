# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
"""#3689: a monitor finding's issue title fits GitHub's 256-character limit.

`_render_title` built `"{component}: {failure_class} in {where}"` with no cap.
A browser `window.onerror` payload serialized as JSON became a ~2,000-character
failure class, `gh issue create` rejected the title, the filing errored, and
the environment's watermark was held back -- the same window, and the same
rejection, every cycle (35 in a row on one consumer). Same class as #3656.

The finding is matched by the fingerprint marker in its body, never by its
title, so truncating the title changes nothing about deduplication.
"""

from __future__ import annotations

import json
import unittest

from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.issues import _render_title

_LIMIT = 256

_BLOB = json.dumps({
    "message": "",
    "url": "https://app.example.com/main.dart.js",
    "lineNumber": 7541,
    "columnNumber": 12,
    "error": "TypeError: Cannot read properties of null (reading 'x')",
    "stack": "at f (main.dart.js:7541:12)\n" * 60,
})


def _artifact(failure_class: str, where: str | None = "Shell.Render (app)") -> FailureArtifact:
    return FailureArtifact(
        component="web-app",
        check_type="error-logs",
        failure_class=failure_class,
        failure_signature=failure_class,
        observed_text="",
        context={"Where": where} if where else None,
    )


class TitleFitsGitHubsLimit(unittest.TestCase):

    def test_an_oversized_failure_class_is_truncated_to_the_limit(self):
        self.assertGreater(len(_BLOB), 1000)

        title = _render_title(_artifact(_BLOB))

        self.assertLessEqual(len(title), _LIMIT)
        self.assertTrue(title.startswith("web-app: {"), title)
        self.assertTrue(title.endswith("… in Shell"), title)

    def test_same_input_gives_the_same_title(self):
        self.assertEqual(_render_title(_artifact(_BLOB)), _render_title(_artifact(_BLOB)))

    def test_a_title_that_fits_is_unchanged(self):
        self.assertEqual(
            _render_title(_artifact("NullReferenceException")),
            "web-app: NullReferenceException in Shell",
        )

    def test_without_a_location_the_cap_still_holds(self):
        title = _render_title(_artifact(_BLOB, where=None))
        self.assertLessEqual(len(title), _LIMIT)
        self.assertTrue(title.endswith("…"), title)


if __name__ == "__main__":
    unittest.main()
