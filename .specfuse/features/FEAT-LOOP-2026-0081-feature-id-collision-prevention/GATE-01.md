---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_lint_roadmap_id_binding -v -b"
cost_budget_usd: 17.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:2b222fecf49940594354062723277ef9258c9df1:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:3d74d0118e306d9a8a4ff1a47e1fa7a9dd56ff69:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:91ff206ee775d5b8825e2a12bf1f609161ccdf99:96d553d4c432986fc79b9bbf5d20174c7eb1034d:b38c86e63300be8d4d05e484b94997d9e3033b1e:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e0688276d543039fce70aaad77e6de6c453949a8:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-27T20:13:13.051932+00:00
  ok: true
  failing: []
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
