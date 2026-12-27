---
class: added
trace: FEAT-LOOP-2026-0081
---
New ERROR from the roadmap lint (`lint_roadmap`, `roadmap-link-gate`): "<ID> is claimed by more than one slug". One feature ID found with two different slugs across the `features/<ID>-<slug>` paths in `roadmap.md` and `roadmap-archive.md`, the feature folder names, and PLAN.md `feature_id`/`slug` frontmatter fails the lint, and the message lists every source with the slug it claims. A tree where every ID has one slug is unaffected, and this repository was probed clean. The check reads local files only; an unreadable PLAN.md or features folder contributes no claim.
