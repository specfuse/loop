#!/usr/bin/env bash
#
# Copyright 2026 Specfuse Contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
# sync-scaffold.sh — vendor shared substrate from core, then copy canonical
# .specfuse/ sources into specfuse/loop/data/.
#
# Two stages:
#   1. Vendor-from-core (skipped when core is absent): the shared Specfuse
#      methodology substrate — the neutral rules and the event schema — has a
#      single source of truth in the methodology core (specfuse/methodology/).
#      This stage copies those files from core INTO the canonical .specfuse/, so
#      core is the vendoring source. It runs only in a dev checkout where core is
#      a sibling; CI (no core) skips it and just verifies drift between the
#      already-committed .specfuse/ and data/.
#      Vendored from core: correlation-ids, never-touch, security-boundaries,
#      verification-discipline, and the event schema. NOT vendored:
#      result-contract.md (loop-surface-specific, stays loop-local) and
#      role-switch-hygiene.md (orchestrator multi-role concept; N/A to the loop's
#      fresh-session-per-WU model).
#   2. Vendor-skills: .specfuse/skills/ is a byte-for-byte copy of the loop's
#      canonical, marketplace-published plugin at plugins/specfuse/skills/. The
#      loop operates on .specfuse/skills/ (via .claude/skills forward symlinks);
#      plugins/specfuse/ is the single source of truth. Guarded by
#      tests/test_skills_vendored_in_sync.py.
#   3. Package-sync: specfuse/loop/data/ is a byte-for-byte copy of the canonical
#      .specfuse/ sources, plus the repo docs/ files listed in
#      scripts/sync-scaffold-docs.txt (copied to specfuse/loop/data/docs/). Run this after editing any canonical source, then
#      commit and run the drift-guard test (tests/test_scaffold_data_in_sync.py).
#
# Usage: scripts/sync-scaffold.sh
#
# REPO_ROOT and SPECFUSE_CORE may be overridden by the environment (used by tests).

set -euo pipefail

REPO_ROOT="${REPO_ROOT:-$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)}"
SRC="$REPO_ROOT/.specfuse"
DEST="$REPO_ROOT/specfuse/loop/data"
CORE="${SPECFUSE_CORE:-$REPO_ROOT/../specfuse/methodology}"

if [[ ! -d "$SRC" ]]; then
  echo "error: canonical source dir not found: $SRC" >&2
  exit 1
fi
if [[ ! -d "$DEST" ]]; then
  echo "error: package data dir not found: $DEST" >&2
  exit 1
fi

# Files vendored FROM core (relative both under $CORE and under $SRC).
CORE_FILES=(
  rules/correlation-ids.md
  rules/never-touch.md
  rules/security-boundaries.md
  rules/verification-discipline.md
  schemas/event.schema.json
  schemas/events/initiative_created.schema.json
  schemas/events/spec_validated.schema.json
  schemas/events/spec_issue_resolved.schema.json
  schemas/events/spec_issue_routed.schema.json
)

# Baseline of what was last vendored, so a destination that differs from core
# can be classified rather than clobbered (#581). A destination matching its
# recorded hash means core moved forward -> fast-forward. A destination that
# does NOT match means the loop edited a core-owned file -> stop and let a
# human decide. Before this, both cases looked identical ("differs from core")
# and the sync silently reverted loop-local edits: FEAT-2026-0073's
# enforcement-surfaces block was deleted with only a routine `vendored:` line.
VENDOR_BASELINE="$SRC/.vendored.json"

baseline_hash() {  # $1=rel — recorded hash, or empty when unknown
  # awk with a literal index() match: relpaths contain `/`, which collides with
  # sed's default substitute delimiter and made this silently abort mid-run.
  [[ -f "$VENDOR_BASELINE" ]] || return 0
  awk -v key="\"$1\":" '
    index($0, key) && match($0, /"[a-f0-9][a-f0-9]*"[[:space:]]*,?[[:space:]]*$/) {
      print substr($0, RSTART + 1, RLENGTH - 2)
    }' "$VENDOR_BASELINE" | tr -d '", \t'
}

file_hash() {  # $1=path
  if command -v shasum >/dev/null 2>&1; then shasum -a 256 "$1" | cut -d' ' -f1
  else sha256sum "$1" | cut -d' ' -f1; fi
}

# Vendored paths that are dirty in core's own checkout (#3285).
#
# The classification below reads destination-vs-core and so cannot see the case
# where CORE ITSELF is uncommitted: the destination then legitimately matches
# core, the run reports `unchanged`, and the baseline is rewritten with the new
# hash — after which nothing here can detect the divergence again. That is how
# 3194d24 vendored a `verification-discipline.md` the umbrella had never seen;
# it surfaced on the umbrella's publish PR after v0.17.0 was tagged and on PyPI.
#
# Prints one relative path per line. Silent when core is not a git work tree (an
# installed copy) or git is unavailable: the check cannot be made, and this
# stage already degrades rather than failing when it cannot verify. A dirty file
# OUTSIDE CORE_FILES is not reported — unrelated umbrella work must not block a
# vendor run.
dirty_core_files() {
  command -v git >/dev/null 2>&1 || return 0
  git -C "$CORE" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 0
  # --porcelain output is `XY <path>`; -uall so a never-added file counts too.
  git -C "$CORE" status --porcelain -uall -- "${CORE_FILES[@]}" 2>/dev/null \
    | sed 's/^.\{3\}//'
}

# Vendored paths changed by core commits that were never pushed (#3287).
#
# The check above only proves the edit was committed. A commit reachable from
# nowhere but this checkout reaches the loop exactly as an uncommitted edit did,
# and gets baselined out of detection the same way — narrower window, same
# failure. Answered from local refs: a sync script does not reach the network.
#
# Silent, like the check above, whenever it cannot be made: no git, not a work
# tree, a detached HEAD, or a branch with no upstream. A commit touching a file
# OUTSIDE CORE_FILES is not reported.
unpushed_core_files() {
  command -v git >/dev/null 2>&1 || return 0
  git -C "$CORE" rev-parse --is-inside-work-tree >/dev/null 2>&1 || return 0
  git -C "$CORE" rev-parse --abbrev-ref '@{u}' >/dev/null 2>&1 || return 0
  # --name-only prints repo-root-relative paths; the pathspec is cwd-relative,
  # which -C makes CORE, so a core that is a subdirectory still filters right.
  git -C "$CORE" log --name-only --pretty=format: '@{u}..HEAD' \
    -- "${CORE_FILES[@]}" 2>/dev/null | sed '/^$/d' | sort -u
}

vendored=0
echo "Vendoring shared substrate from core:"
if [[ -d "$CORE" ]]; then
  echo "  from: $CORE"
  echo "  to:   $SRC"

  dirty="$(dirty_core_files)"
  if [[ -n "$dirty" ]]; then
    {
      echo
      echo "error: core has uncommitted changes to vendored file(s):"
      while IFS= read -r rel; do [[ -n "$rel" ]] && echo "  $rel"; done <<< "$dirty"
      echo
      echo "These files are owned by the methodology core ($CORE). Vendoring"
      echo "from a dirty checkout copies an edit no other consumer of the"
      echo "substrate will ever receive, and records it in the baseline as"
      echo "though it came from upstream — after which this script can no"
      echo "longer tell it apart from a clean vendor."
      echo
      echo "Commit the canonical edit in core first, then re-run. If the change"
      echo "is loop-specific it does not belong in a vendored file at all: move"
      echo "it to a loop-local rule, repo docs, or a comment at the code it"
      echo "describes."
    } >&2
    exit 1
  fi

  unpushed="$(unpushed_core_files)"
  if [[ -n "$unpushed" ]]; then
    {
      echo
      echo "error: core has unpushed commits touching vendored file(s):"
      while IFS= read -r rel; do [[ -n "$rel" ]] && echo "  $rel"; done <<< "$unpushed"
      echo
      echo "The edit is committed but reachable from nowhere but this checkout,"
      echo "so vendoring it ships substrate no other consumer has — the same"
      echo "failure a dirty checkout produces, and baselined out of detection"
      echo "the same way."
      echo
      echo "Push core, then re-run. If you believe it is already pushed, this"
      echo "compares against a remote-tracking ref that may be stale: run"
      echo "'git -C $CORE fetch' and re-run. (This script does not reach the"
      echo "network on its own.)"
    } >&2
    exit 1
  fi

  diverged=()
  for rel in "${CORE_FILES[@]}"; do
    core_path="$CORE/$rel"
    dest_path="$SRC/$rel"
    if [[ ! -f "$core_path" ]]; then
      echo "error: core source missing: $core_path" >&2
      exit 1
    fi
    mkdir -p "$(dirname "$dest_path")"
    if cmp -s "$core_path" "$dest_path" 2>/dev/null; then
      echo "  unchanged: $rel"
      continue
    fi
    # Differs from core. Local edit, or core moving forward?
    if [[ -f "$dest_path" ]]; then
      recorded="$(baseline_hash "$rel")"
      if [[ -n "$recorded" && "$(file_hash "$dest_path")" != "$recorded" ]]; then
        diverged+=("$rel")
        continue
      fi
    fi
    cp "$core_path" "$dest_path"
    echo "  vendored:  $rel"
    vendored=$((vendored + 1))
  done

  if [[ ${#diverged[@]} -gt 0 ]]; then
    {
      echo
      echo "error: core-vendored file(s) edited locally; refusing to overwrite:"
      for rel in "${diverged[@]}"; do echo "  $rel"; done
      echo
      echo "These files are owned by the methodology core ($CORE) and this repo"
      echo "has changed them since they were last vendored. Overwriting would"
      echo "silently revert that work, which is how FEAT-2026-0073's"
      echo "enforcement-surfaces block was lost."
      echo
      echo "Resolve by choosing one, then re-run:"
      echo "  - the change belongs to everyone: land it in core, then re-vendor;"
      echo "  - the change is loop-specific: move it out of the vendored file"
      echo "    (a loop-local rule, repo docs, or a comment at the code it"
      echo "    describes) and restore the file to core-identical;"
      echo "  - the local copy is the one to keep for now: update the baseline"
      echo "    hash in $VENDOR_BASELINE deliberately, recording why."
    } >&2
    exit 1
  fi

  # Record what is now vendored, so the next run can classify a difference.
  {
    echo "{"
    last=$((${#CORE_FILES[@]} - 1))
    for i in "${!CORE_FILES[@]}"; do
      rel="${CORE_FILES[$i]}"
      sep=","; [[ "$i" -eq "$last" ]] && sep=""
      printf '  "%s": "%s"%s\n' "$rel" "$(file_hash "$SRC/$rel")" "$sep"
    done
    echo "}"
  } > "$VENDOR_BASELINE"

  echo "  $vendored file(s) updated from core."
else
  echo "  core not found at $CORE — skipping (dev-only stage)."
  echo "  set SPECFUSE_CORE to re-vendor; CI verifies committed .specfuse/↔data/ drift."
fi
echo

# Vendor .specfuse/skills/ from the canonical plugin source (plugins/specfuse/
# skills/), exactly as the rules above are vendored from core. plugins/specfuse/
# is the loop's canonical, marketplace-published plugin; .specfuse/skills/ is a
# byte-identical vendored copy so the loop's dogfood session (via the
# .claude/skills forward symlinks) resolves skills at .specfuse/skills/ unchanged.
PLUGIN_SKILLS="$REPO_ROOT/plugins/specfuse/skills"
echo "Vendoring skills from canonical plugin:"
if [[ -d "$PLUGIN_SKILLS" ]]; then
  echo "  from: $PLUGIN_SKILLS"
  echo "  to:   $SRC/skills"
  if diff -rq "$PLUGIN_SKILLS" "$SRC/skills" >/dev/null 2>&1; then
    echo "  unchanged: skills/ already in sync"
  else
    rm -rf "$SRC/skills"
    cp -R "$PLUGIN_SKILLS" "$SRC/skills"
    echo "  vendored:  skills/ ($(find "$SRC/skills" -mindepth 1 -maxdepth 1 -type d | wc -l | tr -d ' ') skills)"
  fi
else
  echo "error: canonical plugin skills dir not found: $PLUGIN_SKILLS" >&2
  exit 1
fi
echo

# Discovery links: .claude/skills/ forward symlinks into .specfuse/skills/, so
# Claude Code's discovery (which reads .claude/skills/) picks up every skill.
# Creates only what's missing; an existing entry is left exactly as found —
# never replaced, never re-pointed, even if it resolves outside
# .specfuse/skills/ (operator tooling under .agents/skills/ is not this
# script's business). Guarded by tests/test_skill_discovery_links.py.
CLAUDE_SKILLS="$REPO_ROOT/.claude/skills"
echo "Creating missing skill discovery links:"
mkdir -p "$CLAUDE_SKILLS"
linked=0
for skill_dir in "$SRC/skills"/*/; do
  [[ -d "$skill_dir" ]] || continue
  name="$(basename "$skill_dir")"
  link_path="$CLAUDE_SKILLS/$name"
  if [[ -e "$link_path" || -L "$link_path" ]]; then
    continue
  fi
  ln -s "../../.specfuse/skills/$name" "$link_path"
  echo "  linked: $name"
  linked=$((linked + 1))
done
if [[ "$linked" -eq 0 ]]; then
  echo "  no missing links; all skills already linked."
fi
echo

synced=0

sync_file() {
  local rel="$1"
  local src_path="$SRC/$rel"
  local dest_path="$DEST/$rel"
  local dest_dir
  dest_dir="$(dirname "$dest_path")"
  if [[ ! -f "$src_path" ]]; then
    echo "error: canonical source missing: $src_path" >&2
    return 1
  fi
  mkdir -p "$dest_dir"
  if cmp -s "$src_path" "$dest_path" 2>/dev/null; then
    echo "  unchanged: $rel"
  else
    cp "$src_path" "$dest_path"
    echo "  synced:    $rel"
    synced=$((synced + 1))
  fi
}

FILES=(
  VERSION
  gitignore.snippet
  verification.yml.example
  agent-settings.json.example
  monitoring.yml.example
  monitoring.overrides.yml.example
  monitoring-secrets-checklist.md
  roadmap.template.md
  LEARNINGS.template.md
  CHANGELOG.seed.md
  templates/GATE.template.md
  templates/DECISIONS.template.md
  templates/PLAN.template.md
  templates/WU.template.md
  rules/close-discipline.md
  rules/correlation-ids.md
  rules/design-for-diagnosis.md
  rules/never-touch.md
  rules/human-output.md
  rules/operator-escalation.md
  rules/planning-discipline.md
  rules-local/README.md
  rules/result-contract.md
  rules/security-boundaries.md
  rules/verification-discipline.md
  schemas/event.schema.json
  schemas/events/initiative_created.schema.json
  schemas/events/spec_validated.schema.json
  schemas/events/spec_issue_resolved.schema.json
  schemas/events/spec_issue_routed.schema.json
)

echo "Syncing scaffold data:"
echo "  from: $SRC"
echo "  to:   $DEST"
echo

for f in "${FILES[@]}"; do
  sync_file "$f"
done

# Docs: repo docs/ is canonical for the packaged docs/ copies (#3585). The list
# lives in sync-scaffold-docs.txt beside this script, which the drift guard
# (tests/test_scaffold_data_in_sync.py) reads too. A tree with no docs/ (a test
# fixture) skips the stage; a listed doc missing from docs/ is an error.
DOCS_MANIFEST="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/sync-scaffold-docs.txt"
docs_checked=0
echo
echo "Syncing docs:"
if [[ -d "$REPO_ROOT/docs" ]]; then
  while IFS= read -r rel || [[ -n "$rel" ]]; do
    [[ -z "$rel" || "$rel" == \#* ]] && continue
    src_path="$REPO_ROOT/$rel"
    dest_path="$DEST/$rel"
    if [[ ! -f "$src_path" ]]; then
      echo "error: canonical doc missing: $rel (listed in $DOCS_MANIFEST)" >&2
      exit 1
    fi
    mkdir -p "$(dirname "$dest_path")"
    docs_checked=$((docs_checked + 1))
    if cmp -s "$src_path" "$dest_path" 2>/dev/null; then
      echo "  unchanged: $rel"
    else
      cp "$src_path" "$dest_path"
      echo "  synced:    $rel"
      synced=$((synced + 1))
    fi
  done < "$DOCS_MANIFEST"
else
  echo "  no docs/ at $REPO_ROOT — skipping."
fi

echo
if [[ "$synced" -eq 0 ]]; then
  echo "Scaffold data already in sync ($((${#FILES[@]} + docs_checked)) files checked)."
else
  echo "$synced file(s) updated."
fi
