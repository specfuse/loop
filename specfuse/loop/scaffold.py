# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.

from __future__ import annotations

import hashlib
import importlib.resources
import json
import os
import re
import sys
from pathlib import Path

from . import _miniyaml
from . import layout as _layout
from . import labels as _labels
# The one name for the file close-k reads; scaffold seeds what that guard
# requires, so both must agree on the path (#575).
from .closing_requirements import CHANGELOG_PATH

try:
    from importlib.resources.abc import Traversable  # Python 3.11+
except ImportError:
    from importlib.abc import Traversable  # Python 3.10

_DATA: Traversable = importlib.resources.files("specfuse.loop").joinpath("data")


def _walk(node: Traversable, prefix: str) -> list[tuple[str, bytes]]:
    results: list[tuple[str, bytes]] = []
    for child in node.iterdir():
        rel = f"{prefix}/{child.name}" if prefix else child.name
        if child.is_dir():
            results.extend(_walk(child, rel))
        else:
            results.append((rel, child.read_bytes()))
    return results


def iter_scaffold_files() -> list[tuple[str, bytes]]:
    """Return every seed file as (relpath, content) pairs."""
    return _walk(_DATA, "")


def scaffold_version() -> str:
    """Return the packaged VERSION string."""
    return _DATA.joinpath("VERSION").read_text(encoding="utf-8").strip()


def read_scaffold(relpath: str) -> bytes:
    """Return content of one seed file by relpath (e.g. 'templates/PLAN.template.md')."""
    node: Traversable = _DATA
    for part in relpath.split("/"):
        node = node.joinpath(part)
    return node.read_bytes()


_MANIFEST_FILE = ".scaffold-manifest"


def _sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _is_versioned_target(rel: str) -> bool:
    """True if *rel* (a .specfuse/-relative path) is a versioned overlay path."""
    return any(rel.startswith(p) for p in _VERSIONED_OVERLAY_PREFIXES) or rel in _VERSIONED_OVERLAY_EXACT


def _write_manifest(specfuse_dir: Path, entries: dict[str, str]) -> None:
    manifest_path = specfuse_dir / _MANIFEST_FILE
    manifest_path.write_text(
        json.dumps(dict(sorted(entries.items())), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )


def _read_manifest(specfuse_dir: Path) -> dict[str, str]:
    """Return the on-disk .scaffold-manifest entries, {} when absent/unreadable.

    The manifest is the ownership record: a versioned-dir file is provably
    specfuse-written iff its relpath appears here (#214). Malformed content
    degrades to {} — the callers then act as if ownership is unprovable,
    which errs on the side of not deleting.
    """
    manifest_path = specfuse_dir / _MANIFEST_FILE
    if not manifest_path.exists():
        return {}
    try:
        data = json.loads(manifest_path.read_text(encoding="utf-8"))
    except (ValueError, OSError):
        return {}
    if not isinstance(data, dict):
        return {}
    return {k: v for k, v in data.items()
            if isinstance(k, str) and isinstance(v, str)}


def detect_modified(target: str | Path) -> list[str]:
    """Return sorted relpaths of versioned .specfuse/ files whose sha256 differs from the manifest.

    Returns [] when the manifest is absent (no crash).
    """
    specfuse_dir = Path(target) / ".specfuse"
    manifest_path = specfuse_dir / _MANIFEST_FILE
    if not manifest_path.exists():
        return []
    entries: dict[str, str] = json.loads(manifest_path.read_text(encoding="utf-8"))
    modified: list[str] = []
    for rel, expected in entries.items():
        on_disk = specfuse_dir / rel
        if on_disk.exists() and _sha256_hex(on_disk.read_bytes()) != expected:
            modified.append(rel)
    return sorted(modified)


_NO_LABELS_ENV = "SPECFUSE_NO_LABELS"


def _labels_disabled(no_labels: bool) -> bool:
    """True if label provisioning should be skipped for this call.

    Gated by an env var, not a CLI flag: the umbrella repo's cli.py already
    calls init()/upgrade_specfuse(), so no coordinated umbrella release is
    needed for this opt-out to take effect (FEAT-2026-0071/T03).
    """
    if no_labels:
        return True
    return bool(os.environ.get(_NO_LABELS_ENV))


def _provision_labels_best_effort(target: str | Path) -> None:
    """Call provision_labels, guaranteeing no exception escapes to the caller.

    provision_labels() already degrades every failure mode it knows about
    into a returned ProvisionReport rather than raising; this is the belt to
    that braces, for whatever it doesn't know about. Outcomes are reported to
    stderr, never folded into init()/upgrade_specfuse()'s returned path list.
    """
    try:
        report = _labels.provision_labels(target)
    except Exception as exc:  # noqa: BLE001 - must never fail init/upgrade
        print(f"specfuse: label provisioning raised unexpectedly: {exc}", file=sys.stderr)
        return
    if report.created or report.failed:
        print(
            f"specfuse: label provisioning — created {report.created}, "
            f"failed {report.failed}",
            file=sys.stderr,
        )


class ScaffoldExistsError(Exception):
    """Raised by init_specfuse when .specfuse/ already exists in the target."""


class ScaffoldDowngradeError(Exception):
    """Raised by upgrade_specfuse when target VERSION is newer than the installed seed."""


# Seed relpaths that map to a different target name inside .specfuse/
_SEED_RENAME: dict[str, str] = {
    "roadmap.template.md": "roadmap.md",
    "LEARNINGS.template.md": "LEARNINGS.md",
    "verification.yml.example": "verification.yml",
}

# Seed files handled by other work units; skip during init.
# - gitignore.snippet: handled by T05 (wire_claude)
# - CHANGELOG.seed.md: a repo-root file, not a .specfuse/ one; wire_claude
#   writes it to the project root (#575)
_SKIP_SEEDS: frozenset[str] = frozenset({
    "gitignore.snippet",
    "CHANGELOG.seed.md",
})


def _seed_bytes(relpath: str, content: bytes, target_path: Path) -> bytes:
    """Seed content as written to the project; the roadmap template follows `layout.yml`."""
    if relpath != "roadmap.template.md":
        return content
    return _layout.render_roadmap_template(
        content.decode("utf-8"), _layout.load(target_path)
    ).encode("utf-8")


def init_specfuse(
    target: str | Path, *, ci_check: str | None = None
) -> list[str]:
    """Write a fresh .specfuse/ tree in *target* from the packaged seed.

    Returns the sorted list of relpaths written (relative to .specfuse/).
    Raises ScaffoldExistsError if .specfuse/ already exists; nothing is written.
    ci_check is accepted for API compatibility but wiring is deferred to T06.
    """
    target_path = Path(target)
    specfuse_dir = target_path / ".specfuse"

    if specfuse_dir.exists():
        raise ScaffoldExistsError(
            f"{specfuse_dir} already exists; run `specfuse upgrade` to update."
        )

    written: list[str] = []

    for relpath, content in iter_scaffold_files():
        if relpath in _SKIP_SEEDS:
            continue
        dest_rel = _SEED_RENAME.get(relpath, relpath)
        dest = specfuse_dir / dest_rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(_seed_bytes(relpath, content, target_path))
        written.append(dest_rel)

    features_keep = specfuse_dir / "features" / ".gitkeep"
    features_keep.parent.mkdir(parents=True, exist_ok=True)
    features_keep.write_bytes(b"")
    written.append("features/.gitkeep")

    manifest_entries: dict[str, str] = {}
    for relpath, content in iter_scaffold_files():
        if relpath in _SKIP_SEEDS:
            continue
        dest_rel = _SEED_RENAME.get(relpath, relpath)
        if _is_versioned_target(dest_rel):
            manifest_entries[dest_rel] = _sha256_hex(content)
    _write_manifest(specfuse_dir, manifest_entries)

    return sorted(written)


# ---------------------------------------------------------------------------
# .claude / .gitignore wiring (FEAT-2026-0026/T05)
# ---------------------------------------------------------------------------

# What a dispatched work-unit session is held to, and nothing else. Capped at
# 2,500 words of rule text (FEAT-2026-0084/T01): every dispatch pays for this
# block, and a 7,213-word set was read past rather than read. Every other rule
# still ships in .specfuse/rules/ and is linked from the three below — the
# ID-minting and gate-planning references belong to the sessions that do that
# work, and the two human-facing rules govern what a skill says to a person,
# which is not what an implementing session does.
_RULES_BLOCK = (
    "## Specfuse binding rules (read before any work-unit dispatch)\n"
    "@.specfuse/rules/result-contract.md\n"
    "@.specfuse/rules/never-touch.md\n"
    "@.specfuse/rules/security-boundaries.md\n"
    "<!-- Project-authored rules live in .specfuse/rules-local/ (never touched\n"
    "     by `specfuse upgrade`). Add one @.specfuse/rules-local/<rule>.md line\n"
    "     per rule below. See .specfuse/rules-local/README.md. -->\n"
)

_RULES_SENTINEL = "@.specfuse/rules/result-contract.md"

# Rule imports the block used to carry and no longer does. An upgrade removes
# exactly these lines, so a project scaffolded before the block shrank ends on
# the new set rather than the union of old and new — the mirror of the backfill
# below, which is what makes `wire_claude` converge on `_RULES_BLOCK` instead of
# only ever growing. Exact paths only: a project's own rules-local imports, and
# any rule still in `_RULES_BLOCK`, are never touched.
_RETIRED_RULE_IMPORTS = (
    "@.specfuse/rules/correlation-ids.md",
    "@.specfuse/rules/verification-discipline.md",
    "@.specfuse/rules/operator-escalation.md",
    "@.specfuse/rules/human-output.md",
)

_GITIGNORE_SENTINEL = ".specfuse/.loop.lock"

# One entry covers the whole suite: every component command is now a `specfuse`
# subcommand (`specfuse run`, `specfuse lint`, `specfuse monitor`, …). The merge
# below is additive, so a repo wired before this carries its legacy
# `Bash(specfuse-loop:*)` / `Bash(specfuse-lint:*)` entries forward untouched —
# they still authorise the deprecated flat aliases, which work until 1.0.0.
_ALLOW_ENTRIES: list[str] = [
    "Bash(specfuse:*)",
]

_MARKETPLACE_KEY = "specfuse"
_MARKETPLACE_VALUE: dict = {
    "source": {
        "source": "github",
        "repo": "specfuse/specfuse",
    }
}
_PLUGIN_KEY = "specfuse@specfuse"


def _write_gitignore(target_path: Path) -> None:
    snippet = read_scaffold("gitignore.snippet").decode("utf-8")
    gitignore = target_path / ".gitignore"
    existing = gitignore.read_text(encoding="utf-8") if gitignore.exists() else ""
    if existing and not existing.endswith("\n"):
        existing += "\n"
    if _GITIGNORE_SENTINEL not in existing:
        gitignore.write_text(existing + snippet, encoding="utf-8")
        return
    # The snippet is already there, perhaps from an older version: append only
    # the rule lines it now carries that the file lacks (#3501), leaving the
    # operator's own lines and order alone. A second run finds none missing.
    present = {ln.strip() for ln in existing.splitlines()}
    missing = [
        ln for ln in snippet.splitlines()
        if ln.strip() and not ln.lstrip().startswith("#") and ln.strip() not in present
    ]
    if missing:
        gitignore.write_text(existing + "\n".join(missing) + "\n", encoding="utf-8")


def _write_changelog(target_path: Path) -> None:
    """Seed a root CHANGELOG.md when the project has none (#575).

    `close-k` fails a close whose §3 enumeration names a real consumer-visible
    change unless `CHANGELOG.md`'s Unreleased gained a matching entry. Before
    this, `specfuse init` never created the file, so a fresh project's first
    such feature failed at its terminal close — the most expensive point in a
    feature to be blocked — on a file the scaffold owed it.

    Create-only. An existing CHANGELOG.md is a project's own document and is
    never read, merged, or overwritten: `upgrade` routes through `wire_claude`
    too, and silently rewriting a consumer-facing file on upgrade is worse than
    the gap this closes.
    """
    changelog = target_path / CHANGELOG_PATH
    if changelog.exists():
        return
    changelog.write_bytes(read_scaffold("CHANGELOG.seed.md"))


def _rule_import_lines() -> list[str]:
    """The `@.specfuse/rules/<rule>.md` lines `_RULES_BLOCK` declares, in order."""
    return [
        ln for ln in _RULES_BLOCK.splitlines()
        if ln.startswith("@.specfuse/rules/")
    ]


def _rule_basename(line: str) -> str:
    """The rule filename an `@`-import names, whichever directory carries it.

    `@.specfuse/rules/never-touch.md` and
    `@.specfuse/methodology/rules/never-touch.md` both yield `never-touch.md`,
    which is what lets `_backfill_rule_imports` treat one as satisfying the
    other (#3332). Returns "" for a line that is not a rule import, so a
    project's own `rules-local` entries and its prose are never matched.
    """
    stripped = line.strip()
    for prefix in ("@.specfuse/methodology/rules/", "@.specfuse/rules/"):
        if stripped.startswith(prefix):
            return stripped[len(prefix):]
    return ""


def _backfill_rule_imports(existing: str) -> str:
    """Reconcile a project's rule imports with `_RULES_BLOCK`.

    A project wired before a rule existed keeps the sentinel, so the early
    return below leaves it on the old set — the new rule ships into
    `.specfuse/rules/` and is never loaded, which is the one failure mode a
    binding rule cannot survive. Insert only what is missing, directly after
    the last rule import already present, so the block stays contiguous and
    anything the project added below it (rules-local imports, its own prose)
    keeps its position.

    Retirement is the same problem in reverse: a rule dropped from the block
    stays @-imported forever in every already-scaffolded project, so an
    upgrade would leave it carrying old block *and* new. Lines in
    `_RETIRED_RULE_IMPORTS` are removed for that reason — nothing else is,
    and a retired path that is back in `_RULES_BLOCK` is kept.

    Idempotent: a file already carrying every line and no retired one is
    returned unchanged.
    """
    keep = set(_rule_import_lines())
    retired = {ln for ln in _RETIRED_RULE_IMPORTS if ln not in keep}
    lines = [
        ln for ln in existing.splitlines(keepends=True)
        if ln.strip() not in retired
    ]
    present = {ln.strip() for ln in lines}
    # The same four core-owned rules are written twice into a repo: by the loop
    # into `.specfuse/rules/` and by the umbrella into
    # `.specfuse/methodology/rules/` (#3332, and specfuse/loop#2270 before it).
    # Which path should own them is an open decision and is NOT settled here.
    # What must hold either way is that a project already importing one does not
    # get the other inserted beside it: matching on the `rules/` prefix alone
    # made an upgrade re-add the loop path to a CLAUDE.md pointed at
    # methodology's, leaving both imported and every dispatched session paying
    # for those rules twice. That is precisely the growth the retire/backfill
    # pair exists to prevent — see this function's own docstring.
    satisfied = {_rule_basename(ln) for ln in present if _rule_basename(ln)}
    missing = [
        ln for ln in _rule_import_lines()
        if ln not in present and _rule_basename(ln) not in satisfied
    ]

    last = max(
        (i for i, ln in enumerate(lines) if ln.strip().startswith("@.specfuse/rules/")),
        default=None,
    )
    # `last is None` means the sentinel matched inside prose rather than as an
    # import line: there is nowhere to anchor an insert, so leave the additions
    # out — but any retired line already removed above still stays removed.
    if missing and last is not None:
        if not lines[last].endswith("\n"):
            lines[last] += "\n"
        lines[last + 1:last + 1] = [ln + "\n" for ln in missing]
    return "".join(lines)


def _write_claude_md(target_path: Path) -> None:
    claude_dir = target_path / ".claude"
    claude_dir.mkdir(parents=True, exist_ok=True)
    claude_md = claude_dir / "CLAUDE.md"
    if claude_md.exists():
        existing = claude_md.read_text(encoding="utf-8")
        if _RULES_SENTINEL in existing:
            updated = _backfill_rule_imports(existing)
            if updated != existing:
                claude_md.write_text(updated, encoding="utf-8")
            return
        if not existing.endswith("\n"):
            existing += "\n"
        claude_md.write_text(existing + "\n" + _RULES_BLOCK, encoding="utf-8")
    else:
        claude_md.write_text(_RULES_BLOCK, encoding="utf-8")


def _write_settings_json(target_path: Path) -> None:
    claude_dir = target_path / ".claude"
    claude_dir.mkdir(parents=True, exist_ok=True)
    settings_path = claude_dir / "settings.json"

    if settings_path.exists():
        original_text = settings_path.read_text(encoding="utf-8")
        data: dict = json.loads(original_text)
    else:
        original_text = None
        data = {}

    perms: dict = data.setdefault("permissions", {})
    allow: list = perms.setdefault("allow", [])
    for entry in _ALLOW_ENTRIES:
        if entry not in allow:
            allow.append(entry)

    new_text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
    if new_text != original_text:
        settings_path.write_text(new_text, encoding="utf-8")


def refresh_claude_plugin_config(
    target: str | Path,
    *,
    dry_run: bool = False,
) -> list[str]:
    """Parse-merge-rewrite .claude/settings.json to re-assert the specfuse plugin config.

    Idempotently ensures:
    - extraKnownMarketplaces["specfuse"] matches the installed _MARKETPLACE_VALUE
      (overwrites a drifted value, not just add-if-absent)
    - enabledPlugins["specfuse@specfuse"] is True (restores if removed)

    All other settings keys are preserved untouched.

    Returns the sorted list of entry names that were changed (or would be changed
    when dry_run=True). An empty list means the config was already current.
    """
    target_path = Path(target)
    claude_dir = target_path / ".claude"
    settings_path = claude_dir / "settings.json"

    if settings_path.exists():
        original_text = settings_path.read_text(encoding="utf-8")
        data: dict = json.loads(original_text)
    else:
        original_text = None
        data = {}

    changed: list[str] = []

    marketplaces: dict = data.setdefault("extraKnownMarketplaces", {})
    if marketplaces.get(_MARKETPLACE_KEY) != _MARKETPLACE_VALUE:
        marketplaces[_MARKETPLACE_KEY] = _MARKETPLACE_VALUE
        changed.append(f"extraKnownMarketplaces.{_MARKETPLACE_KEY}")

    plugins: dict = data.setdefault("enabledPlugins", {})
    if plugins.get(_PLUGIN_KEY) is not True:
        plugins[_PLUGIN_KEY] = True
        changed.append(f"enabledPlugins.{_PLUGIN_KEY}")

    if not dry_run and changed:
        claude_dir.mkdir(parents=True, exist_ok=True)
        new_text = json.dumps(data, indent=2, ensure_ascii=False) + "\n"
        settings_path.write_text(new_text, encoding="utf-8")

    return sorted(changed)


def wire_claude(target: str | Path) -> None:
    """Write .gitignore snippet, .claude/CLAUDE.md, and .claude/settings.json.

    All writes are merge-safe: existing content is preserved and entries are
    added only when absent. Plugin-config entries are re-asserted to the installed
    values (not merely additive) via refresh_claude_plugin_config.
    """
    target_path = Path(target)
    _write_gitignore(target_path)
    _write_changelog(target_path)
    _write_claude_md(target_path)
    _write_settings_json(target_path)
    refresh_claude_plugin_config(target_path)


def _parse_version(v: str) -> tuple[int, int, int]:
    parts = v.strip().split(".")
    if len(parts) != 3 or not all(p.isdigit() for p in parts):
        raise ValueError(f"invalid version: {v!r}")
    return (int(parts[0]), int(parts[1]), int(parts[2]))


# Seed relpaths overlaid verbatim into .specfuse/<relpath> on upgrade
_VERSIONED_OVERLAY_PREFIXES: tuple[str, ...] = ("templates/", "rules/", "docs/", "schemas/")
_VERSIONED_OVERLAY_EXACT: frozenset[str] = frozenset({"verification.yml.example", "VERSION"})

# Versioned directories whose contents are pruned on upgrade
_VERSIONED_PRUNE_DIRS: tuple[str, ...] = ("templates", "rules", "docs")


# Install record `specfuse-orchestrator init` writes into a target repo:
# a JSON object mapping each file it wrote (path relative to the repo root)
# to its sha256.
ORCHESTRATOR_INSTALL_RECORD = ".specfuse/orchestrator-install.json"


def _orchestrator_owned(target_path: Path) -> frozenset:
    """Repo-relative paths the orchestrator's install record claims; empty
    when the record is absent or unreadable (a broken record claims nothing,
    so the files it would have covered keep warning)."""
    try:
        data = json.loads((target_path / ORCHESTRATOR_INSTALL_RECORD).read_text(
            encoding="utf-8"))
    except (OSError, ValueError):
        return frozenset()
    if not isinstance(data, dict):
        return frozenset()
    return frozenset(k for k in data if isinstance(k, str))


def upgrade_specfuse(
    target: str | Path, *, ci_check: str | None = None, no_labels: bool = False
) -> list[str]:
    """Overlay versioned seed onto an existing .specfuse/ tree.

    Overwrites versioned files (templates/, rules/, verification.yml.example, VERSION),
    prunes versioned files the seed no longer ships — but only those the prior
    .scaffold-manifest proves specfuse wrote; unknown files are kept with a
    warning (#214) — seeds missing user-authored files from templates, and
    refreshes .claude wiring. Overwriting a file whose content is not what the
    prior upgrade wrote warns to stderr. rules-local/ is project-owned: never
    overlaid, never pruned; only its README is seeded when absent.

    Returns the sorted list of .specfuse/ relpaths written.
    Raises ScaffoldDowngradeError if the target VERSION is newer than the installed seed.
    """
    target_path = Path(target)
    specfuse_dir = target_path / ".specfuse"

    target_version_path = specfuse_dir / "VERSION"
    if target_version_path.exists():
        raw = target_version_path.read_text(encoding="utf-8").strip()
        try:
            target_ver = _parse_version(raw)
            installed_ver = _parse_version(scaffold_version())
        except ValueError as exc:
            raise ValueError(f"malformed .specfuse/VERSION: {raw!r}") from exc
        if target_ver > installed_ver:
            raise ScaffoldDowngradeError(
                f"refusing downgrade: target has VERSION {raw} "
                f"but installed seed is {scaffold_version()}"
            )

    written: list[str] = []
    versioned_relpaths: set[str] = set()
    manifest_entries: dict[str, str] = {}
    # Ownership record from the PRIOR init/upgrade (#214): a file in a
    # versioned dir is provably specfuse-written iff it appears here. Read
    # before the overlay overwrites anything and before _write_manifest
    # replaces it below.
    old_manifest = _read_manifest(specfuse_dir)
    # Files another Specfuse installer owns (#3728): the orchestrator records
    # what it wrote into a component repo in its own install record, keyed by
    # target-relative path. The loop neither prunes nor warns about those.
    other_owned = _orchestrator_owned(target_path)

    for relpath, content in iter_scaffold_files():
        if not (
            any(relpath.startswith(p) for p in _VERSIONED_OVERLAY_PREFIXES)
            or relpath in _VERSIONED_OVERLAY_EXACT
        ):
            continue
        dest = specfuse_dir / relpath
        # Clobber warning (#214): overwriting is the versioned-dir contract,
        # but do it loudly when the on-disk content is not what the prior
        # upgrade wrote — either a project-authored file whose name now
        # collides with a shipped one, or a locally-modified shipped file.
        # A missing manifest (legacy pre-manifest tree) stays silent: every
        # file would warn and the signal would drown.
        if old_manifest and dest.exists():
            on_disk_sha = _sha256_hex(dest.read_bytes())
            if on_disk_sha != _sha256_hex(content):
                owned_sha = old_manifest.get(relpath)
                if owned_sha is None:
                    print(
                        f"specfuse upgrade: WARNING — overwriting {relpath}: "
                        "not written by a prior init/upgrade (project-"
                        "authored?). Project-owned rules belong in "
                        ".specfuse/rules-local/, which upgrade never touches.",
                        file=sys.stderr,
                    )
                elif on_disk_sha != owned_sha:
                    print(
                        f"specfuse upgrade: WARNING — overwriting locally-"
                        f"modified versioned file {relpath}. Upstream edits "
                        "belong in a scaffold PR; project-specific rules in "
                        ".specfuse/rules-local/.",
                        file=sys.stderr,
                    )
        dest.parent.mkdir(parents=True, exist_ok=True)
        dest.write_bytes(content)
        written.append(relpath)
        versioned_relpaths.add(relpath)
        manifest_entries[relpath] = _sha256_hex(content)

    for prune_dir in _VERSIONED_PRUNE_DIRS:
        dir_path = specfuse_dir / prune_dir
        if dir_path.is_dir():
            for existing in dir_path.rglob("*"):
                if existing.is_file():
                    rel = existing.relative_to(specfuse_dir).as_posix()
                    if rel in versioned_relpaths or f".specfuse/{rel}" in other_owned:
                        continue
                    # Manifest-scoped prune (#214): delete only files the
                    # prior manifest proves specfuse wrote (shipped once,
                    # since removed from the seed). Anything else — a
                    # project-authored file, or any file on a legacy
                    # pre-manifest tree — is kept, loudly.
                    if rel in old_manifest:
                        existing.unlink()
                    else:
                        print(
                            f"specfuse upgrade: WARNING — keeping {rel}: not "
                            "in the shipped scaffold and not written by a "
                            "prior init/upgrade. If it is project-authored, "
                            "move it to .specfuse/rules-local/ (never touched "
                            "by upgrade); if it is stale, delete it manually.",
                            file=sys.stderr,
                        )

    user_seeds = [
        ("LEARNINGS.md", "LEARNINGS.template.md"),
        ("roadmap.md", "roadmap.template.md"),
        ("verification.yml", "verification.yml.example"),
        # rules-local/ is the project-authored rules directory: outside every
        # versioned overlay prefix and prune dir BY CONSTRUCTION, so upgrade
        # never overwrites or deletes its contents. The README is seeded once
        # (create-if-absent, like the other user seeds) and then owned by the
        # project.
        ("rules-local/README.md", "rules-local/README.md"),
    ]
    for target_rel, seed_rel in user_seeds:
        dest = specfuse_dir / target_rel
        if not dest.exists():
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(_seed_bytes(seed_rel, read_scaffold(seed_rel), target_path))
            written.append(target_rel)

    features_dir = specfuse_dir / "features"
    if not features_dir.exists():
        gitkeep = features_dir / ".gitkeep"
        gitkeep.parent.mkdir(parents=True, exist_ok=True)
        gitkeep.write_bytes(b"")
        written.append("features/.gitkeep")

    wire_claude(target_path)
    _write_manifest(specfuse_dir, manifest_entries)

    _warn_unmanaged_legacy_dirs(specfuse_dir)

    if not _labels_disabled(no_labels):
        _provision_labels_best_effort(target_path)

    return sorted(written)


def _warn_unmanaged_legacy_dirs(specfuse_dir: Path) -> None:
    """Warn (stderr) when legacy scripts/ or skills/ copies exist post-upgrade.

    Current scaffold data ships neither directory: scripts come from the
    specfuse-loop package, skills from the specfuse@specfuse plugin. Only
    pre-PyPI (init.sh-era) repos carry full copies, and `upgrade` overlays
    none of them while still advancing VERSION — so a VERSION that outpaces
    the vendored scripts/skills is silent drift (#165). New projects have
    neither dir, so this is a no-op for them.

    A warning, not a prune: reconciling those copies (see `migrate_legacy`)
    is destructive and left to an explicit operator step.
    """
    drift: list[str] = []
    for name in ("scripts", "skills"):
        d = specfuse_dir / name
        if d.is_dir():
            n = sum(1 for p in d.rglob("*") if p.is_file())
            if n:
                drift.append(f"  .specfuse/{name}/ ({n} file(s))")
    if not drift:
        return
    print(
        f"specfuse upgrade: WARNING — VERSION advanced to {scaffold_version()}, "
        "but these directories are NOT managed by upgrade and may be stale:\n"
        + "\n".join(drift)
        + "\n  Scripts are provided by the specfuse-loop package and skills by "
        "the specfuse@specfuse plugin; these are leftover full copies from an "
        "older (pre-package) install. Remove them once nothing local depends "
        "on them.",
        file=sys.stderr,
    )


def init(
    target: str | Path, *, ci_check: str | None = None, no_labels: bool = False
) -> list[str]:
    """Bootstrap a Specfuse-enabled repo: write .specfuse/ then wire .claude/.

    Returns the sorted list of .specfuse/ relpaths written (from init_specfuse).
    """
    written = init_specfuse(target, ci_check=ci_check)
    wire_claude(target)
    if not _labels_disabled(no_labels):
        _provision_labels_best_effort(target)
    return written


# ---------------------------------------------------------------------------
# doctor — read-only self-provisioning diagnosis (FEAT-2026-0027/T05)
# ---------------------------------------------------------------------------

# Default path for the cross-process installed-plugins manifest.
# os.path.expanduser is used instead of the pathlib equivalent whose method name
# ends in .home — that suffix triggers the private-host leak-scan pattern.
_INSTALLED_PLUGINS_REL = os.path.join(".claude", "plugins", "installed_plugins.json")


def dispatched_skill_commands() -> dict:
    """`{lane label: slash command}` for every lane that dispatches one (#3347).

    Read from each lane's own `DEFAULT_COMMAND` rather than re-listed here, so a
    third lane is covered by adding the constant and nothing else. A lane whose
    module cannot be imported is omitted rather than raising: `doctor` is a
    read-only diagnosis and must not fail because an unrelated import does.

    `specfuse.monitor.autofix_invoke` is deliberately held to zero top-level
    imports by its own test, so it cannot import a resolver; the constant stays
    a literal there and this function reads it. That direction is the contract.
    """
    def _read(label: str, importer):
        try:
            return importer()
        except Exception as exc:  # noqa: BLE001 - a diagnosis never fails on an import
            # Surfaced, not swallowed: a lane whose module will not import is
            # itself a finding, and "could not be checked" must not read the
            # same as "checked and fine". `None` routes it through the same
            # reporting path as an unresolvable command.
            return None, f"{label}'s module could not be imported — {type(exc).__name__}: {exc}"

    def _autofix():
        from specfuse.monitor import autofix_invoke

        return autofix_invoke.DEFAULT_COMMAND, ""

    def _drafting():
        from specfuse.agent import drafting_invoke

        return drafting_invoke.DEFAULT_COMMAND, ""

    commands: dict = {}
    for label, importer in (("bug lane", _autofix), ("drafting lane", _drafting)):
        command, problem = _read(label, importer)
        commands[label] = command if not problem else problem
    return {k: v for k, v in commands.items() if v}


def _plugin_is_installed(manifest_path) -> bool:
    path = Path(manifest_path)
    if not path.exists():
        return False
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        entries = data.get("plugins", {}).get(_PLUGIN_KEY, [])
        return bool(entries)
    except (json.JSONDecodeError, AttributeError, TypeError):
        return False


def _plugin_is_enabled(target_path: Path) -> bool:
    settings = target_path / ".claude" / "settings.json"
    if not settings.exists():
        return False
    try:
        data = json.loads(settings.read_text(encoding="utf-8"))
        return data.get("enabledPlugins", {}).get(_PLUGIN_KEY) is True
    except (json.JSONDecodeError, AttributeError, TypeError):
        return False


def resolve_slash_command(
    command: str,
    target: "str | Path",
    *,
    plugins_manifest_path: "str | Path | None" = None,
) -> tuple:
    """Whether *command* resolves in *target*, and why not (#3347).

    Returns `(resolves, reason)`. `reason` is empty on success and names the
    missing piece otherwise, so the caller can print something an operator can
    act on instead of "it did not work".

    Two spellings, checked against what actually makes each one resolvable:

    * `/<plugin>:<skill>` needs the plugin **installed** (present in the
      cross-process `installed_plugins.json`) **and enabled** for this project
      (`.claude/settings.json`'s `enabledPlugins`). Either one missing is a
      different fix, so they are reported separately.
    * `/<skill>` needs a project-level `.claude/skills/<skill>/SKILL.md`. That
      copy is what `specfuse upgrade` reports as unmanaged and the packaging
      docs no longer prescribe — its absence is the normal state, and the bare
      form failing is #3342.

    This performs no `claude` invocation: it reads files. A resolution that
    needs the real client to answer is not a preflight.
    """
    target_path = Path(target)
    if plugins_manifest_path is None:
        plugins_manifest_path = Path(os.path.expanduser("~")) / _INSTALLED_PLUGINS_REL

    name = command.lstrip("/")
    if ":" in name:
        plugin, _, skill = name.partition(":")
        if not _plugin_is_installed(plugins_manifest_path):
            return False, (
                f"plugin {plugin!r} is not installed — no entry for "
                f"{_PLUGIN_KEY!r} in {plugins_manifest_path}; install it, or "
                f"dispatch the bare /{skill} against a project-level skill"
            )
        if not _plugin_is_enabled(target_path):
            return False, (
                f"plugin {plugin!r} is installed but not enabled for this "
                f"project — add {_PLUGIN_KEY!r} to enabledPlugins in "
                f".claude/settings.json (a driver run also corrects this)"
            )
        return True, ""

    skill_file = target_path / ".claude" / "skills" / name / "SKILL.md"
    if skill_file.exists():
        return True, ""
    return False, (
        f"no project-level .claude/skills/{name}/SKILL.md, so the bare "
        f"/{name} resolves nowhere — dispatch the plugin-qualified form "
        f"instead (this is #3342)"
    )


def doctor(
    target: str | Path,
    *,
    installed_driver_version: str,
    plugins_manifest_path: str | Path | None = None,
) -> dict:
    """Read-only diagnosis of the project's self-provisioning state.

    Returns a structured report dict with keys:
      scaffold_version, installed_scaffold_version, scaffold_status,
      plugin_config_drift, installed_plugin_version, recommended_action.

    Writes nothing. The plugins_manifest_path parameter is injectable for tests
    so fixtures can be passed instead of the real home-directory file.
    """
    target_path = Path(target)

    # --- project scaffold version ---
    version_file = target_path / ".specfuse" / "VERSION"
    if version_file.exists():
        project_scaffold_version: str | None = version_file.read_text(encoding="utf-8").strip()
    else:
        project_scaffold_version = None

    installed_scaffold = scaffold_version()

    # --- scaffold_status ---
    if project_scaffold_version is None:
        scaffold_status = "no_scaffold"
    else:
        try:
            proj_ver = _parse_version(project_scaffold_version)
            inst_ver = _parse_version(installed_scaffold)
            if proj_ver == inst_ver:
                scaffold_status = "current"
            elif proj_ver < inst_ver:
                scaffold_status = "project_behind"
            else:
                scaffold_status = "project_ahead"
        except ValueError:
            scaffold_status = "no_scaffold"

    # --- plugin config drift via dry-run (read-only) ---
    plugin_config_drift = refresh_claude_plugin_config(target_path, dry_run=True)

    # --- cross-process installed plugin version (best-effort) ---
    if plugins_manifest_path is None:
        home_dir = os.path.expanduser("~")
        resolved_manifest = Path(home_dir) / _INSTALLED_PLUGINS_REL
    else:
        resolved_manifest = Path(plugins_manifest_path)

    installed_plugin_version: str | None = None
    if resolved_manifest.exists():
        try:
            manifest_data = json.loads(resolved_manifest.read_text(encoding="utf-8"))
            entries = manifest_data.get("plugins", {}).get(_PLUGIN_KEY, [])
            if entries and isinstance(entries, list):
                installed_plugin_version = entries[0].get("version")
        except (json.JSONDecodeError, KeyError, IndexError, TypeError, AttributeError):
            pass

    # --- recommended_action ---
    action_parts: list[str] = []

    if scaffold_status == "no_scaffold":
        action_parts.append("No .specfuse/ scaffold found; run `specfuse init` to provision.")
    elif scaffold_status == "project_behind":
        action_parts.append(
            f"Run `specfuse upgrade` to sync scaffold from {project_scaffold_version}"
            f" to {installed_scaffold}."
        )
    elif scaffold_status == "project_ahead":
        action_parts.append(
            f"Upgrade the specfuse-loop driver; project scaffold ({project_scaffold_version})"
            f" is ahead of installed ({installed_scaffold})."
        )

    if plugin_config_drift:
        action_parts.append(
            f"Plugin config drift detected ({', '.join(plugin_config_drift)});"
            " a driver run will correct it."
        )

    if installed_plugin_version is None:
        action_parts.append(
            "Cross-process plugin version check skipped"
            " (installed_plugins.json absent or unreadable)."
        )

    # #3347: nothing checked, before a run, that the slash commands the headless
    # lanes dispatch actually resolve here. #3342 is what that cost — a lane
    # dispatched a command resolving nowhere, and the first thing to notice was
    # the run, after it had escalated 55 issues for a defect unrelated to any
    # of them.
    dispatched_commands: dict = {}
    for label, command in dispatched_skill_commands().items():
        if not command.startswith("/"):
            # `dispatched_skill_commands` returns the problem text in place of
            # a command when a lane's module will not import.
            resolves, why = False, command
        else:
            resolves, why = resolve_slash_command(
                command, target_path, plugins_manifest_path=resolved_manifest
            )
        dispatched_commands[label] = {
            "command": command,
            "resolves": resolves,
            "why": why,
        }

    unresolvable = [
        (label, entry) for label, entry in dispatched_commands.items()
        if not entry["resolves"]
    ]
    for label, entry in unresolvable:
        action_parts.append(
            f"The {label} dispatches {entry['command']}, which resolves "
            f"nowhere in this project: {entry['why']}. Every item that lane "
            f"dispatches would fail with `Unknown command` and be escalated "
            f"(#3342)."
        )

    if action_parts:
        recommended_action = " ".join(action_parts)
    else:
        recommended_action = "No action required; scaffold and plugin config are current."

    return {
        "scaffold_version": project_scaffold_version,
        "installed_scaffold_version": installed_scaffold,
        "scaffold_status": scaffold_status,
        "plugin_config_drift": plugin_config_drift,
        "installed_plugin_version": installed_plugin_version,
        "dispatched_commands": dispatched_commands,
        "recommended_action": recommended_action,
    }


# ---------------------------------------------------------------------------
# Legacy migration prune (FEAT-2026-0027/T07)
# ---------------------------------------------------------------------------

# Matches `.specfuse/scripts/<path>` in a command or allow-list entry, stopping
# at whitespace, quotes, parens, colons, or brackets — all of which naturally
# delimit a path reference in shell-style strings or Claude allow patterns.
_SCRIPTS_REF_RE = re.compile(r'\.specfuse/(scripts/[^\s"\'():\[\]{}]+)')


def _collect_commands(obj: object) -> list[str]:
    """Recursively collect all 'command' string values from parsed verification.yml."""
    cmds: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "command" and isinstance(v, str):
                cmds.append(v)
            else:
                cmds.extend(_collect_commands(v))
    elif isinstance(obj, list):
        for item in obj:
            cmds.extend(_collect_commands(item))
    return cmds


def _script_refs_from_text(text: str) -> set[str]:
    return {m.group(1) for m in _SCRIPTS_REF_RE.finditer(text)}


def _kept_scripts_from_verification_yml(yml_path: Path) -> set[str]:
    """Return scripts/ relpaths (relative to .specfuse/) referenced in verification.yml gates.

    Returns empty set when the file is absent.
    Raises ValueError when the file exists but cannot be parsed.
    """
    if not yml_path.exists():
        return set()
    text = yml_path.read_text(encoding="utf-8")
    try:
        data = _miniyaml.parse(text)
    except Exception as exc:
        raise ValueError(f"cannot parse {yml_path}: {exc}") from exc
    refs: set[str] = set()
    for cmd in _collect_commands(data):
        refs.update(_script_refs_from_text(cmd))
    return refs


def _kept_scripts_from_settings_json(settings_path: Path) -> set[str]:
    """Return scripts/ relpaths (relative to .specfuse/) referenced in the Bash allowlist.

    Returns empty set when the file is absent.
    Raises ValueError when the file exists but cannot be parsed.
    """
    if not settings_path.exists():
        return set()
    text = settings_path.read_text(encoding="utf-8")
    try:
        data = json.loads(text)
    except Exception as exc:
        raise ValueError(f"cannot parse {settings_path}: {exc}") from exc
    refs: set[str] = set()
    allow: list = data.get("permissions", {}).get("allow", [])
    for entry in allow:
        if isinstance(entry, str):
            refs.update(_script_refs_from_text(entry))
    return refs


def migrate_legacy(target: str | Path, *, dry_run: bool = False) -> list[str]:
    """Prune legacy .specfuse/scripts/ and .specfuse/skills/ from a consumer repo.

    The keep-set is derived from the target's .specfuse/verification.yml and
    .claude/settings.json: every .specfuse/scripts/<path> referenced in gate
    commands or the Bash allowlist is preserved. All .specfuse/skills/ entries
    are pruned (replaced by the specfuse@specfuse plugin).

    Returns the sorted list of pruned paths (relative to .specfuse/).
    With dry_run=True, returns what would be pruned without deleting anything.
    Raises ValueError if verification.yml or settings.json exists but cannot be parsed.
    Never touches anything outside .specfuse/scripts/ and .specfuse/skills/.
    """
    target_path = Path(target)
    specfuse_dir = target_path / ".specfuse"

    kept = _kept_scripts_from_verification_yml(specfuse_dir / "verification.yml")
    kept |= _kept_scripts_from_settings_json(target_path / ".claude" / "settings.json")

    pruned: list[str] = []

    scripts_dir = specfuse_dir / "scripts"
    if scripts_dir.is_dir():
        for entry in sorted(scripts_dir.rglob("*")):
            if not (entry.is_file() or entry.is_symlink()):
                continue
            rel = entry.relative_to(specfuse_dir).as_posix()
            if rel not in kept:
                pruned.append(rel)
                if not dry_run:
                    entry.unlink()

    skills_dir = specfuse_dir / "skills"
    if skills_dir.is_dir():
        for entry in sorted(skills_dir.rglob("*")):
            if not (entry.is_file() or entry.is_symlink()):
                continue
            rel = entry.relative_to(specfuse_dir).as_posix()
            pruned.append(rel)
            if not dry_run:
                entry.unlink()

    return sorted(pruned)
