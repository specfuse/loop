---
gate: 1
status: open
feature_oracle: "python3 -m unittest tests.test_lint_roadmap_id_binding -v -b"
cost_budget_usd: 17.00
---

# Gate 1 — one ID, one slug; the ID is re-checked before the folder is written

## Definition of done

1. **Binding lint.** `lint_roadmap(repo_root)` returns an ERROR finding when one feature ID is
   claimed with two different slugs across four sources:
   - the `Folder` cell of `roadmap.md` rows;
   - the `Folder` cell of `roadmap-archive.md` rows;
   - feature folder names;
   - PLAN.md `slug:`.

   The finding names every source and the slug it claims. A consistent tree gives no finding of
   this class, and this repository's tree is consistent. An unreadable input gives a finding, not
   an exception. Proven by `tests/test_lint_roadmap_id_binding.py`.
2. **Confirm before write.** `ids.confirm_free` and `python3 -m specfuse.loop.ids confirm <ID>`
   report an ID taken in any of these, naming the source:
   - this tree;
   - another worktree of the same repository;
   - the fetched `origin/main` roadmap;
   - a GitHub issue or PR.

   A free ID exits 0. An unreachable GitHub or a failing fetch prints a warning and does not make
   the ID taken. Proven by `tests/test_ids_confirm.py` with injected git and gh readers. No test
   uses the network.
3. **The skill calls it.** `/draft-feature` step 6, in both copies, runs `ids confirm` immediately
   before writing the folder, and says this narrows the race window rather than closing it.
   Proven by a test in `tests/test_ids_confirm.py`.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap. The close records it in
`FOLLOW-UPS.md`, and on its own it does not make the verdict `not_met`. The verdict is still
`not_met` for any of these:
- a probe or reading that shows the unmodified code contradicting a clause;
- a clause with no test asserting it;
- a skipped test.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** The new ERROR runs in `roadmap-link-gate` for
  every unit of every feature. The 2026-12-27 probe found zero violations. T01 re-runs it and
  blocks rather than ship if it is not still zero.
- **Flag-scope table (§3).** n/a: no flag.
- **Escalation-predicate satisfiability (§2).** See PLAN.md.

## Reflection notes

<written by the human at review time>
