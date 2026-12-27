---
id: FEAT-LOOP-2026-0081/T02
type: implementation
status: done
attempts: 1
planned_cost_usd: 5.00
effort: medium
produces_driver_helper: confirm_free
produces:
  - specfuse/loop/ids.py
  - plugins/specfuse/skills/draft-feature/SKILL.md
  - .specfuse/skills/draft-feature/SKILL.md
  - tests/test_ids_confirm.py
model: sonnet
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-27T19:42:34.695208+00:00
duration_seconds: 51.873
cost_usd: 0.27323
input_tokens: 18
output_tokens: 8121
---

# T02 — re-check the ID immediately before the folder is written

**Objective.** Narrow the collision window. Add `ids.confirm_free(repo_root, feature_id, ...)`
and `python3 -m specfuse.loop.ids confirm <ID>`, and have `/draft-feature` run it immediately
before it writes a feature folder. An ID claimed between the step-1 proposal and the write is then
caught, not collided with.

**Context.**
- References: `FEAT-LOOP-2026-0081/T02`; `GATE-01.md` clauses 2 and 3; PLAN.md decisions 3 and 4.
- The code lives in `specfuse/loop/ids.py`.
- **The original collision.** Two worktrees of one repository drafted three minutes apart, and the
  colliding PR was created after the first scan ran. So the sources that matter at write time are:
  - **this tree:** reuse `ids._existing_ids` and `ids.parse`, and also count folder names under
    `.specfuse/features/`;
  - **every other worktree of the same repository:** `git worktree list --porcelain`, then the
    same local read in each;
  - **the fetched `origin/main` roadmap:** `git fetch origin main`, then
    `git show origin/main:.specfuse/roadmap.md`;
  - **GitHub issues and PRs:** `gh search issues|prs --repo <repo> "<ID>"` (title or body).
- **Injection.** git and gh are reached through injected runners, defaulting to `subprocess.run`
  with `check=False`, so every test runs with no network.
- **Degradation.** A failing fetch, a missing `gh` or a gh error degrades to a warning on stderr
  and does not make the ID taken.
- **The result** names the source and, for a worktree, its path; for GitHub, the issue or PR
  number.
- **CLI.** `confirm` is a new subcommand beside `next` in `ids.main`. It exits 0 when free and 1
  when taken, and prints one line per claiming source.
- **The call site.** Step 6 ("Write only on accept") of
  `plugins/specfuse/skills/draft-feature/SKILL.md` is the canonical copy. Sync it into
  `.specfuse/skills/draft-feature/SKILL.md`; the two must stay identical. Step 1's next-ID scan is
  unchanged. Say plainly in the prose that this narrows the race window and does not close it, and
  that the roadmap lint (T01) is the backstop.

**Acceptance criteria.**

1. Red first: `tests/test_ids_confirm.py` (new) fails on HEAD.
2. `TakenTest`: one test per source. Each injects a claim for the ID in that one source and asserts
   `confirm_free` reports it taken, naming the source:
   - this tree;
   - a sibling worktree, with its path in the result;
   - `origin/main`;
   - GitHub, with the issue or PR number in the result.
3. `FreeTest`: an ID claimed nowhere confirms free. The CLI exits 0 for it and 1 for a taken ID,
   driven through `ids.main([...])` with injected runners.
4. `DegradeTest`: a failing fetch, a missing `gh` and a gh error each give a warning and a free
   result when no other source claims the ID.
5. `SkillTest`: both skill copies are identical. Step 6 names `ids confirm`, places it before the
   folder write, and says it narrows the window rather than closing it.
6. `python3 -m unittest tests.test_ids_confirm tests.test_ids -b` passes, and so does the skill-sync
   test.

**Do not touch.** `next_id` and the migrate commands' behaviour; `lint_roadmap.py` (T01); the
`roadmap-add` skill.

**Verification.** The narrow tier for `implementation`, plus the modules in criterion 6.

**Escalation triggers.** If honouring the sibling-worktree read needs a write to `.git/`, stop and
say so. The read must be read-only.
