---
class: added
trace: FEAT-LOOP-2026-0081
---
New `python3 -m specfuse.loop.ids confirm <ID>` and `ids.confirm_free(repo_root, feature_id)`. They re-check that a feature ID is still free in this tree, every sibling worktree (`git worktree list`), the fetched `origin/main` roadmap, and GitHub issues and PRs (`gh search`). The command prints one `<ID> taken: <source>` line per claim and exits 1 when the ID is taken, 0 with no output when it is free, 2 for a malformed ID. A failing `git fetch` or a missing or failing `gh` prints a `warning:` on stderr and never makes the ID taken. `/draft-feature` step 6 runs it immediately before it writes the folder; this narrows the race window between two drafts and does not close it, so the roadmap lint above is the backstop.
