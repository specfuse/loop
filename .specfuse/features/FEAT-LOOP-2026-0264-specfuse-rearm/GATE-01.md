---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_rearm_oracle -v -b"
cost_budget_usd: 25.00
baseline:
  sha: d8f9f4504bb51bae2aaafe9c8f109e252a4f3383
  probed_at: 2026-12-28T22:30:55.782727+00:00
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:3d74d0118e306d9a8a4ff1a47e1fa7a9dd56ff69:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:7b6fc55cbf8ed660f007d6c02287b0d154e05bee:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:83ccd3629a5f981aaac8bf2d629a3592ffa43f23:96d553d4c432986fc79b9bbf5d20174c7eb1034d:a38295352054790029faf407e7e6d033a875323c:adbb920fcd32cb42513052ee81f3c022774895f7:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c35b6fe9917af891911a674cd55f52619a364c6c:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366:fe490f75d0140947e4d12329eb28cb9eca797c56
  entry_sha: d8f9f4504bb51bae2aaafe9c8f109e252a4f3383
  source: attributed:FEAT-LOOP-2026-0264/T02
  failing:
    - gate: tests
      failure_class: tests
      failure_signature: "(errors=1,"
    - gate: coverage
      failure_class: other
      failure_signature: "no_gate_marker"
---

# Gate 1 — one command re-arms a work unit by every rule, and `/unblock-wu` calls it

## Definition of done

Each clause has a test class in the module named after it. Every test drives the real entrypoint
(`python3 -m specfuse.loop.rearm`, as a subprocess or through `rearm.main`) against a feature
fixture in a temporary directory; none touches this repo's `.specfuse/features/`.

1. **Re-arm in one write** (`tests/test_rearm_oracle.py`). A `blocked_human` implementation unit
   re-armed with `--reason` ends `status: pending`, `attempts: 0`, `re_arm_count` one higher, and
   one new `re_arm_history` entry with `timestamp`, `prior_status`, `prior_attempts`,
   `prior_cost_usd`, `prior_duration_seconds` and the reason verbatim; the file is written once;
   the body and every other frontmatter line are unchanged; stdout ends with
   `resume_command_for`'s command. Existing history lines stay byte-identical, including a
   `prior_status: done` line, while the top-level `status` changes (#3837). The id resolves from a FEAT id, from `--feature` with a bare
   `T01`, and from an `INIT-YYYY-NNNN/FNN/TNN` id; an unknown id exits 1 naming it.
2. **Refusals and dry run** (`tests/test_rearm_refusals.py`). Each of these exits non-zero, prints
   why, and leaves every file byte-identical: an empty or whitespace-only reason; a `type: human`
   unit (message names `/unblock-wu <WU-ID> --done --evidence`); a status outside the re-armable
   set (PLAN.md A3; the message lists the set); a spinning-escalated unit without `--reproduced` or
   `--override`. `--reproduced` writes `reproduced_signature` equal to
   `escalation_failure_signature`, `--override` writes `re_arm_override: true`, and
   `loop.rearm_reproduction_gate` then returns `(True, "")`. `--dry-run` prints each planned change
   and writes nothing.
3. **Close, gate, lint** (`tests/test_rearm_close_gate.py`). A `close` or `close-intermediate`
   unit loses its `verdict:` key in the same write; a `done` close is re-armable. A gate at
   `awaiting_review` becomes `open`; a gate already `open` is not rewritten. The feature lint runs
   after the write: clean, exit 0 with the resume command; errors, exit 1, errors printed, no resume
   command.
4. **Unsandboxed, multi-line, optional fields** (`tests/test_rearm_unsandboxed.py`).
   `--unsandboxed --rationale` writes `unsandboxed: true`, `unsandboxed_rationale` and the history
   `reason` as the same verbatim string, and `load_wu` accepts the unit; the misuses in PLAN.md
   decision 5 are refused. A multi-line reason reads back through `read_frontmatter` byte-equal to
   what was given, and the feature still lints. `--answer-ref` writes `answer_ref`; a malformed one
   is refused. A unit whose last `attempt_outcome` is `could_not_run` gets `failure_evidence`
   (`gate`, `command`, `output`) copied from that event.
5. **Skill and docs** (`tests/test_rearm_skill_docs.py`). Both `/unblock-wu` copies are identical,
   run `python3 -m specfuse.loop.rearm` for `r`, `w` and `u`, keep the per-unit
   propose-and-confirm, the rule that the reason is the operator's own words and the
   `--done --evidence` section, and no longer list the frontmatter edits to make by hand.
   `docs/methodology.md` and `docs/skills.md` name the command, and their packaged copies are
   identical.
6. **Additive.** `rearm.py` is classified in `arm_eval` (`tests/test_judge_path_registry.py`); no
   event type or frontmatter key is added, and the gate's broad run (which lints the existing
   feature folders) stays green.

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: a new command; no existing behaviour
  changes.
- **Flag-scope table (§3).** None: the command's flags exist only on the command.
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).
- **Judge surface.** `arm_eval.py` (T01) is a judge module; the terminal judge-editing stop will
  halt before the close (PLAN.md decision 10).

## Reflection notes

<written by the human at review time>
