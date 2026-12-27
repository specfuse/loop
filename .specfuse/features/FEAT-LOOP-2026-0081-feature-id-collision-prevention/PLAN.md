---
feature_id: FEAT-LOOP-2026-0081
title: Feature-ID collision prevention
slug: feature-id-collision-prevention
branch: feat/FEAT-LOOP-2026-0081-feature-id-collision-prevention
roadmap_goal: A feature ID claimed by two different slugs fails the next roadmap lint, and `/draft-feature` re-checks that its ID is still free, in sibling worktrees, on the fetched main and on GitHub, immediately before it writes the folder.
autonomy_default: auto
status: active
planned_cost_usd: 15.00
---

# Plan: Feature-ID collision prevention

Two features were drafted three minutes apart in different worktrees of the same repo and both
took `FEAT-2026-0093`. One merged. The other was renumbered by hand after its gate had closed,
across:
- the folder;
- the PLAN.md frontmatter;
- every unit ID;
- the retrospective;
- the staged lessons;
- the criteria file;
- the generated docs;
- two roadmap rows;
- the archive anchor;
- the branch;
- a closed-and-reopened PR.

The next-ID scan is a point-in-time read. Run once at the start of drafting, it cannot see an ID
claimed while the interview runs.

## Re-scope (2026-12-27, operator decision)

This feature was drafted on 2026-10-29 as two gates: prevention, then a `specfuse renumber`
command. Since then:
- **The next-ID scan.** It shipped as `python3 -m specfuse.loop.ids next` (FEAT-2026-0247,
  FEAT-LOOP-2026-0248), so the drafted "extract the scan into a function" unit is done.
- **Renumbering.** `ids migrate --all` already rewrites IDs repo-wide, and `id-aliases.yml` keeps
  old IDs resolvable.
- **No new collision** has been reported since the original one.

The operator chose to keep only what is still missing, as one gate. The renumbering gate and the
next-ID unit are dropped. These two remain:
1. a lint error when one ID is claimed by two slugs;
2. a late re-check before `/draft-feature` writes the folder.

## Decisions

1. **One gate, two implementation units, one terminal `close`.** This is below the ceremony
   threshold.
2. **The binding check lives in `lint_roadmap.py`** (`_check_id_slug_binding`) at ERROR. It reads
   four sources:
   - the `Folder` cell of `roadmap.md` rows;
   - the `Folder` cell of `roadmap-archive.md` rows;
   - feature folder names;
   - PLAN.md `slug:` frontmatter.

   A re-run probe on 2026-12-27 found 115 IDs and none divergent, so the error is armable with no
   cleanup.
3. **The re-check is a function plus a command.** `ids.confirm_free(repo_root, feature_id, ...)`
   and `python3 -m specfuse.loop.ids confirm <ID>`, which exits non-zero and names the source when
   the ID is taken. The sources are:
   - this tree;
   - every other worktree of the same repository (`git worktree list`), which is the original
     collision's case;
   - the fetched `origin/main` roadmap;
   - GitHub issue and PR titles and bodies, when `gh` is reachable.

   An unreachable GitHub or a failing fetch degrades to a warning and never blocks. The lint is the
   backstop.
4. **`/draft-feature` step 6 calls `ids confirm`** immediately before writing the folder. The prose
   says this narrows the window rather than closing it. The canonical skill is under `plugins/`,
   synced into `.specfuse/`.
5. **Out of scope:** a renumber command; moving the GitHub scan of `roadmap-add` into code; any
   network call inside the lint.

## Existing-mechanism search (mandatory — see `.specfuse/rules/planning-discipline.md` §1)

- **Grep command run:** `grep -rn "slug\|_check_uniqueness\|def next_id\|_existing_ids\|worktree" specfuse/loop/lint_roadmap.py specfuse/loop/ids.py`.
- **Verdict:** `_check_uniqueness` compares anchors (an ID defined twice), not slugs. The ID
  readers are `ids._existing_ids` and `ids.parse`, which the re-check reuses for the local sources.
  Nothing reads sibling worktrees or `origin/main` for IDs.

## Escalation-predicate satisfiability (mandatory for any severity flip — §2)

On a consistent tree the new ERROR fires on nothing: the 2026-12-27 probe found 115 IDs with zero
divergence, and T01 re-runs the probe. A clean ID confirms with exit 0 and no output beyond the
ID.

## Task graph

```yaml
gates:
  - gate: 1
    file: GATE-01.md
    work_units:
      - id: FEAT-LOOP-2026-0081/T01
        file: WU-01-id-slug-binding-lint.md
        depends_on: []
      - id: FEAT-LOOP-2026-0081/T02
        file: WU-02-confirm-before-write.md
        depends_on: [FEAT-LOOP-2026-0081/T01]
      - id: FEAT-LOOP-2026-0081/G1-CLOSE
        file: WU-90-gate-1-close.md
        depends_on: [FEAT-LOOP-2026-0081/T02]
```

## Post-merge checklist

- Draft a feature in a second worktree while a first worktree holds an uncommitted folder with the
  proposed ID. `/draft-feature` stops at step 6 and names the other worktree.

## Notes

- The two units touch different files, but run in sequence so the close sees one diff order.
