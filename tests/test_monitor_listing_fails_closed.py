"""#3661: a failed finding lookup never files a duplicate issue.

`_list_findings` used to return `[]` when `gh issue list` failed, so
`find_finding_issue` answered "no issue carries this fingerprint" and
`record_finding` filed a new one. In one bad hour a scheduled monitor filed 17
duplicates for 11 fingerprints. A failed listing now raises, so the filing is
skipped and its window retried. And once duplicates exist, the issue a
fingerprint resolves to no longer depends on `gh issue list`'s newest-first
order: an open issue wins, then the oldest.
"""

from __future__ import annotations

import json
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace

from specfuse.monitor import cli
from specfuse.monitor.artifact import FailureArtifact
from specfuse.monitor.issues import (
    FindingListingError,
    find_finding_issue,
    record_finding,
)

_REPO = "acme-widget/repo"
_FP = "a" * 64
_NOW = datetime(2026, 11, 29, 13, 0, tzinfo=timezone.utc).timestamp()


def _artifact():
    return FailureArtifact(
        component="orders-worker",
        check_type="error-logs",
        failure_class="exception",
        failure_signature="System.InvalidOperationException",
        observed_text="boom",
        target_coordinates={},
    )


class _Runner:
    """Answers every `gh issue list` with `listing`; anything else succeeds."""

    def __init__(self, listing):
        self.listing = listing
        self.calls = []

    def __call__(self, args, check=True):
        self.calls.append(args)
        if args[:3] == ["gh", "issue", "list"]:
            return self.listing
        return SimpleNamespace(
            returncode=0, stdout=f"https://github.com/{_REPO}/issues/999\n", stderr="")

    def created(self):
        return [c for c in self.calls if c[:3] == ["gh", "issue", "create"]]


_FAILURES = {
    "gh exits non-zero": SimpleNamespace(
        returncode=1, stdout="", stderr="HTTP 502: Bad Gateway (https://api.github.com/graphql)"),
    "gh prints nothing": SimpleNamespace(returncode=0, stdout="", stderr=""),
    "gh prints something that is not JSON": SimpleNamespace(
        returncode=0, stdout="<html>error</html>", stderr=""),
    "gh prints JSON that is not a list": SimpleNamespace(
        returncode=0, stdout=json.dumps({"message": "rate limited"}), stderr=""),
}


def _row(number, *, state="OPEN", closed_at=None):
    return {
        "number": number,
        "title": f"[monitor] #{number}",
        "state": state,
        "closedAt": closed_at,
        "body": (
            f"<!-- specfuse:finding fingerprint={_FP} -->\n"
            "<!-- specfuse:finding-meta occurrences=1 last_seen=1000.0 -->\nbody"
        ),
    }


def _listing(rows):
    return SimpleNamespace(returncode=0, stdout=json.dumps(rows), stderr="")


class TestFailedListingFailsClosed(unittest.TestCase):

    def test_a_failed_listing_raises_instead_of_reading_as_no_match(self):
        for name, result in _FAILURES.items():
            with self.subTest(name):
                with self.assertRaises(FindingListingError):
                    find_finding_issue(_Runner(result), _REPO, _FP, now=_NOW)

    def test_the_error_carries_what_gh_said(self):
        with self.assertRaises(FindingListingError) as caught:
            find_finding_issue(_Runner(_FAILURES["gh exits non-zero"]), _REPO, _FP, now=_NOW)
        self.assertIn("HTTP 502: Bad Gateway", str(caught.exception))

    def test_a_failed_listing_files_no_issue(self):
        for name, result in _FAILURES.items():
            with self.subTest(name):
                runner = _Runner(result)
                with self.assertRaises(FindingListingError):
                    record_finding(_FP, _artifact(), _REPO, runner=runner, now=_NOW)
                self.assertEqual(runner.created(), [])

    def test_an_empty_listing_still_files_the_first_sighting(self):
        runner = _Runner(_listing([]))
        self.assertEqual(record_finding(_FP, _artifact(), _REPO, runner=runner, now=_NOW), "999")
        self.assertEqual(len(runner.created()), 1)

    def test_the_quiet_pass_skips_a_failed_listing_without_crashing(self):
        lines = cli._annotate_quiet_findings(
            _Runner(_FAILURES["gh exits non-zero"]), _REPO, now=_NOW,
            components={"orders-worker"}, seen=set(), dry_run=False)
        self.assertTrue(any("quiet" in line and "skipped" in line for line in lines), lines)


class TestDuplicateResolution(unittest.TestCase):
    """`gh issue list` orders newest first; the choice must not follow it."""

    def _resolve(self, rows):
        return find_finding_issue(_Runner(_listing(rows)), _REPO, _FP, now=_NOW)["number"]

    def test_the_oldest_of_several_open_duplicates_wins(self):
        self.assertEqual(self._resolve([_row(300), _row(200), _row(100)]), 100)

    def test_an_open_duplicate_wins_over_an_older_closed_one(self):
        closed = _row(100, state="CLOSED", closed_at="2026-11-29T12:00:00Z")
        self.assertEqual(self._resolve([_row(200), closed]), 200)

    def test_an_open_original_wins_over_a_newer_closed_copy(self):
        closed = _row(200, state="CLOSED", closed_at="2026-11-29T12:00:00Z")
        self.assertEqual(self._resolve([closed, _row(100)]), 100)

    def test_the_oldest_closed_duplicate_wins_when_none_is_open(self):
        rows = [_row(n, state="CLOSED", closed_at="2026-11-29T12:00:00Z") for n in (300, 100, 200)]
        self.assertEqual(self._resolve(rows), 100)


if __name__ == "__main__":
    unittest.main()
