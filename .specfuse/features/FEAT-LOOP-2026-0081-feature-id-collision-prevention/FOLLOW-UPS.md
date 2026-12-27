<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Follow-ups — FEAT-LOOP-2026-0081

Six entries: five proof gaps and one reading of clause 1 for the judge. For each proof gap the
unmodified code behaves as the clause says, so under `GATE-01.md` none makes the verdict `not_met`.
Every probe row is a substitution in a copy of the tree under which `tests.test_lint_roadmap_id_binding`
and `tests.test_ids_confirm` stayed green (see `RETROSPECTIVE.md` "Mutation probe").

### 1. An unreadable `PLAN.md` or features folder gives no finding

**Tracked as #3900.**

**Criterion (verbatim, `GATE-01.md` clause 1):** "An unreadable input gives a finding, not an
exception."

**Evidence:** with `PLAN.md` replaced by a directory, and again with the `features/` folder at mode 0,
`lint_roadmap(root)` returned `[]` (no finding, no exception). `_check_id_slug_binding` skips both
silently (`_read_text_safely` returns `None`; the `iterdir` `OSError` is caught). The only test,
`test_unreadable_roadmap_returns_finding_not_exception`, feeds an unreadable `roadmap.md`, which the
earlier `_lint_roadmap_impl` return already handles, so it would pass without the new check.

**Re-run condition:** decide whether "an unreadable input" covers the PLAN.md and folder sources. If it
does, make the check emit a finding for a `PLAN.md` that exists but cannot be read, and add a test for
it. If it does not, reword the clause.

### 2. Slug case-folding and the frontmatter boundary are untested

**Tracked as #3901.**

**Criterion:** clause 1, "claimed with two different slugs across four sources".

**Evidence:** removing `.lower()` from the slug (`slug.lower().rstrip("-")`) kept both modules green;
so did reading `PLAN.md` past its closing `---` (`plan_text.split("\n---", 1)[0]` replaced by
`plan_text`). No test has two claims that differ only in case, or a `slug:` line in a PLAN.md body.

**Re-run condition:** add one case each (`Widget` against `widget` is one slug; a body line
`slug: other` below the frontmatter is not a claim), then re-run the two probes.

### 3. A worktree list that includes the current tree is not tested with a claim in it

**Tracked as #3902.**

**Criterion:** clause 2, "report an ID taken in any of these, naming the source" (this tree; another
worktree).

**Evidence:** replacing the skip of the current worktree (`if other.resolve() == root: continue`) with
`pass` kept both modules green. `test_sibling_worktree` passes `[root, sibling]` but `root` claims
nothing there, and `test_this_tree` passes no worktree list. With the mutation a claimed current tree
would be reported twice (as "this tree" and as "worktree").

**Re-run condition:** add a test where the current tree claims the ID and `git worktree list` includes
it, asserting exactly one claim.

### 4. A GitHub claim made in an issue or PR body is not tested

**Tracked as #3903.**

**Criterion:** clause 2, "a GitHub issue or PR"; `PLAN.md` decision 3, "issue and PR titles and bodies".

**Evidence:** dropping the body from the searched text (`text = title` only) kept both modules green;
every fake item in `TakenTest` and `FreeTest` carries the ID in the title and an empty body.

**Re-run condition:** add a `TakenTest` case with the ID only in `body`, and one for a PR (the fake
returns PR items as an empty list, so no PR claim is ever asserted either).

### 5. No test reads `gh`'s argument shape or a real result

**Tracked as #3904.**

**Criterion:** clause 2, "a GitHub issue or PR".

**Evidence:** `FakeGh` ignores everything in `argv` except `argv[2]`. A wrong flag (for example
`--json number,title` with no `body`) would pass every test. No post-merge line covers a live search.

**Re-run condition:** a `## Post-merge checklist` line in `PLAN.md` (or a test asserting the argv
list) that runs `ids confirm` against a known-claimed ID with a reachable `gh` and sees the issue or
PR number named.

### 6. The skill's stop-on-taken instruction is not pinned

**Tracked as #3905.**

**Criterion:** clause 3, "runs `ids confirm` immediately before writing the folder".

**Evidence:** removing "On exit 1, stop", the `ids next` fallback, or the sentence that a failing fetch
or missing `gh` only warns, from both skill copies, kept `tests.test_ids_confirm` green. `SkillTest`
pins the command's presence and order, and the "narrows" and "does not close" wording, not what the
session does on exit 1.

**Re-run condition:** assert `On exit 1, stop` and `ids next` appear in step 6 of the skill.
