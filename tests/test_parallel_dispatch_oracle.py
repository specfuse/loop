#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Feature oracle for parallel dispatch (FEAT-LOOP-2026-0105, gate 1).

One class per clause 1-8 of the gate's Definition of done. Each drives a real
`loop.run()` in a temporary git repository with only the `claude -p` boundary
stubbed (`loop.dispatch` / `loop.verify`, the seam of
`tests/test_fix_unit_insertion_e2e.py`). `max_parallel_sessions` is written to
the repository's `.specfuse/verification.yml` and read by the driver itself.
"""

from __future__ import annotations

import contextlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

from tests._loop_loader import load_loop
from tests._workspace import integration_workspace

loop = load_loop()

_FEATURE_ID = "FEAT-2026-9916"
_SLUG = "parallel-dispatch"
_BRANCH = f"feat/{_FEATURE_ID}-{_SLUG}"
_UNITS = ("T01", "T02", "T03")
_UNIT_IDS = [f"{_FEATURE_ID}/{u}" for u in _UNITS]
_SESSION_SECONDS = 2.0
# Set by TestObservable.test_clause: the STATUS.json files it read.
OBSERVED_STATUSES: "list[dict]" = []

_COMPLETE_RESULT = """```result
status: complete
summary: done
```
"""

# What the serial walk writes for the three-unit gate, as (unit, event type).
# `None` is the feature-level correlation id.
_PER_UNIT_SERIAL_EVENTS = (
    "agent_session_started",
    "agent_session_finished",
    "task_started",
    "attempt_outcome",
    "task_completed",
)


def _git(root: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        check=True, capture_output=True, text=True,
    ).stdout.strip()


def _worktree_count(root: Path) -> int:
    return len(_git(root, "worktree", "list").splitlines())


def _unit_file(unit: str) -> str:
    return f"WU-{unit[1:]}-{unit}.md"


def _batch_payloads(result: dict) -> "list[dict]":
    return [e["payload"] for e in result["events"]
            if e["event_type"] == "parallel_batch"]


def _unit_frontmatter(unit: str, overrides: str) -> str:
    """The fixture unit's frontmatter, each key in *overrides* replaced."""
    defaults = (
        f"id: {_FEATURE_ID}/{unit}\ntype: implementation\n"
        "model: claude-haiku-4-5-20251001\nstatus: pending\nattempts: 0\n"
        "planned_cost_usd: 1.0\n")
    replaced = set(re.findall(r"^(\w+):", overrides, re.MULTILINE))
    return "".join(
        line for line in defaults.splitlines(keepends=True)
        if line.split(":", 1)[0] not in replaced) + overrides


def _scaffold(root: Path, *, max_parallel_sessions: "int | None",
              unit_frontmatter: "dict[str, str] | None" = None,
              gate_budget: "float | None" = None,
              units: "tuple[str, ...]" = _UNITS,
              depends_on: "dict[str, tuple[str, ...]] | None" = None) -> Path:
    fdir = root / ".specfuse" / "features" / f"{_FEATURE_ID}-{_SLUG}"
    fdir.mkdir(parents=True)
    if max_parallel_sessions is not None:
        cfg = root / ".specfuse" / "verification.yml"
        cfg.write_text(
            cfg.read_text()
            + f"defaults:\n  max_parallel_sessions: {max_parallel_sessions}\n")
    (root / ".specfuse" / "roadmap.md").write_text(
        f"---\nproject: {_SLUG}\n---\n\n# Roadmap\n\n"
        "| Feature ID | Title | Status | Folder | Detail |\n"
        "|------------|-------|--------|--------|--------|\n"
        f"| {_FEATURE_ID} | Parallel dispatch fixture | active | {_SLUG} | — |\n"
    )
    graph = "".join(
        f"      - id: {_FEATURE_ID}/{u}\n"
        f"        file: {_unit_file(u)}\n"
        "        depends_on: ["
        + ", ".join(f"{_FEATURE_ID}/{d}"
                    for d in (depends_on or {}).get(u, ()))
        + "]\n"
        for u in units)
    (fdir / "PLAN.md").write_text(
        "---\n"
        f"feature_id: {_FEATURE_ID}\n"
        "title: Parallel dispatch fixture\n"
        f"slug: {_SLUG}\n"
        f"branch: {_BRANCH}\n"
        "roadmap_goal: run independent sessions at once\n"
        "autonomy_default: auto\n"
        "status: active\n"
        "---\n\n"
        f"# Plan: {_SLUG}\n\n"
        "```yaml\n"
        "gates:\n"
        "  - gate: 1\n"
        "    file: GATE-01.md\n"
        "    work_units:\n"
        f"{graph}"
        "```\n"
    )
    budget = ("" if gate_budget is None
              else f"cost_budget_usd: {gate_budget}\n")
    (fdir / "GATE-01.md").write_text(
        f"---\ngate: 1\nstatus: open\n{budget}---\n\n# Gate 1\n")
    for u in units:
        (fdir / _unit_file(u)).write_text(
            f"---\n{_unit_frontmatter(u, (unit_frontmatter or {}).get(u, ''))}"
            f"---\n\n# {u}\n\nDo the thing.\n"
        )
    _git(root, "add", ".")
    _git(root, "commit", "-q", "-m", "scaffold parallel-dispatch fixture")
    return fdir


class _Sessions:
    """The stubbed agent boundary: writes `src/<unit>.py`, sleeps, and counts
    how many sessions are inside it at once.

    With `gather` set, a batched session (one given a `cwd`) waits, up to
    `gather_timeout` seconds, until that many batched sessions have entered
    before it sleeps, so the count does not depend on how fast the batch
    launches them (#3674). A serial session (no `cwd`) never waits, so a run
    forced serial still counts one at a time."""

    def __init__(self, root: Path, seconds: float, *,
                 gather: "int | None" = None, gather_timeout: float = 10.0):
        self.root = root
        self.seconds = seconds
        self.gather = gather
        self.gather_timeout = gather_timeout
        self.lock = threading.Lock()
        self.entered = threading.Condition(self.lock)
        self.batched_entered = 0
        self.running = 0
        self.peak = 0
        self.order: list[str] = []
        self.worktree_counts: list[int] = []
        self.running_at_start: "dict[str, int]" = {}

    def _session(self, wu, base: Path, *, batched: bool = False) -> str:
        with self.lock:
            self.running += 1
            self.peak = max(self.peak, self.running)
            self.order.append(wu.wu_id)
            self.running_at_start[wu.wu_id] = self.running
            self.worktree_counts.append(_worktree_count(self.root))
            if batched and self.gather:
                self.batched_entered += 1
                self.entered.notify_all()
                self.entered.wait_for(
                    lambda: self.batched_entered >= self.gather,
                    timeout=self.gather_timeout)
        try:
            unit = wu.wu_id.split("/")[-1].lower()
            target = base / "src" / f"{unit}.py"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(f"# deliverable for {wu.wu_id}\n")
            for declared in wu.produces:
                path = base / declared
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(f"# by {wu.wu_id}\n")
            time.sleep(self.seconds)
        finally:
            with self.lock:
                self.running -= 1
        return _COMPLETE_RESULT

    def dispatch(self, wu, failure_note, cost_tracking=True, *, cwd=None):
        return self._session(wu, Path(cwd) if cwd else Path.cwd(),
                             batched=cwd is not None)

    def dispatch_without_cwd(self, wu, failure_note, cost_tracking=True):
        return self._session(wu, Path.cwd())

    def verify(self, wu, feature_dir, gate_file=None):
        with self.lock:
            self.worktree_counts.append(_worktree_count(self.root))
        return True, "(stub)"


class _RunCase(unittest.TestCase):
    def setUp(self):
        self._cwd = os.getcwd()
        self._originals = {n: getattr(loop, n) for n in ("dispatch", "verify")}

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._originals.items():
            setattr(loop, name, original)

    def _run_gate(self, *, max_parallel_sessions, seconds=0.05,
                  accepts_cwd=True, unit_frontmatter=None,
                  extra_config="", gate_budget=None,
                  gather: "int | None" = None) -> dict:
        with integration_workspace() as root:
            os.chdir(root)
            if extra_config:
                cfg = root / ".specfuse" / "verification.yml"
                cfg.write_text(cfg.read_text() + extra_config)
            fdir = _scaffold(root, max_parallel_sessions=max_parallel_sessions,
                             unit_frontmatter=unit_frontmatter,
                             gate_budget=gate_budget)
            sessions = _Sessions(root, seconds, gather=gather)
            loop.dispatch = (sessions.dispatch if accepts_cwd
                             else sessions.dispatch_without_cwd)
            loop.verify = sessions.verify

            started = time.monotonic()
            rc = loop.run(None, dry_run=False)
            wall = time.monotonic() - started

            events_file = fdir / "events.jsonl"
            events = [
                json.loads(line) for line in
                (events_file.read_text().splitlines()
                 if events_file.is_file() else [])
                if line.strip()]
            squashes = []
            for sha in _git(root, "log", "--reverse", "--format=%H").splitlines():
                message = _git(root, "log", "-1", "--format=%B", sha)
                if not message.startswith("feat: "):
                    continue
                trailer = next(
                    line.split(":", 1)[1].strip()
                    for line in message.splitlines()
                    if line.startswith("Feature:"))
                files = _git(root, "show", "--name-only", "--format=",
                             sha).splitlines()
                squashes.append((trailer, files))
            statuses = []
            for u in _UNITS:
                text = (fdir / _unit_file(u)).read_text()
                statuses.append(next(
                    line.split(":", 1)[1].strip()
                    for line in text.splitlines()
                    if line.startswith("status:")))
            result = {
                "rc": rc,
                "wall": wall,
                "sessions": sessions,
                "events": events,
                "squashes": squashes,
                "statuses": statuses,
                "worktrees_after": _worktree_count(root),
                "branches": _git(root, "branch", "--format=%(refname:short)"
                                 ).splitlines(),
                "feature_dir_rel": fdir.relative_to(root).as_posix(),
            }
            os.chdir(self._cwd)
        return result


class TestOffMeansUnchanged(_RunCase):
    """Clause 1."""

    def _assert_serial(self, result: dict) -> None:
        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["statuses"], ["done"] * 3)
        self.assertEqual(result["sessions"].order, _UNIT_IDS)
        self.assertEqual(result["sessions"].peak, 1)
        self.assertEqual(set(result["sessions"].worktree_counts), {1})
        self.assertEqual(result["worktrees_after"], 1)
        self.assertEqual(
            [e for e in result["events"]
             if e["event_type"].startswith("parallel_batch")], [])
        per_unit = [
            (e["correlation_id"], e["event_type"]) for e in result["events"]
            if e["correlation_id"] in _UNIT_IDS
            and e["event_type"] in _PER_UNIT_SERIAL_EVENTS]
        self.assertEqual(
            per_unit,
            [(uid, kind) for uid in _UNIT_IDS
             for kind in _PER_UNIT_SERIAL_EVENTS])

    def test_key_absent_runs_serially(self):
        self._assert_serial(self._run_gate(max_parallel_sessions=None))

    def test_dispatch_without_cwd_runs_serially(self):
        self._assert_serial(
            self._run_gate(max_parallel_sessions=3, accepts_cwd=False))

    def test_event_sequence_is_the_same_in_every_off_case(self):
        sequences = [
            [(e["correlation_id"], e["event_type"])
             for e in self._run_gate(**kwargs)["events"]]
            for kwargs in (
                {"max_parallel_sessions": None},
                {"max_parallel_sessions": 1},
                {"max_parallel_sessions": 3, "accepts_cwd": False},
            )]
        self.assertEqual(sequences[1], sequences[0])
        self.assertEqual(sequences[2], sequences[0])


class TestConcurrentSessions(_RunCase):
    """Clause 2."""

    # Long enough that the batch's own overhead (worktree add/remove, diff
    # apply) is small next to the time it saves, even on a loaded machine.
    _PROOF_SESSION_SECONDS = 5.0

    def test_three_units_run_at_once_and_land_one_at_a_time(self):
        # Same fixture run serially: start-up and the serial judge/commit
        # overhead are in both walls, so machine load cancels out.
        serial = self._run_gate(
            max_parallel_sessions=1, seconds=self._PROOF_SESSION_SECONDS)
        self.assertEqual(serial["rc"], 0)
        result = self._run_gate(
            max_parallel_sessions=3, seconds=self._PROOF_SESSION_SECONDS)

        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["sessions"].peak, 3)
        self.assertLess(result["wall"], 0.75 * serial["wall"])
        self.assertEqual(result["statuses"], ["done"] * 3)
        self.assertEqual([uid for uid, _ in result["squashes"]], _UNIT_IDS)
        feature_prefix = result["feature_dir_rel"] + "/"
        for unit, (_, files) in zip(_UNITS, result["squashes"],
                                     strict=True):
            self.assertEqual(
                [f for f in files if not f.startswith(feature_prefix)],
                [f"src/{unit.lower()}.py"])
            self.assertEqual(
                [f for f in files
                 if Path(f).name.startswith("WU-")],
                [feature_prefix + _unit_file(unit)])
        self.assertEqual(result["worktrees_after"], 1)
        self.assertEqual(sorted(result["branches"]), sorted(["main", _BRANCH]))

    def test_the_same_gate_at_one_runs_one_session_at_a_time(self):
        result = self._run_gate(max_parallel_sessions=1, seconds=0.2)

        self.assertEqual(result["rc"], 0)
        self.assertEqual(result["sessions"].peak, 1)
        self.assertEqual(result["statuses"], ["done"] * 3)


def _tree_changes(root: Path) -> "dict[str, str]":
    """Every path in *root* that differs from HEAD, with its contents. Gate
    logs are left out: their names are timestamps."""
    paths = set(_git(root, "diff", "--name-only", "HEAD").splitlines())
    paths.update(_git(
        root, "ls-files", "--others", "--exclude-standard").splitlines())
    return {p: (root / p).read_text() for p in sorted(paths)
            if "/gate-logs/" not in p}


def _without_log_stamp(prompt: str) -> str:
    """A gate report names its log file by the time it ran."""
    return re.sub(r"\d{8}T\d{12}Z\.log", "<stamp>.log", prompt)


class TestSamePrompt(_RunCase):
    """Clause 3."""

    def test_batched_session_gets_the_serial_prompt_and_files(self):
        cfg = {"probe": [{"name": "probe", "command": "cat README.md"}]}
        close_id = f"{_FEATURE_ID}/G1-CLOSE"
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(root, max_parallel_sessions=2)
            (fdir / "WU-90-close.md").write_text(
                f"---\nid: {close_id}\ntype: close-intermediate\n"
                "model: claude-haiku-4-5-20251001\nstatus: pending\n"
                "attempts: 0\noracles: [probe]\n---\n\n# Close\n\nClose it.\n")
            (fdir / "GATE-01-CRITERIA.md").write_text(
                loop.criteria_state.render_criteria_state([
                    loop.criteria_state.CriterionStateEntry(
                        criterion_id="T01#1", criterion="It works.",
                        oracle=None, kind=None, state="unverified",
                        proved_at_sha=None, attempt=None)]))
            _git(root, "add", ".")
            _git(root, "commit", "-q", "-m", "add close unit")
            rel = fdir.relative_to(root)

            def load(unit_id, name):
                return loop.load_wu(rel, {
                    "id": unit_id, "file": name, "depends_on": []})

            batched: dict = {}

            def batched_dispatch(wu, failure_note, cost_tracking=True, *,
                                 cwd=None):
                batched[wu.wu_id] = (wu.body, _tree_changes(Path(cwd)))
                return _COMPLETE_RESULT

            loop.dispatch = batched_dispatch
            batch = loop._SessionBatch(
                [load(close_id, "WU-90-close.md"),
                 load(_UNIT_IDS[0], _unit_file("T01"))],
                2, False, rel, cfg)
            batch.close()
            self.assertEqual(_tree_changes(root), {})

            serial: dict = {}

            def serial_dispatch(wu, failure_note):
                serial[wu.wu_id] = (wu.body, _tree_changes(root))
                return _COMPLETE_RESULT

            wu = load(close_id, "WU-90-close.md")
            wu.attempts = 1
            loop.execute_unit_attempt(
                wu, rel, None, dispatch_fn=serial_dispatch,
                verify_fn=lambda wu, fd: (True, ""), cost_tracking=False,
                prerun_cfg=cfg)
            os.chdir(self._cwd)

        body, files = serial[close_id]
        self.assertIn("## Captured oracle output (pre-dispatch)", body)
        self.assertIn("## Re-verification worklist (gate 1)", body)
        self.assertIn(
            f"{rel.as_posix()}/{loop.RETROSPECTIVE_FILENAME}", files)
        self.assertEqual(
            _without_log_stamp(batched[close_id][0]), _without_log_stamp(body))
        self.assertEqual(batched[close_id][1], files)

    def test_member_whose_prep_halts_gets_no_session(self):
        kwargs = {
            "unit_frontmatter": {"T02": "prep: [broken]\n"},
            "extra_config": 'broken:\n  - name: boom\n    command: "false"\n',
        }
        serial = self._run_gate(max_parallel_sessions=1, **kwargs)
        batched = self._run_gate(max_parallel_sessions=3, **kwargs)

        def halt_payload(result):
            [event] = [
                e for e in result["events"]
                if e["event_type"] == "attempt_outcome"
                and e["correlation_id"] == _UNIT_IDS[1]]
            return {k: event["payload"].get(k)
                    for k in ("attempt", "outcome", "halt_class", "summary")}

        self.assertEqual(halt_payload(batched), halt_payload(serial))
        self.assertEqual(halt_payload(batched)["outcome"], "prep_halted")
        self.assertEqual(batched["statuses"], serial["statuses"])
        self.assertEqual(batched["rc"], serial["rc"])
        self.assertEqual(
            sorted(batched["sessions"].order), [_UNIT_IDS[0], _UNIT_IDS[2]])
        self.assertLessEqual(batched["sessions"].peak, 2)


# What the base commit holds for the change-kind cases. `crlf.txt` carries CRLF
# endings and a byte that is not UTF-8.
_BASE_FILES = {
    "kinds/modified.txt": b"one\r\ntwo\r\n",
    "kinds/crlf.txt": b"one\r\ncaf\xe9\r\n",
    "kinds/deleted.txt": b"delete me\n",
    "kinds/old-name.txt": b"rename me\nline two\nline three\n",
    "kinds/binary.bin": b"\x00\x01\x02base",
    "kinds/run.sh": b"#!/bin/sh\n",
}


def _commit_base_files(root: Path, files: "dict[str, bytes]") -> None:
    # `input` is a common global setting, and converts CRLF on `git add`.
    _git(root, "config", "core.autocrlf", "input")
    for rel, data in files.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    # The base is committed byte for byte, so each case starts from it.
    _git(root, "-c", "core.autocrlf=false", "add", *files)
    _git(root, "commit", "-q", "-m", "base files")


def _blob(root: Path, spec: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(root), "cat-file", "blob", spec],
        check=True, capture_output=True).stdout


def _change_added(base: Path) -> None:
    (base / "kinds/added.txt").write_bytes(b"added\n")
    _git(base, "add", "kinds/added.txt")  # the session staged this one itself


def _change_modified(base: Path) -> None:
    (base / "kinds/modified.txt").write_bytes(b"one\r\nchanged\r\n")
    (base / "kinds/crlf.txt").write_bytes(b"one\r\ncaf\xe9\r\nthree\r\n")


def _change_deleted(base: Path) -> None:
    (base / "kinds/deleted.txt").unlink()


def _change_renamed(base: Path) -> None:
    (base / "kinds/old-name.txt").rename(base / "kinds/new-name.txt")


def _change_binary(base: Path) -> None:
    (base / "kinds/binary.bin").write_bytes(b"\x00\xff\xfe changed \x00")


def _change_mode(base: Path) -> None:
    (base / "kinds/run.sh").chmod(0o755)


def _change_untracked(base: Path) -> None:
    (base / "kinds/deep/er").mkdir(parents=True)
    (base / "kinds/deep/er/untracked caf\u00e9.txt").write_bytes(b"new\r\n")
    (base / "kinds/link").symlink_to("modified.txt")


class TestDiffApply(unittest.TestCase):
    """Clause 4."""

    def setUp(self):
        self._cwd = os.getcwd()
        self._originals = {n: getattr(loop, n) for n in ("dispatch", "verify")}

    def tearDown(self):
        os.chdir(self._cwd)
        for name, original in self._originals.items():
            setattr(loop, name, original)

    def _land_second_member(self, change):
        """Run the gate as one batch whose second member also applies *change*;
        return what the checks need, read before cleanup."""
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold(root, max_parallel_sessions=3)
            _commit_base_files(root, _BASE_FILES)
            sessions = _Sessions(root, 0.05, gather=3)
            seen: dict = {}

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                result = sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)
                if wu.wu_id == _UNIT_IDS[1]:
                    self.assertIsNotNone(cwd)
                    change(Path(cwd))
                return result

            def verify(wu, feature_dir, gate_file=None):
                if wu.wu_id == _UNIT_IDS[1]:
                    # The main tree as the serial walk judges it.
                    seen["files"] = {
                        p.relative_to(root).as_posix(): p.read_bytes()
                        for p in (root / "kinds").rglob("*") if p.is_file()}
                    seen["staged"] = _git(
                        root, "diff", "--cached", "--name-only")
                return True, "(stub)"

            loop.dispatch = dispatch
            loop.verify = verify
            self.assertEqual(loop.run(None, dry_run=False), 0)

            squashes = {}
            for line in _git(root, "log", "--format=%H %s").splitlines():
                sha, subject = line.split(" ", 1)
                if subject.startswith("feat: "):
                    squashes[subject.removeprefix("feat: ")] = sha
            first, second = squashes["T01"], squashes["T02"]
            # `HEAD` had moved past the batch base when the second landed.
            _git(root, "merge-base", "--is-ancestor", first, f"{second}^")
            names = _git(
                root, "-c", "core.quotePath=false", "diff", "--no-renames",
                "--name-status", f"{second}^", second, "--", "kinds")
            seen["status"] = sorted(
                tuple(line.split("\t")) for line in names.splitlines())
            seen["tree"] = {
                line.split("\t")[1]: line.split()[0]
                for line in _git(
                    root, "-c", "core.quotePath=false", "ls-tree", "-r",
                    second, "--", "kinds").splitlines()}
            seen["blobs"] = {
                rel: _blob(root, f"{second}:{rel}") for rel in seen["tree"]}
            os.chdir(self._cwd)
        self.assertEqual(sessions.peak, 3)
        self.assertEqual(len(sessions.order), 3)
        self.assertEqual(seen["staged"], "")
        return seen

    def test_added(self):
        seen = self._land_second_member(_change_added)
        self.assertEqual(seen["status"], [("A", "kinds/added.txt")])
        self.assertEqual(seen["blobs"]["kinds/added.txt"], b"added\n")

    def test_modified(self):
        seen = self._land_second_member(_change_modified)
        self.assertEqual(seen["status"], [
            ("M", "kinds/crlf.txt"), ("M", "kinds/modified.txt")])
        # The main tree holds the session's bytes; the squash converts line
        # endings by the repository's own setting, as on the serial path.
        self.assertEqual(
            seen["files"]["kinds/crlf.txt"],
            b"one\r\ncaf\xe9\r\nthree\r\n")
        self.assertEqual(
            seen["files"]["kinds/modified.txt"], b"one\r\nchanged\r\n")
        self.assertEqual(
            seen["blobs"]["kinds/crlf.txt"].replace(b"\r\n", b"\n"),
            b"one\ncaf\xe9\nthree\n")

    def test_deleted(self):
        seen = self._land_second_member(_change_deleted)
        self.assertEqual(seen["status"], [("D", "kinds/deleted.txt")])
        self.assertNotIn("kinds/deleted.txt", seen["files"])

    def test_renamed(self):
        seen = self._land_second_member(_change_renamed)
        self.assertEqual(seen["status"], [
            ("A", "kinds/new-name.txt"), ("D", "kinds/old-name.txt")])
        self.assertEqual(
            seen["blobs"]["kinds/new-name.txt"],
            _BASE_FILES["kinds/old-name.txt"])

    def test_binary(self):
        seen = self._land_second_member(_change_binary)
        self.assertEqual(seen["status"], [("M", "kinds/binary.bin")])
        self.assertEqual(
            seen["blobs"]["kinds/binary.bin"], b"\x00\xff\xfe changed \x00")

    def test_mode_changed(self):
        seen = self._land_second_member(_change_mode)
        self.assertEqual(seen["status"], [("M", "kinds/run.sh")])
        self.assertEqual(seen["tree"]["kinds/run.sh"], "100755")

    def test_untracked(self):
        seen = self._land_second_member(_change_untracked)
        new = "kinds/deep/er/untracked caf\u00e9.txt"
        self.assertEqual(
            seen["status"], [("A", new), ("A", "kinds/link")])
        self.assertEqual(seen["files"][new], b"new\r\n")
        self.assertEqual(seen["tree"]["kinds/link"], "120000")

    def test_failed_apply_leaves_the_main_tree_as_it_was(self):
        with integration_workspace() as root:
            os.chdir(root)
            _commit_base_files(root, {"shared.txt": b"base\n",
                                      "other.txt": b"base\n"})
            worktree = root.parent / f"{root.name}-session"
            _git(root, "worktree", "add", "-q", "--detach", str(worktree))
            try:
                base = loop.snapshot_session_tree(worktree)
                (worktree / "shared.txt").write_bytes(b"session\n")
                (worktree / "other.txt").write_bytes(b"session\n")
                (worktree / "new.txt").write_bytes(b"session\n")
                (root / "shared.txt").write_bytes(b"landed first\n")
                _git(root, "commit", "-q", "-am", "move HEAD")
                (root / "wip.txt").write_bytes(b"operator\n")
                index = (root / ".git" / "index").read_bytes()
                status = _git(root, "status", "--porcelain")

                self.assertFalse(
                    loop.apply_session_diff(worktree, base, root))

                self.assertEqual((root / ".git" / "index").read_bytes(), index)
                self.assertEqual(_git(root, "status", "--porcelain"), status)
                self.assertEqual(
                    (root / "shared.txt").read_bytes(), b"landed first\n")
                self.assertEqual(
                    (root / "other.txt").read_bytes(), b"base\n")
                self.assertFalse((root / "new.txt").exists())
            finally:
                _git(root, "worktree", "remove", "--force", str(worktree))
                os.chdir(self._cwd)

    def test_conflict_falls_back_to_one_serial_run(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(root, max_parallel_sessions=3)
            # Outside every unit's `produces:` list.
            _commit_base_files(root, {"shared.txt": b"base\n"})
            sessions = _Sessions(root, 0.05)
            calls: "list[tuple[str, bool]]" = []
            statuses: "list[str]" = []
            applied: "list[bool]" = []
            original_apply = loop.apply_session_diff

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                calls.append((wu.wu_id, cwd is not None))
                base = Path(cwd) if cwd else root
                unit = wu.wu_id.split("/")[-1]
                text = sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)
                if unit in ("T01", "T02"):
                    (base / "shared.txt").write_text(f"edited by {unit}\n")
                return text, {"cost_usd": 0.25, "input_tokens": 10,
                              "output_tokens": 5}

            def recording_apply(worktree, base, main):
                before = _git(main, "status", "--porcelain")
                ok = original_apply(worktree, base, main)
                if not ok:
                    statuses.extend([before, _git(
                        main, "status", "--porcelain")])
                applied.append(ok)
                return ok

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            loop.apply_session_diff = recording_apply
            try:
                self.assertEqual(loop.run(None, dry_run=False), 0)
            finally:
                loop.apply_session_diff = original_apply

            events = [
                json.loads(line) for line in
                (fdir / "events.jsonl").read_text().splitlines()
                if line.strip()]
            frontmatter = (fdir / _unit_file("T02")).read_text()
            shared = _git(root, "show", "HEAD:shared.txt")
            os.chdir(self._cwd)

        self.assertEqual(applied, [True, False, True])
        self.assertEqual(statuses[1], statuses[0])
        self.assertEqual(
            sorted(c for c in calls if c[0] == _UNIT_IDS[1]),
            [(_UNIT_IDS[1], False), (_UNIT_IDS[1], True)])
        self.assertEqual(len(calls), 4)
        outcomes = [
            e["payload"] for e in events
            if e["event_type"] == "attempt_outcome"
            and e["correlation_id"] == _UNIT_IDS[1]]
        self.assertEqual(
            [(o["attempt"], o["outcome"]) for o in outcomes],
            [(1, "parallel_apply_conflict"), (1, "passed")])
        self.assertEqual(outcomes[0]["cost_usd"], 0.25)
        self.assertIn("\nstatus: done\n", frontmatter)
        self.assertIn("\nattempts: 1\n", frontmatter)
        # The unit's cost covers both sessions.
        self.assertIn("\ncost_usd: 0.5\n", frontmatter)
        self.assertEqual(shared, "edited by T02")


class TestEligibility(_RunCase):
    """Clause 5. T01 and T03 always qualify; each rule is shown on T02, with a
    control that differs in one field and is admitted."""

    def _assert_rule(self, reason: str, failing: str, admitted: str,
                     *, budget: "float | None" = None) -> None:
        kwargs = {"max_parallel_sessions": 3, "seconds": 0.5,
                  "gate_budget": budget}
        first = "produces:\n  - src/t01.py\n"

        left_out = self._run_gate(
            unit_frontmatter={"T01": first, "T02": failing}, gather=2,
            **kwargs)
        self.assertEqual(left_out["rc"], 0)
        self.assertEqual(
            _batch_payloads(left_out),
            [{"members": [_UNIT_IDS[0], _UNIT_IDS[2]],
              "excluded": [{"wu_id": _UNIT_IDS[1], "reason": reason}]}])
        self.assertEqual(
            left_out["sessions"].running_at_start[_UNIT_IDS[1]], 1)
        self.assertEqual(left_out["sessions"].peak, 2)
        self.assertEqual(len(left_out["sessions"].order), 3)

        control = self._run_gate(
            unit_frontmatter={"T01": first, "T02": admitted}, gather=3,
            **kwargs)
        self.assertEqual(control["rc"], 0)
        self.assertEqual(
            _batch_payloads(control),
            [{"members": _UNIT_IDS, "excluded": []}])
        self.assertEqual(control["sessions"].peak, 3)

    def test_type(self):
        self._assert_rule("type", "type: docs\n", "type: qa_execution\n")

    def test_shared_produces(self):
        self._assert_rule(
            "shared_produces",
            "produces:\n  - src/t01.py\n",
            "produces:\n  - src/t02.py\n")

    def test_driver_surface(self):
        # Squashing a driver path halts an unpinned run for a restart; a
        # pinned process records the edit and carries on.
        with mock.patch.dict(os.environ, {loop.PINNED_BUILD_ENV_VAR: "x"}):
            self._assert_rule(
                "driver_surface",
                "produces:\n  - specfuse/loop/helper.py\n",
                "produces:\n  - specfuse/other/helper.py\n")

    def test_budget(self):
        self._assert_rule(
            "budget", "planned_cost_usd: 9.0\n", "planned_cost_usd: 1.0\n",
            budget=5.0)

    def test_one_eligible_unit_forms_no_batch(self):
        result = self._run_gate(
            max_parallel_sessions=3,
            unit_frontmatter={"T02": "type: docs\n", "T03": "type: docs\n"})

        self.assertEqual(result["rc"], 0)
        self.assertEqual(_batch_payloads(result), [])
        self.assertEqual(result["sessions"].peak, 1)
        self.assertEqual(set(result["sessions"].worktree_counts), {1})


class TestSelectParallelBatch(unittest.TestCase):
    """`select_parallel_batch` where a run cannot show the difference."""

    def _units(self, root: Path, specs: "list[dict]") -> list:
        units = []
        for number, spec in enumerate(specs, 1):
            path = root / f"WU-{number}.md"
            cost = spec.get("cost")
            path.write_text(
                "---\n"
                + (f"planned_cost_usd: {cost}\n" if cost is not None else "")
                + "---\n")
            units.append(loop.WorkUnit(
                wu_id=f"T{number}", file=path, depends_on=[],
                type=spec.get("type", "implementation"), model="m",
                status="pending", attempts=0, title="", body="",
                produces=spec.get("produces", [])))
        return units

    def _select(self, specs: "list[dict]", remaining):
        with tempfile.TemporaryDirectory() as tmp:
            members, excluded = loop.select_parallel_batch(
                self._units(Path(tmp), specs), remaining)
        return ([u.wu_id for u in members],
                [(e["wu_id"], e["reason"]) for e in excluded])

    def test_qa_types_are_admitted(self):
        self.assertEqual(
            self._select(
                [{"type": "qa_authoring"}, {"type": "qa_curation"},
                 {"type": "close"}], None),
            (["T1", "T2"], [("T3", "type")]))

    def test_an_excluded_unit_claims_no_path(self):
        self.assertEqual(
            self._select(
                [{"type": "docs", "produces": ["a"]},
                 {"produces": ["a"]}], None),
            (["T2"], [("T1", "type")]))

    def test_the_first_failing_rule_names_the_reason(self):
        driver = "specfuse/loop/loop.py"
        self.assertEqual(
            self._select(
                [{"produces": ["a"], "cost": 1.0},
                 {"type": "docs", "produces": ["a", driver]},
                 {"produces": ["a", driver]},
                 {"produces": [driver]}], 5.0),
            (["T1"], [("T2", "type"), ("T3", "shared_produces"),
                      ("T4", "driver_surface")]))

    def test_the_batch_shrinks_in_plan_order_to_fit_the_budget(self):
        self.assertEqual(
            self._select(
                [{"cost": 2.0}, {"cost": 4.0}, {"cost": 3.0}, {}], 5.0),
            (["T1", "T3"], [("T2", "budget"), ("T4", "budget")]))

    def test_without_a_gate_budget_no_planned_cost_is_needed(self):
        self.assertEqual(self._select([{}, {}], None), (["T1", "T2"], []))


_BLOCKED_RESULT = """```result
status: blocked
blocked_reason: the fixture cannot finish
```
"""


def _events(feature_dir: Path) -> "list[dict]":
    return [json.loads(line) for line in
            (feature_dir / "events.jsonl").read_text().splitlines()
            if line.strip()]


def _status(feature_dir: Path, unit: str) -> str:
    return loop.read_frontmatter(feature_dir / _unit_file(unit))[0]["status"]


class TestHaltFinishesBatch(_RunCase):
    """Clause 6."""

    def test_a_blocked_member_halts_after_the_others_are_judged(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(root, max_parallel_sessions=3)
            sessions = _Sessions(root, 0.05)

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                result = sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)
                return _BLOCKED_RESULT if wu.wu_id == _UNIT_IDS[0] else result

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = loop.run(None, dry_run=False)
            events = _events(fdir)
            statuses = [_status(fdir, u) for u in _UNITS]
            landed = _git(root, "log", "--format=%s").splitlines()
            os.chdir(self._cwd)

        self.assertEqual(rc, 1)
        self.assertEqual(statuses, ["blocked_human", "done", "done"])
        self.assertIn("feat: T02", landed)
        self.assertIn("feat: T03", landed)
        [escalation] = [
            e for e in events if e["event_type"] == "human_escalation"]
        self.assertEqual(escalation["correlation_id"], _UNIT_IDS[0])
        self.assertEqual(
            {e["correlation_id"]: e["payload"]["outcome"] for e in events
             if e["event_type"] == "attempt_outcome"},
            dict(zip(_UNIT_IDS, ["blocked", "passed", "passed"],
                     strict=True)))
        self.assertIn(
            "Parallel batch outcomes:\n"
            f"  {_UNIT_IDS[0]}: blocked\n"
            f"  {_UNIT_IDS[1]}: passed\n"
            f"  {_UNIT_IDS[2]}: passed\n", stdout.getvalue())

    def test_the_budget_brake_stops_the_next_batch_not_the_running_one(self):
        units = ("T01", "T02", "T03", "T04")
        ids = [f"{_FEATURE_ID}/{u}" for u in units]
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(
                root, max_parallel_sessions=3, gate_budget=2.0, units=units,
                depends_on={"T03": ("T01", "T02"), "T04": ("T01", "T02")})
            sessions = _Sessions(root, 0.05)

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                # The first member alone overspends the gate.
                return sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd), {
                        "cost_usd": 2.5, "input_tokens": 10}

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                rc = loop.run(None, dry_run=False)
            events = _events(fdir)
            statuses = [_status(fdir, u) for u in units]
            os.chdir(self._cwd)

        self.assertEqual(rc, 1)
        self.assertEqual(statuses, ["done", "done", "pending", "pending"])
        self.assertEqual(sorted(sessions.order), ids[:2])
        self.assertEqual(
            [e["payload"]["members"] for e in events
             if e["event_type"] == "parallel_batch"], [ids[:2]])
        [escalation] = [
            e for e in events if e["event_type"] == "human_escalation"]
        self.assertEqual(
            (escalation["payload"]["reason"],
             escalation["payload"]["next_wu_id"]),
            ("gate_budget_exceeded", ids[2]))
        self.assertIn(f"  {ids[1]}: passed\n", stdout.getvalue())

    def test_a_driver_restart_halt_waits_for_the_batch(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(
                root, max_parallel_sessions=3,
                units=("T01", "T02", "T03", "T04"),
                depends_on={"T04": ("T01",)})
            sessions = _Sessions(root, 0.05)

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                if wu.wu_id == _UNIT_IDS[0]:
                    # Undeclared, so eligibility could not leave it out.
                    helper = Path(cwd) / "specfuse" / "loop" / "helper.py"
                    helper.parent.mkdir(parents=True)
                    helper.write_text("# driver edit\n")
                return sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            with mock.patch.dict(os.environ):
                os.environ.pop(loop.PINNED_BUILD_ENV_VAR, None)
                rc = loop.run(None, dry_run=False)
            statuses = [_status(fdir, u) for u in (*_UNITS, "T04")]
            os.chdir(self._cwd)

        # #3673: the undeclared driver edit no longer lands mid-batch -- the
        # member is refused (unpinned run), the batch is still judged, and the
        # run halts before the next dispatch with T01 pending for a serial
        # retry. tests/test_batch_undeclared_driver_edit.py pins the detail.
        self.assertEqual(rc, 1)
        self.assertEqual(statuses, ["pending", "done", "done", "pending"])

    def test_a_preexisting_failure_halt_waits_for_the_batch(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(root, max_parallel_sessions=3)
            sessions = _Sessions(root, 0.05)

            def verify(wu, feature_dir, gate_file=None):
                if wu.wu_id == _UNIT_IDS[0]:
                    return False, "### tests: FAIL\n"
                return True, "(stub)"

            loop.dispatch = sessions.dispatch
            loop.verify = verify
            with mock.patch.object(
                    loop, "attribute_failure_to_baseline",
                    return_value=([{
                        "gate": "tests", "failure_class": "tests",
                        "failure_signature": "fixture"}], False)):
                rc = loop.run(None, dry_run=False)
            events = _events(fdir)
            statuses = [_status(fdir, u) for u in _UNITS]
            os.chdir(self._cwd)

        self.assertEqual(rc, 1)
        self.assertEqual(statuses[1:], ["done", "done"])
        self.assertEqual(sorted(sessions.order), _UNIT_IDS)
        [escalation] = [
            e for e in events if e["event_type"] == "human_escalation"]
        self.assertEqual(
            escalation["payload"]["reason"], "preexisting_gate_failure")
        self.assertEqual(
            [e["correlation_id"] for e in events
             if e["event_type"] == "task_completed"], _UNIT_IDS[1:])

    def test_an_interrupt_keeps_every_members_work(self):
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold(root, max_parallel_sessions=3)
            sessions = _Sessions(root, 0.05)
            others_wrote = threading.Barrier(3, timeout=30)

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                unit = wu.wu_id.split("/")[-1].lower()
                target = Path(cwd) / "src" / f"{unit}.py"
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(f"# deliverable for {wu.wu_id}\n")
                others_wrote.wait()
                if wu.wu_id == _UNIT_IDS[0]:
                    raise KeyboardInterrupt
                time.sleep(1.0)
                return _COMPLETE_RESULT

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            with self.assertRaises(KeyboardInterrupt):
                loop.run(None, dry_run=False)

            for unit, wu_id in zip(_UNITS, _UNIT_IDS, strict=True):
                self.assertEqual(
                    _git(root, "show",
                         f"{loop.attempt_work_ref(wu_id, 1)}:"
                         f"src/{unit.lower()}.py"),
                    f"# deliverable for {wu_id}")
            self.assertEqual(_registered_worktrees(root), [root.resolve()])
            self.assertFalse(_sessions_dir(root).exists())
            os.chdir(self._cwd)

    def test_stopping_a_real_session_kills_its_process(self):
        sleeper = [sys.executable, "-c", "import time; time.sleep(60)"]
        processes = loop._SessionProcesses()
        with tempfile.TemporaryDirectory() as tmp:
            done: "list[subprocess.CompletedProcess]" = []
            thread = threading.Thread(
                target=lambda: done.append(processes.run(sleeper, "", tmp)),
                daemon=True)
            thread.start()
            deadline = time.monotonic() + 10
            while tmp not in processes._running:
                self.assertLess(time.monotonic(), deadline)
                time.sleep(0.01)
            processes.stop([tmp])
            thread.join(10)
            self.assertFalse(thread.is_alive())
            # One that registers after the stop is killed too.
            late = processes.run(sleeper, "", tmp)

        self.assertNotEqual(done[0].returncode, 0)
        self.assertNotEqual(late.returncode, 0)


def _sessions_dir(root: Path) -> Path:
    return (root / _git(root, "rev-parse", "--git-common-dir")
            ).resolve() / "specfuse-sessions"


def _registered_worktrees(root: Path) -> "list[Path]":
    return [Path(line.removeprefix("worktree ")).resolve()
            for line in _git(root, "worktree", "list", "--porcelain"
                             ).splitlines()
            if line.startswith("worktree ")]


class TestNoWorktreeOutlivesRun(_RunCase):
    """Clause 7."""

    def _assert_nothing_left(self, root: Path) -> None:
        self.assertEqual(_registered_worktrees(root), [root.resolve()])
        sessions = _sessions_dir(root)
        self.assertEqual(
            list(sessions.iterdir()) if sessions.exists() else [], [])
        branches = set(_git(
            root, "branch", "--list", "--format=%(refname:short)"
        ).splitlines())
        self.assertLessEqual(branches, {"main", _BRANCH})

    def test_after_each_oracle_class_run(self):
        original = integration_workspace
        checked: "list[str]" = []

        @contextlib.contextmanager
        def checking_workspace():
            with original() as root:
                yield root
                self._assert_nothing_left(root)
                checked.append(str(root))

        for case in (
            TestOffMeansUnchanged("test_key_absent_runs_serially"),
            TestConcurrentSessions(
                "test_three_units_run_at_once_and_land_one_at_a_time"),
            TestSamePrompt(
                "test_batched_session_gets_the_serial_prompt_and_files"),
            TestSamePrompt("test_member_whose_prep_halts_gets_no_session"),
            TestDiffApply("test_untracked"),
            TestDiffApply("test_conflict_falls_back_to_one_serial_run"),
            TestEligibility("test_budget"),
        ):
            with self.subTest(case=case.id()):
                before = len(checked)
                with mock.patch.dict(
                        globals(),
                        {"integration_workspace": checking_workspace}):
                    outcome = unittest.TestResult()
                    case.run(outcome)
                self.assertEqual(
                    [text for _, text in outcome.errors + outcome.failures],
                    [])
                self.assertGreater(len(checked), before)

    def test_member_worktrees_live_under_the_git_common_dir(self):
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold(root, max_parallel_sessions=3)
            branches = _git(root, "branch", "--list")
            sessions = _Sessions(root, 0.05)
            seen: "list[tuple[Path, str]]" = []

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                result = sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)
                seen.append((Path(cwd).resolve(),
                             _git(root, "status", "--porcelain",
                                  "--untracked-files=all", "--ignored")))
                return result

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            self.assertEqual(loop.run(None, dry_run=False), 0)

            self.assertEqual(len(seen), 3)
            parent = _sessions_dir(root)
            for path, status in seen:
                self.assertEqual(path.parent.parent, parent)
                self.assertNotIn("specfuse-sessions", status)
            self.assertEqual(
                sorted(_git(root, "branch", "--list").replace("*", " ").split()),
                sorted([*branches.replace("*", " ").split(), _BRANCH]))
            self._assert_nothing_left(root)
            os.chdir(self._cwd)

    def test_a_raising_session_is_reported_and_leaves_nothing(self):
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold(root, max_parallel_sessions=3)
            sessions = _Sessions(root, 0.05)

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                result = sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)
                if wu.wu_id == _UNIT_IDS[1]:
                    raise RuntimeError("session blew up")
                return result

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            stderr = io.StringIO()
            with contextlib.redirect_stderr(stderr):
                rc = loop.run(None, dry_run=False)

            self.assertNotEqual(rc, 0)
            self.assertIn("RuntimeError: session blew up", stderr.getvalue())
            self.assertIn(_UNIT_IDS[1], stderr.getvalue())
            self._assert_nothing_left(root)
            os.chdir(self._cwd)

    def test_a_stale_worktree_is_removed_at_start_up_and_named(self):
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold(root, max_parallel_sessions=3)
            stale = _sessions_dir(root) / "dead-run" / "T01"
            _git(root, "worktree", "add", "-q", "--detach", str(stale))
            (stale / "leftover.txt").write_text("from a killed run\n")
            sessions = _Sessions(root, 0.05)
            loop.dispatch = sessions.dispatch
            loop.verify = sessions.verify
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                self.assertEqual(loop.run(None, dry_run=False), 0)

            self.assertEqual(
                [line for line in stdout.getvalue().splitlines()
                 if line.startswith("removed stale session worktree")],
                [f"removed stale session worktree {stale}"])
            self.assertFalse(stale.exists())
            self._assert_nothing_left(root)
            os.chdir(self._cwd)

    def test_the_sweep_leaves_other_worktrees_and_live_runs(self):
        with integration_workspace() as root:
            live_run = _sessions_dir(root) / "live-run"
            live = live_run / "T01"
            other = root.parent / f"{root.name}-other"
            _git(root, "worktree", "add", "-q", "--detach", str(live))
            _git(root, "worktree", "add", "-q", "--detach", str(other))
            lock = loop._filelock.acquire_tree_lock(live_run, ".owner.lock")
            try:
                self.assertEqual(loop.sweep_session_worktrees(root), [])
                self.assertTrue(live.exists())
            finally:
                lock.close()
            try:
                self.assertEqual(loop.sweep_session_worktrees(root), [live])
                self.assertTrue(other.exists())
            finally:
                _git(root, "worktree", "remove", "--force", str(other))
            self._assert_nothing_left(root)


class TestObservable(_RunCase):
    """Clause 8.

    FEAT-LOOP-2026-0262/T12: the two wall-clock bounds scale with what this
    run measured, not with fixed numbers. Measured over five runs (load
    average about 10), `progress.refresh_outlook` plus `progress_events.emit`
    cost 0.014 s inside the batch window, 0.012 s of it after the last
    session ended: the bookkeeping this feature adds is not what made the
    test flaky under load, so the bounds follow the machine instead.
    """

    def _status_path(self, root: Path) -> Path:
        [fdir] = (root / ".specfuse" / "features").iterdir()
        return fdir / "work" / "STATUS.json"

    def test_clause(self):
        with integration_workspace() as root:
            os.chdir(root)
            fdir = _scaffold(root, max_parallel_sessions=3)
            sessions = _Sessions(root, _SESSION_SECONDS)
            all_running = threading.Barrier(3, timeout=30)
            all_read = threading.Barrier(3, timeout=30)
            seen: "dict[str, dict]" = {}
            own: "dict[str, float]" = {}
            overhead = [0.0]
            overhead_lock = threading.Lock()

            def timed(real):
                def wrapper(*args, **kwargs):
                    began = time.monotonic()
                    try:
                        return real(*args, **kwargs)
                    finally:
                        with overhead_lock:
                            overhead[0] += time.monotonic() - began
                return wrapper

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                began = time.monotonic()
                try:
                    return dispatch_inner(wu, failure_note, cost_tracking,
                                          cwd=cwd)
                finally:
                    own[wu.wu_id] = time.monotonic() - began

            def dispatch_inner(wu, failure_note, cost_tracking=True, *,
                               cwd=None):
                all_running.wait()
                seen[wu.wu_id] = json.loads(
                    self._status_path(root).read_text())
                # No session ends before every one has read.
                all_read.wait()
                return sessions.dispatch(
                    wu, failure_note, cost_tracking, cwd=cwd)

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            with mock.patch.object(
                    loop._progress, "refresh_outlook",
                    timed(loop._progress.refresh_outlook)), \
                    mock.patch.object(
                        loop._progress.progress_events, "emit",
                        timed(loop._progress.progress_events.emit)):
                self.assertEqual(loop.run(None, dry_run=False), 0)
            events = [
                json.loads(line) for line in
                (fdir / "events.jsonl").read_text().splitlines()
                if line.strip()]
            # `main` records why a run stopped; `run` alone does not.
            loop._progress.notify_stop(raised=False)
            final = json.loads(self._status_path(root).read_text())
            os.chdir(self._cwd)

        self.assertEqual(sorted(seen), _UNIT_IDS)
        # For tests.test_status_contract: the samples this run observed.
        global OBSERVED_STATUSES
        OBSERVED_STATUSES = [*seen.values(), final]
        for status in seen.values():
            running = status.get("batch_sessions", [])
            self.assertEqual(
                sorted(s["wu_id"] for s in running), _UNIT_IDS)
            for session in running:
                self.assertTrue(session["started_at"])
        self.assertNotIn("batch_sessions", final)

        [finished] = [
            e for e in events if e["event_type"] == "parallel_batch_finished"]
        self.assertEqual(finished["correlation_id"], _FEATURE_ID)
        payload = finished["payload"]
        self.assertEqual(payload["members"], _UNIT_IDS)
        self.assertEqual(
            payload["outcomes"], {uid: "passed" for uid in _UNIT_IDS})
        # The recorded sum is the sessions' own measured time, however slow
        # the machine made them.
        self.assertEqual(sorted(own), _UNIT_IDS)
        for duration in own.values():
            self.assertGreaterEqual(duration, _SESSION_SECONDS)
        measured = sum(own.values())
        self.assertAlmostEqual(
            payload["sum_session_seconds"], measured, delta=0.1 * measured)
        # The batch wall clock covers the sessions, which ran at once: it is
        # below their sum plus the bookkeeping measured in this run.
        self.assertGreaterEqual(payload["wall_seconds"], _SESSION_SECONDS)
        self.assertLess(
            payload["wall_seconds"],
            payload["sum_session_seconds"] + overhead[0])
        # Written once the last member is judged, after its completion.
        order = [(e["correlation_id"], e["event_type"]) for e in events]
        self.assertGreater(
            order.index((_FEATURE_ID, "parallel_batch_finished")),
            order.index((_UNIT_IDS[2], "task_completed")))

    def test_a_serial_status_file_is_byte_for_byte_unchanged(self):
        stamp = "2026-01-01T00:00:00+00:00"
        with integration_workspace() as root:
            os.chdir(root)
            _scaffold(root, max_parallel_sessions=None)
            sessions = _Sessions(root, 0.05)
            seen: "list[bytes]" = []

            def dispatch(wu, failure_note, cost_tracking=True, *, cwd=None):
                seen.append(self._status_path(root).read_bytes())
                return sessions.dispatch(wu, failure_note, cost_tracking)

            loop.dispatch = dispatch
            loop.verify = sessions.verify
            with mock.patch.object(loop._progress, "_now", lambda: stamp):
                self.assertEqual(loop.run(None, dry_run=False), 0)
            os.chdir(self._cwd)

        # FEAT-LOOP-2026-0262 adds the status contract's identity and
        # `activity` keys to every write, and gate 2 the `plan`, `halt_at` and
        # `eta` outlook; with those set aside, a serial run's file is still exactly
        # what it was before batching existed.
        contract = ("schema_version", "pid", "host", "heartbeat_seconds",
                    "branch", "repo_root", "run_id", "activity",
                    "plan", "halt_at", "eta")
        stripped = []
        for data in seen:
            status = json.loads(data)
            for key in contract:
                self.assertIn(key, status)
                status.pop(key)
            stripped.append((json.dumps(status) + "\n").encode())
        self.assertEqual(
            [re.sub(rb'"elapsed_seconds": [0-9.]+',
                    b'"elapsed_seconds": 0', data) for data in stripped],
            [('{"feature": "%s", "wu_id": "%s", "attempt": 1, '
              '"max_attempts": 3, "phase": "agent", "gate": null, '
              '"gates_running": [], "started_at": "%s", '
              '"updated_at": "%s", "elapsed_seconds": 0, '
              '"files_touched": [], "stop_reason": null}\n'
              % (_FEATURE_ID, uid, stamp, stamp)).encode()
             for uid in _UNIT_IDS])


class TestConfigError(_RunCase):
    """Clause 9, validation: a bad `max_parallel_sessions` stops the run."""

    def _run_with(self, literal: "str | None") -> "tuple[dict, str]":
        extra = ("" if literal is None
                 else f"defaults:\n  max_parallel_sessions: {literal}\n")
        output = io.StringIO()
        with contextlib.redirect_stdout(output), \
                contextlib.redirect_stderr(output):
            result = self._run_gate(
                max_parallel_sessions=None, extra_config=extra)
        return result, output.getvalue()

    def test_a_bad_value_stops_the_run_before_any_dispatch(self):
        for literal in ("0", "-1", '"3"', "true", "2.5"):
            with self.subTest(value=literal):
                result, output = self._run_with(literal)

                self.assertNotEqual(result["rc"], 0)
                for expected in ("CONFIGURATION ERROR",
                                 ".specfuse/verification.yml",
                                 "max_parallel_sessions"):
                    self.assertIn(expected, output)
                self.assertEqual(result["sessions"].order, [])

    def test_an_absent_key_and_a_valid_value_dispatch(self):
        for literal in (None, "3"):
            with self.subTest(value=literal):
                result, output = self._run_with(literal)

                self.assertEqual(result["rc"], 0, output)
                self.assertEqual(
                    sorted(result["sessions"].order), _UNIT_IDS)


if __name__ == "__main__":
    unittest.main()
