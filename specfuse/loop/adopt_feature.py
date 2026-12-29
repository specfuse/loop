#!/usr/bin/env python3
#
# Copyright 2026 Specfuse contributors
# Licensed under the Apache License, Version 2.0. See LICENSE.
#
"""Adopt a picked specfuse:feature issue into a dispatchable loop-feature folder."""

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

from . import gh_features as _gh_features


def _encode_id(feature_id: str) -> str:
    """Map INIT-YYYY-NNNN/FNN -> INIT-YYYY-NNNN-FNN; FEAT-YYYY-NNNN unchanged."""
    return feature_id.replace("/", "-")


def _make_slug(title: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")


def _plan_md(candidate: dict, encoded_id: str, slug: str) -> str:
    fid = candidate["feature_id"]
    title = candidate["title"]
    branch = f"feat/{encoded_id}-{slug}"
    autonomy = candidate.get("autonomy") or "review"
    source_url = candidate.get("url", "")
    initiative = candidate.get("initiative")

    fm_lines = [
        "---",
        f"feature_id: {fid}",
        f"title: {title}",
        f"slug: {slug}",
        f"branch: {branch}",
        f"roadmap_goal: {title}",
        f"autonomy_default: {autonomy}",
        "status: planned",
        f"source_issue_url: {source_url}",
    ]
    if initiative is not None:
        fm_lines.append(f"initiative: {initiative}")
    fm_lines.append("---")

    wu01_file = f"WU-01-{slug}.md"
    # One terminal gate (#3685): the unit adopt writes, then a `close`. Later
    # gates, if the refinement finds any, are drafted by the human or by
    # /draft-feature, never declared here without a file or a unit.
    graph = f"""\
```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: {fid}/T01
        file: {wu01_file}
        depends_on: []
      - id: {fid}/G1-CLOSE
        file: {_CLOSE_FILE}
        depends_on: [{fid}/T01]
```"""

    body = (
        f"\n# Plan: {title}\n\n"
        f"Adopted from GitHub issue: {source_url}\n\n"
        "Scaffolded by `adopt_feature`, not drafted. Before arming: split WU-01 "
        "into units of 30-45 lines (`/authoring-work-units`), each with a red "
        "test first and `produces:` declared; complete the two sections below; "
        "and declare GATE-01.md's `feature_oracle`. `/draft-feature` walks all "
        "three.\n\n"
        "This file owns the **shape** of the feature: gate order, work units, "
        "dependency edges.\n"
        "WU files own their own status; GATE files own gate status.\n\n"
        "## Existing-mechanism search (mandatory — see "
        "`.specfuse/rules/planning-discipline.md` §1)\n\n"
        "To be completed before arming: the grep run and its verdict, or exactly "
        "`n/a — no enforcement or measurement designed`.\n\n"
        "## Escalation-predicate satisfiability (mandatory for any severity "
        "flip — §2)\n\n"
        "To be completed before arming: what each new or raised check reports on "
        "an input already in its final state, or `n/a` when the feature flips "
        "no severity.\n\n"
        "## Task graph\n\n"
        f"{graph}\n"
    )

    return "\n".join(fm_lines) + "\n" + body


_CLOSE_FILE = "WU-90-gate-1-close.md"


def _wu01_md(candidate: dict) -> str:
    fid = candidate["feature_id"]
    title = candidate["title"]
    task_type = candidate.get("task_type") or "implementation"
    body_text = candidate.get("body", "")
    source_url = candidate.get("url", "")

    # No `model:` (#3685): the type default applies, so the unit follows the
    # project's defaults instead of a pin that goes stale with the next model.
    fm = (
        "---\n"
        f"id: {fid}/T01\n"
        f"type: {task_type}\n"
        "status: draft\n"
        "attempts: 0\n"
        "---"
    )

    objective = (
        f"**Objective.** Deliver {source_url or 'the adopted issue'} as written "
        "below. Scaffolded by `adopt_feature` from the issue body: refine before "
        "arming. Split it into one unit per finding or deliverable, 30-45 lines "
        "each, red test first, `produces:` declared (`/authoring-work-units`), "
        "then flip the units to `pending`."
    )
    return f"{fm}\n\n# {title}\n\n{objective}\n\n{body_text}\n"


def _close_wu(feature_id: str, has_initiative: bool = False) -> str:
    """The terminal `close` unit: retrospective, changelog and verdict in one (#3685).

    With *has_initiative* the feature closes under the `light` profile
    (FEAT-LOOP-2026-0272): criterion 1 asks for `## Measurements` and the
    tagged `## Consumer-visible contract changes`, not per-clause records and
    a `## Cost analysis`."""
    fm = (
        "---\n"
        f"id: {feature_id}/G1-CLOSE\n"
        "type: close\n"
        "status: draft\n"
        "attempts: 0\n"
        # Load-bearing: it writes the changelog entry, outside the feature
        # folder, so the auto-close predicate must not skip it (#293).
        "auto_close_disabled: true\n"
        "---"
    )
    if has_initiative:
        criterion_1 = (
            "1. `RETROSPECTIVE.md` has a `## Measurements` section: each oracle "
            "re-run fresh, with its command and exit code. Its `## Consumer-visible "
            "contract changes` section lists every change, each bullet ending "
            "`— planned: \"<quote from the plan>\"` or `— unplanned`, or the "
            "`n/a — no consumer-visible contract change` line.\n"
        )
    else:
        criterion_1 = (
            "1. `RETROSPECTIVE.md` records, per Definition-of-done clause, what was "
            "proven and by which test, with a `## Cost analysis` section reconciling "
            "each unit against `events.jsonl`.\n"
        )
    body = (
        "\n# G1-CLOSE — terminal close\n\n"
        f"**Objective.** Close `{feature_id}`: record what gate 1 proved and the "
        "feature's changelog entry.\n\n"
        f"**Context.** The terminal close of `{feature_id}`. Read `GATE-01.md`'s "
        "Definition of done, the feature's `events.jsonl` and the commits on the "
        "feature branch. Obligations: `.specfuse/rules/close-discipline.md`.\n\n"
        "**Acceptance criteria.**\n\n"
        f"{criterion_1}"
        "2. Each consumer-visible change is recorded with "
        "`python3 -m specfuse.loop.changelog_fragments add`, tracing to "
        f"`{feature_id}`.\n"
        "3. `specfuse lint --closing` exits 0 before this unit reports "
        "`complete`.\n\n"
        "**Do not touch.** Source and test files. Permitted closing surfaces: "
        "`RETROSPECTIVE.md`, `LEARNINGS-pending.md`, `FOLLOW-UPS.md`, "
        "`changelog.d/` or `CHANGELOG.md`.\n\n"
        "**Verification.** `specfuse lint --closing`, plus the `doc` gates in "
        "`.specfuse/verification.yml`.\n\n"
        "**Escalation triggers.** A Definition-of-done clause no test or event "
        "proves: say so in `RETROSPECTIVE.md` and record `not_met` with a "
        "follow-up rather than inventing evidence.\n"
    )
    return fm + body


def _gate_md(gate_num: int, title_line: str, body_text: str) -> str:
    return (
        f"---\ngate: {gate_num}\nstatus: open\n"
        "# feature_oracle: \"<command>\"   # REQUIRED before the feature goes "
        "active: the executable proof of the Definition of done.\n"
        "---\n\n"
        f"# Gate {gate_num} — {title_line}\n\n"
        "## Definition of done\n\n"
        f"{body_text}\n\n"
        "## Arming discipline (see `.specfuse/rules/planning-discipline.md`)\n\n"
        "Before flipping this gate's units to `pending`:\n\n"
        "- **Runtime probe for a default/severity flip (§4).** A unit that flips "
        "a default or a severity is armed only after running the exact command "
        "its tests gate will run, with the failure list pasted here.\n"
        "- **Flag-scope table (§3).** A unit that introduces or flips a behavior "
        "flag carries a flag-scope table.\n"
        "- **Escalation-predicate satisfiability (§2).** A unit that raises a "
        "check to `ERROR` is armed only once PLAN.md shows the check reports zero "
        "on a correct input.\n\n"
        "## Reflection notes\n\n"
        "<written by the human at review time>\n"
    )


def adopt_feature(candidate: dict, root: Path) -> Path:
    """Scaffold a loop-feature folder from a picked specfuse:feature candidate.

    Returns the created folder path.
    Raises FileExistsError if the folder already exists.
    """
    fid = candidate["feature_id"]
    encoded_id = _encode_id(fid)
    slug = _make_slug(candidate["title"])
    folder = root / f"{encoded_id}-{slug}"

    if folder.exists():
        raise FileExistsError(f"folder already exists: {folder}")

    folder.mkdir(parents=True)

    (folder / "PLAN.md").write_text(_plan_md(candidate, encoded_id, slug))
    (folder / "GATE-01.md").write_text(
        _gate_md(1, candidate["title"], f"Gate 1 implementation complete: {candidate['title']}")
    )
    (folder / f"WU-01-{slug}.md").write_text(_wu01_md(candidate))
    (folder / _CLOSE_FILE).write_text(_close_wu(fid, bool(candidate.get("initiative"))))

    return folder


def _gh_viewer() -> "str | None":
    """The login gh is authenticated as, or None when gh cannot say."""
    try:
        done = subprocess.run(
            ["gh", "api", "user", "--jq", ".login"],
            capture_output=True, text=True, timeout=30, check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    login = done.stdout.strip()
    return login if done.returncode == 0 and login else None


def assigned_elsewhere(assignees: list, viewer: "str | None") -> list:
    """The assignees who are not *viewer*; all of them when *viewer* is unknown."""
    return [a for a in assignees if a != viewer]


def main(_runner=None, _root=None, _viewer=None) -> None:
    """CLI: adopt_feature.py <repo> <issue-number>

    An issue already assigned to someone other than the user running this is
    adopted anyway, with a warning naming them on stderr (#3703 point 5): two
    people adopting the same issue should find out, not be stopped.
    """
    import argparse

    parser = argparse.ArgumentParser(
        description="Adopt a specfuse:feature GitHub issue into a loop-feature folder."
    )
    parser.add_argument("repo", help="GitHub repo (owner/repo)")
    parser.add_argument("issue_number", type=int, help="Issue number to adopt")
    parsed = parser.parse_args()

    root = _root if _root is not None else Path(".specfuse/features")
    candidates = _gh_features.list_features(parsed.repo, runner=_runner)
    matched = [c for c in candidates if c["number"] == parsed.issue_number]
    if not matched:
        print(
            f"no specfuse:feature issue with number {parsed.issue_number} in {parsed.repo}",
            file=sys.stderr,
        )
        sys.exit(1)

    picked = matched[0]
    assignees = picked.get("assignees") or []
    if assignees:
        others = assigned_elsewhere(assignees, (_viewer or _gh_viewer)())
        if others:
            print(
                f"WARNING: issue #{parsed.issue_number} is already assigned to "
                f"{', '.join(others)}; check with them before working on it. "
                "Adopting anyway.",
                file=sys.stderr,
            )

    folder = adopt_feature(picked, root=root)
    print(folder)


if __name__ == "__main__":
    main()
