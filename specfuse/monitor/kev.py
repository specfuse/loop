"""CISA Known Exploited Vulnerabilities (KEV) catalog reader.

Provider-neutral: returns the set of listed ``cveID`` values from the live CISA
feed or from a local ``kev_file``. Only a ``kev_file`` is aged (``dateReleased``
against ``max_age``); a live fetch is never aged.
"""

from __future__ import annotations

import json
import re
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Callable, NamedTuple, Optional

from specfuse.monitor.durations import parse_duration_seconds

DEFAULT_URL = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"
DEFAULT_TIMEOUT = 30
DEFAULT_MAX_AGE = "30d"


class KevUnavailable(Exception):
    """The catalog could not be fetched, read or parsed."""


class KevStale(Exception):
    """A ``kev_file`` is older than ``max_age``."""


class KevCatalog(NamedTuple):
    cve_ids: frozenset
    age: Optional[timedelta]  # None for a live fetch


def default_fetcher(url: str, timeout: float = DEFAULT_TIMEOUT) -> str:
    if not url.lower().startswith("https://"):
        raise ValueError(f"KEV feed url must be https: {url!r}")
    with urllib.request.urlopen(url, timeout=timeout) as response:  # nosec B310
        return response.read().decode("utf-8")


_FRACTION = re.compile(r"\.(\d+)")


def _parse_released(value: object) -> datetime:
    if not isinstance(value, str) or not value:
        raise KevUnavailable("kev_file has no dateReleased")
    text = value.strip()
    if text.endswith(("Z", "z")):
        text = text[:-1] + "+00:00"

    def pad(match: re.Match) -> str:
        return "." + (match.group(1) + "000000")[:6]

    text = _FRACTION.sub(pad, text, count=1)
    try:
        parsed = datetime.fromisoformat(text)
    except ValueError as exc:
        raise KevUnavailable(
            f"kev_file dateReleased is not parseable: {value!r}"
        ) from exc
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed


def _cve_ids(document: object) -> frozenset:
    if not isinstance(document, dict) or not isinstance(
        document.get("vulnerabilities"), list
    ):
        raise KevUnavailable("KEV catalog has no vulnerabilities list")
    ids = set()
    for entry in document["vulnerabilities"]:
        cve = entry.get("cveID") if isinstance(entry, dict) else None
        if not isinstance(cve, str) or not cve:
            raise KevUnavailable("KEV catalog entry has no string cveID")
        ids.add(cve.upper())
    return frozenset(ids)


def _loads(text: str, source: str) -> object:
    try:
        return json.loads(text)
    except (ValueError, TypeError) as exc:
        raise KevUnavailable(f"KEV catalog from {source} is not JSON: {exc}") from exc


def load_catalog(
    kev_file: Optional[str] = None,
    *,
    fetcher: Optional[Callable[[str, float], str]] = None,
    url: str = DEFAULT_URL,
    timeout: float = DEFAULT_TIMEOUT,
    now: Optional[datetime] = None,
    max_age: str = DEFAULT_MAX_AGE,
) -> KevCatalog:
    if kev_file is None:
        fetch = fetcher or default_fetcher
        try:
            text = fetch(url, timeout)
        except Exception as exc:
            raise KevUnavailable(f"KEV fetch failed: {exc}") from exc
        return KevCatalog(_cve_ids(_loads(text, url)), None)

    try:
        text = Path(kev_file).read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise KevUnavailable(f"kev_file {kev_file!r} unreadable: {exc}") from exc
    document = _loads(text, kev_file)
    ids = _cve_ids(document)
    released = _parse_released(document.get("dateReleased"))
    current = now or datetime.now(timezone.utc)
    if current.tzinfo is None:
        current = current.replace(tzinfo=timezone.utc)
    age = current - released
    limit = timedelta(seconds=parse_duration_seconds(max_age, "kev_max_age"))
    if age > limit:
        raise KevStale(
            f"kev_file {kev_file!r} dateReleased {released.isoformat()} is older than {max_age}"
        )
    return KevCatalog(ids, age)
