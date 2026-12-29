import json
import os
import re
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest import mock

from specfuse.monitor import kev
from specfuse.monitor.kev import KevStale, KevUnavailable, default_fetcher, load_catalog


def _doc(released="2026-12-28T18:50:03.3861Z", ids=("CVE-2024-0001", "cve-2023-1234")):
    doc = {
        "catalogVersion": "x",
        "count": len(ids),
        "vulnerabilities": [{"cveID": i} for i in ids],
    }
    if released is not None:
        doc["dateReleased"] = released
    return doc


class LiveFetchTest(unittest.TestCase):
    def test_listed_cve_ids_are_returned(self):
        calls = []

        def fetcher(url, timeout):
            calls.append((url, timeout))
            return json.dumps(_doc())

        result = load_catalog(fetcher=fetcher)
        self.assertEqual(result.cve_ids, {"CVE-2024-0001", "CVE-2023-1234"})
        self.assertIsNone(result.age)
        self.assertEqual(
            calls,
            [
                (
                    "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json",
                    30,
                )
            ],
        )
        self.assertEqual(kev.DEFAULT_URL, calls[0][0])

    def test_unusable_feeds_raise_unavailable(self):
        def boom(url, timeout):
            raise OSError("down")

        for fetcher in (
            boom,
            lambda u, t: "not json",
            lambda u, t: json.dumps({"count": 0}),
            lambda u, t: json.dumps({"vulnerabilities": [{"cveID": 5}]}),
            lambda u, t: json.dumps({"vulnerabilities": [{}]}),
        ):
            with self.assertRaises(KevUnavailable):
                load_catalog(fetcher=fetcher)

    def test_live_fetch_is_never_aged(self):
        text = json.dumps(_doc(released="2024-12-28T00:00:00Z"))
        now = datetime(2026, 12, 28, tzinfo=timezone.utc)
        result = load_catalog(fetcher=lambda u, t: text, now=now)
        self.assertIsNone(result.age)


class DefaultFetcherTest(unittest.TestCase):
    def test_calls_urlopen_once_with_timeout(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            urlopen.return_value.__enter__.return_value.read.return_value = b"{}"
            self.assertEqual(default_fetcher(kev.DEFAULT_URL, 30), "{}")
        self.assertEqual(urlopen.call_count, 1)
        self.assertEqual(urlopen.call_args.kwargs["timeout"], 30)

    def test_non_https_raises_before_call(self):
        with mock.patch("urllib.request.urlopen") as urlopen:
            for url in (
                "http://example.com/k.json",
                "file:///etc/passwd",
                "ftp://example.com/k",
            ):
                with self.assertRaises(ValueError):
                    default_fetcher(url, 30)
        urlopen.assert_not_called()


class KevFileTest(unittest.TestCase):
    def setUp(self):
        self._dir = tempfile.TemporaryDirectory()
        self.addCleanup(self._dir.cleanup)

    def _write(self, text):
        path = Path(self._dir.name) / "kev.json"
        path.write_text(text, encoding="utf-8")
        return str(path)

    def test_file_is_read(self):
        path = self._write(json.dumps(_doc()))
        now = datetime(2026, 12, 29, 18, 50, tzinfo=timezone.utc)
        result = load_catalog(path, now=now, max_age="30d")
        self.assertEqual(result.cve_ids, {"CVE-2024-0001", "CVE-2023-1234"})
        self.assertIsNotNone(result.age)

    def test_relative_path(self):
        self._write(json.dumps(_doc()))
        now = datetime(2026, 12, 29, tzinfo=timezone.utc)
        old = os.getcwd()
        os.chdir(self._dir.name)
        try:
            self.assertTrue(load_catalog("kev.json", now=now).cve_ids)
        finally:
            os.chdir(old)

    def test_missing_or_invalid_file(self):
        with self.assertRaises(KevUnavailable):
            load_catalog(str(Path(self._dir.name) / "nope.json"))
        with self.assertRaises(KevUnavailable):
            load_catalog(self._write("{not json"))

    def test_release_shapes_fresh_then_stale(self):
        for released in (
            "2026-12-28T18:50:03.3861Z",
            "2026-12-28T18:50:03.386Z",
            "2026-12-28T18:50:03Z",
            "2026-12-28T18:50:03+00:00",
        ):
            path = self._write(json.dumps(_doc(released=released)))
            with self.subTest(released=released):
                fresh = datetime(2026, 12, 29, 18, 50, 3, tzinfo=timezone.utc)
                self.assertTrue(load_catalog(path, now=fresh, max_age="30d").cve_ids)
                stale = datetime(2027, 1, 28, 18, 50, 4, tzinfo=timezone.utc)
                with self.assertRaises(KevStale):
                    load_catalog(path, now=stale, max_age="30d")

    def test_bad_release_is_unavailable(self):
        for released in (None, "", "yesterday", 5):
            path = self._write(json.dumps(_doc(released=released)))
            with self.subTest(released=released):
                with self.assertRaises(KevUnavailable):
                    load_catalog(path, now=datetime(2026, 12, 29, tzinfo=timezone.utc))


class NeutralModuleTest(unittest.TestCase):
    def test_neutral_module_names_no_provider(self):
        pattern = re.compile(r"azure|appinsights|servicebus|kusto", re.IGNORECASE)
        source = Path("specfuse/monitor/kev.py").read_text(encoding="utf-8")
        self.assertIsNone(pattern.search(source))


if __name__ == "__main__":
    unittest.main()
