#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Per-repository scratch folders that a killed run cannot strand (#3789).

The loop's large temporary trees -- red-on-base checkouts, agent item
worktrees, a run's ``TMPDIR`` -- used to live in the system temp dir, which in
an agent sandbox is one folder shared by every agent on the machine, and which
nothing swept after a ``kill -9``.

They live under a per-repository root, ``/tmp/sf-<8 hex>/``, instead: the
name comes from the git common dir, so linked worktrees share it, and the path
is short enough for a Unix socket (#3974) and holds no ``.git`` segment, which
Vite and Vitest ignore (#3961). Where ``/tmp`` cannot be written the system
temp dir is used, and ``<git-common-dir>/specfuse-tmp/`` only when neither can.
This is the pattern session worktrees already
use (``loop.sweep_session_worktrees``, FEAT-LOOP-2026-0105/T06): each folder is
claimed under an owner lock that the kernel releases when its process dies, so
a sweep removes exactly the folders whose owner is gone and never one a live
run holds.
"""

from __future__ import annotations

import contextlib
import hashlib
import os
import shutil
import stat
import subprocess
import tempfile
import time
import uuid
from pathlib import Path
from typing import Callable

from . import _filelock

#: The fallback folder under the git common dir, for a machine with no writable
#: temp dir.
SCRATCH_DIRNAME = "specfuse-tmp"
#: Held in a claimed folder for as long as its owner lives.
OWNER_LOCK = ".owner.lock"
#: A folder younger than this is left alone even when unlocked: it may be one
#: whose owner has created it and not yet taken the lock.
_SWEEP_MIN_AGE_SECONDS = 60


def _private_writable(root: Path) -> bool:
    """Create *root* for this user alone, and say whether it can be written.

    The parent is shared by every user, so a link or another user's folder
    already holding the name is refused.
    """
    try:
        root.mkdir(mode=0o700, exist_ok=True)
        found = root.lstat()
        if not stat.S_ISDIR(found.st_mode):
            return False
        if hasattr(os, "getuid"):
            if found.st_uid != os.getuid():
                return False
            root.chmod(0o700)
        os.rmdir(tempfile.mkdtemp(dir=root))
    except OSError:
        return False
    return True


def scratch_root(repo: "Path | str") -> "Path | None":
    """The scratch root of the repository at *repo*, created on first use, or
    None when *repo* is not inside a git repository."""
    try:
        done = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
            capture_output=True, text=True, check=False,
        )
    except OSError:
        return None
    common = done.stdout.strip()
    if done.returncode != 0 or not common:
        return None
    common_dir = (Path(repo) / common).resolve()
    user = os.getuid() if hasattr(os, "getuid") else ""
    digest = hashlib.sha256(os.fsencode(f"{user}:{common_dir}")).hexdigest()[:8]
    # Shared /tmp on purpose, for a short path; `_private_writable` refuses a
    # link or another user's folder.
    bases = ["/tmp"] if os.name == "posix" else []  # nosec B108
    for base in (*bases, tempfile.gettempdir()):
        root = Path(base).resolve() / f"sf-{digest}"
        if _private_writable(root):
            return root
    return common_dir / SCRATCH_DIRNAME


class ScratchDir:
    """A claimed scratch folder: its owner lock is held until `release`."""

    def __init__(self, path: Path, lock) -> None:
        self.path = path
        self._lock = lock

    def unlock(self) -> None:
        """Drop the lock and keep the folder: what is left in it is the next
        sweep's to judge."""
        if self._lock is not None:
            self._lock.close()
            self._lock = None

    def release(self) -> None:
        """Drop the lock, then the folder and everything in it."""
        self.unlock()
        shutil.rmtree(self.path, ignore_errors=True)


def claim(root: "Path | str", prefix: str) -> ScratchDir:
    """Create ``<root>/<prefix>-<pid>-<id>/`` and hold its owner lock."""
    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    path = root / f"{prefix}-{os.getpid()}-{uuid.uuid4().hex[:8]}"
    path.mkdir()
    return ScratchDir(path, _filelock.acquire_tree_lock(path, OWNER_LOCK))


def _remove_tree(path: Path) -> bool:
    shutil.rmtree(path, ignore_errors=True)
    return not path.exists()


def sweep(
    root: "Path | str", prefix: str, *, now: "float | None" = None,
    remove: "Callable[[Path], bool]" = _remove_tree,
) -> "list[Path]":
    """Remove the ``<prefix>-*`` folders under *root* whose owner is gone.

    A folder whose owner lock is held belongs to a live process and is left
    alone, as is one younger than a minute. *remove* does the removing and
    says whether it did; a caller whose folders can hold work worth keeping
    passes one that leaves those. Returns the folders removed. A worktree
    inside a removed folder stays registered until the caller runs
    ``git worktree prune``.
    """
    root = Path(root)
    now = time.time() if now is None else now
    removed: "list[Path]" = []
    try:
        candidates = sorted(root.glob(f"{prefix}-*"))
    except OSError:
        return removed
    for path in candidates:
        try:
            if not path.is_dir() or now - path.stat().st_mtime < _SWEEP_MIN_AGE_SECONDS:
                continue
            lock = _filelock.acquire_tree_lock(path, OWNER_LOCK)
        except (BlockingIOError, OSError):
            continue
        with contextlib.suppress(OSError):
            lock.close()
        if remove(path):
            removed.append(path)
    return removed
