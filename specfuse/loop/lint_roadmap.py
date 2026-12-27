#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Roadmap link-integrity lint (FEAT-2026-0034/T01).

`.specfuse/roadmap.md` and `.specfuse/roadmap-archive.md` are one link graph,
not two independent files: a `#feat-…` ref written inside the archive resolves
against the archive's own anchors, while the same ref written
`roadmap.md#feat-…` resolves against the roadmap's — and `/roadmap-archive`
moves detail sections between the two files on every run, so the rot is
bidirectional by construction. This module loads both files together and
checks four invariants:

  1. Every `blocked` row's detail section carries a `**Blocked by.**` block
     with at least one resolvable link (WARN, symmetrically, when that block
     is attached to a non-`blocked` row).
  2. Every `#feat-…` ref resolves against the anchor set of the file it
     names — a bare `#…` against its own file, a `roadmap.md#…` /
     `roadmap-archive.md#…` ref against the named file.
  3. Every `<a id="feat-YYYY-NNNN">` anchor is immediately followed (blank
     lines allowed) by the matching `## FEAT-YYYY-NNNN` heading.
  4. No `feat-…` ID is defined by more than one anchor, whether the
     duplicates land in one file or split across both.

Plus a WARN for a row whose Detail cell is `—` while a detail section for
that ID already exists (a live section nothing points at).

This module intentionally does not import `loop.py`. `auto_archive_feature`
there parses the same anchor/heading pairing and is the *producer* of shapes
3 and 4 above; sharing its parser would let this checker inherit its bugs
instead of catching them. Read as reference, reimplemented independently.

Findings, not exceptions: every check function is defensive about malformed
input (a truncated file, a dangling anchor, a row missing a column) and
`lint_roadmap` wraps the whole pass in a catch-all so a roadmap this checker
cannot make sense of still produces a finding instead of a traceback — a
linter that crashes in a gate cannot tell "found a problem" from "could not
look" (`LEARNINGS [FEAT-2026-0072/G1-CLOSE]`).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from urllib.parse import urlparse
import json
import re

from specfuse.loop import ids as _ids
from specfuse.loop import layout as _layout

SEVERITY_ERROR = "error"
SEVERITY_WARN = "warn"

ROADMAP_FILENAME = "roadmap.md"
ARCHIVE_FILENAME = "roadmap-archive.md"

_ANCHOR_PATTERN = _ids.FEATURE_ID_PATTERN.lower()
_ANCHOR_RE = re.compile(r'<a\s+id="(' + _ANCHOR_PATTERN + r')"\s*>\s*</a>', re.IGNORECASE)
_HEADING_RE = re.compile(r'^##\s+(' + _ids.FEATURE_ID_PATTERN + r')\b', re.IGNORECASE)
_ROW_RE = re.compile(r'^\|\s*(' + _ids.FEATURE_ID_PATTERN + r')\s*\|')
_LINK_RE = re.compile(r'\[[^\]]*\]\(([^)]+)\)')
_REF_RE = re.compile(
    r'^(roadmap\.md|roadmap-archive\.md)?#(' + _ANCHOR_PATTERN + r')$', re.IGNORECASE
)
_BLOCKED_BY_RE = re.compile(r'^\*\*Blocked by\.\*\*\s*(.*)$')
_ORPHAN_DETAIL_CELLS = {"—", "-", ""}
# A detail section's status marker. Trailing prose on the same line is common
# and intentional (`**Status: done.** <close commentary>`), so the pattern
# captures only the word (#465).
_SECTION_STATUS_RE = re.compile(r"^\*\*Status:\s*([a-z_]+)\.?\*\*", re.MULTILINE)


@dataclass(frozen=True)
class Finding:
    severity: str
    file: str
    line: int
    message: str


@dataclass
class _FileDoc:
    filename: str
    path: Path
    lines: list


def lint_roadmap(repo_root: Path) -> list:
    """Load roadmap.md + roadmap-archive.md as one link graph and return findings.

    Never raises: malformed input degrades to findings, per the module docstring.
    """
    try:
        return _lint_roadmap_impl(Path(repo_root))
    except Exception as exc:  # noqa: BLE001 - defensive backstop, a gate script must not crash
        return [Finding(
            SEVERITY_ERROR, ROADMAP_FILENAME, 0,
            f"lint_roadmap could not finish parsing ({exc!r}) — the roadmap or "
            "archive file is malformed beyond what this checker recovers from; "
            "fix the structure by hand and re-run",
        )]


def _lint_roadmap_impl(repo_root: Path) -> list:
    roadmap_path = repo_root / ".specfuse" / "roadmap.md"
    archive_path = repo_root / ".specfuse" / "roadmap-archive.md"

    roadmap_text = _read_text_safely(roadmap_path)
    if roadmap_text is None:
        return [Finding(
            SEVERITY_ERROR, ROADMAP_FILENAME, 0,
            f"{roadmap_path} not found — cannot lint the roadmap link graph",
        )]
    archive_text = _read_text_safely(archive_path)
    if archive_text is None:
        archive_text = ""

    roadmap_doc = _FileDoc(ROADMAP_FILENAME, roadmap_path, roadmap_text.splitlines())
    archive_doc = _FileDoc(ARCHIVE_FILENAME, archive_path, archive_text.splitlines())

    roadmap_anchors = _find_anchors(roadmap_doc.lines)
    archive_anchors = _find_anchors(archive_doc.lines)
    anchor_sets = {
        ROADMAP_FILENAME: {aid for _, aid in roadmap_anchors},
        ARCHIVE_FILENAME: {aid for _, aid in archive_anchors},
    }

    findings = []
    findings += _check_anchor_adjacency(roadmap_doc, roadmap_anchors)
    findings += _check_anchor_adjacency(archive_doc, archive_anchors)
    findings += _check_uniqueness(roadmap_anchors, archive_anchors)
    findings += _check_ref_resolution(roadmap_doc, anchor_sets)
    findings += _check_ref_resolution(archive_doc, anchor_sets)

    rows = _parse_table_rows(roadmap_doc.lines)
    findings += _check_blocked_by(roadmap_doc, archive_doc, rows, repo_root)
    findings += _check_orphan_sections(roadmap_doc, archive_doc, rows)
    findings += _check_section_status(roadmap_doc, archive_doc, rows)
    findings += _check_unkeyed_planned(rows, repo_root)
    findings += _check_id_slug_binding(repo_root, roadmap_doc, archive_doc)
    findings += _layout.validate(repo_root)

    return findings


def _read_text_safely(path: Path):
    try:
        return path.read_text()
    except OSError:
        return None


def _find_anchors(lines):
    """Return [(0-based line index, lowercase feat id), ...] in file order."""
    anchors = []
    for i, line in enumerate(lines):
        m = _ANCHOR_RE.search(line)
        if m:
            anchors.append((i, m.group(1).lower()))
    return anchors


_ENTRY_FILE_SUFFIXES = (".yaml", ".yml", ".json")
_EXPLICIT_ANCHOR_RE = re.compile(r'<a\s+(?:id|name)\s*=\s*"([^"]+)"', re.IGNORECASE)
_MD_HEADING_RE = re.compile(r'^ {0,3}#{1,6}\s+(.*?)\s*#*\s*$')


def _github_slug(text: str) -> str:
    text = re.sub(r'<[^>]+>', '', text)
    text = re.sub(r'\[([^\]]*)\]\([^)]*\)', r'\1', text)
    text = re.sub(r'[`*~]', '', text.lower())
    text = re.sub(r'[^\w\- ]', '', text)
    return text.replace(' ', '-')


def _collect_anchor_names(text: str) -> set:
    """Fragments a `.md` file answers to: explicit `<a id|name>` plus GitHub heading slugs."""
    names = set()
    seen = {}
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith(("```", "~~~")):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        names.update(_EXPLICIT_ANCHOR_RE.findall(line))
        m = _MD_HEADING_RE.match(line)
        if m:
            slug = _github_slug(m.group(1))
            n = seen.get(slug, 0)
            seen[slug] = n + 1
            names.add(slug if n == 0 else f"{slug}-{n}")
    return names


def _json_entry_ids(value, entry_key: str) -> set:
    """Every scalar `entry_key` value in a parsed JSON document, at any depth."""
    ids = set()
    if isinstance(value, dict):
        for key, item in value.items():
            if key == entry_key and isinstance(item, (str, int)) and not isinstance(item, bool):
                ids.add(str(item))
            ids |= _json_entry_ids(item, entry_key)
    elif isinstance(value, list):
        for item in value:
            ids |= _json_entry_ids(item, entry_key)
    return ids


def _collect_entry_ids(path: Path, entry_key: str):
    """Ids a YAML or JSON decision file answers to, or None when it cannot be read (#3567).

    YAML is scanned by line rather than parsed: `_miniyaml` refuses block scalars
    and flow mappings by design, and decision files hold long rationale. A line
    inside a block scalar that looks like the key therefore counts as an id, which
    can only let a typo pass, never fail a good link.
    """
    try:
        text = path.read_text(encoding="utf-8")
        if path.suffix == ".json":
            return _json_entry_ids(json.loads(text), entry_key)
    except (OSError, UnicodeDecodeError, ValueError):
        return None
    line_re = re.compile(
        rf"""^\s*(?:-\s+)*["']?{re.escape(entry_key)}["']?\s*:\s+"""
        r"""(?:"([^"]*)"|'([^']*)'|([^\s#"'][^#]*?))\s*(?:\#.*)?$"""
    )
    ids = set()
    for line in text.splitlines():
        m = line_re.match(line)
        if m:
            ids.add(next(group for group in m.groups() if group is not None))
    return ids


def _entry_anchor_problem(target: Path, link_path: str, fragment: str, entry_key: str):
    """Why `fragment` does not resolve in a YAML or JSON decision file, or None."""
    ids = _collect_entry_ids(target, entry_key)
    if ids is None:
        return f"'{link_path}', which could not be read as YAML or JSON"
    if not ids:
        return f"'{link_path}', which has no entries under entryKey '{entry_key}'"
    if fragment not in ids:
        return f"'{link_path}', which has no anchor '{fragment}'"
    return None


def _declared_decisions_location(repo_root: Path):
    """Resolved `decisions.location` only when layout.yml declares a `decisions:` block."""
    data = _layout._read(repo_root / _layout.LAYOUT_RELPATH)
    if not isinstance(data, dict) or not isinstance(data.get("decisions"), dict):
        return None
    return _layout.get(_layout.load(repo_root), "decisions.location")


def _find_headings(lines):
    """Return [(0-based line index, lowercase feat id), ...] in file order."""
    headings = []
    for i, line in enumerate(lines):
        m = _HEADING_RE.match(line)
        if m:
            headings.append((i, m.group(1).lower()))
    return headings


def _check_anchor_adjacency(doc: _FileDoc, anchors) -> list:
    findings = []
    lines = doc.lines
    for i, aid in anchors:
        j = i + 1
        while j < len(lines) and lines[j].strip() == "":
            j += 1
        if j >= len(lines):
            findings.append(Finding(
                SEVERITY_ERROR, doc.filename, i + 1,
                f"anchor '{aid}' has no heading anywhere after it in "
                f"{doc.filename} — add a '## {aid.upper()}' heading immediately "
                "after this anchor",
            ))
            continue
        if _ANCHOR_RE.search(lines[j]):
            findings.append(Finding(
                SEVERITY_ERROR, doc.filename, i + 1,
                f"anchor '{aid}' is immediately followed by another anchor, not "
                f"its heading — insert the '## {aid.upper()}' heading directly "
                "after this anchor",
            ))
            continue
        hm = _HEADING_RE.match(lines[j])
        if not hm:
            findings.append(Finding(
                SEVERITY_ERROR, doc.filename, i + 1,
                f"anchor '{aid}' is not immediately followed by a '## FEAT-…' "
                f"heading — add '## {aid.upper()}' directly after this anchor",
            ))
            continue
        hid = hm.group(1).lower()
        if hid != aid:
            findings.append(Finding(
                SEVERITY_ERROR, doc.filename, i + 1,
                f"anchor '{aid}' is immediately followed by the heading for "
                f"'{hid}', not its own — move this anchor directly above its "
                f"'## {aid.upper()}' heading",
            ))
    return findings


_SLUG_PATH_RE = re.compile(
    r'features/(' + _ids.FEATURE_ID_PATTERN + r')-([a-z0-9][a-z0-9-]*)', re.IGNORECASE
)
_PLAN_FIELD_RE = re.compile(r'^(feature_id|slug):\s*["\']?([^"\'\s#]+)', re.MULTILINE)
_FOLDER_NAME_RE = re.compile(
    r'^(' + _ids.FEATURE_ID_PATTERN + r')-([a-z0-9][a-z0-9-]*)$', re.IGNORECASE
)


def _check_id_slug_binding(repo_root, roadmap_doc: _FileDoc, archive_doc: _FileDoc) -> list:
    """ERROR when one feature ID is claimed by two different slugs.

    Sources: `features/<ID>-<slug>` paths in roadmap.md and roadmap-archive.md,
    feature folder names, and PLAN.md `feature_id` + `slug` frontmatter. Never
    raises; an unreadable folder or PLAN.md contributes no claim.
    """
    claims = {}  # id -> [(source, slug)]

    def add(fid, slug, source):
        claims.setdefault(fid.upper(), []).append((source, slug.lower().rstrip("-")))

    for doc in (roadmap_doc, archive_doc):
        for i, line in enumerate(doc.lines):
            for m in _SLUG_PATH_RE.finditer(line):
                add(m.group(1), m.group(2), f"{doc.filename}:{i + 1}")

    features_dir = Path(repo_root) / ".specfuse" / "features"
    try:
        folders = sorted(p for p in features_dir.iterdir() if p.is_dir())
    except OSError:
        folders = []
    for folder in folders:
        m = _FOLDER_NAME_RE.match(folder.name)
        if m:
            add(m.group(1), m.group(2), f"folder {folder.name}")
        plan_text = _read_text_safely(folder / "PLAN.md")
        if plan_text is None:
            continue
        head = plan_text.split("\n---", 1)[0] if plan_text.startswith("---") else ""
        fields = dict(_PLAN_FIELD_RE.findall(head))
        if "feature_id" in fields and "slug" in fields:
            add(fields["feature_id"], fields["slug"], f"{folder.name}/PLAN.md frontmatter")

    findings = []
    for fid, entries in sorted(claims.items()):
        if len({slug for _, slug in entries}) <= 1:
            continue
        listing = "; ".join(f"{src} claims '{slug}'" for src, slug in entries)
        findings.append(Finding(
            SEVERITY_ERROR, ROADMAP_FILENAME, 0,
            f"{fid} is claimed by more than one slug: {listing} — decide which "
            "claim is right and correct the others (a renumbering left a stale claim, "
            "or two features drafted the same ID)",
        ))
    return findings


def _check_uniqueness(roadmap_anchors, archive_anchors) -> list:
    occurrences = {}
    for filename, anchors in (
        (ROADMAP_FILENAME, roadmap_anchors), (ARCHIVE_FILENAME, archive_anchors),
    ):
        for i, aid in anchors:
            occurrences.setdefault(aid, []).append((filename, i + 1))

    findings = []
    for aid, occ in occurrences.items():
        if len(occ) <= 1:
            continue
        files_used = {f for f, _ in occ}
        if len(files_used) > 1:
            for filename, line in occ:
                findings.append(Finding(
                    SEVERITY_ERROR, filename, line,
                    f"anchor '{aid}' is defined in both roadmap.md and "
                    "roadmap-archive.md — remove the duplicate and keep the "
                    "definition only in the file the feature currently belongs to",
                ))
        else:
            filename = occ[0][0]
            first_line = occ[0][1]
            for dup_filename, line in occ[1:]:
                findings.append(Finding(
                    SEVERITY_ERROR, dup_filename, line,
                    f"anchor '{aid}' is defined twice in {filename} (first at "
                    f"line {first_line}) — remove the duplicate anchor",
                ))
    return findings


def _check_ref_resolution(doc: _FileDoc, anchor_sets) -> list:
    findings = []
    for i, line in enumerate(doc.lines):
        for href in _LINK_RE.findall(line):
            href = href.strip()
            m = _REF_RE.match(href)
            if not m:
                continue
            prefix, fid = m.group(1), m.group(2).lower()
            if prefix:
                target_filename = (
                    ROADMAP_FILENAME if prefix.lower() == "roadmap.md" else ARCHIVE_FILENAME
                )
            else:
                target_filename = doc.filename

            if fid in anchor_sets.get(target_filename, ()):
                continue

            other_filename = ARCHIVE_FILENAME if target_filename == ROADMAP_FILENAME else ROADMAP_FILENAME
            if fid in anchor_sets.get(other_filename, ()):
                correct_form = f"#{fid}" if other_filename == doc.filename else f"{other_filename}#{fid}"
                message = (
                    f"ref '{href}' in {doc.filename} does not resolve — anchor "
                    f"'{fid}' is defined in {other_filename}, not {target_filename}; "
                    f"rewrite to '{correct_form}'"
                )
            else:
                message = (
                    f"ref '{href}' in {doc.filename} does not resolve — no anchor "
                    f"'{fid}' found in roadmap.md or roadmap-archive.md"
                )
            findings.append(Finding(SEVERITY_ERROR, doc.filename, i + 1, message))
    return findings


def _parse_table_rows(lines) -> list:
    """Parse `| FEAT-... | Title | Status | Folder | Detail |` rows.

    Tolerant of short/malformed rows (a missing column collapses to ""
    rather than raising) — malformed input must produce findings, not a
    traceback.
    """
    rows = []
    for i, line in enumerate(lines):
        m = _ROW_RE.match(line)
        if not m:
            continue
        cells = [c.strip() for c in line.strip().split("|")]
        if cells and cells[0] == "":
            cells = cells[1:]
        if cells and cells[-1] == "":
            cells = cells[:-1]
        feature_id = cells[0] if len(cells) > 0 else m.group(1)
        status = cells[2] if len(cells) > 2 else ""
        detail = cells[4] if len(cells) > 4 else ""
        rows.append({"id": feature_id, "status": status, "detail": detail, "line": i + 1})
    return rows


def roadmap_statuses(repo_root=None) -> dict:
    """Map FEAT-ID -> status string, read from .specfuse/roadmap.md.

    Every feature row — including `done`, `abandoned`, and `deferred` ones —
    lives in roadmap.md; roadmap-archive.md holds only detail sections, never
    rows. Returns {} when roadmap.md is absent, rather than raising, so
    callers (e.g. a policy file present before a roadmap) can skip cleanly.
    """
    root = Path(repo_root) if repo_root is not None else Path.cwd()
    roadmap_path = root / ".specfuse" / ROADMAP_FILENAME
    if not roadmap_path.is_file():
        return {}
    lines = roadmap_path.read_text(encoding="utf-8").splitlines()
    return {row["id"]: row["status"] for row in _parse_table_rows(lines)}


def _check_unkeyed_planned(rows, repo_root: Path) -> list:
    """With `ids.key` set, warn on each `planned` row still allocated the legacy way."""
    try:
        key = _layout.get(_layout.load(repo_root), "ids.key")
    except Exception:  # noqa: BLE001 - a bad layout is _layout.validate's finding, not ours
        return []
    if not key:
        return []
    findings = []
    for row in rows:
        if row["status"] != "planned":
            continue
        parsed = _ids.parse(row["id"])
        if parsed is None or parsed.key:
            continue
        findings.append(Finding(
            SEVERITY_WARN, ROADMAP_FILENAME, row["line"],
            f"{row['id']} is planned but has no project key; layout.yml sets "
            f"ids.key: {key} — re-key it with "
            "`python3 -m specfuse.loop.ids migrate --planned-only`",
        ))
    return findings


def _detail_sections(lines) -> dict:
    """Map lowercase feat id -> (heading_idx, body_start_idx, body_end_idx).

    A section's body runs from just after its `## FEAT-…` heading up to
    (not including) the next heading or anchor line — whichever comes
    first — mirroring the shape `auto_archive_feature` moves, but computed
    independently rather than shared with it.
    """
    headings = _find_headings(lines)
    anchor_positions = {i for i, _ in _find_anchors(lines)}
    sections = {}
    for idx, fid in headings:
        end = len(lines)
        for j in range(idx + 1, len(lines)):
            if j in anchor_positions or _HEADING_RE.match(lines[j]):
                end = j
                break
        sections[fid] = (idx, idx + 1, end)
    return sections


def _find_blocked_by(section, lines):
    _heading_idx, body_start, body_end = section
    for j in range(body_start, body_end):
        m = _BLOCKED_BY_RE.match(lines[j].strip())
        if m:
            return j, m.group(1)
    return None, None


def _check_blocked_by(roadmap_doc: _FileDoc, archive_doc: _FileDoc, rows, repo_root: Path) -> list:
    findings = []
    declared_location = _declared_decisions_location(repo_root)
    entry_key = _layout.load(repo_root).decisions.entry_key
    roadmap_sections = _detail_sections(roadmap_doc.lines)
    archive_sections = _detail_sections(archive_doc.lines)

    for row in rows:
        fid = row["id"].lower()
        status = row["status"].strip().lower()

        if fid in roadmap_sections:
            doc, section = roadmap_doc, roadmap_sections[fid]
        elif fid in archive_sections:
            doc, section = archive_doc, archive_sections[fid]
        else:
            doc, section = None, None

        blocked_by_line = blocked_by_text = None
        if section is not None:
            blocked_by_line, blocked_by_text = _find_blocked_by(section, doc.lines)

        if status == "blocked":
            if section is None:
                findings.append(Finding(
                    SEVERITY_ERROR, roadmap_doc.filename, row["line"],
                    f"{row['id']} has status: blocked but no detail section was "
                    "found in roadmap.md or roadmap-archive.md — add one with a "
                    "'**Blocked by.**' block naming the blocker",
                ))
                continue
            if blocked_by_text is None:
                findings.append(Finding(
                    SEVERITY_ERROR, doc.filename, section[0] + 1,
                    f"{row['id']}'s detail section has status: blocked but no "
                    "'**Blocked by.**' block — add one naming at least one blocker",
                ))
                continue
            links = [h.strip() for h in _LINK_RE.findall(blocked_by_text)]
            if not links:
                findings.append(Finding(
                    SEVERITY_ERROR, doc.filename, blocked_by_line + 1,
                    f"{row['id']}'s '**Blocked by.**' block has no links — add at "
                    "least one resolvable blocker link",
                ))
                continue
            for href in links:
                if _REF_RE.match(href):
                    continue  # feat-ref resolution is covered by _check_ref_resolution
                parsed = urlparse(href)
                if parsed.scheme in ("http", "https") and parsed.netloc:
                    continue
                link_path, fragment, _ = _layout.split_link(href)
                target = (doc.path.parent / link_path).resolve()
                if not target.exists():
                    findings.append(Finding(
                        SEVERITY_ERROR, doc.filename, blocked_by_line + 1,
                        f"{row['id']}'s Blocked-by link '{href}' does not resolve "
                        "to a file on disk and is not a well-formed URL — fix the "
                        "path",
                    ))
                    continue
                if fragment and target.is_file() and target.suffix == ".md":
                    try:
                        names = _collect_anchor_names(target.read_text(encoding="utf-8"))
                    except (OSError, UnicodeDecodeError):
                        names = None
                    if names is not None and fragment not in names:
                        findings.append(Finding(
                            SEVERITY_ERROR, doc.filename, blocked_by_line + 1,
                            f"{row['id']}'s Blocked-by link '{href}' points at "
                            f"'{link_path}', which has no anchor '{fragment}'",
                        ))
                elif (
                    fragment and entry_key and target.is_file()
                    and target.suffix in _ENTRY_FILE_SUFFIXES
                ):
                    problem = _entry_anchor_problem(target, link_path, fragment, entry_key)
                    if problem:
                        findings.append(Finding(
                            SEVERITY_ERROR, doc.filename, blocked_by_line + 1,
                            f"{row['id']}'s Blocked-by link '{href}' points at {problem}",
                        ))
                if declared_location is not None:
                    location = (repo_root / declared_location).resolve()
                    try:
                        target.relative_to(location)
                    except ValueError:
                        findings.append(Finding(
                            SEVERITY_ERROR, doc.filename, blocked_by_line + 1,
                            f"{row['id']}'s Blocked-by link '{href}' points at "
                            f"'{link_path}', which is not under decisions.location "
                            f"'{declared_location}' — link a decision record there",
                        ))
        else:
            if blocked_by_text is not None:
                findings.append(Finding(
                    SEVERITY_WARN, doc.filename, blocked_by_line + 1,
                    f"{row['id']} has a '**Blocked by.**' block but status is "
                    f"'{row['status']}', not blocked — remove the block or set "
                    "status: blocked",
                ))
    return findings


def _check_section_status(roadmap_doc: _FileDoc, archive_doc: _FileDoc, rows) -> list:
    """A detail section's `**Status:**` must agree with its table row (#465).

    The row is authoritative -- `fire_terminal_flips` owns it and deliberately
    does not touch section prose, which is a human record. So a section only
    stays accurate if its feature's close ceremony had a criterion naming it,
    and the closes that lacked one drifted: 21 of 42 archived sections
    disagreed with their rows before #464 repaired them by hand.

    ERROR rather than WARN, unlike the orphan-detail check. An orphan section
    is untidy; a section stating `active` under a row saying `done` means the
    roadmap asserts two different facts about one feature and a reader has no
    way to tell which is authoritative -- the same resolvable-but-wrong shape
    the duplicate-anchor check exists for.

    An ABSENT status line is not a finding. Nine real sections carry none, and
    whether the line is mandatory is a close-discipline.md contract question
    this check must not settle by fiat.
    """
    findings = []
    by_file = (
        (roadmap_doc, _detail_sections(roadmap_doc.lines)),
        (archive_doc, _detail_sections(archive_doc.lines)),
    )
    for row in rows:
        row_status = row["status"].strip().lower()
        if not row_status:
            continue
        fid = row["id"].lower()
        for doc, sections in by_file:
            if fid not in sections:
                continue
            _, body_start, body_end = sections[fid]
            body = "\n".join(doc.lines[body_start:body_end])
            m = _SECTION_STATUS_RE.search(body)
            if m is None:
                continue
            section_status = m.group(1).lower()
            if section_status == row_status:
                continue
            offset = body[:m.start()].count("\n")
            findings.append(Finding(
                SEVERITY_ERROR, doc.filename, body_start + offset + 1,
                f"{row['id']}'s detail section says '**Status: {section_status}.**' "
                f"but its roadmap row says '{row_status}' \u2014 the row is "
                f"authoritative; rewrite the section marker to "
                f"'**Status: {row_status}.**' and keep any prose after it",
            ))
    return findings


def _check_orphan_sections(roadmap_doc: _FileDoc, archive_doc: _FileDoc, rows) -> list:
    findings = []
    roadmap_sections = _detail_sections(roadmap_doc.lines)
    archive_sections = _detail_sections(archive_doc.lines)

    for row in rows:
        if row["detail"].strip() not in _ORPHAN_DETAIL_CELLS:
            continue
        fid = row["id"].lower()
        if fid in roadmap_sections:
            location = roadmap_doc.filename
        elif fid in archive_sections:
            location = archive_doc.filename
        else:
            continue
        findings.append(Finding(
            SEVERITY_WARN, ROADMAP_FILENAME, row["line"],
            f"{row['id']}'s Detail cell is '{row['detail']}' but a detail section "
            f"already exists in {location} — link it, e.g. '[→ detail](#{fid})' "
            f"or '[→ archive](roadmap-archive.md#{fid})'",
        ))
    return findings
