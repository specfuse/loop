---
gate: 1
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_security_sensitive_oracle -v -b"
cost_budget_usd: 28.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:430c28aaaceef281b5291b03e2a1e45d1f893cb8:4acc6dfc5e8cece358c167d876515eba4a39a500:57e6b335c6c871ceaa9deb856914a05fd4ee899d:7510f0bd87636c3cb09b525b388810bfa10f7d58:7b6fc55cbf8ed660f007d6c02287b0d154e05bee:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:a38295352054790029faf407e7e6d033a875323c:bbd1aea514612d76722a18c7aece7c767cf1a076:bc0d1c96443accd165ac5d5083fa9568ea1f3e0e:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:caffe2d63ceacde448842a91bc7a12c206a67523:e0688276d543039fce70aaad77e6de6c453949a8:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:fa2f4f88657587b6e3b560977858810846b1d366
  ran_at: 2026-12-28T22:12:37.787723+00:00
  ok: true
  failing: []
---

# Gate 1 — a security-sensitive check files a minimal issue and is never fixed or merged automatically

## Definition of done

Every clause has a test class that asserts it with a fake `gh` runner and a stub transport; no test
reaches GitHub or a telemetry provider. The oracle, `tests/test_security_sensitive_oracle.py`, runs
the user-visible path end to end: a `monitoring.yml` with a sensitive check lints clean, a finding
goes through `cli.run_cycle`, and the filed issue, the autofix decision and the public-repository
refusal are read back from the fake `gh`.

1. **Additive key.** `sensitivity: security` on any check type lints clean; any other value, or a
   non-string, is a finding naming the allowed set. A config without the key lints exactly as on
   HEAD, and a finding from a check without the key renders a byte-identical title and body
   (PLAN.md decision 1).
2. **Minimal issue.** A sensitive finding's title and body carry the component, the check type, the
   check's position (`checks[<i>]`), the fingerprint, the target coordinates when the artifact has
   them, and the sensitivity marker; they carry no `observed_text`, no `failure_class`, no
   `failure_signature`, no `Instances` and no context entry, and the title uses no `Where`. With
   `report_fields` set, exactly the named context entries appear, redacted by `redaction.py`; a named
   key the artifact lacks is left out. The dry-run listing (`cli._describe`) prints no observed text
   for a sensitive finding (decisions 2, 9, 14).
3. **Never fixed or merged automatically.** With the component's `autofix: "on"` and a diagnosis
   that would otherwise fire, `autofix.decide` / `autofix_run.run_autofix` decline with reason
   `security_sensitive` and never invoke the fix session, whether sensitivity is read from the body
   marker or resolved from the config. `FindingsAutofixProvider` does not advertise the finding and
   reports one line naming the issue, the check and the reason. `BugsProvider` does not advertise a
   `bug`-triaged issue labelled `monitoring-finding` and `security`, and reports why (decisions 3,
   10, 11).
4. **Diagnosis gated.** With `diagnose: auto`, `FindingsDiagnoseProvider` does not advertise a
   sensitive finding for automatic diagnosis (first diagnosis or after a reopen) unless every
   matching sensitive check sets `allow_diagnosis: true`. A `rediagnose` label on a sensitive finding
   without that permission produces one comment saying why, the label removed, and no session; with
   it, today's behaviour (decisions 4, 15).
5. **Label.** A sensitive finding's issue carries `security` besides `monitoring-finding`,
   `component:*` and `check:*`, the label created through `ensure_label`; an update to an existing
   issue adds it in the same edit; when it cannot be created the finding is not filed and the run
   reports a filing error. `security` is in `labels.LABEL_REGISTRY` (decisions 5, 12).
6. **Public repository refused.** When `gh repo view --json visibility` says `PUBLIC`, or cannot be
   read, a sensitive finding is not filed and the summary names the component, the check and the
   cause; the run exits non-zero. `allow_public_repo: true` files it in a public repository. A
   non-sensitive finding is filed as today and no visibility read is made for it (decisions 6, 13).
7. **Lint of the companion keys.** `report_fields`, `allow_diagnosis` and `allow_public_repo` are
   each rejected without `sensitivity: security`; `report_fields` must be a list of non-empty
   strings, the other two booleans; each finding names the key.
8. **Docs.** `docs/concepts/monitoring-schema.md`, `monitoring-to-fix.md` and
   `monitoring-runners.md` (and their packaged copies) and both `monitoring.yml.example` copies state
   the keys and the guarantees, including the edit-history limit (PLAN.md).

**How a mutation probe counts.** A substitution that breaks clause wording with no test failing,
where the unmodified code does behave as the clause says, is a proof gap: the close records it in
`FOLLOW-UPS.md` as a follow-up, and on its own it does not make the verdict `not_met`. A probe or
reading that shows the unmodified code contradicting a clause, a clause with no test class
asserting it, or a skipped test still does.

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Runtime probe for a default/severity flip (§4).** None: no default changes; a check without the
  key behaves as on HEAD (clause 1 asserts it).
- **Escalation-predicate satisfiability (§2).** n/a (PLAN.md).
- **Flag-scope table (§3)** for `sensitivity: security`:

| Code path | Gated by the key? | Why |
|---|---|---|
| `issues._render_title` / `_render_body` (create, update, reopen) | yes | decision 2: the body is the exposure |
| `issues.record_finding` labels (create and edit) | yes | decision 5 |
| `cli.run_cycle` filing, rollup entry title | yes | decision 6; the rollup reuses `_render_title` |
| `cli._describe` (dry-run listing) | yes | decision 14: CI logs are an exposure |
| `autofix.decide` / `autofix_run.run_autofix` | yes | decision 3 |
| `agent/providers/findings_autofix.py` advertise | yes | decision 3: refusal reported, not silent |
| `agent/providers/bugs.py` advertise | yes | decision 3: the only automatic merge path |
| `agent/providers/findings_diagnose.py` advertise / execute | yes | decision 4 |
| `fingerprint.fingerprint_artifact` | no | dedupe must not change when the key is set |
| reopen comment, quiet annotation | no | they carry counts and timestamps, no row contents |
| `/diagnose-issue` run by a person | no | a person's decision; the docs say what the issue omits |
| adapters (`providers/*.py`) | no | they still produce full artifacts; only egress changes |

## Reflection notes

<written by the human at review time>
