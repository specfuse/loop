# LEARNINGS

Durable, reusable rules distilled from every gate's retrospective. The `lessons` work
unit appends here; planning reads here before detailing any new feature. This is the
feedback loop that makes each plan better than the last.

Append only. Phrase each entry as a rule that would change how a FUTURE work unit is
written or executed, not a one-off observation. De-duplicate against what is here.
Feature-specific observations stay in that feature's `RETROSPECTIVE.md` and are not
promoted here.

This file is loaded **whole** into every planning session, so it must stay bounded.
The `lessons` step and `/learnings-suggest` ADD entries; `/learnings-curate` is the
compaction counterpart — it merges duplicates, retires superseded entries into
`LEARNINGS-archive.md`, and promotes broadly-applicable rules into
`.specfuse/rules/*.md`. Run it when this file grows large enough to dilute signal.

## Format

```
- [FEAT-2026-0001/G1] Implementation WUs must name the module a new route/handler
  lives in; "add it to the router" cost a blocked attempt when no router existed yet.
```

## Entries

<!-- lessons work units append below this line -->

- [meta/first-live-use] Scope a feature's acceptance criteria to the feature's
  own footprint — its slug, the paths it creates or edits, the symbols it
  introduces. Acceptance criteria that grep or scan the WHOLE repo will trip
  on pre-existing, unrelated state and (correctly) cause the agent to emit
  `status: blocked` even when the WU's own work is fine. Example failure mode:
  a "no TODO comments anywhere in the tree" check that fires on legacy code
  the WU never touches. Rule: bound checks to the feature's path prefixes
  (e.g. `src/<slug>/**`) or to files the WU declares in `generated_surfaces` /
  `files_changed`; repo-wide invariants belong in a separate hygiene WU or in
  the repo's `code` gate set, not in a per-feature acceptance criterion.

- [meta/first-live-use] Name what the WU is expected to PRODUCE, not only what
  it must NOT touch. The "Do not touch" section bounds the WU on one side;
  without an equally-explicit "produces" list, an agent can helpfully write
  files that should belong to a later WU (e.g. docs that were T92's job
  showing up in T01's commit) without the verification gates objecting. Rule:
  in addition to the "Do not touch" list, the WU's Acceptance criteria should
  name the specific files/sections the WU is expected to author. A reviewer
  reading the diff should be able to point at every changed file and find it
  in either the WU's produces-list or the gate's verification output.

- [meta/first-live-use] The "hygiene WU" pattern — when a substantive WU
  discovers a pre-existing bug in a path its "Do not touch" rule forbids
  (typical case: shared module, infrastructure config, dependency version),
  the right move is to insert a narrow hygiene WU EARLIER in the gate (or as
  a precursor gate) that fixes only that issue. Not: loosen the blocked WU's
  scope to permit the cross-cutting fix (muddies its boundary). Not: fix it
  manually out-of-loop and pretend the gate ran clean (silent drift between
  the methodology's history and git's). The hygiene WU should have a single,
  obvious acceptance criterion ("module X's attribute Y matches the
  azurerm-3.x name `automatic_channel_upgrade`") and pass on its own
  verification; the original blocked WU then runs after, unmodified.

- [meta/loop-driver-bugs] Driver bookkeeping (frontmatter status flips,
  events.jsonl appends, per-attempt notes) must be committed if it should
  survive across WUs — uncommitted writes are wiped by the inter-attempt
  `git reset --hard`. The fix in commit bcc9bee separates agent-work commits
  (per-WU squash) from bookkeeping commits (`chore(loop): ...`). When
  authoring WUs whose verification commands themselves write to disk,
  remember the agent's working tree is reset between failed attempts —
  scratch files written during a failed attempt won't persist into the next
  attempt's prompt unless the agent explicitly buffers them in the prompt-
  facing failure note that the driver hands to the next attempt.

- [FEAT-LOOP-2026-0003/G1-LESSONS] State the exact expected file count in the
  Do-not-touch section (e.g. "exactly three files: X, Y, Z"). An agent that
  touches one extra file to be helpful does so because the WU did not
  explicitly forbid it — a numeric bound closes that door without ambiguity.
  Both T01 (3 files) and T02 (2 new files) finished in one attempt with no
  scope drift; attribute at least part of that to the explicit count. Rule:
  every WU's Do-not-touch must name specific paths AND state the total count
  of files expected to change, so a reviewer reading the diff has a
  falsifiable scope claim.

- [FEAT-LOOP-2026-0003/G1-LESSONS] When a WU defines a CLI surface or invokes an
  external command that returns structured data, the AC must specify three
  things: (1) the exact fields/keys to request or parse, (2) the output
  field delimiter (tab, space, comma), and (3) how to render an absent or
  None optional field (empty string, `-`, or another sentinel). Omitting
  any of these forces the agent to make a reasonable-but-breaking choice the
  next consumer inherits silently. T02's CLI printed the Python string
  `"None"` for a missing `task_type` because the WU said what to print but
  not how to render absence. A parser expecting an empty field gets the
  literal four-character string instead.

- [FEAT-LOOP-2026-0003/G1-LESSONS] Cut gates along the offline/live boundary:
  a gate whose entire scope can be unit-tested without external systems
  (network, live auth, real API) can be verified deterministically and
  atomically by the driver. Live integration belongs in a dedicated later
  gate. The benefit is not just CI speed — it is that the offline gate's
  verification is free of flakiness, reproducible across machines, and
  never blocked by token/quota limits. Rule: when detailing a new gate, ask
  "can every WU in this gate be tested without a network call?" If yes, mark
  it offline-first in the PLAN and keep live-integration WUs out of scope
  for that gate.

- [FEAT-LOOP-2026-0003/G1-LESSONS] Closing-WU numbering conventions (e.g.
  "90+ range so they sort last") must live in a binding rule or the
  `draft-feature` template, not in a PLAN.md comment. A comment in one
  feature's PLAN is invisible to the next feature's author and produces
  inconsistent scaffolding. Rule: any implicit scaffold convention that
  future `draft-feature` runs must reproduce — WU numbering, section
  ordering, required closing sequence — belongs in `.specfuse/rules/` or
  the WU authoring guide, and the linter should enforce it if feasible.

- [FEAT-LOOP-2026-0003/G2-LESSONS] Output volume above ~80k tokens in a single
  WU session is a prospective split signal, not just a retrospective
  warning. T03 produced 95k output tokens (6× the prior max) because it
  combined new script logic, 260 lines of tests requiring intimate
  knowledge of another module's internal data structures, AND a one-line
  cross-gate fix. The WU succeeded in one attempt, but it is not the safe
  default for WUs of similar density. Rule: when a WU spec includes (a)
  two or more new files totalling 400+ lines AND (b) a test suite that
  must replicate another module's internal schemas or protocol shapes to
  write correct stubs, split at the logic/test-coverage seam: a script WU
  lands first, a test-coverage WU (T0N-test) runs after it. The split
  point is justified by coupling — tests that depend on the script's
  internals cannot be authored before the script exists anyway.

- [FEAT-LOOP-2026-0003/G2-LESSONS] When a WU's acceptance criteria include a
  linter integration ("tool X exits 0 on the produced artifact"), the spec
  must also include a companion failure-mode AC: "tool X exits non-zero on
  a known-bad version of that artifact." Without an explicit failure-mode
  AC, an agent will implement and test the happy path only; the rejection
  direction tests only the linter's own correctness, not the integration
  from this WU's output. Rule: for every AC of the form "lint_plan / ruff
  / mypy exits 0 on artifact Y," add a sibling AC naming a specific
  malformed variant and asserting a non-zero exit. T03's `TestMalformedBody`
  test class was added via a pre-arm review catch, not from the original
  spec — it would not have been written without that catch.

- [FEAT-LOOP-2026-0003/G2-LESSONS] Automated code gates (tests, ruff, bandit,
  coverage --fail-under) pass trivially for prose and markdown artifacts.
  A WU whose only output is a SKILL.md, a doc file, or a template receives
  a structurally vacuous "pass" from the driver — no test runs, no linter
  fires, nothing falsifiable executes. Rule: for WUs producing purely prose
  artifacts, the Verification section must declare one of: (a) a structural
  linter that checks required sections/keys (e.g. `grep -c "^## Method"
  SKILL.md`), or (b) "human review at PR" as the explicit verification
  gate with a checklist of what the reviewer must confirm. Letting code
  gates stand in for prose quality produces a false-positive "pass" signal
  that the driver cannot distinguish from a real verification.

- [FEAT-LOOP-2026-0003/G2-LESSONS] The hygiene WU pattern
  ([meta/first-live-use]) covers *surprise* cross-cutting fixes discovered
  during a WU's execution. It does NOT apply to cross-module changes the
  WU author already anticipated: if a change to a gate-N module is listed
  in the WU's own AC 0 before dispatch, that change belongs bundled into
  the substantive WU — creating a hygiene WU for it adds unnecessary gate
  complexity. The distinction is: surprise-during-grind → hygiene WU;
  planned-and-listed-in-ACs → bundle and document in the commit message.
  T03 widened `gh_features.list_features` (planned, in AC 0) correctly as
  a bundle; the commit message explicitly called out both concerns. Rule:
  before inserting a hygiene WU, check whether the cross-cutting change was
  already in the dispatched WU's ACs. If it was, the hygiene WU is the
  wrong tool — strengthen the commit message instead.

- [FEAT-LOOP-2026-0003/G2-LESSONS] Scaffold-generated WU bodies (from
  `adopt_feature.py`, `draft-feature`, or any template emitter) are
  structural scaffolding, not actionable specs. The `_closing_wu()` helper
  in T03's adopt script generates closing WUs with generic ACs ("The
  artifact for this unit exists and is substantive") and generic escalation
  triggers. These satisfy the linter's five-section structural check but
  are not dispatchable without human refinement. Rule: any WU whose body
  was generated by a scaffold tool must be reviewed and its ACs rewritten
  to be specific and falsifiable before the driver dispatches it. The
  plan-next WU (Opus model) is the natural checkpoint for this review —
  G2-PLAN's scope should include a pass over every scaffold-generated WU
  body in the gate it details.

- [FEAT-LOOP-2026-0003/G3-LESSONS] When a WU's acceptance criteria name values
  that live in an external system — label names, API field names, event
  schema keys, shared protocol constants — those values must be verified
  against the authoritative documentation in that external system before
  the gate is armed. Inventing plausible values from the feature's internal
  conventions is a silent correctness risk: the value looks right to the
  author, satisfies the WU's AC, and only fails at smoke time. T06's label
  scheme (`loop:in-progress`/`loop:complete`) was invented by G2-PLAN; the
  correct scheme (`state:in-progress`/`state:done`) came from reading the
  orchestrator's `naming-convention.md §5.1` and `labels.md` at gate-3
  arming time. Rule: for every WU AC that references an external system's
  vocabulary, add a pre-arm check line to the WU spec: "verify [value]
  against [authoritative source] before locking this AC." The gate review
  document is the right place to list these open verifications; the gate is
  not armed until every item is checked.

- [FEAT-LOOP-2026-0003/G3-LESSONS] The two-case linter test pattern from
  [FEAT-LOOP-2026-0003/G2-LESSONS] ("exits 0 on valid artifact, exits non-zero
  on malformed artifact") is incomplete when an adapter embeds content from
  an external surface verbatim. A third case is required: the external
  surface's format variant may be structurally valid by that surface's own
  convention but use a syntax the local linter does not accept (e.g., ATX
  headings `## Context` vs the loop's bold-preamble `**Context.**`). Gate 3
  surfaced this exactly: `adopt_feature.py` embedded `#287`'s body verbatim;
  `lint_plan.py` rejected it not because sections were absent but because
  ATX-heading detection was not implemented. Rule: when a WU spec writes an
  adapter that embeds external-source content, add a third linter test
  fixture that represents the external surface's actual heading/formatting
  convention (verified against a real example from that surface). If the
  linter rejects this fixture, that is a pre-dispatch blocking finding — the
  linter must be widened before the adapter is dispatchable, not after.

- [FEAT-LOOP-2026-0003/G3-LESSONS] WUs that mutate state in an external
  production system (live GitHub issues, deployed infrastructure, databases
  with real data) are a categorically different class from automated WUs —
  not because their output is hard to machine-verify (the G2-LESSONS
  prose-artifact problem), but because the mutation itself is irreversible at
  execution time and cannot be safely delegated to the driver's subprocess
  loop. Rule: when a gate plan includes a live-mutation WU, designate it
  out-of-loop in the WU spec before the gate is armed. The WU spec must
  include: (1) an explicit pre-condition checklist stating what to verify
  before running, (2) a cleanup/restore acceptance criterion confirming the
  external system was returned to its pre-smoke state, (3) a smoke journal
  filename as the mandatory output artifact, and (4) `artifact-changed` as
  the driver-side verification proxy. The gate plan's arming note should
  document the human-operated designation so reviewers understand why no
  driver events exist for this WU.

- [FEAT-LOOP-2026-0003/G3-LESSONS/multi-gate] Plan-next WUs (Opus) produce
  forward-design drafts from the prior gate's artifacts alone — they cannot
  read other repositories or external documentation. This creates a
  systematic blind spot: all values that name cross-repo contracts (label
  namespaces, API field names, event schemas, shared protocol constants)
  will be invented from first principles rather than verified. The
  inventions are not random; they are plausible, internally consistent, and
  wrong in precisely the way a well-reasoned guess is wrong. Gate 3
  confirmed: G2-PLAN named the label-scheme uncertainty in GATE-03-REVIEW.md
  Flagged 2 and prescribed the verification path; the human checked before
  arming and found the correct scheme. The process works when the review
  document is explicit and the human acts on it. Rule: every gate review
  document produced by a plan-next WU must include a "Cross-repo contracts"
  section listing each value the plan invented alongside the authoritative
  source the human must read before arming. The gate is not armed until
  every item in that section is checked and its entry updated with the
  verified value.

- [FEAT-LOOP-2026-0003/G4-LESSONS] When a terminal-case plan-next WU evaluates
  branch-B (extend with an escalation gate) vs opening a new feature, three
  tests must all pass before gate extension is chosen: (1) **Scope** — the
  fix fits in hours of work, not a feature's worth; a single WU completing
  in minutes is well within the threshold. (2) **Contiguous proof** — the
  smoke evidence, the artifact under fix, and the proposed fix all live on
  the active branch already; a new feature would re-discover the same
  evidence from scratch. (3) **Disciplined trigger** — the escalation fired
  on live, concrete evidence (a specific, reproducible failure against a real
  artifact), not on speculative risk. If all three pass, extend with a gate.
  If any fails — scope grows to weeks, evidence requires a fresh branch, or
  the finding is theoretical — open a new feature instead. Appending gates
  on weak evidence or large scope corrodes the "feature ends" contract and
  trains future plan-next WUs to treat gate extension as a low-cost default.
  T08 closed gate 4 in 2m54s at 7,826 output tokens; the entire fix was
  one regex + three test cases. That scope is the bar.

- [FEAT-LOOP-2026-0003/G4-LESSONS] A gate's substantive WU count should match
  its actual scope, not be inflated to match a prior gate's shape. Gate 4
  closed the roadmap goal with one substantive WU — the smallest in the
  feature — plus the standard four-WU closing sequence. No extra WUs were
  added for structural symmetry with gate 3's three-WU split. The four-WU
  closing sequence (RETRO → LESSONS → DOCS → PLAN) is fixed scaffolding and
  applies at every gate regardless of size; what varies is the gate's
  substantive WU list. Rule: when sizing a gate — especially an escalation
  gate appended at a terminal case — let the work drive the WU count. A
  single-WU gate on a genuinely bounded fix is correct methodology, not an
  indication the gate was rushed or under-designed.

- [FEAT-LOOP-2026-0004/G1-LESSONS] Tools that perform tree-global git mutations
  must enforce concurrency at the working-tree level, not at a logical-unit
  or feature-id level. A pidfile is insufficient for the SIGKILL case: the
  pid-holding process is dead, the file remains, and the next launch either
  stalls or skips the check. `flock(2)` (Python: `fcntl.flock(fd, LOCK_EX |
  LOCK_NB)`) is the correct primitive — the kernel releases the advisory lock
  automatically on process exit, including SIGKILL, with no cleanup step.
  Rule: when a WU adds concurrency protection to any subprocess-heavy driver,
  specify `flock` + a `.lock` file tracked in `.gitignore` as the locking
  primitive; explicitly rule out pidfiles in the WU spec and explain the
  SIGKILL rationale so the agent does not substitute a pidfile as a "simpler"
  alternative.

- [FEAT-LOOP-2026-0004/G1-LESSONS] When a Python function must hold a POSIX
  advisory lock for its entire execution lifetime, assign the file descriptor
  to a named local variable in that function's stack frame and never close or
  release it explicitly. Do NOT use `with` / a context manager (closes the fd
  on `__exit__`), and do NOT assign to `_` (may trigger GC and premature
  release). The kernel releases the flock on process exit — including SIGKILL
  — making `atexit` hooks and `try/finally` unnecessary. Rule: a WU spec that
  requires a "held for process lifetime" lock must state this fd-lifetime
  constraint explicitly; without it, an agent familiar with Python
  context-manager idioms will wrap the acquire in `with`, silently releasing
  the lock at the end of the block.

- [FEAT-LOOP-2026-0004/G1-LESSONS] When a bootstrap or `init.sh` script must
  append a single line to a file (`.gitignore`, config, `.env.example`)
  idempotently, use `grep -qxF "$line" "$file" || echo "$line" >> "$file"`.
  The `-x` flag (full-line match) prevents a shorter prefix of the line from
  satisfying the check; the `-F` flag (literal string, no regex) prevents
  special characters in the line from producing false positives. Re-running
  the script in either INIT or UPGRADE mode leaves the file untouched when
  the line is already present. Rule: any WU that authors or modifies an
  `init.sh`-style bootstrap script must use this idiom for line-append
  idempotency; a plain `grep -q` without `-xF` is a latent bug waiting for a
  line whose content is a prefix of another line already in the file.

- [FEAT-LOOP-2026-0004/G1-LESSONS] An escalation trigger is load-bearing only
  when it names the exact structural condition that would fire it — not just
  the outcome ("if this gets complicated, block"). T01's trigger read: "If
  `run()` cannot acquire the lock before a git mutation without a larger
  refactor of its early-setup ordering, block and name the ordering conflict."
  That precision let the agent confirm non-firing explicitly ("the function's
  structure was already compatible") rather than quietly work around the
  constraint. Rule: when authoring a WU that touches an existing function with
  non-trivial call ordering, write the escalation trigger as a falsifiable
  structural claim — name the specific site, the condition, and what a
  violating scenario looks like — so the agent can report "trigger checked,
  did not fire" rather than omitting the check entirely.

- [FEAT-LOOP-2026-0005/G1-LESSONS] Closing-ceremony weight should scale with
  feature size. The four-WU closing sequence (RETRO → LESSONS → DOCS → PLAN)
  is the right default for multi-gate features, where each gate accumulates
  enough state to justify independent retrospective and planning steps. A
  single-gate feature produces a thin closing sequence that costs more in
  ceremony overhead than it yields in structured value. Rule: when a feature
  is scoped to a single gate from the start, use the `close` WU type to
  collapse the closing sequence into one dispatch. This is not a shortcut —
  the `close` WU still requires the full set of closing artifacts
  (RETROSPECTIVE.md, LEARNINGS.md entries, docs/roadmap reconciliation,
  terminal verdict); it eliminates the four-way dispatch overhead, not the
  obligations.

- [FEAT-LOOP-2026-0005/G1-LESSONS] When a WU adds a new named type to a
  validation or dispatch system (a WU type, a gate category, a CLI command),
  the WU's acceptance criteria must explicitly require updating every regex,
  constant, or enum that references the full set of valid names. Missing one
  produces a silent correctness gap: the new type works at execution time but
  fails any validation path that checks names by pattern. T01 added the
  `close` WU type; the agent correctly updated `CORRELATION_ID_RE` to include
  the `CLOSE` segment — but this was inferred, not required by the WU AC.
  Rule: before dispatching a WU that introduces a new named type, enumerate
  all regex/enum/constant sites that list type names explicitly and add each
  as a falsifiable AC (e.g. "CORRELATION_ID_RE includes CLOSE segment").

- [FEAT-LOOP-2026-0005/G1-LESSONS] The two-case linter-guard test pattern
  ([FEAT-LOOP-2026-0003/G2-LESSONS]: accept valid, reject malformed) needs a third
  case when the change modifies a guard that previously accepted an existing
  class of artifacts: a regression test on a pre-existing valid fixture.
  Without it, a conditional branch added to handle the new case can
  accidentally shadow or break the original acceptance path. T01's third test
  (`test_four_wu_closing_sequence_still_passes`) used the live
  `FEAT-LOOP-2026-0001-health-endpoint` fixture and confirmed that four-WU features
  still lint cleanly after the `close` branch was added. Rule: when a WU
  modifies a validation guard that previously accepted a class of inputs, add
  "regression on existing valid fixture" as an explicit AC — name a specific
  existing fixture and assert the linter still exits 0 on it.

- [FEAT-LOOP-2026-0006/G1-CLOSE] When a WU implements new per-attempt instrumentation
  fields in the driver (e.g. `duration_seconds`, a future memory counter), that
  WU's own event record will lack those fields — the driver dispatching the
  implementing WU runs old code, before the commit lands. This bootstrap gap is
  structural and expected: the first WU tracked by the new field is the one
  dispatched after the implementing WU's commit. Rule: WU specs that add new
  driver-owned tracking fields should note the bootstrap gap in the Acceptance
  criteria — specifically which fields will be absent from the implementing WU's
  own `events.jsonl` entry — so a reviewer reading the log doesn't flag the
  absence as a correctness bug.

- [FEAT-LOOP-2026-0007/G1-LESSONS] The `code` gate (`python3 -m unittest discover`)
  passes when no new tests are registered — it cannot detect that required new
  symbols, files, or functions were never written. T04 declared `status: complete`,
  the driver committed only the WU status flip, and verification passed on the
  unchanged codebase because the existing tests made no assertion about the absent
  functions. Rule: any WU that requires new importable symbols must include an
  explicit existence check in its own Verification section — not just "run the
  code gate." The canonical form is `python3 -c "from module import symbol_name"`
  for functions, or `python3 -c "from module import CONSTANT_NAME"` for constants;
  a `grep -c "^def symbol_name"` on the target file is an acceptable alternative
  when the import would trigger side-effects. Without this, an agent can claim
  complete without having written any production code and pass driver verification.

- [FEAT-LOOP-2026-0007/G1-LESSONS] Escalation triggers guard against wrong changes
  but not against absent changes. T04's trigger read "stop if changing
  `dispatch()`'s signature breaks T02 or T03 tests" — a correct wrong-change
  guard. Its mirror was missing: "stop if the required functions are absent from
  your edits." Rule: every implementation WU that requires new named symbols must
  include a completeness escalation trigger alongside any correctness trigger. The
  canonical form is: "If [required_function_name] / [required_file] is absent
  from the files you edited, emit `status: blocked` — do not claim complete." The
  driver's verification cannot substitute for this because it runs gates against
  the post-commit tree; a completeness gap that passes the gates is invisible to
  the driver and only becomes visible at integration time.

- [FEAT-LOOP-2026-0007/G1-LESSONS] When WU N produces a constant, directive, or prose
  artifact that WU N+1 must extend or specialize (e.g., T03 produced the
  `CAVEMAN_DIRECTIVE` body; T04 needed a "softer" variant of it), WU N's spec
  must either specify the content or include a note: "the exact text will be
  inferred by WU N+1 from this WU's output." Without that note, WU N+1's author
  has no spec anchor and the agent must infer the upstream content from the commit
  diff — which is correct in context but makes the dependency invisible to future
  readers. Rule: when a chain of WUs progressively refines a shared artifact,
  document the inheritance relationship explicitly in each WU's Context section so
  the dependency is auditable without reading commit history.

- [FEAT-LOOP-2026-0007/G2-LESSONS] A WU session that bills 0 input/output tokens has
  produced nothing — but the driver currently commits it as `done` because the
  WU frontmatter status flip is the only staged change, and the code gate passes
  on the unchanged codebase. T08H (a hygiene WU with three explicit safeguards)
  repeated T04's exact failure via this path: 0 tokens, 225 s elapsed, status
  flipped to done, no symbols written. Rule: the driver must treat a 0-token WU
  session as a failed attempt, not a completed one. Until the driver enforces
  this, plan-next WUs should add a sentinel AC: "events.jsonl must show
  `input_tokens > 0` for this WU; if it does not, re-dispatch from scratch."

- [FEAT-LOOP-2026-0007/G2-LESSONS] Agent-side safeguards (smoke-import checks in AC,
  completeness escalation triggers) are bypassed when the agent session crashes
  or produces 0 tokens before reaching those checks. T08H carried AC 9 (explicit
  smoke-import check) and two escalation triggers — none fired because the session
  generated no output at all. The G1-LESSONS entries on smoke checks and
  completeness triggers remain necessary; they are not sufficient. Rule: for any
  WU that re-lands symbols that previously failed silently (a hygiene WU),
  include a plan-next note requesting a driver-side pre-dependency-unlock check:
  run the WU's declared smoke-import command from the Verification section before
  advancing the dependency frontier. Agent-side guards catch reasoning failures;
  driver-side checks catch session crashes.

- [FEAT-LOOP-2026-0007/G2-LESSONS] A gate that introduces a new enforcement mechanism
  (budget brake, slot cap, rate limiter) cannot exercise that mechanism against
  itself — the GATE.md for the implementing gate is authored before the code
  lands, and setting a budget against a gate mid-flight is undefined. T07
  introduced `cost_budget_usd` and the brake was never fired in Gate 2 because
  GATE-02.md had no budget field. Rule: when a plan-next WU details a gate whose
  substantive WUs include a new enforcement mechanism, add a note to the gate
  review document: "set `cost_budget_usd` (or equivalent) in GATE-N+1.md before
  arming the next gate to exercise this mechanism for the first time." The
  implementing gate's own GATE.md is intentionally left without a budget; the
  first exercise belongs to the successor.

- [FEAT-LOOP-2026-0008/G1-CLOSE] When a feature's whole purpose is to fix a failure
  mode the methodology itself enables (a hollow pass, a silent no-op, a
  trust-model gap), its close ceremony must run a recursive audit: did the
  guards this feature was built to add actually land, AND are they wired into
  the path they were meant to intercept? Defining the helpers is not enough —
  an unwired helper is a hollow pass with extra steps. Rule: the close WU for
  any methodology-fix feature must include a "Guard-helper existence audit"
  section that runs grep / ls against the named symbols AND a wiring check
  (`grep -n "<helper_name>(" <target_file>` returns a call site in the path the
  feature names, not only the definition). If either check fails, the verdict
  must NOT claim the goal is met and the WU must emit `status: blocked` —
  hollow-passing the close ceremony of an anti-hollow-pass feature is the
  worst-case recursive failure and the methodology must catch it.

- [driver/files_changed-guard] The `files_changed` guard's diff check must
  account for **untracked** files, not just tracked diffs. `git diff
  head_before -- <path>` returns 0 ("no diff") for a freshly-created file
  the agent just wrote, because `git diff` doesn't see untracked files.
  Without the fix, a WU that legitimately creates new deliverables (a new
  `.tf`, `.sh`, `.md`, etc.) spins to `blocked_human` with the message
  "RESULT block declared files_changed paths that show NO diff against
  HEAD before this attempt" — even though the file is present and correct
  on disk. Compounding factor: `git reset --hard head_before` between
  attempts only resets tracked content; the untracked file persists, the
  next attempt re-writes the same bytes, and the false positive recurs.
  Rule: guards that probe "did this attempt actually change X" against a
  git baseline must combine `git diff --quiet` with `git ls-files --others
  --exclude-standard` to catch added-untracked. Symptom seen 4× in
  FEAT-LOOP-2026-0012 (T04, T08, G3-PLAN, T11); fix lives in
  `verify_files_changed`.

- [FEAT-LOOP-2026-0002/G1-CLOSE] Per-WU coverage acceptance criteria must use a
  per-file threshold (`coverage report --include=<path> --fail-under=N`),
  not a TOTAL roll-up. A per-file threshold is falsifiable about the module
  the WU touched: it survives unrelated changes elsewhere in the tree,
  decouples module-level completion from TOTAL drift, and forces the WU
  spec to name the actual surface under test. FEAT-LOOP-2026-0002's four
  per-module WUs (T01 loop.py ≥ 95%, T02 validate-event.py ≥ 90%,
  T03 lint_plan.py ≥ 90%, T04 _miniyaml.py ≥ 90%) each carried its own
  `--include=` AC; the floor-flip WU (T05) then satisfied the TOTAL claim
  as a derived consequence. Rule: when authoring a coverage WU that targets
  a specific module, the AC must read `coverage report --include=<file>
  --fail-under=N`, not `coverage report --fail-under=N`. A TOTAL-only AC
  can be silently satisfied by *other* modules' coverage and tells a
  reviewer nothing about whether the WU's named surface was actually
  exercised.

- [FEAT-LOOP-2026-0002/G1-CLOSE] When raising a project's `--fail-under` coverage
  floor, enumerate every site that asserts the floor and flip them
  atomically in a single WU. Sites typically include
  `.specfuse/verification.yml` (the methodology's `code` gate command),
  `scripts/smoke-test.sh` (the local smoke runner the operator runs before
  push), and any CI-side coverage step (`.github/workflows/ci.yml` if it
  carries an inline `--fail-under` rather than delegating to the others).
  A flip in one without the others produces silent drift where one gate
  enforces the new floor and another still enforces the old; a re-arm that
  changes the test floor without changing the smoke floor (or vice versa)
  lets the gates disagree across attempts. Rule: the floor-flip WU spec
  must list every `--fail-under` site as a falsifiable AC (`grep -n
  "fail-under" <files>` returning `=N` for each), and the close-WU's
  recursive audit must include the same grep so an inconsistent flip
  blocks the close. FEAT-LOOP-2026-0002 T05 flipped both
  `.specfuse/verification.yml` and `scripts/smoke-test.sh` in one commit;
  the close ceremony audited both.

- [FEAT-LOOP-2026-0002/G1-CLOSE] When a WU's AC uses a real existing artifact as
  "regression on valid fixture" evidence, the author must verify the
  artifact's actual contract status against the script under test before
  dispatching — not after. T02's AC 4 originally read "assert
  `validate-event.py` accepts a real event line from FEAT-LOOP-2026-0008's
  events.jsonl"; the agent identified that the orchestrator's schema rejects
  driver-emitted events, and attributed that rejection to the schema's
  `source` enum being the orchestrator protocol.
  The re-arm fix inverted the AC to "rejects this real event" — semantically
  the right boundary evidence, polarity corrected.

  > **Correction [FEAT-LOOP-2026-0060/G1-CLOSE].** The parenthetical attribution
  > above was wrong, and being wrong is what made the gap look intentional
  > for four features. The vendored `specfuse/loop/data/schemas/event.schema.json`
  > in this repository has **no `source` enum at all** — `properties.source`
  > carries exactly `type`, `description`, `pattern`, and its description
  > explicitly names *"the loop's single-repo `driver`"* as a legitimate
  > emitter. The schema anticipated the driver; it merely lacked its
  > vocabulary. The only thing rejecting driver events was the closed 28-entry
  > `event_type` enum. Read as "by design", that misattribution licensed
  > `loop.py`'s own comment to cite the gap as *precedent to follow*, and four
  > more unsanctioned types accumulated before FEAT-LOOP-2026-0060 measured it at
  > 359 of 1043 corpus events (34%). Meta-rule: a lesson that explains **why a
  > tool rejects an artifact** must name the schema construct doing the
  > rejecting and be re-checked against the vendored file before it is cited,
  > because a wrong *reason* attached to a right *observation* is the most
  > durable kind of wrong — the observation keeps confirming it.

  Rule: every AC of the
  form "tool X accepts/rejects existing artifact Y" must include, in the
  WU's Context section, the contract claim that justifies the polarity
  (e.g., "Y's `source` field is in X's enum, therefore X accepts Y"). If
  the author cannot state the justifying contract, the AC is a guess and
  must be verified by running the tool on the artifact at author-time, not
  defer that verification to the agent's first attempt.

- [FEAT-LOOP-2026-0002/G1-CLOSE/driver-incident] Bookkeeping commits the
  driver writes (`commit_bookkeeping` in `loop.py`) must force-add
  through `.gitignore` because some paths the driver intends to commit
  live under user-configured ignore prefixes — specifically
  `.specfuse/<feature>/work/<wu>/attempt-N.md`, persisted by the
  spinning-escalation path for human review while `.gitignore` declares
  `.specfuse/**/work/` as scratch (the rule landed alongside
  FEAT-LOOP-2026-0004's lock-file ignore work). Without `git add -f`,
  `git add` returns exit 1 and the driver crashes with partially-flipped
  state on disk (WU frontmatter + `events.jsonl` append written, no
  commit). Force-add is safe for this function only because its caller
  is always the driver itself and curates the path list to driver-managed
  state; it is NOT a general license to bypass ignore rules elsewhere.
  Surfaced in FEAT-LOOP-2026-0002/T03's first dispatch (3-attempt spin);
  driver fix in commit `17319cb` / cherry-pick `bf2fd16`. Rule: any
  driver helper that commits a curated, driver-owned path list must
  `git add -f` and must NOT be reused for paths that come from the
  agent, RESULT block, or user input.

- [FEAT-LOOP-2026-0014/T01/driver-wipes-uncommitted] The driver's per-attempt
  `git reset --hard head_before` (between failed dispatches) WIPES any
  tracked-file modifications that aren't committed at the moment the
  driver runs, INCLUDING uncommitted edits to driver source
  (`.specfuse/scripts/loop.py`), other features' WU specs, or
  `.specfuse/LEARNINGS.md`. Untracked files survive (because `reset
  --hard` only touches tracked files), but a tracked file modified in
  the working tree and not yet committed disappears on the first WU
  block. Surfaced 2026-06-11 during FEAT-LOOP-2026-0014/T01 cycles: a session
  authored loop.py improvements + a WU rewrite + LEARNINGS appends, did
  not commit, ran the loop on the same feature, and the driver reset
  wiped all three. Rule for operators: BEFORE running `python3
  .specfuse/scripts/loop.py` against an active feature, commit
  EVERYTHING tracked-but-uncommitted under `.specfuse/` (and anywhere
  else you've touched) — or move work to a non-tracked path. Rule for
  driver authors: consider extending the head_before reset to preserve
  files outside the active feature's folder (an allowlist of paths the
  agent is explicitly authorized to touch); current behavior is
  documented as a gotcha until that lands.

- [FEAT-LOOP-2026-0014/T01/gh-claudeP-broken] **CORRECTED 2026-08-03 by
  FEAT-LOOP-2026-0041/G1-CLOSE. The original diagnosis below was wrong at the
  layer it blamed, and the ban it imposed cost two features.** Symptom
  (unchanged, still real): `gh auth status` fails inside a dispatched
  `claude -p` session — "The token in GH_TOKEN is invalid" / "X Failed to
  log in to github.com using token (GH_TOKEN)", and in a later probe
  `tls: failed to verify certificate x509 -26276` — while the same
  `GH_TOKEN` succeeds from the operator's shell.
  **Cause: the command sandbox, not the `gh` binary and not a
  `gh`↔claude-p subprocess interaction.** The original entry ruled the
  sandbox out because the failure persisted under
  `--dangerously-skip-permissions`; that flag governs permission
  *prompts*, not the sandbox, so it was never going to help and its
  not-helping was not evidence. Probed 2026-08-03 with raw-output
  discipline: sandboxed, `gh auth status` → invalid-token and
  `gh issue view` → TLS certificate failure; unsandboxed, both exit 0
  against the real API.
  **A dispatched work unit CAN exercise `gh` — it must run unsandboxed.**
  Evidence: FEAT-LOOP-2026-0041/T04 ran with `unsandboxed: true` and completed
  a full live round-trip on attempt 1 — `✓ Logged in to github.com`, a
  real `gh issue view` returning issue JSON, then create → comment →
  read-back → parse → close against scratch issue #327, with every raw
  `gh` dump quoted in its RESULT and in that feature's `RETROSPECTIVE.md`.
  **Rule for WU authoring (replaces the old ban):** a `gh` acceptance
  criterion IS writable, in a WU that carries `unsandboxed: true` plus its
  `unsandboxed_rationale`. Confine the escape to the single WU that needs
  it and say in the gate document that a second WU wanting the flag is an
  escalation, not a copy-paste. A `gh` call from a WU *without* the flag
  fails with an invalid-token or TLS error that reads like a broken
  feature rather than a sandbox artifact — that misreading is what cost
  FEAT-LOOP-2026-0040 its D-9/D-10/D-11 (deferred to an `OPERATOR-JOURNAL.md`
  never written, close hedged to this day) and what nearly cost
  FEAT-LOOP-2026-0041 the same. The old fallbacks — operator-manual
  post-merge verification, shell-side preflight, `curl` with `$GH_TOKEN`
  — remain available but are no longer the *only* options and should not
  be preferred over an unsandboxed WU when the surface under test is the
  `gh` round-trip itself. The old entry's closing claim that
  `unsandboxed: true` is INSUFFICIENT for this surface is withdrawn: it
  is sufficient, and it is the right lever.

- [FEAT-LOOP-2026-0014/T01/preflight-must-dump-raw] When a preflight or
  diagnostic asks a `claude -p` session to classify the result of an
  external command ("output VALID or INVALID"), the model can emit
  either word without running the command, and the script gets a
  false positive. Rule: every probe that aims to verify an external
  tool's behavior must demand the *raw stdout+stderr* be dumped
  between unforgeable BEGIN/END markers and then grep the dumped
  text for a signature only the real tool emits (e.g. `gh auth
  status` prints `Logged in to github.com` on success; `curl /user`
  prints `"login":` on success). Apply to any future preflight or
  diagnostic skill that consults a `claude -p` session for ground
  truth: never trust agent classification when raw output exists.

- [FEAT-LOOP-2026-0014/T01/unsandboxed-opt-in] The driver supports per-WU
  sandbox-escape via WU frontmatter `unsandboxed: true` +
  `unsandboxed_rationale: "<one-line>"`. The driver REFUSES to
  dispatch if `unsandboxed: true` without rationale (the rationale
  IS the audit signal). The driver emits an `unsandboxed_dispatch`
  event in events.jsonl BEFORE each attempt and prints a `⚠
  UNSANDBOXED dispatch` console line. Implemented in
  `.specfuse/scripts/loop.py::load_wu` (validation) and
  `loop.py::dispatch` (flag injection) and the attempt loop
  (event + console). The `/unblock-wu` skill offers re-arm-
  unsandboxed as an explicit per-WU decision; recovery-time
  escalation only — at planning time, prefer (a) operator-manual
  verification or (b) AC redesign when the trigger surface is a
  CLI's auth round-trip (see gh-claudeP-broken above). Sandbox-
  escape is NOT a substitute for AC redesign when the surface is
  broken upstream.

- [FEAT-LOOP-2026-0013/G1-CLOSE] Test fixtures that combine `subprocess.run`
  (especially `git`) with `tempfile.TemporaryDirectory` on Python 3.12
  race against `shutil.rmtree` on cleanup. Two specific causes, both
  must be addressed together: (1) git's `gc.autoDetach` (default true
  since git 2.0) means any `git commit` / `git gc --auto` background-
  detaches a gc subprocess that outlives the parent and is still
  writing to `.git/objects` when `TemporaryDirectory.cleanup()` fires;
  (2) the index lock and other writers may not have flushed when the
  parent exits. Symptom: `OSError: [Errno 39] Directory not empty:
  '/tmp/.../.git/objects'`, intermittent, timing-dependent — three
  occurrences across different tests in this repo before fix. Rule:
  any test fixture that initializes a temp git repo inside a
  `TemporaryDirectory` MUST (a) pass `-c gc.auto=0` to every `git`
  invocation inside the fixture body (or `git -C <root> config gc.auto
  0` after `git init`), AND (b) run a sync barrier — `subprocess.run(
  ["git", "-C", str(root), "rev-parse", "HEAD"], check=True,
  capture_output=True)` — in a `finally:` block after the `yield`,
  before the `TemporaryDirectory` context exits. Either alone is
  insufficient; both close the race deterministically. Belt-and-
  suspenders `ignore_cleanup_errors=True` is explicitly rejected — it
  hides future leaks and erodes verification-as-oracle.

- [FEAT-LOOP-2026-0013/G1-CLOSE] An oracle of the form
  `unittest -q 2>&1 | tail -1` is fragile when the tests-under-test
  spawn subprocesses whose stdout is forwarded to the parent — that
  subprocess output can arrive AFTER unittest's `OK` / `FAILED`
  summary line, and `tail -1` will quietly start returning chatter
  instead of the verdict. The drift is silent: the oracle's output
  changes shape but the underlying tests are still passing (or
  failing) for the same reasons. T01's AC4 and G1-CLOSE's AC2 both
  used this oracle; both produced one-distinct-line output on this
  close run, but the line was driver chatter from an inner
  integration test, not `OK`. Rule: when an AC's oracle is "are
  N runs of a test suite all clean," prefer an exit-code count
  (`for i in $(seq 1 N); do unittest -q >/dev/null 2>&1; [ $? -eq 0
  ] && pass=$((pass+1)) || fail=$((fail+1)); done; echo "PASS:$pass
  FAIL:$fail"`) over a `tail -1 | sort | uniq -c` pattern. The exit
  code IS the verdict; stdout-tail is a proxy that decouples from the
  verdict the first time a downstream test starts logging. Apply at
  WU author time for any "run-N-times" AC.

- [FEAT-LOOP-2026-0013/G1-CLOSE] **Amends and supersedes v1's gc.auto=0 +
  sync-barrier rule above (entry dated v1, line 618).** Test fixtures
  that combine `subprocess.run` (especially `git`) with
  `tempfile.TemporaryDirectory` on Python 3.12 race against
  `shutil.rmtree` on cleanup. v1's rule (a) gc.auto=0 + (b) sync
  barrier is necessary but proved INSUFFICIENT on Linux ext4 CI
  runners: FEAT-LOOP-2026-0013 v1 shipped with both fixes, passed 50×
  macOS-local, and the SAME `OSError: Directory not empty` race fired
  on Linux runner `27412918877` (PR #9). Linux ext4 surfaces a
  cleanup race that macOS APFS hides. Rule (revised): any test
  fixture that initializes a temp git repo inside a
  `TemporaryDirectory` MUST do all three: (a) pass `-c gc.auto=0` to
  every `git` invocation in the fixture body (or `git -C <root>
  config gc.auto 0` after `git init`); (b) run a sync barrier —
  `subprocess.run(["git", "-C", str(root), "rev-parse", "HEAD"],
  check=True, capture_output=True)` — in a `finally:` block after
  the `yield`, before the `TemporaryDirectory` context exits; (c)
  construct the `TemporaryDirectory` with `ignore_cleanup_errors=True`
  (Python 3.10+) as belt-and-suspenders against Linux-only surfaces
  the gc + sync barrier doesn't cover. The v1 stance that
  `ignore_cleanup_errors=True` "hides future leaks and erodes
  verification-as-oracle" is REVERSED: when the root cause is being
  attacked AT THE SAME TIME (a)+(b), the suppression is
  harm-reduction, not symptom-only. Three together close the race
  deterministically on Linux CI; root-cause AND suppression, not
  either-or.

- [FEAT-LOOP-2026-0013/G1-CLOSE] Oracle environment must match goal
  environment. A `roadmap_goal` of "deterministic on Python 3.12 CI
  runners" cannot be falsified by a 50× macOS-local audit — macOS
  APFS and Linux ext4 differ on whether in-flight directory writes
  race against `rmtree`, and the CI environment is the only place
  the goal's environment lives. v1's close ceremony reported the
  goal met on macOS-local evidence alone; the same fix failed on
  the very next CI run. Rule: when authoring a close-ceremony AC
  whose oracle is "run the failing test N times", the oracle command
  MUST be runnable in (or equivalent to) the environment named by
  `roadmap_goal`. For Linux-CI goals: add a Docker probe
  (`scripts/check-linux-race.sh` shape — Linux image, identical
  `tail` of the suite) and treat the operator-side probe run as the
  load-bearing AC, with macOS-local audit kept only as a necessary-
  but-not-sufficient pre-check. The verdict must explicitly call
  out the operator-side step and the CI run as the FINAL oracle.

- [FEAT-LOOP-2026-0013/G1-CLOSE] Script-parity ≠ environment-parity. A
  pre-push hook (or any locally-runnable script) that REPRODUCES
  CI's commands verbatim does NOT reproduce CI's environment — it
  still runs on the developer's filesystem, kernel, and tempdir
  semantics. A race that is non-deterministic on macOS and
  deterministic on Linux ext4 will not surface in a pre-push hook
  on a Mac no matter how faithfully the hook mirrors the CI YAML.
  Rule: any pre-push gate intended to catch CI-environment-only
  failures (filesystem races, kernel-version-specific syscalls,
  glibc-vs-musl behavior, container runtime semantics) MUST run
  inside a container that matches CI's image. Document the
  distinction at the gate's spec-author time so future amendments
  do not collapse "we run the same commands" with "we run in the
  same environment." Pre-push hooks running on developer machines
  cannot catch races that are deterministic-on-CI; only a
  Docker-probe or equivalent environment-parity gate can.

- [FEAT-LOOP-2026-0013/G1-CLOSE] Centralize-or-enumerate cross-cutting
  fixture patterns BEFORE the first fix-shape is dispatched. When a
  test fixture pattern (an `integration_workspace`, a `_minimal_git_
  repo`, a tempdir-backed harness) is duplicated across multiple test
  files via copy-paste, fixing one site does not generalize — the
  same race / leak / config-gap can fire from any of the other sites
  on the next CI run, in a DIFFERENT test name. FEAT-LOOP-2026-0013's v1
  shipped a fix to `tests/test_driver_integration.py::
  integration_workspace`, passed 50× macOS-local + 50× Linux Docker,
  and the SAME race fired in `tests/test_loop_files_changed_guard.py
  ::integration_workspace` on Linux CI (v2 attempt). The repo has
  FIVE copies of `def integration_workspace()` plus ~50 bare
  `tempfile.TemporaryDirectory()` call sites. Rule: when an
  implementation WU author identifies a fixture-level race or leak,
  the WU spec MUST include a discovery AC: `grep -rn "def
  <fixture_name>" tests/` (or equivalent for the pattern at hand)
  and enumerate every site in the WU spec by file + line number.
  The fix-shape is correct only when applied to every enumerated
  site — typically by centralizing into one shared helper and
  replacing duplicate definitions with imports. Single-site fixes
  on cross-cutting patterns are a structural under-discovery, not a
  bounded scope. Cost of missing this on FEAT-LOOP-2026-0013: two ship-
  and-CI-re-fail cycles + a re-arm cycle = ~$5 in agent costs and
  three days of methodology rounds.

- [FEAT-LOOP-2026-0013/G1-CLOSE; FEAT-LOOP-2026-0040/G2-CLOSE-INTERMEDIATE; FEAT-LOOP-2026-0041/G1-CLOSE/sandbox-git-temp-repo-errors; FEAT-LOOP-2026-0059/G1-CLOSE/signing-agent-in-sandbox]
  **`git commit` exiting 128 inside a throwaway temp repo is host config or the sandbox, not
  a regression — and four separate features each paid to rediscover that.** Signature:
  `error: Couldn't get agent socket?` or `gpg failed to sign the data`, then
  `fatal: failed to write commit object`, exit 128, from a `git commit` inside a
  `TemporaryDirectory` fixture. Cause: `commit.gpgsign = true` with `gpg.format = ssh` is set
  in the operator's GLOBAL config, and the signing agent's unix socket is unreachable from a
  dispatched or sandboxed session. Confirmed both ways — re-running under
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false` passes, and
  the same modules pass unsandboxed. Cost: FEAT-LOOP-2026-0013 burned $4.70 / 2552s across two
  attempts before an operator disabled it locally; three consecutive WUs of FEAT-LOOP-2026-0041
  each re-established it independently; FEAT-LOOP-2026-0040 and FEAT-LOOP-2026-0059 hit it again after
  that entry was written. **This merged entry exists because four tags nobody reads together
  failed to stop the fifth rediscovery.** Rules. (a) A fixture that builds a scratch repo pins
  `commit.gpgsign` and `tag.gpgsign` to false alongside `user.name`/`user.email` —
  `git -C <root> config commit.gpgSign false` right after `git init`. (b) Before recording a
  red gate as a regression, ask whether the failing command reads ambient host config, and
  reproduce the primitive in isolation (`git init` + `git commit` in a temp dir): a
  sandbox- or config-caused failure reproduces there with zero test code involved. (c) When a
  sandboxed suite reports errors whose tracebacks are all `git` subprocess calls against temp
  directories, re-run just those modules unsandboxed and quote that as the evidence rather
  than bisecting the change under test. (d) This is a DIFFERENT failure from the
  `mktemp`/sandbox one — that is the executor lacking a filesystem privilege, this is host
  configuration leaking into a fixture, and they need different fixes. (e) Sibling trap in the
  opposite direction ([FEAT-LOOP-2026-0042/G2-CLOSE/live-tests-fire-when-unsandboxed]): the
  unsandboxed re-run that clears these false reds is also the run where credential-gated live
  tests stop skipping and reach the real external system. The sandbox boundary silently
  changes which tests are meaningful, and a close that re-runs oracles crosses it in both
  directions.

- [FEAT-LOOP-2026-0013/G1-CLOSE] FEAT-LOOP-2026-0008's `files_changed` diff
  guard is recursively validated. During FEAT-LOOP-2026-0013 v3-attempt-3
  attempt-1, the dispatched agent emitted `status: complete` with
  `files_changed: ["tests/_workspace.py", ...]` but did not write
  `tests/_workspace.py` (the new file at the center of the v3 fix).
  The FEAT-LOOP-2026-0008/T02 `verify_files_changed` guard caught the
  unchanged path (`attempt_outcome: files_changed_mismatch` in
  `events.jsonl`), rolled the squash back via
  `git reset --hard head_before`, and re-dispatched. Attempt-2
  wrote the file correctly and completed. Without the guard, the
  driver would have committed only the WU frontmatter status flip,
  `status: done` would have advanced the dependency frontier, and
  the gate would have closed against a missing file. This is the
  same failure mode FEAT-LOOP-2026-0007's T04/T08H/T08 hit before
  FEAT-LOOP-2026-0008 landed; the guard now closes it. Rule (durable,
  observational): the value of driver-side completeness guards is
  proven across multiple feature shipments; agent-side ACs and
  spec-side completeness triggers are necessary but the driver-side
  guard is the load-bearing safety net. Catalog this incident as
  the second live recursive validation of FEAT-LOOP-2026-0008 (after
  FEAT-LOOP-2026-0008's own close ceremony's audit-of-itself); use it
  when justifying analogous driver-side guards on other surfaces
  (e.g. FEAT-LOOP-2026-0012's planned closing-deliverable guard).

- [FEAT-LOOP-2026-0010/G1] Name load-bearing strings once in the
  foundation WU and reference them as exact-match literals in every
  dependent WU. FEAT-LOOP-2026-0010/T01 specified the exact anchor string
  and back-link string for the archive format; T02 and T04 consumed
  those strings without drift, producing byte-reproducible output
  across the dependent chain. The pattern is reliable because it
  eliminates the "reasonable-but-different" synonym a later agent
  would otherwise invent. Rule: for any WU that introduces a string
  that a later WU must match (section headings, anchor IDs, back-link
  templates, CLI flag names), quote the exact target string in the
  foundation WU's Acceptance criteria and repeat it verbatim in each
  dependent WU's Context section — do not leave the dependent WU to
  infer it from the diff.

- [FEAT-LOOP-2026-0010/G1] Interactive skill WUs that ship an `--auto`
  batch mode must state explicitly in their Context section whether
  downstream dogfood WUs in the same gate are expected to
  subprocess-invoke the skill or re-implement its algorithm by direct
  file editing. FEAT-LOOP-2026-0010/T02 shipped the `roadmap-archive`
  skill with `--auto`; T04 re-implemented the algorithm directly (no
  subprocess call) and produced correct output — but the contract was
  implicit. An agent dispatched after T02 with no such note may
  choose either approach; subprocess-invoke and direct-edit produce
  the same result only when the skill has no side-effects on unrelated
  rows (which is a non-trivial property to verify at WU author time).
  Rule: every skill WU that ships a batch mode must include a
  "downstream use" note in Context naming which of the two patterns
  the next WU should follow and why.

- [FEAT-LOOP-2026-0010/G1] A gate-close assertion that event count in
  `events.jsonl` equals the gate's WU count must run before the
  driver marks a gate `passed`. FEAT-LOOP-2026-0010/T02 completed and had
  its WU frontmatter updated correctly, but no `task_started` /
  `task_completed` events were appended; the retro WU (T90) could not
  reconstruct T02's wall-clock span from the log and could only
  estimate cost from WU frontmatter. Missing events are detectable
  only by cross-referencing frontmatter against `events.jsonl` — a
  fragile, retro-only check. Rule: when authoring a gate-plan or
  driver feature, add a gate-close pre-condition: `assert len([e for e
  in events if e["feature_id"] == gate_id]) >= expected_wu_count`
  (or equivalent grep on `events.jsonl`); if the count is short,
  block gate advancement and surface the gap for operator review
  before the gate is marked passed.

- [FEAT-LOOP-2026-0010/G2] For regex-heavy row-mutation WUs — where the
  agent must compute byte-offset or capture-group index arithmetic
  against a match object to locate and rewrite a specific cell — a
  concrete before/after fixture in the WU spec reduces first-attempt
  failure rate. T05 required 2 attempts; the most likely cause was
  off-by-one arithmetic in the Detail-cell update step. Rule: any WU
  spec that requires an agent to (a) match a structured text row via
  regex and (b) mutate a specific field within that row must include
  an exact before/after example showing the raw bytes of the row
  before the mutation and the expected bytes after. "Apply the
  Conventions section's format" is insufficient — show the
  transformation, not just the format.

- [FEAT-LOOP-2026-0010/G2] A helper function that is fully test-validated
  but not yet exercised in production (e.g., T05's idempotency path
  in `auto_archive_feature`) must be flagged explicitly in the
  plan-next WU so the feature-close checklist includes a smoke-test
  at real completion time. Test coverage cannot substitute for
  production exercise when the path depends on the exact byte content
  of files written by other tools (e.g., `commit_bookkeeping`,
  `wrap-feature`). Rule: when a WU's retro notes that a code path was
  tested but not yet production-exercised, the plan-next WU for that
  gate must add a named checklist item: "smoke-test [path/function]
  at feature-close by triggering the production condition and
  confirming the return value matches the test fixture." Omitting this
  step leaves a class of silent failures (wrong byte sentinel,
  column-format mismatch) undetected until the next feature exercises
  the path in production.

- [FEAT-LOOP-2026-0010/G2] When a driver-side helper must replicate the
  logic of an existing skill (e.g., `auto_archive_feature` in
  `loop.py` replicating `roadmap-archive`), the correct implementation
  pattern is to re-implement the algorithm directly in Python, NOT to
  subprocess-invoke the skill file. The pattern was established in T04
  (file-editing WU) and confirmed in T05 (driver hook): subprocess
  invocation is brittle in the driver's execution context (path
  assumptions, working-directory state, no clean stderr capture) while
  direct re-implementation is pure-function, unit-testable, and has no
  external dependencies. This pattern is now a settled decision for
  this codebase. Rule: when authoring a WU that adds a driver-side
  hook replicating skill behavior, state in the Context section: "use
  direct Python re-implementation, not subprocess invocation" and name
  the skill's algorithm steps the re-implementation must match
  verbatim. Do not leave the choice implicit; an agent without this
  note may choose subprocess invocation as the "DRY" option.

- [FEAT-LOOP-2026-0015/G1] The §10 helper-duplication escalation trigger
  must be authored with the target file's specific coupling surfaces in
  mind, not just the obvious symbol names. FEAT-LOOP-2026-0015/T02's §10
  grep checked `CLOSING_SEQUENCE|_CLOSING_TYPES` but omitted
  `CORRELATION_ID_RE` — a separate constant in the same file that
  encodes overlapping knowledge about the closing-type lexicon. The
  omission caused a silent divergence that T03's first attempt surfaced
  as a blocking failure. Rule: before authoring a §10 escalation
  trigger, enumerate every site in the target file that encodes
  overlapping knowledge about the new symbol (type registries, regexes,
  schema constants, enum members, doc examples) and include a grep
  pattern for each. A §10 trigger that only checks the most obvious
  coupling point is incomplete; the correct test is "is there ANY other
  location in the file — or in the files that import it — that must
  mirror this change?"

- [FEAT-LOOP-2026-0015/G1] A WU re-armed after a hygiene-WU resolves its
  blocking condition may silently produce zero file changes on its
  first re-dispatch attempt — even though the hygiene fix is committed
  and the blocking pre-condition is gone. FEAT-LOOP-2026-0015/T03 exited
  `files_changed_mismatch` on the second dispatch's first attempt
  (all four expected paths unchanged) despite T02H having landed. The
  plausible cause is cached tool-call state from the prior blocked
  session, which prevented the re-armed agent from perceiving the
  hygiene changes as "new context requiring action." No driver-level
  mitigation exists as of this writing. Rule: when arming a WU that
  was previously blocked by a missing pre-condition (now resolved via
  a hygiene WU), add a note to the arm-gate review: "first attempt
  may exit `files_changed_mismatch`; if so, re-dispatch unmodified —
  the second attempt will perceive the post-hygiene state correctly."
  Account for this extra dispatch in the WU's planned cost.

- [FEAT-LOOP-2026-0015/G1] `low` effort ($0.50 planned cost) is
  systematically undersized for WUs that touch three or more files
  when any of those files carry documentation coupling (a prose rule
  that must stay consistent with a code constant, a template whose
  prose must agree with a linter, a skill whose examples must reflect
  the current valid-type set). FEAT-LOOP-2026-0015/T03 was classified
  `low` and planned at $0.50; it touched four files (two templates,
  one skill, one test file) and ran $1.53 on its productive dispatch
  alone — 3× plan. T02H was classified `low` and ran $0.98 across two
  attempts against a $0.50 plan, driven by the surrounding regex
  correctness surface and documentation coupling in `correlation-
  ids.md`. Rule: classify a WU as `medium` ($0.80–$1.00 planned cost)
  when it touches three or more files OR when any touched file has
  documentation coupling. Reserve `low` for WUs that touch exactly
  one or two files with no prose-consistency obligation. Pure-additive
  dict extension in a single file (T01's profile: one driver file,
  three dict entries, four tests) is the canonical `low`/`medium`
  boundary case; T01 completed at $0.42 on a $1.00 medium plan,
  suggesting `low` is appropriate there — but only for that pattern.

- [FEAT-LOOP-2026-0015/G1] When a WU modifies a scaffold template (e.g.,
  `PLAN.template.md`, `WU.template.md`), the gate must include a test
  that renders the template (or a representative excerpt) and runs the
  downstream linter against the rendered output. Verifying that the
  template file itself is well-formed is insufficient — the gate's
  oracle must be "lint passes on a PLAN.md produced from this
  template." FEAT-LOOP-2026-0015/T03 introduced
  `tests/test_template_closing_shapes.py` for exactly this: it
  constructs minimal closing-WU sequences from the template shapes and
  asserts `lint_plan.py` accepts them. This extends the existing prose-
  artifact rule ([FEAT-LOOP-2026-0003/G2-LESSONS]) specifically to
  templates: the structural linter that counts required sections must
  run on a RENDERED instance, not on the raw template text (which may
  pass naive section-count checks while producing linter-rejecting
  output when instantiated). Rule: any WU that edits a scaffold
  template file must declare, in its Verification section, the command
  that (a) instantiates the template into a minimal artifact and (b)
  runs the downstream linter on that artifact. A test file exercising
  this path is the preferred form; a Makefile or inline shell command
  is acceptable when a test file is out of scope.

- [FEAT-LOOP-2026-0015/G2-CLOSE] Planned-cost estimation for WUs that touch
  the driver core (`loop.py`) is systematically half the actual cost
  at the current model mix (Sonnet 4.6 + Opus 4.7). Gate 2's five
  substantive WUs ran 106–194% over plan; the gate subtotal ran 147%
  over plan ($14.84 actual vs $6.00 planned). The pattern is
  uniform across all five WUs, not driven by outliers. Rule: when a
  WU is `implementation` type AND touches `.specfuse/scripts/loop.py`
  (or `lint_plan.py`), set the planned-cost floor at:
  `low → $1.50`, `medium → $2.50`, `high → $4.00`. Use the existing
  `low/medium/high` effort taxonomy but with these driver-core
  floors. Outside `loop.py` / `lint_plan.py`, the prior floors
  ([FEAT-LOOP-2026-0015/G1]) still apply. Two-gate evidence (Gate 1 +68%,
  Gate 2 +147%) — this is no longer noise.

- [FEAT-LOOP-2026-0015/G2-CLOSE] Type-keyed assertion tables
  (`dict[str, list[Callable]]`) are the right shape for a guard whose
  required deliverables differ by WU subtype. T07 landed
  `CLOSING_ASSERTIONS_BY_TYPE` with three keys (`close`,
  `close-intermediate`, `plan-next`), each carrying a per-subtype
  assertion list (5/3/2 respectively). The shape lets a new subtype be
  added without touching existing entries — additive-only — and lets
  each assertion be tested in isolation. Compare to a single-callable
  guard (`assert_closing_deliverables` as one giant if-chain): the
  if-chain forces shared early-return logic and makes per-subtype
  testing harder. Rule: when a driver guard must enforce
  context-dependent deliverables (different per WU type, per gate,
  per language), prefer a type-keyed dispatch table over inline
  branching. Each table entry is a unit-testable assertion; the
  dispatcher is a one-line `assertions = TABLE.get(wu.type, [])`
  lookup.

- [FEAT-LOOP-2026-0015/G2-CLOSE] Lint surfaces introduced into a
  populated codebase should default to WARN (not ERROR) until a
  backfill sweep runs against existing artifacts. T05's `oracle_env`
  lint surface defaults to WARN because every WU authored before
  this feature pre-dates the field; an ERROR-only default would have
  spuriously blocked every legacy feature on its first re-lint. T08
  applied the same WARN-first stance to `planned_cost_usd`. Rule:
  when adding a new required field via lint, the rollout shape is
  (1) WARN-only for one feature cycle to confirm the field is being
  set in new authoring, (2) backfill sweep across legacy artifacts
  (single hygiene WU), (3) WARN → ERROR flip in a follow-on feature.
  Skipping step 1 and going ERROR-on-first-ship is a known
  spurious-block pattern.

- [FEAT-LOOP-2026-0015/G2-CLOSE] When a planning artifact (PLAN.md's
  `## Planned-cost table`) and a per-unit frontmatter field
  (`WU.frontmatter.planned_cost_usd`) carry overlapping numeric
  knowledge, the two go stale the moment one is revised without the
  other. T08's WU frontmatter says `planned_cost_usd: 0.80` while
  PLAN.md's table row says `0.50` — both refer to the same WU.
  Neither is wrong; the WU was upgraded from `low` to `medium` after
  the table was drafted, and the table didn't track. Rule: designate
  ONE source as authoritative and have the other read from it. For
  this codebase the per-WU frontmatter is authoritative (set at draft
  time, revisable per-WU during planning); PLAN.md's table should be
  generated from the frontmatter or carry a stale-warning comment.
  Until the generation lands, treat WU frontmatter as the value the
  cost-analysis section quotes, with a footnote on any discrepancy.

- [FEAT-LOOP-2026-0015/G2-CLOSE] The recursive-dogfood close ceremony
  pattern from [FEAT-LOOP-2026-0008/G1-CLOSE] is now validated on a
  multi-gate feature whose terminal close is the FIRST production
  exercise of the new contract it shipped. This WU (G2-CLOSE) used
  `type: close` (new), wrote `verdict: met` (new field), produced a
  `## Cost analysis` section (new assertion target), and was
  exercised by T07's guard (new code) against its own commit. All six
  AC7 recursive grep checks passed. The pattern works: a methodology
  feature whose terminal close uses the methodology's own new shape
  is the load-bearing test that the contract is sound. Rule
  (reinforcing [FEAT-LOOP-2026-0008/G1-CLOSE]): any future feature whose
  scope is "ship a new close-ceremony contract" MUST close its own
  terminal gate using that contract. Falling back to the previous
  contract "to be safe" invalidates the feature's central claim.

## FEAT-LOOP-2026-0017/G1-CLOSE — close-WU hollow-pass surfaces compound

- **Verify-gate cannot catch impl-WU hollow-pass on its own.**
  Sonnet 4.6 hollow-passed FEAT-LOOP-2026-0017/T01 three times by
  modifying only the WU frontmatter; tests passed because they
  ran against unchanged code. The existence-check discipline
  (authoring-work-units §9) caught it ONLY at the next close-WU
  layer. Rule: any implementation WU that declares
  `produces_driver_helper: <symbol>` should have a driver-side
  post-impl existence guard, not only a close-WU existence
  check. Until then, escalate driver-wiring impl-WUs to Opus
  4.7 by default — Sonnet's hollow-pass rate on this shape is
  high.

- **`assert_closing_deliverables` diff-only-touches-wu bypass
  was a silent hollow-pass loophole.** Added "for test fixture
  convenience" but no test actually depended on it. Real
  close-WU runs could pass with zero substantive output (only
  the driver's bookkeeping write in the squash diff). Removed
  in commit `6084a89` with regression test
  `test_close_fails_when_diff_only_touches_wu_file`. Rule:
  every "skip-assertions-on-trivial-diff" shortcut in the
  driver is a hollow-pass loophole until proven otherwise; any
  future addition needs an existing test that depends on it
  AND a paired test asserting it doesn't bypass real runs.

- **Methodology-level guard contracts must be cross-checked at
  feature plan time.** FEAT-LOOP-2026-0015 added T06 (driver owns
  roadmap flip — close WU MUST NOT touch roadmap.md) and T07
  (close-deliverable guard REQUIRES docs/ or roadmap.md in
  squash) in the same feature. They contradict each other.
  Lint did not catch this. The first feature to actually
  exercise the post-T06 close-contract (FEAT-LOOP-2026-0017)
  surfaced it. Rule: when a feature adds or changes a guard
  contract, the planning phase must include a "does any other
  guard contract this contradicts?" review step — ideally
  enforced by lint.

- **Operator's global git config can silently break tempdir-git
  tests across the whole repo.** Global `commit.gpgsign=true`
  with SSH signing → tempdir subprocesses fail `git commit -m
  init` with exit 128 because ssh-agent isn't reachable. Two
  test files (`test_loop_files_changed_guard.py`,
  `test_loop_orchestration.py`) had `_init_git` helpers that
  omitted the `git config commit.gpgSign false` pattern used by
  `tests/_workspace.py:36` and others. Reproduced on `main`.
  Fixed in commit `36cd193`. Rule: every tempdir-git test
  helper MUST run `git config commit.gpgSign false` after `git
  init`. Worth a lint check on tempdir-git patterns in tests.

- **The driver's `commit_bookkeeping` step is itself subject to
  the same signing flake.** During FEAT-LOOP-2026-0017/T01 cycle 2,
  after the spinning-escalation, the driver tried to commit
  the blocked-status marker and crashed with the same exit 128
  signing failure — losing the audit trail commit. Rule: every
  driver `git commit` call site is a hidden subprocess-signing
  failure mode; the driver should detect signing is enabled and
  warn (or set `commit.gpgsign=false` for its own commits).

- **Opus 4.7 has a verdict-flip blind-spot for close-WUs.**
  Three consecutive attempts of FEAT-LOOP-2026-0017/G1-CLOSE
  produced the bulky deliverables (RETROSPECTIVE.md, LEARNINGS
  append) every time but consistently failed to flip the
  one-line `verdict: not_set` frontmatter field, even with
  explicit retry feedback ("verdict 'not_set' absent or not in
  VERDICT_VALUES"). Likely cause: WU-body's "set verdict ONLY
  when X AND Y AND Z confirmed" caution overrides the terse
  retry signal; model stays neutral rather than commit.
  Workaround: operator finishes manually. Rule (provisional,
  needs deep-analysis): close-WU bodies should not
  over-condition the verdict-flip directive; consider promoting
  verdict-flip to a separate single-instruction step OR
  auto-deriving verdict from the RETROSPECTIVE.md's
  "Feature-arc verdict" section content. Tagged for
  deep-analysis session.

- **Uncommitted re-arm edits get reset.** Operator's first
  re-arm of T01 (status: blocked_human → pending) was not
  committed; the driver's `reset_preserving_events` on the
  next failed attempt wiped the re-arm via `git reset --hard
  head_before`. Cost: a full dispatch cycle that reproduced
  the original hollow-pass state. Rule: every operator-side
  re-arm via `/unblock-wu` (or manual frontmatter edit) MUST
  commit before re-dispatch. Worth building into the
  `/unblock-wu` skill as a mandatory step.

- **Full-feature cost can run 10× over plan when dogfood
  surfaces compound bugs.** FEAT-LOOP-2026-0017 planned cost $3.20;
  actual $39.37 (12.3× overrun). All overspend on cycles where
  agent worked correctly but verify-gates failed for reasons
  outside WU stated scope (pre-existing repo bugs surfaced by
  the new feature's surface). Rule: planning-phase cost
  estimates should include a "first-of-its-kind dogfood
  multiplier" (typical 5-15×) when the feature introduces a new
  contract no prior feature has exercised end-to-end.

- **[FEAT-LOOP-2026-0018/G1-CLOSE-INTERMEDIATE] Effort-band pricing is
  blind to spec density and history-as-fixture reads.** Gate 1
  overran +132% ($4.10 plan → $9.51 actual) across three WUs
  whose plans used the standard effort-band defaults
  (`implementation/high` → $1.50–1.80, `implementation/medium`
  → $0.80). T02 (tests) shipped 15 named test classes + 12
  lint-clean synthetic fixture directories on a single attempt
  for $4.18 — 92k output tokens, 2.79× plan. T03 (CLI +
  calibration) read 4 historical feature folders as fixtures
  in a single attempt — 5.3M cache-read tokens, 3.09× plan.
  T01's retry cost on a small-delta cycle was nearly equal to
  its first attempt (~$1.29 vs $1.56) because cache-reload on
  re-dispatch dominates the bill, so "attempt-2 << attempt-1"
  cost models are wrong. Rule: when planning a WU, raise the
  effort-band default by the spec-density inputs the band does
  not see — count named test classes / fixture directories /
  history-folder reads in the AC body and add a per-unit
  surcharge (rough heuristic: +$0.10 per named test class above
  5, +$0.10 per lint-clean fixture directory, +$0.20 per
  historical-feature-folder read). Treat re-dispatch cost as
  full-cycle cost, not delta cost, when budgeting attempts.

- **[FEAT-LOOP-2026-0018/G2-CLOSE-INTERMEDIATE] Effort bands do not see
  wiring-site count; price multi-site driver-wiring per site.**
  Gate 2's three driver-wiring WUs split clean on the site axis:
  T05 wired ONE new site backed by T04's already-paid-for
  scaffolding and came in at 1.21× plan (`xhigh` $2.20). T04
  wired one site PLUS the FEAT-LOOP-2026-0017 ordering invariant
  (stub-retro before `fire_terminal_flips`; post-flip
  `assert_terminal_flips_fired` must hold) and came in at 1.64×
  plan ($4.10). T06 was priced as `medium` ($0.80) but actually
  hooked into BOTH wiring sites T04 and T05 introduced, added a
  PLAN.md frontmatter field, defined precedence ordering between
  the CLI flag and the frontmatter, and shipped tests for each —
  same single-site-pricing-of-multi-site-work shape as gate 1's
  T02 (a 2.86× miss). Reproducible signal: count the distinct
  call-sites or files the WU's AC actually mutates; an
  `implementation/medium` band that touches ≥ 2 distinct wiring
  sites belongs at `high` with a per-extra-site surcharge
  (rough heuristic: +$0.40 per additional wiring site beyond the
  first, +$0.30 per orchestration-invariant the WU must preserve).
  Re-using a sibling WU's scaffolding (T05 ← T04) is the cheap
  case; introducing or coordinating sites is the expensive case.
  Rule: when an AC body names ≥ 2 file paths the WU must mutate,
  or ≥ 2 already-shipped helpers the WU must call into, raise
  the band; effort alone will price single-site work.

- **[FEAT-LOOP-2026-0018/G2-CLOSE-INTERMEDIATE] Driver-wiring
  implementation WUs default to 2 attempts in practice; budget
  accordingly.** Every substantive gate-2 WU (T04, T05, T06)
  needed exactly 2 attempts. None escalated to `blocked_human`;
  none replanned. The first attempt commonly lands code that
  fails an AC-level verifier — symbol-existence check (AC8 in
  driver-wiring WUs), an integration test, or a post-pass
  invariant guard — and the re-dispatch lands clean. Combined
  with the gate-1 finding that re-dispatch cost is full-cycle
  cost (not delta cost), this means an honest cost plan for
  driver-wiring WUs should assume 2× the single-attempt cost,
  not 1× plus a small retry margin. Rule: when authoring a WU
  whose AC includes a symbol-existence guard (`produces_driver_
  helper`) or a multi-site integration assertion, set
  `planned_cost_usd` to 1.5–2× the single-attempt estimate;
  prefer over-budgeting on the planning line to under-budgeting
  and learning it from a 1.6× post-hoc ratio.

- **[FEAT-LOOP-2026-0018/G3-CLOSE] A predicate that scores planner output
  is itself the planner-quality oracle once shipped — run it against the
  feature it shipped in at close ceremony.** FEAT-LOOP-2026-0018 shipped
  `gate_eval.py` (deterministic on-plan / off-plan predicate against
  per-gate cost ratios, hard-overrun ceiling, plan-next overrun, and
  gate-budget exceedance). At G3-CLOSE, running `gate_eval.py backtest
  FEAT-LOOP-2026-0018` against this feature itself returned `G01 auto=False`
  + `G02 auto=False` + `G03 auto=True` — every verdict matched the
  retrospective evidence the human had already written: gates 1 and 2
  documented multi-WU effort-band misclassifications + plan-next
  overruns + budget exceedances; gate 3 came in clean (single-attempt
  per WU, 0.81× plan substantive, well under raised budget). The
  predicate refused its own development gates and accepted its own
  dogfood gate, self-consistent. This is more than a sanity check: it
  promotes the predicate from "thing the close ceremony runs" to "thing
  the close ceremony USES as its planner-quality verdict." Rule: any
  feature that ships a verifier scoring planner output (cost-ratio gate,
  schema lint, drift detector, prediction calibration) must include a
  recursive self-evaluation in its close ceremony — run the verifier
  against the FEATURE'S OWN per-gate evidence and paste the verbatim
  output into the retrospective. When verdicts agree with the human-
  written narrative, that 'self-consistent' note is the
  load-bearing audit signal future planners read at draft-feature
  time. When verdicts disagree, the disagreement itself is the
  feature's first real escaped-bug evidence — promote it to a
  blocking lesson before shipping the next feature.

- **[FEAT-LOOP-2026-0018/G3-CLOSE] A hygiene WU authored mid-gate to fix a
  bug surfaced by that same gate's evidence will, by its own cost,
  often push the gate over the predicate's auto-close criteria —
  pre-commit to whether the gate's predicate verdict is read pre-
  hygiene or post-hygiene.** FEAT-LOOP-2026-0018's gate 3 originally
  evaluated `auto=True` against T07–T10 ($2.34 substantive, well
  under $8.00 budget). G3-CLOSE's first attempt diagnosed a wiring
  bug at `loop.py:2310` (terminal auto-close branch post-loop
  instead of in-loop pre-dispatch); the operator armed hygiene WU
  T11H to relocate the call site. T11H landed structurally clean
  but cost $3.65 against $0.80 planned (4.56×), pushing gate-3
  substantive to $8.40 — over the $8.00 budget AND tripping
  per-WU hard-overrun (criterion 4). The same gate, same data
  shape, same predicate, returned `auto=False` on the re-evaluation.
  Rule: when a gate-N close ceremony surfaces a hygiene WU that
  will land inside gate N, decide explicitly which predicate
  verdict is load-bearing — the PRE-hygiene verdict (the gate's
  outcome BEFORE the fix was needed; load-bearing for what the
  shipped feature actually achieved) or the POST-hygiene verdict
  (the gate's outcome AFTER the fix landed; load-bearing for
  the next planner reading the calibration history). Both are
  legitimate but they answer different questions; the
  retrospective must paste BOTH backtest outputs so the audit
  trail is unambiguous, and the verdict frontmatter must cite
  which one it anchors to. Corollary: hygiene WU `planned_cost_usd`
  must be priced generously, especially when the hygiene WU
  carries an invariant-shaped acceptance criterion (here,
  pre-dispatch ordering) — the hygiene WU's own cost is what
  determines whether the gate's recursive-dogfood verdict
  agrees with itself across the fix boundary.

- [FEAT-LOOP-2026-0016/G1-CLOSE-INTERMEDIATE] Closing-deliverable WUs
  whose acceptance criteria check "is this new file in the diff?"
  must combine `git diff --name-only HEAD` with
  `git ls-files --others --exclude-standard`. `git diff` alone
  omits untracked files, so the AC fails spuriously on the very
  file the WU just created. T03's AC7e shipped with the broken
  single-command form and blocked correctly on first attempt; the
  agent diagnosed it with a direct LEARNINGS cite to
  `[driver/files_changed-guard]`. The same broken pattern existed
  in this WU's AC6 and was fixed pre-emptively (commit 3f77530).
  Generalizing rule: every closing-deliverable WU spec that
  produces a NEW file at the feature-folder root must use the
  combined `{ git diff --name-only HEAD; git ls-files --others
  --exclude-standard; }` form in its existence-check AC.
  Promoting to authoring-work-units §X (closing-deliverable AC
  patterns) is a candidate gate-3 docs task.

- [FEAT-LOOP-2026-0016/G1-CLOSE-INTERMEDIATE] Standardized event
  payload contracts deserve a single emission helper, and the
  feature spec that introduces the contract carries a structural
  bootstrap gap that the retrospective must call out by name.
  T01 introduced `emit_attempt_outcome(...)` and migrated four
  legacy emission sites + added three new ones in one attempt;
  the spec's §10 helper-duplication pre-flight grep caught zero
  collisions, validating the "one helper, all sites" pattern.
  But because the driver runs the OLD code while dispatching the
  WU that ships the NEW code, T01's own events.jsonl lines lack
  the new payload fields — the first WU whose events carry the
  full v1 payload is T03 (the NEXT WU after T01 lands). Rule:
  any feature whose gate 1 ships an event-payload contract
  extension must (a) name the bootstrap gap explicitly in the
  WU spec ("this WU's own events lack the new fields, by
  design"), and (b) reconcile post-hoc in the retrospective by
  pointing to the first WU whose events carry the new shape.
  This pattern was first documented in `[FEAT-LOOP-2026-0006/G1-CLOSE]`
  and is now confirmed across two features — promote to a
  drafting-time checklist item.

- [FEAT-LOOP-2026-0016/G3-CLOSE] A driver helper that buckets
  attempt-level events into gates by parsing the
  `correlation_id` suffix must resolve **both** substantive-WU
  IDs (`TNN`) and closing-WU IDs (`G<n>-…`). T07's
  `summarize_attempt_failure_classes(feature_dir, gate_n=N)`
  delegates to `_gate_number_from_wu_id`, which currently
  matches only `G<n>-…` segments — substantive-WU IDs return
  `None` and are silently filtered out when `gate_n` is set.
  Observed at gate-3 close: T08 had one non-passing
  `attempt_outcome` (sandbox block, correctly diagnosed), the
  helper returned the `(no non-passing attempts in scope)`
  sentinel for `gate_n=3`, the close-guard
  `assert_failure_class_breakdown_when_failures_present`
  passed via the sentinel route, and the recursive-dogfood
  retrospective surfaced the gap. Rule: any helper that takes
  a `gate_n` parameter and resolves it from a `correlation_id`
  must load the gate-WU membership from `PLAN.md`'s
  `gates[].work_units[].id` graph (the authoritative source —
  the same shape that `WU-90-gate-N-close.md` AC10c's
  existence check derives). Corollary: the close-guard tied
  to such a helper is only as load-bearing as the helper's
  bucketing fidelity — when planning a helper-backed guard,
  invariant-test the bucketing against a fixture mixing
  substantive-WU and closing-WU events, not just one or the
  other.

- [FEAT-LOOP-2026-0016/G3-CLOSE] Skill-adding WUs that need to
  create discovery surfaces under `.claude/skills/` cannot
  use a dispatched session to make the symlink, even with
  `unsandboxed: true` on the WU. Claude Code's sandbox lists
  `.claude/skills` under `denyWithinAllow`, which is a deny
  rule inside an allow scope — it survives `unsandboxed: true`.
  Observed at T08's first attempt: agent correctly diagnosed
  the boundary and emitted `status: blocked`; operator created
  the symlink manually from the main Claude Code session
  (which carries different sandbox permissions) and re-armed.
  Rule: skill-adding WU specs must split the work into
  (a) agent-side authoring of `.specfuse/skills/<name>/SKILL.md`
  and (b) operator-side symlink creation at
  `.claude/skills/<name>` — call out the split explicitly in
  the WU spec so the agent does not waste an attempt
  rediscovering the sandbox boundary. Equivalently, the WU
  spec can mark the symlink as a pre-dispatch operator
  prerequisite (analogous to how some test-fixture WUs
  pre-stage data).

- [FEAT-LOOP-2026-0016/G3-CLOSE] Data-layer-first-then-consumers
  feature shape paid off cleanly in this feature's three-gate
  arc. Gate 1 shipped the contract surface (T01 emission +
  T02 frontmatter + T03 tests) in 3 substantive WUs / 3
  attempts / one spec-defect re-arm; gate 2 shipped three
  consumers (T04 / T05 / T06) in 3 substantive WUs / 3
  attempts / **zero** re-arms; gate 3 shipped the close-
  ceremony helper + skill + docs (T07 / T08 / T09) in 3
  substantive WUs / 4 attempts / one sandbox-boundary re-arm.
  Total feature substantive spend $9.04 against $13.20
  planned (-32% under plan). Rule: when a feature's
  `roadmap_goal` describes a contract + ≥ 2 consumers,
  default to a 3-gate arc with the contract isolated in gate
  1, consumer wiring in gate 2, and close-ceremony / skills /
  docs in gate 3 — the alternative ("mix data + consumers in
  one gate to ship faster") sacrifices the bootstrap-gap
  discipline that lets the data-layer's own retrospective be
  reviewed before consumers commit to its shape. Document this
  shape in the next `authoring-work-units` revision as the
  default for contract-shaped features.

- [FEAT-LOOP-2026-0020/history-scrub/three-surfaces] `git filter-repo
  --replace-text` scrubs ONLY file contents (blobs). It does NOT
  touch commit messages or file paths/names. A scrub that runs only
  `--replace-text` looks done (working tree clean) but leaks persist
  in commit-message bodies and any filename that embeds a private
  token. Live evidence: first scrub left 35 message residuals + a
  `SMOKE-INIT-2026-0001-F06.md` filename. Rule: scrub all three
  surfaces in one pass — `--replace-text` + `--replace-message`
  (same mapping file) + `--path-rename` (or `--path … --invert-paths`
  to delete) — and VERIFY each surface separately (a single
  `git log --all -p | grep` blurs which surface still leaks).
  Reusable harness lives at
  `.specfuse/features/FEAT-LOOP-2026-0020-public-readiness-prep/history-scrub/scrub-history.sh`
  (gitignored; `--verify-only` audits read-only).

- [FEAT-LOOP-2026-0020/history-scrub/scope-vs-fixtures] `filter-repo
  --replace-text` rewrites HEAD's blobs too, so a too-broad mapping
  silently edits live SOURCE and TEST FIXTURES. Live evidence:
  blanket-redacting `INIT-2026-0001` — which is the scaffold's own
  canonical orchestrated correlation-ID sample (in
  `.specfuse/rules/correlation-ids.md` + 4 test suites), not an
  org-identifying string — broke 19 tests in one shot. Rules: (1)
  redact only genuinely-private tokens; a shared/sample identifier
  that also names a private instance is NOT automatically a leak —
  classify it. (2) Correct order is redact-working-tree-FIRST (fix
  any tests in lockstep, commit, suite green), THEN history-scrub —
  because once HEAD already matches the redacted form, `--replace-text`
  only rewrites OLD commits and the working tree + tests stay green.
  (3) Always run the test suite immediately after any history rewrite;
  blob substitution can break code with zero error output. Recovery
  path that worked: restore from the PRE-scrub bundle (the first one,
  pre-pass-1 — not an intermediate), re-scope, re-run.

- [FEAT-LOOP-2026-0020/G1-CLOSE-INTERMEDIATE] Do NOT fold an out-of-loop-only
  audit surface into the same gate as in-loop-verifiable ones. An audit/
  remediation WU whose surface the dispatched agent cannot reach at all
  (e.g. the GitHub issue/PR surface — `gh` returns auth errors inside
  `claude -p`, the documented `gh`↔claude-p bug) produces ZERO in-loop
  evidence: both the audit and the fix run in the operator's session. Mixed
  with deferred-but-post-state-verified surfaces (secrets, working-tree
  refs, license headers — loop scans, operator fixes, loop re-scans), it
  inflates the gate's `## What the loop did NOT verify` count past the
  >2 sizing threshold. Rule: when authoring an audit gate, give any
  surface the agent cannot reach its OWN gate, OR mark the WU
  `designated-out-of-loop` at plan time with an operator-journal artifact
  as the verification proxy. Keeps the in-loop gate's deferred list ≤2 and
  stops "deferred but verified post-state" being conflated with "the loop
  never had eyes on this."

- [FEAT-LOOP-2026-0020/G1-CLOSE-INTERMEDIATE] A close-intermediate WU that is
  DISPATCHED (not auto-closed) must carry a hedged `verdict:` in its
  frontmatter, even though the gate is non-terminal. `lint_plan.py`'s
  verdict-exempt set for close-type WUs omits `in_progress`/`in_review`,
  and the driver flips status→`in_progress` at dispatch, so plan-lint
  (the `plannext` gate set) FAILS mid-dispatch on a verdict-less close
  WU — even when AC text says "no terminal verdict." The driver has no
  `close-intermediate` terminal-flip branch (only `close` is read for
  `verdict_permits_terminal_flips`), so a non-`met` value (`met_locally`/
  `partially_met`) satisfies the lint while triggering nothing. Rule:
  author close-intermediate WUs to WRITE a hedged verdict reflecting the
  honest gate state; reserve `met`/`verdict:`-absence semantics for the
  auto-close path, which bypasses the in_progress lint window. (Fix the
  lint exempt-set to include in_progress/in_review only as a separate,
  deliberate WU — do not weaken a gate from inside a close session.)

- [FEAT-LOOP-2026-0020/G2/hollow-pass-presence-gates] The driver enforces the
  `code` gate set (test suite) but does NOT machine-run the per-WU
  file/symbol-presence checks written in WU bodies. Two gate-2 WUs passed
  `done` with deliverables absent: T12 created SECURITY.md but not the
  bundled CODE_OF_CONDUCT.md (its own `test -s CODE_OF_CONDUCT.md` gate was
  never run); T16 touched ZERO files (no hook, no CI gate) yet passed, at
  $1.48 cost. The FEAT-LOOP-2026-0008/0015 hollow-pass guards did not catch
  zero-deliverable or partial-bundle passes. Rules: (1) a WU's body
  presence/symbol checks must be promoted to machine-enforced gates the
  driver actually runs before accepting `complete` — filed as a loop bug.
  (2) Until then, run `/gate-status` before any gate close and spot-check
  that each `done` WU's named deliverable files exist on disk; `done` is
  not evidence of a deliverable. (3) A bundled WU (N files in one WU) is a
  hollow-pass amplifier — prefer one deliverable per WU, or assert every
  bundled file in a single machine gate.

- [FEAT-LOOP-2026-0020/G2/out-of-loop-completion] When the loop cannot reliably
  produce + verify a deliverable (here: hollow passes the driver won't
  catch; a `gh`/`claude -p` auth surface; a CLI the prior WU never shipped),
  completing out-of-loop with REAL re-run verification beats re-dispatching
  the same WU body — a re-dispatch bets on the same gap. Acceptable for the
  loop's own repo; record it explicitly: set `completed_out_of_loop: true` +
  `completed_note` on the WU, and log it in the retrospective's "What the
  loop did NOT verify". Four WUs finished this way across FEAT-LOOP-2026-0020
  (gate-1 T04; gate-2 T12/T16/T18 + the T15 CLI gap).

- [FEAT-LOOP-2026-0020/G2/policy-text-content-filter] Generating standard
  policy/community text inline (Contributor Covenant 2.1, whose
  unacceptable-behavior list enumerates harassment/abuse terms) can trip the
  model OUTPUT content-filter and hard-block the turn ("Output blocked by
  content filtering policy"). Fix: do not generate such text inline — fetch
  it from its canonical source (raw.githubusercontent.com is allowlisted)
  and post-process in shell so the body never passes through model output.
  Applies to any vendored license/policy/CoC boilerplate.

- [FEAT-LOOP-2026-0020/G2/leak-guard-surface-asymmetry] A leak detector needs
  DIFFERENT scopes per caller. Structural regexes (user-path / email /
  private-host) are right on a DIFF (a newly-introduced path is suspicious)
  but false-positive as an absolute repo gate (doc placeholders like
  `/Users/<user>/`, the detector's own test fixtures, config addresses like
  git@github.com). So: pre-commit (`--staged`) runs the full structural +
  denylist + secrets scan on the diff; the CI gate (`--all`) runs only the
  high-confidence checks (gitignored literal denylist + gitleaks secrets).
  Verified: `--all` exits 0 on the clean tree; `--staged` blocks a planted
  path. Generalize: heuristic regexes belong on diffs, not whole-tree gates.

## FEAT-LOOP-2026-0022/G1-CLOSE — deliverable presence is now machine-enforced

- [FEAT-LOOP-2026-0022/G1-CLOSE] The advisory→enforced promotion that
  [FEAT-LOOP-2026-0020/G2/hollow-pass-presence-gates] filed as a loop bug is
  shipped. Three independent driver-side guards now sit in the
  parse→squash→advance pipeline: `WorkUnit.produces` (parsed field +
  advisory lint WARN), `assert_declared_deliverables` (each `produces:`
  path must exist + be non-empty before `complete` is accepted, else
  `deliverable_missing`), and `assert_implementation_touched_files` (an
  `implementation` WU touching zero deliverable files records
  `no_deliverable_files` and blocks). This closes the two shapes the
  no-code-written guard ([FEAT-LOOP-2026-0008/G1-CLOSE]) left open:
  zero-deliverable (T16) and partial-bundle (T12). Rule: a body-level
  `test -s` presence check is advisory and worthless on its own — the
  only presence check that runs is the one the driver runs. Promote
  named-file deliverables to `produces:` so they are enforced, not
  attested.

- [FEAT-LOOP-2026-0022/G1-CLOSE] Recursive-dogfood close validated a third
  time (after [FEAT-LOOP-2026-0008/G1-CLOSE], [FEAT-LOOP-2026-0015/G2-CLOSE]): a
  feature whose purpose is to ship hollow-pass guards must audit that
  its OWN three WUs did not hollow-pass the guards they add. Live
  recursive validation here went past existence — the close ran
  `test_deliverable_presence_gate` (10) and `test_empty_files_escalation`
  (6) and confirmed both the BLOCK path (`deliverable_missing` /
  `no_deliverable_files` fire and escalate to `blocked_human` after
  MAX_ATTEMPTS) and the clean path (a satisfied deliverable does NOT
  block). Existence + green tests + asserted block-outcomes is the
  three-layer audit; existence alone would have missed a guard that
  parses but never fires.

## FEAT-LOOP-2026-0023/G1-CLOSE — seam bugs need an integration layer; terminal flips need ONE owner

- [FEAT-LOOP-2026-0023/G1-CLOSE] Three driver bugs (#47 row-only archive
  anchor, #48 `ensure_feature_branch` raw traceback, #49 auto-close
  leaves `PLAN.md status: active`) were one class: **seam bugs at
  handoffs between subsystems, none catchable by unit tests because unit
  tests stub the handoffs.** They only execute at real feature
  boundaries — rare events the first true autonomous runs finally
  exercised. Rule: when a bug lives in the gap between two subsystems,
  the durable fix is not another unit test on either side — it is an
  end-to-end integration test that stubs ONLY the agent boundary and
  drives the real driver through the whole lifecycle (draft → pick →
  loop → terminal close on BOTH paths → archive). `test_lifecycle_integration.py`
  is that layer; it would have caught all three. This is the
  driver-side analogue of the deliverable-presence layering in
  [FEAT-LOOP-2026-0022/G1-CLOSE] and the no-code-written guard in
  [FEAT-LOOP-2026-0008/G1-CLOSE]: each closes a CLASS by adding the layer
  that runs at the real boundary, not by patching one instance.

- [FEAT-LOOP-2026-0023/G1-CLOSE] Terminal-state flips must have exactly ONE
  driver-side owner called identically by every close path. #49 existed
  because two paths diverged: the dispatched-close path relied on the
  close WU's *agent* to flip `PLAN.md`, while the agent-less auto-close
  path ran no agent and `fire_terminal_flips` never touched PLAN. Fix
  (T01): fold the PLAN flip into `fire_terminal_flips` alongside the
  gate/roadmap/archive flips, gated on `verdict_permits_terminal_flips`,
  reading the verdict from disk (not in-memory `wu.verdict`, which the
  auto-close path leaves None). Corollary, now enforced in the
  `draft-feature` and `authoring-work-units` skills: do NOT add a "flip
  PLAN.md to done" acceptance criterion to a terminal `close` WU — the
  agent flip is redundant and re-opens the divergence. Recursive-dogfood
  close validated a fourth time: this feature's own close audited that
  its three WUs did not hollow-pass — single `fire_terminal_flips`
  definition, no competing PLAN-status writer, all three guard tests
  present and green (14 tests OK).

## FEAT-LOOP-2026-0024/G2-CLOSE — a leak-guard feature can poison its own loop bookkeeping

- [FEAT-LOOP-2026-0024/G2-CLOSE] A leak-scan pre-commit hook scanning the loop's OWN
  bookkeeping diff will flag structural-hit strings the driver itself recorded
  into `events.jsonl`. During this feature, `G1-PLAN` attempt 1 died with
  `squash_commit_failed`: the pre-commit `leak-scan` hook rejected the
  bookkeeping squash on `email: 'git@github.com'` — a config address the driver
  had embedded in a `failure_excerpt` it wrote into `events.jsonl` when T02's
  attempt 1 failed. The leak-guard feature thus poisoned its own loop
  bookkeeping, costing a full re-attempt (+$3.23). This is the
  `[FEAT-LOOP-2026-0020/G2/leak-guard-surface-asymmetry]` insight one level up the
  stack: that entry says heuristic structural regexes belong on *diffs*, not
  whole-tree gates, because diffs of doc/config/fixture content carry benign
  hits (`git@github.com`, `/Users/<user>/`); here the *diff being committed is
  the driver's own event log*, whose `failure_excerpt` field faithfully captures
  whatever the failing gate printed — including a structural hit. Rule: any
  bookkeeping commit a driver makes to a leak-scanned tree must be exempt from
  the structural pre-commit scan over driver-owned state (`events.jsonl`,
  attempt notes), OR the driver must redact structural-hit patterns from
  `failure_excerpt` before persisting them. The CI `--all` gate already excludes
  structural regexes for exactly this false-positive class; the pre-commit hook
  over bookkeeping needs the same carve-out. Fixed driver-side in commit
  `02db0af` ("stop bookkeeping-commit crash on leak-scan self-poison");
  cataloged here so future leak-guard / log-recording features expect the
  self-poison and do not re-pay the re-attempt.

- [FEAT-LOOP-2026-0024/G2-CLOSE] When a feature's headline acceptance can only run in
  an external execution environment (a live GitHub Action firing on a real
  issue/PR event), split the deliverable at the unit-testable seam and ship the
  oracle as operator-deferred — do NOT manufacture in-loop confidence with
  `act`/Docker emulation. Gate 2 shipped the behavioral runner
  (`leak_scan_content.py`, fully unit-tested over fixture event JSON) separately
  from its thin Action wrapper (`leak-scan-content.yml`), so the close honestly
  reports `partially_met`: surface built + seam verified in-loop, live trigger
  operator-confirmed post-merge. This is the
  `[FEAT-LOOP-2026-0020/G2/out-of-loop-completion]` and
  `[FEAT-LOOP-2026-0014/T01/gh-claudeP-broken]` precedents applied at design time
  rather than discovered at block time. Rule: for any WU whose true oracle is an
  external-environment trigger, (a) carve out a pure, importable runner that
  carries the behavioral test, (b) mark the live trigger operator-deferred in the
  PLAN's oracle section and the close WU's `## What the loop did NOT verify`, and
  (c) set the close verdict to `partially_met`/`met_locally` so the driver holds
  the terminal flips until the operator confirms — never `met` on an unconfirmed
  live oracle.

- [FEAT-LOOP-2026-0019/G1] A feature that migrates the verification harness the driver
  itself runs to gate work (the test loader, `verification.yml` gate set, packaging
  of the driver code) cannot be decomposed into separately-gated loop WUs: each WU's
  exit oracle is the very surface being migrated, so no WU can pass alone and the
  driver thrashes (here: one T02 attempt burned ~$5.63 / 49 min on
  `ModuleNotFoundError: No module named 'specfuse'` before abandonment). Author such
  "harness migration" features as a SINGLE atomic change, or complete them
  interactively; do not split package-extraction + shim + test/coverage migration
  into three dispatched WUs gated by the half-migrated harness. Tell at draft time:
  if a WU edits `verification.yml`, the test loader, or how the driver's own code is
  imported, its sibling WUs share a broken oracle until all land together.

- [FEAT-LOOP-2026-0028/G2] A feature gate whose work AND verification live in a SIBLING repo
  (here: the umbrella `specfuse` CLI in specfuse/specfuse, calling the driver's
  scaffold API) cannot be loop-dispatched — the driver runs in this repo and its cwd,
  git, and verification all target it. Draft such a gate's WUs as interactive specs
  (flag them cross-repo in Context), execute them by hand in the sibling repo, and have
  the terminal close record the real oracle result (tests run THERE) under "what the
  loop did NOT verify" with the sibling commit as evidence. Tell at draft time: if a
  WU's `produces:` paths or its test command live outside this repo, it is a cross-repo
  interactive WU, not a dispatchable one.

- [FEAT-LOOP-2026-0027/G3] A WU that adds interactive `input()`/TTY-consent code, or that
  reads operator home-dir data, has two recurring failure modes the loop must defend:
  (1) its tests MUST mock `sys.stdin.isatty` + `builtins.input` (an unmocked prompt
  fails or — pre-fix — hangs the verify gate); (2) committed fixtures MUST be synthetic
  (no real home paths/identifiers), or the leak-scan rejects the squash and the captured
  finding self-poisons events.jsonl. The driver now hardens both: verify() runs gates
  with `stdin=DEVNULL` (input-reading gates EOF-fail fast, not hang) + a process-group
  kill on timeout (genuine hangs actually return). Tell at draft time: any WU touching
  `input()`/`isatty` or `~/.claude`-style reads needs an explicit "mock TTY + synthetic
  fixtures" acceptance criterion.

- [bugs #71/#74] The per-attempt `git reset --hard head_before` destroys ANY uncommitted
  `.specfuse/features/<active>/` state — and two real flows leave state uncommitted by
  design: `draft-feature` writes the whole folder UNTRACKED (#71), and `arm-gate` writes
  tracked-but-uncommitted status flips + AC revisions (#74). The old pre-flight dirty
  check caught only tracked modifications, so an all-untracked folder slipped through, got
  swept into the first squash (now tracked), then was deleted by the next failed attempt's
  reset — crashing the subsequent frontmatter write with a bare FileNotFoundError. The
  driver now pre-flights both: `require_feature_folder_committed` (untracked) +
  `require_feature_folder_unmodified` (tracked-uncommitted, excluding PLAN.md/events.jsonl/
  work/), each a hard-stop before `ensure_feature_branch`. Operator rule: commit the
  feature folder AND any arm-gate edits before running the loop — a committed folder is in
  `head_before` and survives every reset. Tell at authoring time: any state a skill writes
  but does not commit is one failed attempt away from being erased.

- [bugs #75/#76] A leak-scan pre-commit hook rejection is a cascading failure, not a point
  failure: the hook's FINDINGS text QUOTES the offending token; the driver captured that
  into events.jsonl as the attempt note; the next bookkeeping commit re-scanned the log and
  re-tripped on the quoted token (self-poison, #76); and the resulting BookkeepingCommitError
  propagated uncaught out of run() as a raw traceback (#75). Fixes: `redact_leak_findings`
  scrubs the quoted match to `<redacted:sha8>` before capture (keeps audit signal, kills the
  trigger), and run() catches BookkeepingCommitError → graceful halt. General rule: any text
  captured from a rejected-commit stderr into a re-scanned audit surface must be redacted at
  capture, and every commit the driver makes (squash AND bookkeeping) needs a rejection
  handler — the squash path having one is not enough.

- [test-authoring/leak-hygiene] Test files that must embed leak-trigger fixtures (emails,
  `/Users/...` paths, `*.internal` hosts) trip the structural PRE-COMMIT hook
  (`leak_scan --staged`) but PASS the CI `leak-scan` gate (`leak_scan --all` / `scan_repo` is
  structural-free — denylist + gitleaks only). Two rules: (1) for INCIDENTAL fixtures (e.g. a
  tmp-repo `git config user.email`), use an RFC-2606 allowlisted domain — `t@example.com`,
  not `t@test.com` — and the hook passes clean; (2) for tests that genuinely NEED a tripping
  token (e.g. a redaction test's input), commit with `git commit --no-verify` and rely on the
  CI gate — the established `tests/test_leak_scan.py` convention. Tell at authoring time: a WU
  whose tests carry leak fixtures must say which of the two applies, or it spuriously blocks
  on the local hook.

- [process/issue-triage] An open GitHub issue is NOT proof the work is undone. Before drafting
  a feature from one, `git log` for a prior feature that already shipped it: a squash merge
  whose `closes #N` lived only in a feature-BRANCH commit (not the PR body or a default-branch
  commit) does not auto-close the issue. Issue #46 ("issue/PR-body leak guard") sat open while
  FEAT-LOOP-2026-0024 had shipped the Action + runner + docs the same day — its headline acceptance
  was also intentionally left as an operator post-merge live-oracle step. Rule: triage
  open→(read merge history + the feature that names the issue) before assuming a fresh feature
  is warranted; the fix may be "verify the deferred oracle and close," not "build it again."

- [FEAT-LOOP-2026-0029/G1-CLOSE] A WU that authors a parser/consumer must have its input
  artifact's existence verified at draft time — not the format, the *existence*.
  FEAT-LOOP-2026-0029/T01 was drafted to parse a `specfuse upgrade` "health report" string
  format that is implemented NOWHERE in the repo (described only in prose in
  `feature-conversion/SKILL.md`). The agent correctly blocked on attempt 1 rather than
  invent a grammar, but the block cost a dispatch (~$0.71) that a draft-time check would
  have avoided; the WU was re-scoped to a Python data-structure contract
  (`{"feature","ok","detail"}`) consuming `lint_plan.py`'s already-implemented per-feature
  exit code instead. Rule: before dispatching any WU whose acceptance criteria parse,
  consume, or extend an artifact produced by another tool, `grep`/`ls` for that artifact
  in the repo. If it does not exist, the WU's contract must be a code-level data structure
  against an in-repo signal, NOT a parse of a not-yet-emitted string. "The format is
  described in prose in a sibling skill" is not "the format exists."

- [FEAT-LOOP-2026-0029/G1-CLOSE] Sandbox `mktemp -d` denial (`Operation not permitted`) is an
  environment limit that presents as a test failure and will consume the entire 3-attempt
  spinning budget if the WU spec doesn't pre-empt it. FEAT-LOOP-2026-0029/T01's tmp-repo fixture
  for `collect_reports` spun 3 failed attempts on `mktemp: mkdtemp failed on /var/folders/...:
  Operation not permitted` before a re-arm found a working tmp-dir strategy — none of it a
  logic bug. Rule: any WU whose tests build a temp git repo or scratch dir MUST use the
  repo's established `tempfile.TemporaryDirectory` / `$TMPDIR` fixture pattern and the WU
  spec should name the sandbox tmp-dir constraint explicitly, so the agent doesn't
  rediscover the denial under the spinning budget. Pairs with the FEAT-LOOP-2026-0013 tmp-repo
  fixture rules (gc.auto=0 + sync barrier + ignore_cleanup_errors).

- [FEAT-LOOP-2026-0029/G1-CLOSE] Scope a wiring/registration WU's acceptance criteria to the
  artifact's actual *delivery model*, or it will block on an unrelated, out-of-scope defect
  in a different delivery path. FEAT-LOOP-2026-0029/T03 (register a skill) blocked on attempt 1
  because an AC drove the agent into a `scaffold.py` skill-deploy defect (`init()`/
  `upgrade_specfuse()` deploy no skills for anyone) — but Specfuse skills ship via the Claude
  Code **plugin**, not the pip scaffold, so that defect was never on this WU's path. The
  agent correctly escalated instead of weakening the regression; the fix was to re-scope the
  WU (commit da81c27) to the plugin skill-delivery model (real dir in `.specfuse/skills/<name>/`
  + forward `.claude/skills/<name>` discovery symlink). Rule: a WU that wires/registers an
  artifact must name in its Context which delivery mechanism ships it (plugin vs pip scaffold
  vs generator) and bound its ACs to that mechanism's surfaces only; an AC that reaches into
  a sibling delivery path's internals is a mis-scope that will block or force a driver-internals
  edit.

- [FEAT-LOOP-2026-0031/G1-CLOSE] *(operator-authored — the gate auto-closed, so no close session
  ran to write this; see the companion lesson below.)* An injected-runner seam that only
  **some** calls route through gives tests false confidence. `gh_backend.py`'s
  `on_feature_complete` took a `runner=` injection and had a `runner=stub_runner` test suite
  (`tests/test_gh_backend.py`) — but its `gh pr view` idempotency probe called
  `subprocess.run` **directly**, so the stub intercepted `gh pr create` while the probe
  escaped to the real binary. Every existing test passed; the probe was simply never
  exercised. Found by *reading* the module while drafting FEAT-LOOP-2026-0031/T03, not by any
  test — a bypassed seam is invisible to the suite that assumes it. The fix widened
  `_default_runner(args, check=True)` to return the completed process, so the probe inspects
  `.returncode` without raising while side-effecting callers keep raise-on-failure
  (commit ed44c62). Rule: when a module takes a runner/client injection for testability, an
  audit that **every** external call goes through it is part of the seam's contract — grep
  the module for the raw call (`subprocess.run`, `requests.`, the SDK entrypoint) and assert
  zero direct hits. A partial seam is worse than none: it reads as covered.

- [FEAT-LOOP-2026-0031/G1-CLOSE] Auto-close silently voids a close WU's `produces:` contract and
  every acceptance criterion in its body — the deliverable-presence gate (FEAT-LOOP-2026-0022)
  cannot fire on a WU that is never dispatched. FEAT-LOOP-2026-0031's `G1-CLOSE` declared
  `produces: [RETROSPECTIVE.md, .specfuse/LEARNINGS.md]` and carried explicit AC bullets for
  a `## Cost analysis` section, a `## What the loop did NOT verify` list (pre-populated with
  two known deferred `gh` oracles), and four candidate lessons. The gate stayed on-plan, so
  `evaluate_auto_close` fired (`predicate=v1, reasons=[], auto=True`): the WU closed
  `verdict: met` with `attempts: 0`, a 10-line stub retrospective was written, and
  `LEARNINGS.md` received **zero** entries. Nothing failed; the ceremony simply never ran,
  and the feature's only record of its deferred-verification gaps was the operator's session.
  This is §6 ceremony proportionality working as designed — but the design's cost is
  invisible at authoring time, because a carefully-written close WU looks like a contract and
  is actually a conditional. Rule: when drafting a feature whose close WU carries deliverables
  that matter **independently of reflection quality** (a deferred-verification list, a
  cross-repo handoff note, a security caveat), do not rely on the close WU to produce them —
  either put them in a substantive WU that always dispatches, or plan to write them by hand
  after an auto-close. Corollary for reviewers: `auto_close: true` + `attempts: 0` on a close
  WU means its body was never executed; read the WU's ACs as *unfulfilled*, not as evidence.

- [FEAT-LOOP-2026-0032/G2-CLOSE] A gate-1 deferral that names a *later gate* as its verification
  venue is not closed just because that gate ships — the later gate has to actually exercise
  the deferred path. Gate 1 deferred T02's real-Windows timeout `taskkill` branch to "gate 2's
  gate execution." Gate 2's CI oracle (T08) does run a real gate command through Git-Bash on
  `windows-latest`, but that command **passes** (`… && echo GATE_OK`); nothing drives a gate to
  timeout, so the `CREATE_NEW_PROCESS_GROUP` + `taskkill` branch stayed unexercised. The
  deferral read as "gate 2 will close it," gate 2 closed the *happy path*, and the kill path
  silently rode into the close as still-open — caught only because WU-92 AC3 forced folding the
  gate-1 deferrals back in and asking "resolved?". Rule: when deferring an AC to a future gate,
  the deferral must name the **specific WU/oracle** that will exercise it (here: a CI leg that
  drives a gate to timeout and asserts the kill), not just the gate; and the future gate's close
  must verify each inherited deferral was *actually* exercised, not merely that the gate shipped.
  A deferral pointed at a gate is a promise the gate can silently break.

- [FEAT-LOOP-2026-0032/T08] A CI-oracle WU whose real exit condition is a `windows-latest` (or any
  cross-OS) PR job is `done` in-loop the moment its `@skipUnless(sys.platform=="win32")` test is
  collected-and-skipped on the Linux sandbox and the wiring lints — which proves the wiring and
  the skip, NOT that the gate ran green on the target OS. Combined with `[FEAT-LOOP-2026-0024/G2-CLOSE]`:
  such a feature's close must report `partially_met`/`met_locally` (never `met`) until the operator
  confirms the real-runner job is green, so `verdict_permits_terminal_flips` holds the terminal
  `PLAN status → done` flip. Tell at draft time: any WU whose oracle is a CI leg on an OS the loop
  sandbox is not, ships its real proof PR-deferred — enumerate it in the close's `## What the loop
  did NOT verify` and hedge the verdict.

- [FEAT-LOOP-2026-0036] Pin a linter/formatter's RULESET explicitly (`[tool.ruff.lint] select`),
  not just its version. A bare ruff config inherits ruff's *implicit default* `select`; ruff
  0.16 broadened that default from the classic `E4,E7,E9,F` to a large opinionated set
  (B/SIM/PLW/RUF/I/…), so an unpinned `ruff>=0.6` flagged ~300 findings on code clean for
  months and broke the lint gate on every PR — zero code involved, purely a version bump
  redefining "default." A version pin (`<0.16`) only defers the surprise to the next bump; the
  durable fix is to write the intended ruleset down (`select = ["E4","E7","E9","F"]`) so the
  gate is version-independent. Adopting new rule families then becomes a deliberate choice, not
  an accident of upgrading. Same shape for any tool whose "default" behavior you rely on
  implicitly (formatters, type-checkers, test collectors).

- [FEAT-LOOP-2026-0036/T01] A WU's gate verifies the gate's *tools*, not the WU's *premise*. T01's
  job was "make `ruff check` pass under ruff 0.16," but the `code` gate ran the repo's pinned
  ruff 0.15 (clean by the classic default), so the gate went green while the agent changed
  nothing — a hollow pass that only surfaced when T02 lifted the pin and 0.16's ruleset
  appeared. Two compounding causes: (1) a WU that targets a specific tool *version/ruleset*
  must run its gate under that exact version, or the gate can't enforce the goal; (2) T01
  declared no `produces:`, so the deliverable-presence floor had nothing to assert and the
  empty change slid through — do not wave off the `no produces:` WARN on a change-existing-files
  WU. Also: when a WU blocks, check whether the *plan* was wrong before re-arming — here the
  premise (300 real errors) was itself false, so re-arming would have spun forever.

- [FEAT-LOOP-2026-0037] A lint/type-check **adoption** WU must record the PRE-FIX finding count
  per rule code (`ruff check --statistics --select <codes>` before the fix, quoted in the
  WU), not only the post-fix "reports zero findings". Zero-findings is exactly what a hollow
  pass shows too, and the close cannot reconstruct the delta — the result contract bars close
  sessions from running `git`, so the dirty tree is unreadable from there. Only the WU that
  had the findings in front of it can capture the number; without it the close's "how many
  were fixed" criterion degrades into an unverifiable claim. Same shape for any
  adopt-a-stricter-tool WU (new mypy strictness, new bandit codes, a raised coverage floor):
  capture the before-number at the moment it still exists.

- [FEAT-LOOP-2026-0037/T01] `PLW1510` (`subprocess.run` without an explicit `check=`) on a SHARED
  runner helper wants a `check: bool = True` **parameter**, not a hardcoded literal. When one
  helper serves both probing callers (which must inspect `.returncode` without raising) and
  side-effecting callers (which want the raise), `check=True` breaks the probes and
  `check=False` re-hides exactly the silent-failure class the rule exists to surface. The
  per-site decision rule that scales: `check=False` only where the code already reads
  `.returncode` (handling visible at the call site), `check=True` everywhere else, and a
  parameter where one helper does both.

- [FEAT-LOOP-2026-0037/T02] `BLE001` has a linter-satisfying escape hatch that leaves the swallow
  intact: `# noqa: BLE001` plus a reason comment turns the gate green without binding or
  logging the exception. A WU whose criterion reads "narrow the catch, OR bind-and-log where
  a catch-all is intentional" silently permits a third path it never named — and an
  intentional top-level driver guard is precisely where that `noqa` is most tempting. Assert
  the property, not the family: "no unbound catch-all remains" (or explicitly bless `noqa` +
  reason as policy) so the adoption cannot land green with the swallow untouched.

- [FEAT-LOOP-2026-0051/G1-CLOSE] "Probe the oracle before trusting it as an oracle" generalizes
  well beyond gate sets. The invariant is not about gates; it is about any exit oracle whose
  verdict can change without the repo changing — a dependency audit whose advisory database
  updated, a linter release adding a rule, a compiler bump, a license scanner, a
  network-dependent fixture, or an acceptance criterion asserting on a regenerated artifact.
  Wherever an oracle is externally fed, measure it ONCE against the unchanged base tree
  before attributing any failure to a work unit; otherwise the first WU to run inherits the
  red oracle and spins its whole attempt budget against a failure it did not cause and often
  cannot fix. This is the actionable counterpart to the `[FEAT-LOOP-2026-0007/G1-LESSONS]` family:
  those say "don't make a tool's own report the acceptance oracle," this one says what to do
  when you must depend on one anyway.

- [FEAT-LOOP-2026-0051/G1-CLOSE] A pre-flight probe of the full `code` set is cheap enough that
  once-per-gate-entry needs no further debate — record the measurement so it is not
  re-derived: 118s wall-clock on this repo's nine `code` gates, 93% of it duplicated test
  execution (the same suite run bare and again under coverage), ZERO model tokens (it runs
  gate commands and dispatches no agent), and 0s on any resume at an unchanged sha. Against
  a gate whose dispatch wall-clock was 1783s of billed agent time that is 6.6%, paid once.
  General rule: when sizing a brake, compare CPU-seconds against BILLED agent time, not
  against other CPU-seconds — and expect probe cost to be dominated by whichever gates
  duplicate each other's work.
  **AMENDED IN PLACE by [FEAT-LOOP-2026-0102/G1-CLOSE]** — the measurement above stands; the
  conclusion this entry originally drew from it does not. It read "which is a
  `verification.yml` authoring concern rather than a driver one", and that was wrong. The
  duplication was not an authoring mistake anyone could have avoided: the gate-set contract
  required each gate command to be self-contained (so stale artifacts could not make a gate
  falsely pass) and offered no third option between paying for the duplicate run and
  dropping that guarantee — merging `tests` and `coverage` collapses two `failure_class`
  values that `spinning_signature_repeat` and `learnings-suggest` both key on, and dropping
  `clean` reintroduces exactly the false pass the rule forbids. **The fix was in the
  driver.** A gate declaring `needs: [<gate>]` moves the staleness guarantee from a
  per-command convention to a runner invariant — enforced once, instead of re-asserted in
  every command string — and the dependent is skipped, never passed, when its dependency
  fails. Measured on this repo, same tree, one session, changing only the two gate
  declarations: the `code` set fell from 320.2s to 173.4s (−45.8%) and the `coverage` gate
  from 147.6s to 0.5s (−99.7%). Generalize the corrected form: when a contract offers only
  two options and both give something up, the gap is in the contract, and adding the third
  option belongs to whoever owns the contract's enforcement — not to every author who has to
  live inside it.

- [FEAT-LOOP-2026-0051/G1-CLOSE; FEAT-LOOP-2026-0053/G1-CLOSE; FEAT-LOOP-2026-0057/G1-CLOSE/driver-edits-need-a-restart]
  **Python loads the driver once at process start, so a work unit's edit to `loop.py` is dead
  code for everything that same run dispatches afterwards — including the close armed to
  verify it.** Observed in its most expensive form in FEAT-LOOP-2026-0057: T04 wired a pre-dispatch
  hook correctly in one attempt with eight passing tests, and the very next unit dispatched was
  the close designed to read the injected output — whose prompt carried none. Timestamps were
  decisive. Three consequences, each of which a separate feature had to learn on its own.
  (a) **It defuses the hazard**: a WU editing the dispatch path cannot break the run
  dispatching it. (b) **It equally invalidates self-hosting as evidence**: a feature cannot
  cite "it ran against our own gates" when the probe it added never executed — phrase such
  notes as "takes effect on the NEXT run". (c) **A gate whose definition of done asserts
  driver runtime behavior must name its observation point**, and an absent signal must never
  be read as a false claim; sequence a driver restart between the wiring unit and its proof,
  or the proof measures the old code. Note that FEAT-LOOP-2026-0075 later shipped a control for
  this (the `driver_restart_required` halt on a squash touching `specfuse/loop/`), which
  detects the hazard rather than removing it — the rules above still govern how a gate is
  planned around it.

- [FEAT-LOOP-2026-0039/T04] A work unit that enumerates N hand-maintained "surfaces" in prose
  will get the enumeration missed, and the miss costs a whole attempt. T04's body listed
  five seeding surfaces in a numbered block with a per-surface explanation of what breaks
  if you skip it; the attempt edited its three `produces:` files and none of the five,
  reported `complete`, and went red on `tests` + `coverage`. Worse, the enumeration was
  ITSELF incomplete — the retry also had to touch a sixth file the WU never named, and the
  two sibling WUs that copied the same list inherited the same omission. A hand-written
  fan-out list reproduces the previous author's blind spots with perfect fidelity. Two
  fixes, in preference order: make the registry the single source and have the tests read
  from it (adding a seed file becomes one edit), or — when that is out of scope — derive
  the list mechanically at authoring time by grepping the repo for an existing member of
  the same family, never by copying a sibling WU's prose.

- [FEAT-LOOP-2026-0039/G2-CLOSE] An auto-closed gate's skipped ceremony is a DEBT ENTRY, not a
  saving, and the close that inherits it should price it that way. Gate 1 auto-closed
  on-plan and spent $0.00 against a $5.00 close-intermediate — a 100% underrun that
  dominated the gate's headline −32% delta. What it actually did was move the
  per-criterion deferred-verification walk into the terminal close as an explicit
  acceptance criterion, and make it MORE expensive: the session doing the walk had not
  written those WUs and had to reconstruct their verification state from the WU files.
  General rule for any close reading an auto-closed predecessor: report the underrun, then
  say plainly which of it was deferral rather than efficiency, so the number is not read
  as estimation accuracy. General rule for auto-close predicates: a gate whose WUs carry
  criteria the predicate cannot classify as verified-or-deferred is not a candidate for
  auto-close.

- [FEAT-LOOP-2026-0039/G2-CLOSE] Estimate `planned_cost_usd` from mechanical fan-out, not prose
  volume — overrun risk tracks RETRY probability, and retries come from missed
  enumerations, not from long documents. Across this feature's eight substantive WUs the
  pattern was unambiguous and ran opposite to the pre-registered prediction: the two WUs
  that edited a hand-maintained list in many places overran (+29%, +52%, the latter a full
  retry); the three that wrote a lot of content into few files all came in UNDER (−75%,
  −42%, −24%). The gate review had named the two highest-authoring-volume WUs as the
  likeliest overruns; one of them came in 24% under, and the actual worst overrun was a WU
  nobody flagged because its body was short. Count the surfaces a WU must touch, not the
  words it must write.

- [FEAT-LOOP-2026-0039/G2-CLOSE] When a feature's definition of done is an OPERATOR
  EXPERIENCE — an interactive skill, a CLI someone runs by hand, anything whose target is
  a different repository — pre-declare `met_locally` as the ceiling in `PLAN.md` at draft
  time instead of discovering it at the arming review and confirming it at the close. A
  dispatched session has neither a human channel nor access to a target repo, so no gate
  sizing fixes it: splitting the gate three ways produces three gates carrying the same
  deferral. Corollary for the deferred-list threshold (>2 entries or >30% of criteria
  flags gate sizing): when the deferrals share ONE structural root cause, say so and name
  the root cause rather than filing it as an oversized gate — the threshold is calibrated
  for "this gate tried to do too much," and mis-attributing a structural limit to gate
  sizing sends the next plan to fix the wrong thing.

- [FEAT-LOOP-2026-0039/G2-CLOSE] An acceptance criterion naming a test runner the repo does not
  have installed is not an oracle, and it fails silently. Six criteria across four WUs of
  this feature specified `python3 -m pytest <module>` in a repo whose `tests` gate is
  `python3 -m unittest discover` and whose venv has no pytest. Every one of them "passed"
  because the underlying `unittest` bodies run under the gate — so nobody has ever
  executed those criteria as written, and the close could only satisfy them by
  substituting a different runner. Before writing a command into a criterion, confirm it
  is the command the project's own `verification.yml` gate actually runs, or that it is
  installed; a criterion that cannot be executed verbatim is prose.

- [FEAT-LOOP-2026-0069/G1-CLOSE-INTERMEDIATE] For any breaking change to a schema this repo's
  own gates validate, **expand → migrate → contract is the named default ordering — and
  the migrate step's acceptance criterion must be a tree-wide completeness command
  asserted at zero hits, never a prose enumeration of surfaces.** Flip-first is not merely
  risky, it is unsatisfiable by construction: the shipped example is validated by a `code`
  gate, so tightening the validator before migrating turns the gate red on a correct tree,
  and under FEAT-LOOP-2026-0051's preflight baseline probe a red base gate halts the run before
  any WU dispatches. Every intermediate state must be independently green, because the
  driver squashes each WU with the full gate set required to pass. The ordering alone is
  not enough: this gate got the ordering right and still lost its only $5.26 to a migrate
  WU whose criterion tested "a component with the new field exists and validates" (a
  sample) where the flip needed "no non-conforming instance remains anywhere" (a sweep).
  It passed every criterion it carried, so no driver guard could catch it — a
  correctly-scoped WU and an under-scoped one are indistinguishable from outside. The flip
  WU then inherited a non-conforming tree, burned three attempts and a
  `spinning_signature_repeat` escalation, and the hygiene WU written with the sweep
  criterion passed first attempt for $0.83. Same failure as [FEAT-LOOP-2026-0039/T04]
  (hand-written fan-out lists reproduce the author's blind spots) one level up, at the
  criterion rather than the body.

- [FEAT-LOOP-2026-0069/G1-CLOSE-INTERMEDIATE] **A fixture that cannot express the bug class it
  guards is an authoring defect, and it is detectable at authoring time.** Ask of every
  fixture: what is the cardinality of the thing this is meant to catch, and does the
  fixture carry more than one of it? FEAT-LOOP-2026-0039's discovery fixture had one trigger per
  deployable, so it structurally could not express the N-triggers-per-deployable failure —
  and the gap surfaced only on a real repo, twice, across two features. A fixture with
  cardinality 1 where the failure needs N is not a small fixture, it is a fixture testing a
  different question. When a WU's `produces:` includes a fixture, the acceptance criterion
  should name the cardinality the fixture must carry.

- [FEAT-LOOP-2026-0069/G1-CLOSE-INTERMEDIATE] **A gate's definition of done must be decidable by
  that gate.** This gate carried a clause asserting a property of an artifact in a
  different, unwritten feature ("FEAT-LOOP-2026-0040's adapter interface has a machine-checkable
  answer to X"), which is undecidable here and lands in the deferred-verification list as
  an entry no gate sizing can remove. Recast to what the gate actually proves ("the schema
  expresses and the validator enforces X") it is decidable, and the cross-feature intent
  survives as a binding constraint recorded in PLAN.md and the roadmap — which is where a
  claim about another feature belongs.

- [FEAT-LOOP-2026-0069/G1-CLOSE-INTERMEDIATE] **A close reporting a gate-set result must state
  which sandbox each gate ran under.** Three of this repo's ten `code` gates are `bats`
  suites whose `setup` calls `mktemp -d`; under the agent session's default sandbox that
  returns `Operation not permitted` and all thirteen cases fail before a single assertion
  runs. Re-run with the sandbox disabled they are green. A close that reported "7/10" would
  have reported the sandbox and manufactured a regression. Cheap to say, and it is the
  difference between an oracle and a number. The consumer-side complement of
  [FEAT-LOOP-2026-0029/G1-CLOSE], which covers the authoring side (name the tmp-dir constraint
  in the WU spec so an implementation WU doesn't spend its spinning budget rediscovering
  the denial); this one binds every close that re-runs oracles under §1.

- [FEAT-LOOP-2026-0069/G1-CLOSE-INTERMEDIATE] **Do not measure a gate against a plan that was
  re-based onto its own failure.** When a WU is inserted mid-gate in response to a miss,
  the gate's planned cost rises by that WU's estimate, and reconciling actual spend against
  the *re-planned* figure reports the miss as estimating accuracy — here, a +8.6% overrun
  against the as-drafted $11.00 became a −8.1% "underrun" against the re-planned $13.00.
  Report both, and name the as-drafted figure as the honest one. Corollary: a gate whose
  WUs all come in 39–75% under except one 155% overrun did not overrun on estimation, it
  overran on one defect — say which, and price the defect rather than the estimate.

- [FEAT-LOOP-2026-0069/GATE-1-ARM] **`planning-discipline.md` §5's flat $5.00 planning floor is
  wrong for `plan-next` specifically, and the error is large enough to invert a feature's
  cost verdict.** Two independent datasets now agree, and they separate cleanly by WU type
  rather than by feature:

  | WU type | observed actuals | §5 floor |
  |---|---|---|
  | `plan-next` | $15.65 (FEAT-LOOP-2026-0049), **$16.44** (FEAT-LOOP-2026-0069/G1-PLAN, 2 attempts) | $5.00 |
  | `close-intermediate` | $5.67 (FEAT-LOOP-2026-0049), **$10.01** (FEAT-LOOP-2026-0069, 2 attempts) | $5.00 |

  FEAT-LOOP-2026-0069's gate 1 shows the consequence in isolation, because its substantive
  estimating was good: substantive WUs came in at **$11.94 against $11.00 planned (+8.6%,
  four of five under)**, while the two closing WUs came in at **$26.45 against $10.00
  (+165%)**. Gate 1 alone therefore cost **$38.39** against a **$34.00 whole-feature** plan
  — the feature reads as a 63% overrun caused entirely by a rule-supplied constant, not by
  anything the planner judged.

  Three rules follow. **(a)** Draft `plan-next` at a floor of **$12.00** and `close` /
  `close-intermediate` at **$8.00** until more data lands; the flat $5.00 is a floor for the
  cheapest observed case, never an expectation. **(b)** A gate's `cost_budget_usd` must be
  set against those figures plus one re-attempt of its largest WU — a budget summed from
  $5.00 planning estimates is the brake §5 already warns fires by construction, and it now
  has a second dataset. **(c)** When a feature's overrun traces to a floor the rules
  supplied rather than to a judgement the author made, the retrospective must say so and
  propose the floor revision. Otherwise the signal is recorded as "this feature overran"
  and the constant survives to mis-price the next one. This entry exists because
  FEAT-LOOP-2026-0049 produced the same evidence and it was recorded as provenance for the
  $5.00 floor rather than as a reason to move it. Tracked as issue #260.

- [FEAT-LOOP-2026-0069/G2-CLOSE] **The expensive `plan-next` bought the cheap gate — raise the
  §5 floor because planning costs that much and is worth it, not because planning is
  wasteful.** This is the counter-evidence that keeps [FEAT-LOOP-2026-0069/GATE-1-ARM]'s floor
  revision from inviting the wrong correction. `G1-PLAN` cost **$16.44** against a $5.00
  floor, and its §4 runtime probe applied the re-key locally, ran the full 1473-test
  oracle twice, and pasted the resulting four-failure list **verbatim into the WU body**.
  The result, same feature and same author: gate 1, planned without a probe for its own
  WUs, ran **5 WUs / 8 attempts / 3 failures / 1 escalation, $11.94**; gate 2, whose
  hardest WU was handed an enumerated failure list, ran **4 WUs / 4 attempts / 0 failures,
  $4.43 against $12.00 (−63%)** — and the WU flagged most likely to need a second pass
  passed first try for $1.25. A revision framed as "planning WUs overspend" invites cheaper
  probes and costs the next feature a gate. Two riders on the floor itself: **(a)** both of
  this feature's overrunning closing WUs were **two-attempt** WUs whose first attempt was
  `closing_deliverable_missing` ($4.45+$5.57 and $8.61+$7.83) — roughly half the spend went
  to an attempt the driver refused, so the $5.00 floor is priced as if closing WUs pass
  first try, and neither did; **(b)** the rule change must reach
  `.specfuse/templates/WU.template.md` (which quotes the flat $5.00 verbatim at `:31-32`)
  and not only `planning-discipline.md` §5 — the template is the surface a drafting agent
  actually reads. Third dataset for issue #260: `plan-next` $16.44, `close-intermediate`
  $10.01.

- [FEAT-LOOP-2026-0069/G2-CLOSE] **A grep-based acceptance criterion asserting a symbol's
  absence must anchor on the definition or use a word boundary — a bare substring grep is
  evidence of neither presence nor absence.** A WU asserted
  `grep -c "_with_subscriptions" <file>` returns `0`. Re-run fresh at the close it returned
  **`1`**, with the deliverable fully met: the hit was a substring inside the method name
  `test_message_consuming_with_subscriptions_emits_one_target_per_entry`, added by a *later
  WU in the same gate*. A close re-running the criterion literally would have escalated a
  naming coincidence. The mirror failure is worse and silent — the same criterion returns
  `0` if the symbol is **renamed** rather than deleted. Write
  `grep -c "def <symbol>"` or `grep -cE "\b<symbol>\b"`, and say which property is being
  asserted. Same family as [FEAT-LOOP-2026-0039/G2-CLOSE] (a criterion naming a test runner the
  repo does not have): a command written into a criterion is an oracle only if it measures
  the thing the sentence claims. Corollary for closes: when a fresh re-run disagrees with a
  criterion, diagnose the *command* before escalating the *work* — the disagreement is as
  likely to be in the wording as in the tree.

- [FEAT-LOOP-2026-0069/G2-CLOSE] **Any test whose assertion is a relation between two derived
  collections is vacuously true on empty inputs and must assert non-emptiness first.**
  Equal lengths, disjoint sets, stable ordering, round-trip identity — `len([]) == len([])`,
  `sorted([]) == sorted([])`, and two empty sets are disjoint. Two of this feature's
  provider-neutrality boundary tests — the ones guarding the property the whole feature
  exists to protect — passed against a discovery function returning **zero** components,
  and no gate could see it: the tests do real work and their assertions are real, they are
  just true of nothing. This is not the hollow-pass shape the driver already guards
  ([FEAT-LOOP-2026-0022/G1-CLOSE]); it is a *vacuous-truth* shape and needs a different check.
  It was found only because a runtime probe's **passes** were read as carefully as its
  failures. Worth a sweep across a repo's boundary tests, not just the module that
  surfaced it.

- [FEAT-LOOP-2026-0069/G2-CLOSE] **When a gate's definition of done is written in terms of a
  skill but its oracle is a test-local reference implementation, the gap between them is a
  real deferral — name it, or the green reads as "the skill is proven".** Gate 2's DoD said
  *"`/derive-monitoring`, run against a repo whose single deployable carries N triggers,
  emits 1 component with N targets"*. What the oracles prove is that the reference
  algorithm does (fresh, exit 0) and that the skill's prose describes that algorithm
  (fresh, exit 0). No test in the repo composes them, so "an agent following the prose
  reproduces the result on an unseen tree" is unverified. This is not pedantry: it is the
  exact gap that *created* this feature — FEAT-LOOP-2026-0039's gates were green and its skill
  still emitted 30 components on its first real repo, because a passing fixture and an
  agent-executed skill are different oracles. Two fixes, and both are cheap. **Write the
  DoD as what the gate can decide** (the algorithm yields X, the prose describes it), so
  the wording artifact disappears and only the genuine gap remains; and **schedule the
  genuine gap as one named post-merge operator run against a named real repo** — several
  such deferrals usually collapse into a single run. Extends
  [FEAT-LOOP-2026-0069/G1-CLOSE-INTERMEDIATE] (a gate's DoD must be decidable by that gate) from
  cross-*feature* claims to cross-*surface* ones.

- [FEAT-LOOP-2026-0069/G2-CLOSE] **Reject a schema position while it is still unreleased; that
  window is the only time the conservative direction is free.** Gate 1 shipped `invariant`
  permitting `targets` by fall-through — absent from both lookup tables, decided by nobody.
  Gate 2 rejected it for $0.86, on the reasoning that `invariant` already carries
  `fingerprint_by` as its required enumeration key and permitting both would hand the
  downstream fingerprint model two competing keys with nothing in the schema saying which
  wins. The move was free **only because the permissive position had never been merged or
  released**, so no consumer had seen it; the same rejection after a release is a breaking
  change. The asymmetry is the rule: a rejected field can be permitted later without
  breaking anyone, and the reverse cannot. So when a close's contract-change table surfaces
  a position *"never an explicit decision"*, route it to the next gate rather than the next
  feature — the cost of deciding rises discontinuously at release, and an undecided
  fall-through is something a terminal close has to report as an open schema position
  either way.

- [FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE] **"Exactly one writer" is a property of the
  surface, not of the function — audit it by grepping the writes, in both directions, not
  the definition.** `[FEAT-LOOP-2026-0023/G1-CLOSE]` requires terminal-state flips to have ONE
  driver-side owner, and the natural audit — `grep -c "def fire_terminal_flips"` returns
  `1` — proves only that the owner is not duplicated. Aiming the grep at each *surface*
  instead (`write_frontmatter_field(... "status" ...)`, `roadmap_path.write_text`, every
  `set_gate` call site and the value it passes) took the same minute and found
  `loop.py:4462`, which writes `PLAN.md` `status: complete` on the all-gates-passed poll —
  a value absent from `lint_plan.VALID_FEATURE_STATUS`, so re-running the driver on a
  finished feature overwrites the `done` the owner just wrote with a value plan-lint
  rejects and `/wrap-feature` refuses. No gate test could have caught it: tests assert what
  the owner *does*, never what else touches the bytes it owns. Rule: a one-owner audit
  enumerates writers of the surface and classifies each (owner / deliberate inverse /
  defect), and it must cover the reverse transition too — this repo's
  `revert_terminal_surfaces` is a legitimate second writer of the same bytes in the
  `done → active` direction, so an audit phrased as "nothing else writes these bytes" is
  unsatisfiable and will be quietly downgraded to the definition-count check that finds
  nothing.

- [FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE] **A skill may not own a state transition the
  driver owns: the driver exposes an entry point, the skill calls it, and the skill's
  *non*-writing is enforced by a grep-shaped test over the skill text with a positive
  control.** `[FEAT-LOOP-2026-0023/G1-CLOSE]` established one owner across *close paths*; the
  operator-skill surface is the same hazard with a friendlier name, because a skill that
  hand-edits three files is indistinguishable in its effect from the divergence that cost
  issue #49. The shape that worked: order the WUs so the driver primitive lands first
  (`recheck_terminal_verdict` + a `--recheck-verdict` flag), then build the skill on it;
  state the prohibition in the skill text; and assert it as a **grep over SKILL.md** —
  never as prose in the WU body, which verifies nothing. The non-obvious half is the
  positive control: also assert the forbidden pattern *fires* on a purpose-built
  violating instruction, or the guard passes because its regex matches nothing rather than
  because the skill is clean. Corollary for planners: "skill needs a state transition" is
  always two WUs, and the primitive is the first one.

- [FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE] **When a contract is enforced at two moments, the
  earlier enforcer must either explain the later one's requirement or exempt the states
  the later one owns — otherwise it fails on the right tree with the wrong message.** One
  defect class, three incidents: `lint_plan`'s close-WU verdict check omitted
  `in_progress`/`in_review` from its exempt set, so a close WU mid-dispatch failed
  plan-lint with a message about the WU rather than about the missing verdict, while the
  real owner (`assert_verdict_well_formed`) runs at outcome time (this gate's T04);
  closing-guard literals were enforced in `loop.py`'s `assert_*` functions and documented
  nowhere, discoverable only by paying for a refusal (#265); and the outcome contract was
  enforced against a rule generalised from one feature with no surface explaining the
  population it came from (#272). The fix in each case is not more strictness — it is
  making the *earlier* enforcement point name the later one. Two questions at authoring
  time close the class: which other surface enforces this contract, and at what moment?
  If the answer is "a later one", the earlier check exempts the states that later one owns
  and its comment names it.

- [FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE] **An attempt killed before it reaches an outcome
  is invisible to every cost consumer — a close reconciling spend from `events.jsonl`
  reports a lower bound and must say so.** Cost lands in `events.jsonl` at
  `attempt_outcome`/`task_completed` time, so an infra kill, a Ctrl-C, or an OOM mid-attempt
  leaves the tokens spent and nothing recorded — and a recovery that resets the WU makes
  the run look clean in the record while the operator remembers otherwise. This gate's T03
  was killed mid-attempt and recovered; `events.jsonl` shows `attempts: 1, outcome:
  passed` and no trace of the cost. Every downstream consumer inherits the understatement:
  the close's cost analysis, `events_stats.py`'s medians, `/learnings-suggest`'s failure
  clusters. Rule: a close states its actual as a lower bound and names the killed attempts
  it knows about (a recovery commit in the gate's history is the usual evidence); and a
  failure-class breakdown reporting zero driver-recorded failures should say *recorded*
  rather than claiming every WU passed first try.

- [FEAT-LOOP-2026-0070/G1-CLOSE-INTERMEDIATE] **An acceptance record that overwrites the field
  it records leaves no machine-readable trace of what was accepted — carry the
  accepted-from value forward in frontmatter.** `/accept-hedged-close` writes an auditable
  acceptance record and then, correctly, sets the close WU's `verdict` to `met` so the
  driver's one owner recognizes it (`verdict_permits_terminal_flips` is `met`-only, and
  broadening *it* would have been the worse fix). The cost: after acceptance the
  frontmatter is byte-identical to a close that genuinely met every criterion, and the
  hedge survives only in prose that nothing parses. Whenever an operator override mutates
  the very field that recorded the pre-override state, write the provenance alongside it —
  `verdict_accepted_from`, `_reason`, `_at` — so "met" and "hedged, accepted on a stated
  reason with follow-ups open" stay distinguishable to a query, not just to a reader.

- [FEAT-LOOP-2026-0070/G2-CLOSE] **A machine-readable marker embedded in a prose artifact is
  forgeable by the prose that documents it — scope the scan, or make the token
  unquotable.** This gate shipped an auto-close debt marker written into `RETROSPECTIVE.md`
  and a guard that scans for it. The scan is plain text over the whole file with no
  awareness of code fences, so a retrospective that *quotes* the marker with a real gate
  number manufactures debt it must then reconcile. Observed, not reasoned: copying this
  feature's directory, appending the marker literal inside a fenced block, and running the
  guard returned `ok=False` with `autoclose_debt_unreconciled`. The population most likely
  to write that literal is exactly the one documenting the feature that ships it — the
  close, the migration note, the rule file's own example. The general rule: whenever a
  scanner's input is an artifact humans write prose into, the token it looks for must be
  either positionally constrained (first line of a named section), fence-aware, or
  unreproducible by quotation. "No one would write that string by accident" is false for
  precisely the readers who most need the feature explained.

- [FEAT-LOOP-2026-0070/G2-CLOSE] **Cost variance tracks how many distinct things a work unit
  must prove, not whether its test file already exists.** Paired observation across one
  feature's two gates. Gate 1 came in **53.5% under** plan and concluded that a WU
  extending an existing guard test file is *cheaper*, not dearer, than the plan's premium
  for "touches driver internals". Gate 2 priced all four of its WUs on that lesson — all
  four extend existing test files — and came in **19.7% over**, with the deltas monotone in
  acceptance-criterion count (7 ACs −38.5%, 10 ACs −16.9%, 12 ACs +46.1%, 13 ACs +37.4%).
  The mechanism is legible without the statistics: the two overrunning WUs owed three named
  control tests, a registration-order assertion, a documentation row bound by a contract
  test, a tree-wide satisfiability re-probe, three degrade cases, and a truncation case —
  each a separate deliverable with its own oracle. Estimate by counting the distinct
  obligations and controls; treat "extends an existing test file" as a modifier on that
  count, not as the variable. A calibration lesson drawn from one gate's uniform miss is a
  hypothesis, and the next gate is its test — say so when promoting one.

- [FEAT-LOOP-2026-0070/G2-CLOSE] **An arm-time reprice silently invalidates the close's
  as-drafted baseline whenever the resulting delta sits under the linter's threshold — a
  noise threshold is also an audit blind spot.** The gate-2 arming record reconciled the WU
  sum to `PLAN.md`'s `planned_cost_usd` at a delta of exactly $0.00. The operator then
  accepted a scope question at arming, repriced one WU $2.00 → $2.50, and nothing
  re-reconciled: plan-lint's cost-delta check warns above 10% and the drift was 1.5%. The
  terminal close discovered it by re-summing the frontmatter rather than reading the arming
  record. Two fixes, either sufficient: the arming step re-runs the sum and updates the
  record it just invalidated, or the linter reports the delta informationally at any
  magnitude and reserves the threshold for the WARN. Generally — when a check suppresses
  small deltas to avoid noise, something else must still record them, or "reconciles
  exactly" decays into "reconciled exactly, once, before the edits".

- [FEAT-LOOP-2026-0070/G2-CLOSE] **A marker-gated guard that reports zero across all history is
  untested end-to-end by construction, and the close that ships it must not count its own
  vacuous pass as evidence.** The narrowing that makes such a guard *satisfiable* — only
  gates marked by the new writer count as debt — is the same property that makes it inert
  on every artifact that exists, so its first real firing is necessarily in someone else's
  future run. The terminal close of the feature that ships it will see the guard pass
  against itself and must say plainly that the pass is vacuous: no marker existed, the
  predecessor set was empty, the function short-circuited before evaluating anything. The
  real evidence is the negative control, the positive control, the no-marker control, and —
  cheapest of the missing pieces — one lifecycle test that lets the driver actually produce
  the marker and then dispatches the close that must read it. Unit fixtures prove the
  function; only a real sequence proves the guard. A green post-pass reported without that
  distinction is the hollow pass the guards exist to catch, one level up.

- [FEAT-LOOP-2026-0046/G1-CLOSE] **A criterion that mandates a stub does not defer the
  integration risk — it removes it from the WU's scope, and the estimate must stop paying
  for it.** The WU that files GitHub issues was the gate's most expensive at $3.50, priced
  for the risk of discovering `gh` search and create syntax against a live API. Its own
  criterion 9 then forbade invoking the real `gh` binary, so that discovery never happened
  and the unit landed 80.5% under; the whole gate, uniformly stub-scoped, came in 73.4%
  under. Two rules follow, and the second matters more. **Pricing:** when a WU's criteria
  require an injected runner or fixture in place of the external system, price the unit for
  wiring a seam, not for negotiating with the system behind it. **Honesty:** a stub makes an
  unanswered question look answered, so the close must name what the stub declined to ask.
  Here the specific unknown is whether `gh issue list --search` matches an HTML comment —
  the idempotency key is `<!-- specfuse:escalation id=… -->`, and a search that returns
  nothing files a duplicate on every retry, defeating the one property the WU called
  load-bearing. That is invisible to a passing stub test and belongs in
  `## What the loop did NOT verify` with the exact re-run that settles it. Generally: pair
  every stub-mandating criterion with a named deferral in the close, or the gate's green is
  a statement about the seam and silently reads as a statement about the system.

- [FEAT-LOOP-2026-0046/G1-CLOSE] **A close criterion that trips a threshold and then attributes a
  cause is asserting two things; the close must verify the attribution separately.** This
  gate's close carried a mechanical rule: more than two entries under
  `## What the loop did NOT verify` flags the feature's gate sizing. Four entries appeared
  and the flag fired correctly, but the attribution was wrong — every deferral traced to one
  declared scope boundary (no work unit touches live GitHub), which a two-gate split would
  have reproduced unchanged. What would actually have closed them is a different work unit,
  not a different gate count. A flag recorded without that check becomes evidence for a
  conclusion nobody tested, and the next planner reads "gate was too big" from a retrospective
  that never established it. Rule: when authoring a criterion of the form "if metric M exceeds
  N, flag cause C", require the close to state whether C actually explains the observation and
  to name the alternative if it does not. Thresholds are good at detecting; they are not
  evidence about why.

- [FEAT-LOOP-2026-0071/G1-CLOSE] **An entry point that acquires its first subprocess or network
  call has made a consumer-visible contract change, even when its signature and return
  value are untouched.** `scaffold.init()` and `upgrade_specfuse()` were pure filesystem —
  that is why they worked offline, in CI containers, against non-GitHub remotes, and in
  directories that were not git repositories. Adding best-effort label provisioning kept the
  return type identical and could never fail the command, so the diff reads as purely
  additive; but consumers inherit new latency, new stderr, and outbound network calls in
  environments where "filesystem only" may have been an audited property. Rule: when a WU
  puts the first shell-out on a previously pure path, the close enumerates it as the
  headline contract change and the plan ships an opt-out in the same gate — never-fatal is
  a mitigation, not a reason to omit it from the list. Corollary observed here: because the
  wiring uses the real default runner, the pre-existing regression suites silently become
  live-binary probes, so budget for what a real invocation does in a test tmpdir.

- [FEAT-LOOP-2026-0071/G1-CLOSE] **A registry that imports its vocabulary from consumer modules
  guards the names and nothing else — say so, or the drift test reads as broader than it
  is.** The label registry took its seven names from `escalation.py` and `gh_features.py`
  rather than retyping them, and a coverage test recomputes the set at test time, so a name
  added to a consumer without a registry entry fails. That is genuinely structural. But the
  colours and descriptions beside each name remain hand-kept literals with no upstream
  owner, and no test can detect them drifting from what the operator actually wants. Rule:
  when a WU claims a registry "cannot drift", the close states which fields the guard
  covers and which are unguarded by construction. A partial structural guard described as a
  total one is how the unguarded fields stop being reviewed.

- [FEAT-LOOP-2026-0071/G1-CLOSE] **When a plan's scope boundary rejects an interface the roadmap
  already promised, correct the roadmap at the decision, not at the close.** The roadmap
  detail section said "`--no-labels` opts out" while `PLAN.md`, written for the same
  feature, had ruled a CLI flag out of scope in favour of an environment variable — because
  the flag lives in a different repository and would need a coordinated release. The two
  documents disagreed from day one and shipped that way; the close had to carry the
  mismatch as a deferral entry. The roadmap is the surface a consumer reads to learn what
  exists. Rule: a scope decision that changes the shipped interface is a roadmap edit in the
  planning WU that makes it, and any close that finds roadmap prose describing an interface
  that was never built records it under `## What the loop did NOT verify` rather than
  quietly rewriting it as though it had always matched.

- [FEAT-LOOP-2026-0072/G1-CLOSE] **A new check added to a tree-walking linter is only "swept
  clean" for inputs the walk actually reached; a non-zero exit from an unrelated crash is
  not a result for the new check.** T03's criterion 11 required zero findings across every
  directory under `.specfuse/features/` — a deliberate sweep-not-a-sample, and the right
  call. The sweep returned 38 clean and one exit-1, and the exit-1 was a pre-existing
  unhandled `MiniYAMLError` in `read_frontmatter` on a feature whose work-unit files had
  lost their closing `---` fence. Because the new check is called *after* the work-unit loop
  that raised, it never ran for that feature at all. The tempting readings are both wrong:
  "38 of 39 clean" understates it, and "one failure, unrelated, ignore it" silently drops an
  input from the sweep the criterion said was total. Rule: when a WU adds a check to a
  linter that iterates over many inputs, the close's sweep must classify every non-zero exit
  as *this check fired* or *this check never ran*, and for the second class call the check
  function directly on that input rather than inferring the result. Corollary for linter
  authors: a validator that aborts the whole run on one malformed input cannot report on
  anything after the abort point, and its exit code cannot distinguish "found a problem"
  from "could not look" — that is its own defect, and a sweep is where it surfaces.

- [FEAT-LOOP-2026-0072/G1-CLOSE] **An opt-out list for a new blocking check must live where the
  consumer can edit it, or the check is not adoptable — and the close must say which.**
  T03 shipped `DONE_FEATURE_GATE_EXCLUSIONS` as a module-level constant in
  `specfuse/loop/lint_plan.py`, with two entries whose inline reasons are genuinely
  load-bearing (without them the check fires on a bundled fixture, and the likely "fix" is
  someone mutating a shipped fixture to satisfy a linter). That is right for the repo that
  owns the file and wrong for every project that vendors it: a downstream project with an
  equally legitimate exclusion must patch vendored driver source, which the next upgrade
  erases. Rule: when a WU introduces a blocking check whose correctness depends on an
  exclusion list, the plan decides at draft time whether the list is a fact about *this*
  repo's history (constant is fine) or a fact about *any* consumer's tree (it belongs in
  project-local configuration), and the close enumerates the placement as part of the
  consumer-visible contract-change list. A blocking check plus an unreachable opt-out is a
  breaking change with no remedy, which reads as an additive diff.

- [FEAT-LOOP-2026-0072/G1-CLOSE] **When a WU ships a fix for drift that has already been
  reconciled, the fix's active code path is unreachable on the correct tree — the close
  records it as unexercised rather than reading the green guard as coverage.** T02 taught
  `sync-scaffold.sh` to create missing `.claude/skills/` forward symlinks, but the four
  missing links had been restored by hand in a prior PR, so on the live tree all 23 links
  exist and the script reports "no missing links" — the create-branch never runs. Its four
  behavioural criteria are green, and green only against a bats fixture tree with
  `REPO_ROOT` overridden to a temp directory; the WU's own "Do not touch" correctly forbade
  manufacturing the gap on the real tree to exercise it. The guard test passing proves the
  *invariant* holds, not that the *repair* works where it matters. Rule: when a gate pairs
  "assert the invariant" with "reconcile the tree" and "automate the repair", the close
  states explicitly which of the three the real tree exercised, and gives the repair a
  natural-occurrence upgrade condition (here: the next skill added without a hand-made
  link) rather than counting the fixture run as verification on the live surface.

- [FEAT-LOOP-2026-0072/G1-CLOSE] **A declared gate that needs a writable temp directory fails
  spuriously wherever the executor is sandboxed, and the failure is indistinguishable from
  a real one unless the close names the environment condition beside the exit code.** Both
  bats suites in this feature's gate set failed on first run with
  `mktemp: mkdtemp failed on …: Operation not permitted` — the sandbox denying temp-dir
  creation, not a defect in the script or the tests. Overriding `TMPDIR` did not help
  because bats resolves its own; the suites pass cleanly with the sandbox off, and reading
  the fixture first confirmed every path is rooted in `$TESTDIR` via a `REPO_ROOT` override
  so nothing in the real tree is touched. Rule: a WU whose verification shells out to
  `mktemp`, Docker, or any other privileged-ish primitive must name the environment
  precondition in its Verification section, and a close reporting such a failure must state
  whether it re-ran the oracle in a permitting environment and what it read to satisfy
  itself that doing so was safe. An exit code recorded without its environment is not
  evidence; it is a number that will be read as red by whoever sees it next — including the
  driver running the same gates.

- [FEAT-LOOP-2026-0040/G2-CLOSE-INTERMEDIATE] **A completeness sweep whose file list is
  discovered by walking keeps being true as the gate writes new files; one scoped to a
  hand-written path tuple silently stops looking.** T04's tree-wide assertion ("no
  cron-carrying heartbeat target anywhere lacks a conforming dialect") enumerates its
  inputs via `git ls-files` rather than naming paths. When the close re-ran it, the sweep
  collected 14 targets across 4 files — but one of those files, `tests/test_heartbeat_adapter.py`,
  did not exist when T04 ran: T07 created it later in the same gate, and it carries the
  1753-test run. Confirmed by re-running the same module under
  `GIT_CONFIG_COUNT=1 GIT_CONFIG_KEY_0=commit.gpgsign GIT_CONFIG_VALUE_0=false` → OK. This
  is a **different** failure from the already-recorded `mktemp`/sandbox one: that is the
  executor lacking a filesystem privilege, this is host configuration leaking into a
  fixture, and the two need different fixes. Rule: a fixture repo pins `commit.gpgsign`
  and `tag.gpgsign` to false alongside identity; and a close that meets a red gate checks
  whether the failing command reads *ambient host config* before recording the exit code
  as a regression.

- [FEAT-LOOP-2026-0040/G2-CLOSE-INTERMEDIATE] **Do not re-price a gate off the previous gate's
  underrun when the two gates are made of different work; price the migration-and-severity-flip
  unit separately from the new-module units.** Gate 1's three units came in at $2.65
  against $9.50 (−72%), three for three, all first attempt, and the arming review faced an
  explicit temptation to scale gate 2's six units down by the same factor to roughly
  $10.00. It refused, on the stated grounds that gate 1's units were new modules with no
  tree to migrate, no severity flip, and no cross-file assertions to re-aim. Measured
  outcome: the three new-module adapter units did land near gate 1's shape (−62%, −70%,
  +9%), and **the one over-run was exactly the migration unit, at +39% ($4.50 → $6.25)**.
  On the scaled-down plan that unit would have carried ~$1.25 and the budget halt would
  have landed on the gate's first WU. Rule: an estimate is calibrated against work of the
  same *shape*, not the same feature; a WU that tightens a validator, migrates a tree, and
  re-aims existing assertions is a different distribution from a WU that adds a module, and
  a gate mixing both is priced per-unit rather than by one factor. A budget is a halt
  threshold, not a spend target — under-running it costs nothing, and a halt mid-gate costs
  the whole gate.

- [FEAT-LOOP-2026-0040/G3-CLOSE] **A tree-wide sweep that walks `git ls-files` is blind to the
  new file of the WU that introduces it, so the offending WU always passes and the failure
  lands on whoever runs the suite next.** A gate-2 WU shipped a walk-discovered assertion
  over every tracked file; a gate-3 WU shipped a new YAML template that violates it. The
  gate-3 WU's own verification ran green, because at that moment its file was still
  **untracked** — the driver commits *after* the gate set passes, so a `git ls-files` walk
  cannot see the deliverable that made the WU dispatch. The file entered the walk's view
  only once the WU was `done`, and the failure surfaced two WUs later in the terminal
  close's fresh re-run. Rule: a sweep that discovers its own file list must walk the
  **working tree** (tracked plus untracked-not-ignored), not `git ls-files` alone —
  otherwise it structurally cannot fail on the change that introduces the violation. And
  the corollary for closes hardens from advice into a requirement: "the producing WU
  passed" is **no evidence at all** for a walk-discovered assertion, because that walk did
  not include the WU's own output. Re-run it at close time; that is the only run whose tree
  is the tree being shipped.

- [FEAT-LOOP-2026-0040/G3-CLOSE] **A deliberately schema-agnostic structural predicate collides
  with foreign surfaces that happen to share its key, and the collision arrives exactly
  when the feature starts shipping its own config-shaped files.** The sweep above collects
  "every mapping carrying a `cron` key" — chosen on purpose, so a heartbeat target is found
  whether it lives in a shipped config, a discovery fixture, or a test assertion. Then the
  same feature shipped a CI workflow template whose `on.schedule` carries a `cron` the
  domain rule cannot possibly apply to: the required sibling field would make the workflow
  invalid. Both units were right by their own lights and the composite is red. Rule: scope
  a structural sweep by **where** a mapping lives (a named file set, or a required ancestor
  path such as `checks[].targets[]`), not by the bare presence of a key, and expect the
  first collision at the moment the feature ships YAML of its own. Reaching for a
  hand-written exclusion list instead is the regression the walk was built to prevent —
  fix the predicate, keep the walk and its non-vacuity floor.

- [FEAT-LOOP-2026-0040/G3-CLOSE] **Gate padding sized as "one re-attempt of the largest WU"
  prices the retry at the drafted figure, which is the one number a retry disproves.** A
  gate drafted at $23.00 carried a $28.00 budget: $5.00 of padding for exactly one
  re-attempt of its $5.00 unit. That unit needed two failed attempts plus a re-arm and cost
  **$19.77 against $5.00 (+295%)**, while the gate's other three units all under-ran
  (−31% to −52%). The gate reached **97% of its halt threshold before the terminal close
  dispatched**. The failed attempts were not caused by that unit's difficulty at all — they
  died on a red base gate seeded by a *different, already-`done`* WU's test fixture, which
  no per-unit estimate can anticipate and no fresh session of the blocked unit could fix,
  because the offending file was outside its scope. Rule: when a WU fails on a base gate
  its own diff cannot clear, the driver-level response (escalate, fix out-of-band, re-arm)
  must be paired with a **budget re-baseline**, because attempts are billed and a re-arm
  restarts the attempt counter but not the spend. And padding is more honest as a
  proportion of the gate than as a copy of one unit's estimate: a retry costs what the
  retry costs, not what the plan hoped the unit would.

- [FEAT-LOOP-2026-0054/G1-CLOSE] **When a contract gains an earlier enforcement moment, the
  *git state each moment reads* becomes part of the contract, and an equivalence test
  that does not reproduce the real dispatch ordering will report divergence that is not
  there.** A pre-squash lint necessarily inspects the **working tree**; the post-squash
  guard it mirrors inspects a **commit range**. They are the same check over two
  different views, so they are only comparable in the order a real attempt produces
  them: mutate the tree, lint the dirty tree, squash, then run the guard over
  `head_before..HEAD`. Two successive versions of this feature's end-to-end harness
  linted *after* committing, and both reported the lint refusing artifacts the guards
  accepted — a false divergence manufactured entirely by the harness, and one that on a
  worse day gets written up as the feature's core defect. Rule: an equivalence oracle
  between two enforcement moments must reproduce the sequencing of the real pipeline,
  not merely call both functions on the same directory; and it must assert agreement in
  **both** directions (approve/pass and refuse/refuse) on the same tree, because a lint
  that never approves and a lint that always approves both trivially "agree" with a
  guard on half the cases.

- [FEAT-LOOP-2026-0054/G1-CLOSE] **Replacing a duplicated machine-detail table with a pointer
  removes the drift only if the pointer describes the mechanism's *trigger conditions*
  rather than the union of its branches.** This feature deleted a table of literal guard
  strings from a rule file precisely because a second copy of the requirements drifts —
  and the replacement sentence reintroduced the drift one layer up, promising that every
  closing work unit "starts its session with the guard-required files and headings
  already scaffolded in place" and naming five artifacts. Each stub is in fact
  conditional on WU type, on a next gate existing, or on parseable in-gate failures, and
  one of the five is never pre-created by design. For the most common shape — a terminal
  close on a clean gate — the mechanism creates nothing, which is exactly what happened
  on this feature's own close dispatch. Rule: prose that summarises a conditional
  mechanism must state when it fires, or make no coverage claim at all and defer to the
  checker ("run the lint to see what is still missing"). A best-case description is
  worse than no description, because it tells the reader they can skip the check.

- [FEAT-LOOP-2026-0054/G1-CLOSE] **A guard scoped to "this gate" by parsing the gate out of a
  correlation ID silently exempts every ID shape the parser does not recognise — and the
  unrecognised shape is usually the common one.** The failure-class-breakdown guard
  restricts non-passing attempts to the current gate via a parser that matches only
  closing IDs of the form `G<n>-…`; an implementation-WU ID like `FEAT-LOOP-2026-0054/T04`
  parses to nothing and is dropped. The consequence is that the retrospective section
  whose whole purpose is accounting for failed attempts cannot be required on a gate
  whose only failures were implementation work units — which is most gates. It fails
  open and silently: the guard and the skeleton writer read the same filter, so they
  stay consistent with each other while both under-fire, and no divergence test can see
  it. Rule: derive a work unit's gate from the plan's gate graph, which knows the
  answer, rather than from its ID's spelling; and when a guard is conditional on a
  derived scope, add a test that the guard actually FIRES for the common membership
  case, not only that it passes when satisfied.

- [FEAT-LOOP-2026-0055/G1-CLOSE] **A rule that parses a document must be fixture-tested against the
  document shape the project's own template ships, not against a hand-written shape that happens
  to parse.** This feature's boundary check slices the `Do not touch` section with a helper that
  keeps only the lines *after* the heading line. That is correct for `## Do not touch` and wrong
  for `**Do not touch.** <content on the same line>` — the bold-preamble form used by 327 of 327
  work-unit bodies in this repo and prescribed by `WU.template.md`. Every fixture was authored in
  the ATX form, so the unit test suite was green while the rule could not fire on a single real
  work unit, and the motivating incident it was chartered on (FEAT-2026-0066/T04) would have
  armed clean. The sibling slicer for acceptance criteria already handles both forms, which is
  the tell: when two slicers over the same document disagree about what a section looks like, at
  least one of them is being tested against a shape nobody writes. Rule: for any rule whose input
  is a document, copy at least one fixture verbatim out of the shipped template, and reproduce
  the feature's motivating incident as a fixture asserting the rule FIRES — a paraphrase of "the
  T04 shape" satisfies the acceptance criterion and misses the defect.

- [FEAT-LOOP-2026-0055/G1-CLOSE] **A cross-corpus sweep that a work unit's acceptance criteria require
  must be a driver-run gate, not an agent's self-reported observation.** The gate's definition of
  done required the new ERROR rule to report zero findings across every existing feature folder,
  and the producing work unit's criteria said "Any ERROR on an existing feature → stop,
  escalate". That unit reported `passed` on its first attempt. The close ran the same one-line
  sweep and found 15 ERRORs across 4 features — all false positives, all of which would have
  blocked arming on this repo's own work. A sweep is a single command with a countable output:
  the moment it is phrased as something an agent runs and describes, it is only as reliable as
  the agent's diligence on the attempt it was cheapest to skip. Rule: when a criterion is "rule R
  reports zero findings over corpus C", add it to `verification.yml` as a gate the driver
  executes, and treat any criterion whose evidence is a pasted command output as unverified until
  the close re-runs it.

- [FEAT-LOOP-2026-0055/G1-CLOSE] **A rule that refuses work must fire only on certainty and degrade
  everything else to a warning — a rule that guesses is worse than the defect it hunts.** The
  boundary check's first shipped form matched `produces:` paths against every backtick token it
  found in a Do-not-touch section, which turned an allow-enumeration ("These files change: … and
  one new test file `tests/foo.py`") into a deny-list and read a semantic qualifier ("every
  *existing* `check_*` function") as a literal glob. The result was 15 refusals across 4
  legitimate features and zero on the deadlock it was chartered to catch. The fix was not a
  better guess: it was scoping extraction to prohibition clauses and routing anything the
  scoping could not classify to WARN, which took the tree to zero ERRORs while still surfacing
  four genuinely ambiguous boundaries as advisory findings a human can confirm at arm time.
  Rule: for any validation that can block work, split the outcome three ways — fire on an
  unambiguous violation, warn on a match the rule cannot classify, stay silent otherwise — and
  size the ERROR leg by what it can prove, not by what it can pattern-match. A false refusal
  costs a human's trust in the whole check; a WARN costs them ten seconds.

- [FEAT-LOOP-2026-0055/G1-CLOSE] **A close whose gates pass but whose verdict is `not_met` is
  recorded as a passed attempt, so the rework it triggers is invisible to failure-class cost
  analysis.** Every `attempt_outcome` event in this feature carries `outcome: passed`,
  `failure_class: null`, `re_arm_count: 0` — and $11.08 of the $15.30 spent, 72% of the total,
  was a chartered repair work unit plus a discarded first close, both caused by a defect the
  first close found. Grouping portfolio spend by `failure_class` reports this feature as having
  cost nothing to rework. The under-run on the original implementation work (25% of estimate,
  four first-attempt passes) was the *signal* of the defect rather than a win: on a feature
  whose subject is rules that must actually fire, uniformly cheap first-attempt passes mean the
  gates are measuring the wrong thing. Rule: when reconciling planned against actual, count
  verdict-driven rework as its own line rather than letting it disappear into "passed" attempts,
  and treat a large uniform under-run on rule-authoring work as a prompt to check whether the
  rule has ever been observed firing on a real input.

- [FEAT-LOOP-2026-0053/G1-CLOSE] **A reference snapshot captured at a lifecycle event is meaningless
  for the feature that installs the capture, because that feature is already past the event.**
  Gate 1 shipped an immutable `PLAN.baseline.json` written at a feature's first dispatch, so
  that later gates can measure plan drift against the as-activated graph. This feature's own
  first dispatch happened hours before the call site existed, so its baseline will instead be
  written at the next driver invocation — from a PLAN.md that by then contains the next gate's
  drafted work units. The graph recorded as "as-activated" will be the post-drift graph, the
  drift classes will report clean, and the report will mean nothing. Write-once immutability
  makes this permanent rather than self-correcting: the very property that stops drift
  detection being gamed also freezes the wrong reference in place. Rule: for any mechanism
  whose reference state is captured at a lifecycle event, check at close time whether the
  installing feature is already past that event; if it is, say so explicitly in the
  retrospective and forbid the successor gate from treating the installing feature's own
  snapshot as evidence the mechanism works. The first honest test is the first feature that
  starts after the mechanism merges.

- [FEAT-LOOP-2026-0053/G1-CLOSE] **Sweep a new predicate over the whole real corpus at close, and
  read a uniformly not-evaluable result as an unproven approval path rather than a pass.**
  Running the new arm predicate over all 43 real feature directories cost one command and
  returned `would_arm: False` with every class `not_evaluable: no_baseline` on 43 of 43 — the
  designed fail-closed behavior, confirmed at scale instead of on fixtures, and worth having.
  But green-on-fixtures plus refuses-everything-on-real-input is precisely the evidence shape
  that hid FEAT-LOOP-2026-0055's defect, where a document-parsing rule passed every hand-authored
  fixture and could not fire on a single real work unit. A refusal path proven on the corpus
  says nothing about the approval path, and the approval path is the one that will meet real
  frontmatter, real `events.jsonl`, and a real review file for the first time in production.
  Rule: run the sweep, record the counts, and when the corpus is uniformly not-evaluable, name
  the approval path as unverified in `## What the loop did NOT verify` and carry it into the
  successor gate's risk list — do not let "no findings across the corpus" read as coverage.

- [FEAT-LOOP-2026-0053/G2-CLOSE] **A work unit that introduces a validation rule must be drafted
  against the fixtures that already exist, not only against real inputs — a sibling work unit's
  test fixture is an input too, and it is the one the gate actually runs against.** A WU added a
  new veto class requiring `planned_cost_usd` on every drafted work unit. The preceding WU's
  test fixture builder, written before that class existed, emitted frontmatter without the
  field. The new class therefore vetoed its sibling's fixture, and the failure surfaced as the
  *sibling's* test failing under a whole-suite signature — in a file the new WU's Do-not-touch
  clause forbade it to open. Three fresh sessions across two dispatch cycles each re-derived the
  same wrong hypothesis, because the evidence available to them was identical and pointed
  nowhere near a fixture builder; the driver escalated `spinning_signature_repeat` at $5.01 and
  774 seconds, and the fix was one field in one fixture. Note that the WU's satisfiability
  answer under `planning-discipline.md` §2 was present and correct — it reasoned about real
  inputs in their intended final state, which is what §2 asks for, and real inputs were never
  the problem. Rule: when a WU adds a rule that reads artifact X, grep the repo for existing
  fixtures that *produce* X and either confirm they satisfy the new rule or write the fixture
  amendment into the WU's scope at drafting time. Related: work units that touch disjoint source
  surfaces are not thereby independent — check fixture overlap before declaring them so.

- [FEAT-LOOP-2026-0053/G2-CLOSE] **A cost or usage aggregate that reads a per-cycle field silently
  under-counts every re-armed unit, and the error concentrates in exactly the work the aggregate
  exists to catch.** A feature-level budget predicate summed each work unit's `cost_usd`. That
  field is per-dispatch-cycle: the driver's re-arm fold moves the prior cycle's spend into
  `cumulative_cost_usd` and zeroes it, and the operator re-arm path zeroes it while recording the
  prior spend only in `re_arm_history[].prior_cost_usd`. Reconciling the predicate against
  `events.jsonl` at close found it reading $35.89 of a true $42.12 — 14.8% low, all of it the
  two re-armed units, i.e. precisely the over-budget work a budget brake is for. A sibling
  aggregate that had already been fixed for the fold path (#199) was still blind to the operator
  path, because that path zeroes without folding, so the guard `cost_usd == 0 means already
  folded` reads a never-folded unit as a folded one. Rule: any aggregate over per-attempt cost,
  duration, or token counts must sum every field the lifetime is spread across — and a close
  reconciling planned against actual should compute the same total from `events.jsonl` and
  compare, because the event log is the only surface that never loses a cycle.

- [FEAT-LOOP-2026-0053/G2-CLOSE] **An accumulation artifact with no reader delivers none of the
  value it was built to preserve — the gate that builds the writer must name the consumer or
  record a deferral with a home.** A feature whose whole premise was replacing four human gate
  reads with one PR read shipped, tested end to end, the mechanism that accumulates each
  unread gate's doubt into a feature-local review file. Nothing reads that file: a grep across
  every skill and every shipped template returned zero references outside the module that
  writes it and its own tests. Every acceptance criterion passed and the gate's definition of
  done was satisfied as written, because the criteria were scoped to accumulation. The
  checkpoint value the feature exists to preserve is nonetheless not delivered, and no gate
  owns the last hop. The shape is easy to miss precisely because writer-side tests are the
  natural ones to write and they all go green. Rule: when a gate ships a write-side mechanism
  whose purpose is to inform a later human or machine read, its definition of done must name
  the reading surface — or the close must enumerate the missing hop in `## What the loop did
  NOT verify` and hand it to the planning WU with a decision to make, rather than let a green
  gate imply an end-to-end path.

- [FEAT-LOOP-2026-0053/G3-CLOSE] **A path-prefix approximation that is sound as a safety property
  can still make the feature's headline case unreachable, and "accepted v1 limit" in the docs
  is not the same as saying so.** An arming predicate refused to auto-arm any gate whose
  drafted work units produce a path under the driver package prefix — the rule that stops a
  work unit editing its own judge. Every documentation file in the repo is also mirrored into
  that package as shipped data, so the prefix test could not tell a mirrored doc from a change
  to the predicate itself, and *any* gate shipping documentation fired the class. It was
  predicted at arming, accepted as a v1 approximation, and documented with the correct clearing
  action ("the human arms it; do not patch the predicate"). All of that was right and none of
  it changed the consequence: the most probable first encounter an operator has with the new
  autonomy mode is it refusing to arm, for a path-prefix artifact rather than a hazard, on a
  feature whose whole premise is fewer human stops. Rule: when a known approximation blocks the
  *typical* case rather than an edge case, the close must state the reachability consequence in
  the verdict — not only the class, its clearing action, and the fact that it was accepted.
  Naming the limit in a reference page tells an operator what happened; only the verdict tells
  the person deciding whether to adopt it that the headline number is currently out of reach.

- [FEAT-LOOP-2026-0053/G3-CLOSE] **A definition-of-done criterion must name the surface that
  *enforces* a property, not the one that *declares* it — a contract spread across registries
  that do not reference each other is satisfied exactly and still fails.** A work unit shipping
  a new documentation page had an acceptance criterion naming the drift guard's tracked-file
  set by variable and file. Three further test files each carried an independent copy of the
  same shipped-file list, and none of the four referenced the others. The first attempt did
  precisely what the criterion said, registered the page in the one named registry, and the
  suite refused it. Cost was one cheap attempt, and only because the assertion named the
  missing path directly — the same shape surfacing in a sibling work unit's fixture cost $5.01
  on the prior gate. Rule: before writing "verified by X" into a criterion, grep the repo for
  an existing member of the same list and count how many files match; name all of them, or name
  the whole suite rather than one member. Corollary for the close: a criterion satisfied to the
  letter that still failed the gate is a drafting defect worth recording even when its cost was
  trivial, because the cost is a property of how loudly the guard fails, not of the mistake.

- [FEAT-LOOP-2026-0053/G3-CLOSE] **A budget brake evaluated only *before* each unit's dispatch cannot
  observe the unit that overruns, so a gate can exceed its declared budget while the brake reads
  clean.** A per-gate `cost_budget_usd` was checked by a halt predicate that runs ahead of each
  work-unit dispatch. Spend inside the final unit of a gate is therefore structurally invisible
  to it: the gate ended $4.94 (15.7%) over its declared budget and the brake never fired, and
  the same gate's close under-predicted the overrun by more than half because it assumed the
  closing pair would repeat the previous gate's actuals when closing units are the very units
  the brake cannot see. The defect was then documented in the *next* gate's budget comment
  rather than fixed, which converts a driver bug into folklore that each gate re-learns. Rule:
  a spend guard needs a post-unit reconciliation as well as a pre-dispatch check, or the field
  should be named for what it is — an estimate-checker, not a brake. Related: any close
  reconciling planned against actual should compute the total from `events.jsonl`, which is the
  only surface that never loses a cycle, and should state gate spend against the brake rather
  than against the plan.

- [FEAT-LOOP-2026-0060/G1-CLOSE] **A registry derived from a corpus is derived from a lagging
  indicator: code paths that exist but have never executed are invisible to it by
  construction, and no amount of care in running the sweep recovers them.** A work unit was
  told to re-derive the driver's unsanctioned event types "from the corpus", did exactly
  that, found seven, and shipped an incomplete registry. Two further types — `gate_auto_armed`
  and `re_arm_rejected` — are emitted by real `build_event` call sites that have never fired
  in any recorded run. The next work unit derived from call sites, found both, and correctly
  blocked rather than editing the registry it exists to guard; the fix cost a full re-arm plus
  a gate-budget raise. The measurement decayed fast enough to make the point on its own: the
  roadmap row named 3 types, a deliberate corpus sweep one day before implementation found 7,
  the shipped union found 9 — 33% and 78% of the truth respectively. Rule: when a criterion
  asks for a set to be *computed*, name every source that can contribute a member and say
  which is authoritative when they disagree — "what has happened" (logs, corpus, telemetry)
  and "what can happen" (call sites, enum members, route tables) are different sets, and a
  guard built on the first silently under-covers. Corollary: bake the union into the guard
  itself, so a later derivation cannot regress to the cheap source.

- [FEAT-LOOP-2026-0060/G1-CLOSE] **A code comment that records a known gap as *precedent* converts
  a defect into a convention, and every subsequent author learns the defect as house style.**
  `loop.py` documented an unvalidated event type with "…`gate_reached` and `attempt_outcome`
  are the existing precedent for driver-local event types outside the envelope enum and
  per-type registry." The gap was known, written down, and framed as a pattern to follow; four
  more unsanctioned types arrived after it, and by the time it was measured 34% of every event
  the driver had ever emitted failed validation. The comment was also the *only* hit for a
  mandatory existing-mechanism grep — the search found the admission, not a mechanism. Rule:
  when documenting a limitation in code, write it as a defect with its cost ("X is not
  validated; this is a gap, see ISSUE"), never as precedent or prior art. And when an
  existing-mechanism search returns a comment acknowledging the gap rather than a mechanism
  addressing it, that is evidence the gap is load-bearing and under-owned, not evidence the
  decision was already made.

- [FEAT-LOOP-2026-0060/G1-CLOSE] **A close's consumer-visible contract list must be verified
  against the packaging manifest, not inferred from where a file lives — the one artifact
  whose entire job is accuracy about what consumers see is also the easiest to fill in from
  assumption.** This feature's close was instructed to treat a new `verification.yml` gate as
  the headline consumer-visible change, on the stated grounds that downstream projects
  upgrading the scaffold would gain a gate that could fail their builds. Checking the manifests
  rather than the file's plausible-looking location showed the gate script appears in no
  scaffold manifest and no shipped `verification.yml.example`, and a repo-wide grep returned
  three hits, all internal. The real shipped surface was a permissive schema plus three
  additive symbols: nothing downstream could go red. Rule: enumerate contract changes by
  grepping the packaging manifests and shipped templates for each changed path, and state the
  blast radius you measured rather than the one the work unit predicted. This cuts both ways —
  the same assumption that overstates risk here understates it when a file *is* shipped and
  nobody checked.

- [FEAT-LOOP-2026-0060/G1-CLOSE] **A test that exercises a guard's helper function is not the guard
  observed failing; only driving the real assertion proves the guard is not cosmetic.** A
  drift guard shipped with a self-check named "the guard fails on an unregistered type", which
  called the comparison helper directly with a synthetic input and asserted on its return
  value. That verifies the helper's arithmetic; it does not verify that the guard's actual
  test method fails, names the offender, or is even wired to the same derivation. The close
  re-ran the check properly — importing the test module, monkeypatching its derivation
  out-of-tree to inject a synthetic type, and executing the real test method — and confirmed
  a `FAILED (failures=1)` naming the offender in its message. Rule: when a criterion says "the
  guard is confirmed to fail", the evidence must be the guard's own assertion raising, with
  the failure message quoted. A helper-level check is a useful unit test and a false close.

- [FEAT-LOOP-2026-0041/G1-CLOSE/sandbox-git-temp-repo-errors] **The `git commit` exit-128 errors in
  `test_lint_closing.py` and `test_autosync_no_cwd_leak.py` are a command-sandbox
  artifact, not a regression — stop re-diagnosing them.** Signature: 11 errors,
  every traceback ending `subprocess.CalledProcessError: Command '['git', '-C',
  '/tmp/.../tmpXXXXXXXX', 'commit', ...]' returned non-zero exit status 128` in a
  throwaway temp repo. Three consecutive WUs of one feature each spent attention
  independently establishing this. Rule: when a sandboxed suite reports errors whose
  tracebacks are all `git` subprocess calls against temp directories, re-run just
  in the run log rather than in whatever the agent happened to do by hand.

- [FEAT-LOOP-2026-0041/G1-CLOSE/one-renderer-two-callers] **When one format must be identical across two entry
  points, ship one renderer, make both entry points callers, and assert
  byte-identical output.** The interactive skill and the headless CLI both build a
  model and call the single `render()`; neither holds a marker string or a
  section-heading template of its own, and a test greps each caller's source for the
  marker literal and heading templates to keep it that way. The equality assertion is
  on the rendered *strings*, not field-by-field — a field-wise comparison passes while
  whitespace, ordering, and marker placement silently diverge, which is exactly the
  drift a downstream parser then has to absorb. Rule: for any "identical output from N
  surfaces" criterion, the oracle is `assertEqual(render_a(x), render_b(x))` plus a
  no-restated-template check on each caller.

- [FEAT-LOOP-2026-0034/G1-CLOSE/hand-check-the-invariants-before-automating-them] **Before
  drafting a feature that automates a check, run that check by hand over the real corpus
  — the result decides whether the feature's headline criterion is satisfiable on
  arrival, and it is usually cheaper than one blocked attempt.** This feature's gate
  asserts "the new lint exits 0 on this tree", which is unsatisfiable if the tree carries
  rot. Checking the four invariants by hand at draft time found two live violations,
  which were then repaired in a commit *ahead* of the feature — turning a day-one-red
  gate into a green one and letting `PLAN.md` state the exact inherited state (30 anchors
  here, 39 there, zero duplicates, four `blocked` rows all carrying their block). Both
  implementation WUs then landed first-attempt and under estimate, because neither spent
  an attempt discovering the problem the feature was about. Rule: `planning-discipline.md`
  §2's satisfiability question has an operational answer for any check-shaped feature —
  execute the check manually first. Then make the *repair* a separate commit before the
  feature and say so in `PLAN.md`, because a feature that both repairs and checks cannot
  demonstrate its checker ever fires. Corollary the close must record: when the tree is
  cleaned first, every red-before test is a **fixture**, and the suite's green does not
  prove the checker fires on real producer output — say so, or a reader concludes the
  lint found nothing because there was nothing to find.

- [FEAT-LOOP-2026-0034/G1-CLOSE/re-verify-the-producer-not-the-audit] **A defect described in a
  roadmap row is a dated observation, not a current fact; before a close repeats it, drive
  the *producer* and read what it emits today.** Three planning documents — the roadmap
  row, `PLAN.md`, and the close WU body — all asserted that `auto_archive_feature`
  "produces rot shapes 3 and 4 on every run", inherited unchallenged from an audit ~5 days
  older than the feature. Driving the real function over a temp-directory copy of the real
  corpus, for all 9 archivable features, produced **zero** instances of either shape: both
  had been fixed in the producer in the interim (its section regex now stops at the next
  `<a id="`, and it strips its own preceding anchor). What *is* still live is a third shape
  the documents did not name — the archiver moves a section without rewriting the refs
  pointing at it or carried inside it, so 2 of 9 archives introduced two dead refs each,
  one in each direction. Rule: when a feature exists to catch a defect, the close's
  evidence for "the defect is still outstanding" must be an executed run of the producer
  with the findings quoted — never a restatement of the motivating audit. The stale-shape
  failure is asymmetric and quiet: had the shapes been fixed *entirely*, the close would
  have shipped a confident claim about a defect that no longer existed, with a green gate
  agreeing. This is also the cheapest way to satisfy "the checker has met real producer
  output" when the tree was cleaned before the feature ran — copy the corpus to a temp
  dir, run the producer, lint the result, diff the findings against baseline.

- [FEAT-LOOP-2026-0073/G1-CLOSE/measure-every-error-class-not-just-yours] **Before authoring a
  criterion of the form "zero X corpus-wide", run the checker over the real corpus and read
  the breakdown by *every* class it can report — not only the class the feature is about.**
  FEAT-LOOP-2026-0060 measured `event_type` failures, found zero, and authored "the validator
  reports zero total errors" while its Do-not-touch list forbade the only file that could
  deliver them; 285 `correlation_id` failures it never looked at made the criterion
  unsatisfiable by construction. Cost: one blocked attempt, $4.48, and a whole follow-up
  feature. This feature ran the same measurement *first* — `288 errors, by kind
  {'correlation_id': 288}, shapes G<n>-CLOSE 101 / G<n>-PLAN 87 / …` — and recorded it in
  `PLAN.md` as the satisfiability answer, so both WUs landed against a criterion that was
  known reachable. Rule: a "zero errors" criterion's satisfiability evidence is a
  **breakdown, not a total**. Report counts per class; a zero in your class with a non-zero
  elsewhere is exactly the shape that passes review and fails execution. Corollary the plan
  should state up front: the total will have moved by the time the WU runs, so commit to the
  *distribution* ("no new error class") as the block criterion and say explicitly that a
  larger count of the same class is time passing, not a discrepancy. Companion to
  [FEAT-LOOP-2026-0034/G1-CLOSE/hand-check-the-invariants-before-automating-them], which says run
  the check by hand; this says read all of what it prints.

- [FEAT-LOOP-2026-0073/G1-CLOSE/never-invite-what-produces-forbids] **A WU body must not invite a
  change that its own `produces:` list makes impossible — rename permissions, "move this if
  it fits better", "split the file if it grows" are all mutually exclusive with a declared
  path, and the guard is machine-checked while the invitation is prose.** T02's body said
  "rename it if the name no longer fits" while `produces:` declared
  `.specfuse/scripts/event_type_gate.py`. Rename, and the presence gate fires `DELIVERABLE
  MISSING`; keep the name, and the only honest diff lives in another WU's forbidden file, so
  the declared path shows no change and the cross-check fires `FILES_CHANGED MISMATCH`. No
  correct execution satisfies both, which is why three fresh sessions converged on the same
  signature before escalating `spinning_detected` — $5.47, 63% of the feature's total spend,
  on an authoring defect. Same class as the contradiction that halted FEAT-LOOP-2026-0042's
  baseline; that makes two. Rule when authoring: read the body against `produces:` line by
  line and delete any sentence that permits a path to differ from what is declared. Rule when
  re-arming: three attempts with an identical failure signature means **amend the body, do
  not retry it** — and when you withdraw an invitation, say inline that it was withdrawn and
  why, or a future reader helpfully reinstates it. Cosmetic improvements a WU notices in
  passing (this one was a genuinely bad file name) are a follow-up bug, never an in-scope
  option.

- [FEAT-LOOP-2026-0073/G1-CLOSE/passing-attempts-leave-no-measurement-trail] **If a WU's
  acceptance criterion is "measure X and record the numbers", name the artifact the numbers
  land in — a passing attempt leaves no `work/` note and the squash commit body carries no
  RESULT block, so the measurement dies with the session.** T01's criterion 9 required
  reporting the corpus error count and breakdown before and after. It passed on attempt 2, so
  no `work/FEAT-2026-0073_T01/` directory was ever created, and its squash commit is the bare
  `feat:` subject. At close time the only in-repo trace of T01's figure was a *different*
  commit restating `PLAN.md`'s drafting-time 285/38 — which is the exact
  restate-the-planned-number defect FEAT-LOOP-2026-0063 exists to prevent, reproduced in prose
  because the real measurement was unrecoverable. The close had to re-derive it (288/39, +3
  `G<n>-CLOSE` from three features closing in between). Rule: measurement criteria must write
  to a durable path — a committed fixture, a section in a doc the WU already `produces:`, or
  a test that prints the number so it survives in the run log. Asymmetric failure: the loop
  looks fine (the WU passed, the gate is green) right up until a close needs the number and
  finds only a restatement of the plan.

- [FEAT-LOOP-2026-0042/G1-CLOSE-INTERMEDIATE/oracle-vs-moving-head] **A test that diffs the
  working tree against `git show HEAD:<path>` is green exactly once — in the session
  that writes it — and red forever after the driver commits that session.** A WU
  asserting "my change to this document is purely additive" implemented it as a
  `difflib` over working-tree-vs-`HEAD`, asserting lines added > 0 and lines removed
  == 0. It passed the driver's verification, because the driver verifies *before* it
  commits; the commit then made `HEAD` identical to the working tree, and the
  assertion has failed on every run since — including CI — with `AssertionError: 0 not
  greater than 0`. The failure is invisible to the producing WU by construction and
  invisible to the closing WU's own gate set (`plannext` runs `lint_plan.py`, not the
  suite); only `close-discipline.md` §1's fresh full-suite re-run surfaced it, one
  work unit before gate 2 would have been armed on a red branch. Rule: a committed
  test may never take `HEAD` (or `main`, or "the previous commit") as its reference
  point — `HEAD` moves under it and the test measures the driver's commit cadence
  rather than the property. Pin to an immutable SHA the feature already records
  (`GATE-NN.md`'s `baseline.sha`), embed the expected prior text as a fixture, or —
  usually best — assert the structural property directly (the section exists, the
  preserved anchors are all still present) instead of a diff shape. Generalizes to any
  "only additive", "unchanged since", or "no drift from" criterion.

- [FEAT-LOOP-2026-0042/G1-CLOSE-INTERMEDIATE/ephemeral-runner-state-fails-open] **On an
  ephemeral runner, a guardrail whose state lives on local disk does not weaken — it
  disappears, silently, while still reading as present in the source.** "One fix run
  per fingerprint" and "a daily cap" were both one-line temptations to a state file.
  The runners are a GitHub Actions container today and an AKS CronJob tomorrow, so
  each invocation starts with an empty disk: the per-fingerprint guard would fire once
  per *run* rather than once ever, and the daily counter would never reach its cap.
  Nothing errors, no log line appears, and code review sees a rate limiter. The fix
  was to hold the state where the work already lives — an HTML-comment marker on the
  GitHub issue, reusing the existing module's marker convention rather than inventing
  a second ledger — and to derive the count from that state on every read instead of
  maintaining a counter anyone would have to keep in sync. Rule: for any cross-invocation
  guarantee (dedupe, rate limit, cap, backoff, "already did this"), first ask where
  the process's memory actually survives to; if the answer is "the runner's disk" and
  the runner is ephemeral, the guarantee is decorative. Prefer state co-located with
  the durable artifact the work is about, and prefer re-deriving over counting.

- [FEAT-LOOP-2026-0042/G1-CLOSE-INTERMEDIATE/roadmap-row-verbs-are-claims] **A roadmap row's
  verbs are unverified capability claims; run the existing-mechanism search against the
  verbs, not just the nouns.** A row promised to "auto-fire headless `/fix-bug NN`"
  behind a new dial. The dial existed and was validated — the *nouns* checked out — so
  the row read as pure wiring. The verb did not: the skill was titled "(interactive)",
  halted for a human at seven points, and had no headless mode to invoke. Caught at
  draft time by `planning-discipline.md` §1, which cost one properly-scoped $3.50 work
  unit; caught mid-attempt it would have cost a blocked WU or silent scope creep inside
  a wiring unit. Roadmap rows are written before the work and are not re-verified when
  the feature is drafted, so every capability a row treats as pre-existing is an
  assumption with no owner. Rule: when drafting from a roadmap row, list the row's
  verbs ("fire", "invoke", "publish", "roll back") and grep for the concrete mechanism
  each one names, exactly as §1 requires for the nouns — a row that says "just wire up
  X" is the highest-risk shape, because "just" is doing the estimating. Record in the
  retrospective that the row's premise was wrong, so the next feature reading the same
  row is not misled the same way.

- [FEAT-LOOP-2026-0042/G2-CLOSE/result-block-yaml-subset] **A RESULT block that opens with a
  YAML folded or literal scalar (`summary: >`, `evidence: |`) is unparseable by the
  driver, and an honest `status: blocked` is silently recorded as `passed`.** A work
  unit ended with a well-reasoned `blocked` — one acceptance criterion marked
  `met: false`, a `blocked_reason` naming the gap — and the driver recorded
  `outcome: passed`, `agent_status: complete`. Reproduced against the exact recorded
  text: `parse_result_block()` returns `None` because `_miniyaml.parse` raises
  `MiniYAMLError line 2: literal/folded block scalars unsupported` on the `summary: >`
  line, *before* it ever reads `status`. `agent_reported_blocked()` then returns
  `(False, None)` — its documented contract is that a malformed block "falls through to
  `verify()` as usual" — and `verify()` passed, because the WU's gate set (`tests`,
  `lint`, `security`, `coverage`, `leak-scan`) cannot see a criterion like "a pull
  request exists". The forgiving-parse decision is right in isolation: the alternative
  is crashing the driver on free-form LLM output. What is wrong is that the fall-through
  is **indistinguishable from a well-formed pass**, in both directions — the agent has
  no way to learn its report was discarded, and the operator reading `events.jsonl` sees
  a clean gate. Rule, for agents: keep the RESULT block inside the parser's subset —
  plain scalars and simple lists, no `>`/`|`, no anchors; a multi-paragraph `summary` or
  `evidence` belongs in the prose above the block, not in it. Rule, for drivers and any
  agent-to-orchestrator contract: an *unparseable* report is a third state, not a
  synonym for "no objection". Record it as its own outcome (`result_block_unparseable`),
  surface it in the attempt event, and never let the absence of a signal read as the
  presence of a positive one. Generalizes to every hand-rolled parser sitting between an
  agent's self-report and an automated decision.

- [FEAT-LOOP-2026-0042/G2-CLOSE/green-gate-narrower-than-criteria] **When the automated gate
  set is narrower than a work unit's acceptance criteria, the agent's self-report is the
  only oracle for the difference — so discarding it discards the whole verification.**
  A live-run WU's real criteria were "quote raw `gh` output", "name the pull-request
  number", "state that nothing was merged". No gate in any gate set can evaluate those;
  the `code` set checks the suite, the linter, `bandit`, coverage, and a leak scan, all
  of which were green on a tree where the central claim had failed. The gap is
  structural, not a mistake in the drafting: some criteria are only checkable by a
  session that watched the command run. Rule: when a WU's criteria include claims no
  gate can evaluate, say so in the WU itself, and treat the agent's RESULT as
  **load-bearing verification** for exactly those criteria rather than as advisory
  commentary on top of the gates. Corollary for closes: a green gate on such a WU is
  evidence the gates passed and nothing more — re-read the producing WU's own report
  before repeating its `done` as a fact.

- [FEAT-LOOP-2026-0042/G2-CLOSE/registered-is-not-provisioned] **Registering an identifier in
  a code-side registry does not create it in the external system; the first live call is
  where that distinction gets discovered.** A label was added to `LABEL_REGISTRY`
  one gate ahead of its consumer *specifically* to avoid a known failure where code
  queried a label the registry did not declare — and the first live run still crashed
  with `gh issue edit --add-label` exiting non-zero, because the label had never been
  created on the actual repository. Registration and provisioning are two steps with two
  owners: the registry is a compile-time-ish declaration, the provisioning pass is a
  runtime action somebody has to run against each target. Rule: for any registry of
  external names (labels, topics, queues, buckets, webhooks, feature flags), the code
  path that *uses* a name must either tolerate its absence or provision it on demand —
  and the feature that adds the name must name which of the two it chose. "It is in the
  registry" answers a different question than "it exists". Applies identically to
  anything a scaffold declares and a downstream project is expected to sync.

- [FEAT-LOOP-2026-0042/G2-CLOSE/live-tests-fire-when-unsandboxed] **A skip-guarded live test
  is skip-guarded on the sandbox, not on intent — so any later session that runs the
  suite unsandboxed silently reaches the real external system.** A live-reach test was
  written correctly: it skips by name when `gh` is unauthenticated, which is the state
  inside the command sandbox, so it never fires during normal gated runs. The terminal
  close then had to re-run the suite unsandboxed — because ~11 unrelated tests are
  falsely red under the sandbox — and in doing so created and closed scratch issues on
  the live repository, from a work unit explicitly forbidden to reach it. Nothing
  errored and nothing warned; the skip condition simply stopped being true. Rule: gate a
  live test on an **explicit opt-in** the environment cannot supply by accident (an env
  var like `SPECFUSE_LIVE=1`, a marker/tag excluded from the default run), never on the
  ambient availability of the credential it needs — availability is a property of who is
  running the suite, not of whether they meant to fire. And when a close is obliged to
  re-run oracles fresh, read the suite's live-reach inventory first: `close-discipline.md`
  §1 and a live test are on a collision course by default.

- [FEAT-LOOP-2026-0059/G1-CLOSE/classify-beats-prose] **A contract that makes the party with
  the context emit one bounded token beats one that asks them for prose — because every
  downstream reader then gets a mechanical answer instead of a reading.** A hedged
  close's follow-up record required three prose fields (criterion, why unverifiable,
  re-run condition) and no classification. Two consumers needed the same thing from it —
  is `met` reachable at all? — and neither could get it: the operator reverse-engineered
  it from four paragraphs, and the acceptance skill could only quote. Adding a required
  `kind:` from a closed four-value set moved that answer from "read carefully and infer"
  to a one-line function over the set of kinds. The generalization is not about hedged
  verdicts: whenever a producer's prose is repeatedly parsed by consumers for one
  recurring decision, add a required enum field written **by the producer** and compute
  the decision from it in **one** place. Two corollaries earned the hard way. (a) The
  producer writes it, never a reader — the close knows why a criterion went unmet
  because it just tried to meet it; a reader sees only the prose afterwards, and a
  confident guess on an ambiguous entry is worse than an unclassified one. (b) Scope the
  new requirement to records written **after** it ships, not to a corpus sweep — two
  pre-existing records without the field would have made the lint red on arrival and
  unfixable without rewriting closed history, and "the check reads only the artifact
  currently under lint" is a testable property, not a promise.

- [FEAT-LOOP-2026-0059/G1-CLOSE/never-vs-not-here] **A "no test can assert this" category
  needs the *who* and *when*, not just the *whether* — otherwise every claim the suite
  is silent about gets filed as permanently unassertable.** Classifying a follow-up as
  "whether the new output actually helps a human decide faster", the first instinct was
  the never-assertable category, because *"no test can measure this"* pattern-matches to
  "not assertable, ever". It was wrong: no test can measure it, but a named party (an
  operator) at a named moment (the next real run) can, which makes it upgradeable and
  changes the verdict ceiling and therefore the operator's options. The line that
  resolves it: **ever-unassertable means nobody can assert it, at any time, by any
  means; externally-verifiable means no automated check *here* can, but somebody
  specific can, later.** If a taxonomy has both categories, its definitions must draw
  that line explicitly — a one-line gloss like "not assertable, ever" does not, and the
  failure mode is silent and one-directional: over-filing under "never" makes work look
  permanently impossible, and nobody re-audits an entry marked never.

- [FEAT-LOOP-2026-0059/G1-CLOSE/signing-agent-in-sandbox] **A command sandbox that denies the
  commit-signing agent socket turns every test that builds a scratch git repository red,
  with an error that names neither the sandbox nor the test.** Five tests failed with
  `error: Couldn't get agent socket?` / `fatal: failed to write commit object` /
  `returned non-zero exit status 128` from a `git commit` inside a temp-dir fixture —
  because commit signing is configured globally and the signing agent's unix socket is
  outside the sandbox, not because anything under test was broken. All five passed
  unsandboxed. Rule for any session obliged to re-run oracles fresh: before reporting a
  serves both surfaces, while the *writing* genuinely happens twice, at two compression
  levels — six sentences of context in the retrospective, one clause in the changelog.
  The near-free version is only available in one direction. Writing the one-liners
  first forces you to decide what the change **is** before you write the paragraph
  explaining why it matters, and the paragraph comes out better; writing the prose
  first and "extracting" entries from it means summarizing your own summary — one more
  lossy hop, which is exactly the degradation a release-time generator produces, just
  performed by hand. Two corollaries. (a) **Name the second audience.** An artifact a
  ceremony produces and nobody reads is the failure being repeated, not fixed — before
  adding any close deliverable, say who reads it and when. (b) **Classify by the
  consumer's experience, not by the diff.** The one item of six that was hard to
  classify was a new lint check: unambiguously an addition in the diff, unambiguously
  breaking from a downstream project's chair, where it starts failing a close that
  passed last week. The consumer's chair is the tiebreak. Sibling of
  [FEAT-LOOP-2026-0059/G1-CLOSE/classify-beats-prose], which is the same move one level up:
  make the party holding the context emit the bounded token.

- [FEAT-LOOP-2026-0064/G1-CLOSE/patch-the-instance-ask-why] **Patch the instance, ask what
  authoring shape produced it, or it ships again — and the trigger for "ask why" is the
  SECOND occurrence, not the third.** A `python3 -m pytest` subprocess in a repository
  where pytest is a dependency of nothing shipped **five times across three work units
  in two features** (FEAT-LOOP-2026-0042/T02; FEAT-LOOP-2026-0059/T02; FEAT-LOOP-2026-0059/T03) before
  anyone wrote `tests/test_no_pytest_subprocess.py`. Every instance was individually
  patched and every patch was correct, which is precisely why nobody escalated: a fixed
  defect looks finished. The root cause was never in the tests — it was a recurring
  **work-unit acceptance-criterion shape**, "run suite X by name and quote the result",
  which invites reaching for a runner instead of loading the suite in-process. The
  batches also landed inside a single feature, as close as this loop gets to being told
  twice in one sitting, and the fourth and fifth instances still shipped. Rule for any
  session fixing a defect it has seen before: before writing the patch, ask **what
  authoring shape produced this**, and if the answer is a template, a rule, or a
  criterion phrasing rather than this one file, the deliverable is a guard plus a fix to
  that shape — a repeat is a defect in the thing that generates the code, not in the
  code. A guard that fires on the *shape* (AST over the tree, one test) costs about the
  same as the third patch and retires the whole class. Companion to
  [FEAT-LOOP-2026-0039/G2-CLOSE], which names the specific criterion-writing mistake; this
  entry is the general escalation rule that would have caught it two instances earlier.

- [FEAT-LOOP-2026-0067/G1-CLOSE/state-not-value] **A guard that infers "already done" from a
  value cannot distinguish it from "never happened" — replace the inference with an
  explicit marker, do not improve the inference.** Four instances in this driver.
  `detect_rearm_dispatch` read `cost_usd > 0` to mean "a fold is owed", where a zero
  means *the prior cycle cost nothing* or *a prior fold already moved it*; the fold
  silently skipped and the spend survived only in `re_arm_history[].prior_cost_usd`.
  **#306**: a frontmatter scan advanced its index to `len(lines)` and the caller read
  the terminal value as "closing `---` found", so *found it* and *ran off the end*
  were the same number — an unterminated block parsed the whole document as
  frontmatter and blamed an arbitrary body line. **#593** (the presence half, not the
  timing half — see below): a directory satisfied the `produces:` presence gate,
  exists-and-non-empty, while failing the diff match, so *the deliverable was
  produced* and *a directory happens to sit at that path* were the same truthy value.
  **And the fix's own migration**, which is the instance worth remembering: folding
  `re_arm_history[].prior_cost_usd` into `cumulative_cost_usd` without resetting
  `cost_usd` double-counted a work unit that was re-armed and never re-dispatched,
  because offline `cost_usd` means *prior cycle* or *current cycle* depending on
  history the file does not state. Rule: when a check answers "has X already
  happened", the answer must come from a field whose only job is to record that X
  happened — a marker, a counter, a monotone cycle number, written in the same
  atomic write set as the effect it marks. Never from a value the effect *also*
  produces as a side effect, however reliable that side effect looks; that reliability
  is a coincidence and the debugging cost when it breaks is a silent wrong number, not
  a crash. Two corollaries. (a) The marker must be stamped with the effect, not after
  it — a partial write leaving the effect applied and unmarked is worse than the
  inference it replaced. (b) Removing a value guard removes whatever protection it
  gave *by accident*: `cost_usd > 0` prevented a double-fold because a fold zeroes
  `cost_usd`, so the replacement had to provide idempotence deliberately and prove it
  by calling twice. **Scope note, checked rather than assumed:** #593's *headline* —
  a correct check running post-session instead of pre-dispatch, $6.42 across three
  identical refusals — is a **timing** defect and this pattern does not hold on it.
  Do not cite #593 as a value-ambiguity instance without naming which half.

- [FEAT-LOOP-2026-0067/G1-CLOSE/read-site-is-the-invariant] **A guard that reads a field is
  not the same guard when it runs somewhere else — before moving a read, ask what the
  old call site guaranteed that the new one does not.** `fold_cumulative_on_rearm` may
  read `cost_usd` safely because it runs at dispatch, where the field provably holds
  the prior cycle. A migration module reading the same field offline inherited the code
  and not the guarantee: offline, `cost_usd` holds the prior cycle for a unit that was
  never re-dispatched and the current cycle for one that was, and nothing in the file
  says which. The invariant lived in the **call site**, not in the field, so the copied
  read was silently wrong on exactly the shape the fixtures did not model. Rule: when
  lifting a field read out of the function that owns it — into a migration, a lint, a
  report, an offline audit — write down the precondition the original call site
  established, then either assert it at the new site or find a field that carries it
  unconditionally. A cross-check against another source proves the value you are
  *using* is correct; it does not prove the same money is not already recorded
  somewhere else in the same file. Companion to
  [FEAT-LOOP-2026-0067/G1-CLOSE/state-not-value], which is the same defect stated as a
  contract rule; this entry is the reviewer's question that catches it at authoring.

- [FEAT-LOOP-2026-0067/G1-CLOSE/hedge-is-machinery] **Write a hedged verdict's follow-up
  entry as a specification, not as a regret — a re-run condition precise enough to
  author a work unit from is what turns `partially_met` into a fix instead of a dead
  end.** `close-discipline.md` §2 requires the record; this feature is the first
  end-to-end demonstration in this repository that the record *pays*. The close
  reconciled every re-armed WU's frontmatter against its own `events.jsonl` — a
  measurement none of its own acceptance criteria asked for — and found a defect the
  feature had introduced. It was structurally forbidden from fixing it: the module
  belonged to another WU and the damaged record to an already-`done` feature, both on
  its **Do not touch** list. So it wrote FU-1 naming the exact branch, the exact
  tolerance the branch should compare against, the one record to repair, the
  no-invented-numbers constraint, and the exact reconciliation table that would prove
  the repair. The operator armed a fix WU against that text; the WU passed first try
  at $1.38; the re-armed close re-ran the same table and the hedge cleared to `met`.
  Rule for any close returning `met_locally` or `partially_met`: the follow-up entry
  must be authorable-from — a reader must be able to write the fix WU's acceptance
  criteria out of it without re-deriving the diagnosis. "Needs more investigation" and
  "revisit when X is clearer" fail that test and are how a hedge becomes permanent.
  Two supporting details worth copying. (a) **The entry must also say what is
  deliberately excluded, by name.** FU-1 excluded a pre-existing $9.23 under-count on
  a different record that `PLAN.md` had scoped out at plan time — so the fix WU could
  not accidentally widen, and the re-close could not quietly claim a cleaner number
  than the plan authorised. (b) **A close that only asserts cannot produce this
  entry.** The defect was invisible to every criterion and to the full test suite; it
  surfaced only because the close computed a sum and compared it to another sum.
  Companion to [FEAT-LOOP-2026-0067/G1-CLOSE/read-site-is-the-invariant], which is the
  defect FU-1 happened to be about; this entry is about the record, not the defect.

- [FEAT-LOOP-2026-0057/G1-CLOSE/no-unit-owns-the-seam] **When a feature's value is that an
  existing code path starts calling something new, one work unit must own the call
  site, and its acceptance criteria must assert the call — not the callee.** Every
  acceptance criterion in this feature's three implementation units was satisfiable by
  a module in isolation: a red→green test on the module, an import of its symbols, a
  structural guard on a config key. All three passed honestly, first or second try, at
  60% under estimate — and the driver still does not read the two frontmatter keys the
  feature exists to add. `WorkUnit` gained no `prep` or `oracles` field, `load_wu`
  gained no parse branch, and nothing imports either new module outside its own test
  file. The close found it by grepping for callers of every symbol the units declared
  in `produces_driver_helper` and by loading a real WU file through `load_wu`: a unit
  declaring `prep: [code]` and `oracles: [oracles]` returns the identical empty
  outcome as one declaring nothing, because `resolve_prerun_sets` reads
  `getattr(wu, "prep", None)` and the attribute does not exist. Rule at authoring
  time: for any feature whose goal sentence contains "the driver/pipeline/runner now
  does X", name the file and function of the call site in some unit's `produces:`, and
  write at least one criterion whose oracle **fails if the call is deleted**. Two
  corollaries. (a) **A symbol-existence check proves existence, not integration.**
  `produces_driver_helper` plus `python3 -c "from … import foo"` is a real and useful
  guard — it fills the gap where a green test suite cannot detect an absent symbol —
  but it is silent on whether anything calls `foo`, and both units here declared their
  symbols accurately while the feature went unwired. (b) **Scope boundaries that
  correctly protect a seam can also orphan it.** This feature's `PLAN.md` scoped
  `verify()`, `_run_gate_set`, and `extra_gates` out by construction, which was right
  and is why sibling units stayed green — but "do not modify the exit path" was never
  paired with "one unit adds the pre-dispatch call", so the seam was protected by
  three units and crossed by none.

- [FEAT-LOOP-2026-0057/G1-CLOSE/feature-oracle-is-a-different-question] **Re-running every
  producing unit's own oracle is not the feature-level re-run `close-discipline.md` §1
  asks for; a close must ask a question no unit's criteria asked.** Fifteen oracles
  re-ran green in this close — three scoped red→green tests, two symbol imports, a
  structural config guard, and the full sixteen-entry `code` gate set at 2325 tests
  and 93% coverage — and not one of them could observe the defect, because none of
  them asserts on the path the feature was supposed to change. The escalation trigger
  for "a re-run oracle disagrees with a producing unit's self-report" correctly did
  not fire: no oracle disagreed, every unit's `done` was honest, and the definition of
  done was still unmet. Rule: a close's re-run must include at least one measurement
  derived from the **gate's definition of done**, not from the union of the units'
  criteria — the composite question the units were each individually too small to ask.
  Cheap forms that work: grep for callers of every symbol the units declared, load a
  real artifact through the production parser rather than a test double, or run the
  feature's headline sentence as a one-line probe. Companion to
  [FEAT-LOOP-2026-0057/G1-CLOSE/no-unit-owns-the-seam], which is the authoring-time half of
  the same failure; this entry is the close-time detection.

- [FEAT-LOOP-2026-0057/G1-CLOSE/close-is-blind-to-its-own-ledger] **A work unit's
  `attempt_outcome` events are buffered and flushed only at its terminal outcome, so a
  close reading `events.jsonl` mid-session sees every prior unit and **nothing about
  itself** — including nothing about its own earlier attempts. State the close's own
  spend from frontmatter, and never from memory.** (Corrects this entry's first
  version, which read the same observation as "a guard-refused close attempt leaves no
  event at all". It does leave one: `emit_attempt_outcome` appends to the in-memory
  `wu_events` list, and `flush_events` writes the batch when the WU reaches
  `done`/`blocked_human`. A close authored mid-flight sees a file that genuinely holds
  zero events for its own correlation ID, and generalising from that to "the ledger is
  never written" was wrong — the events for a $10.69 two-attempt close appeared on
  disk the moment it completed.) Two practical rules follow. (a) For a close whose
  cost-analysis criterion names its own estimate: `events.jsonl` cannot answer it, but
  a **re-armed** close can, because the driver folds the prior cycle into
  `cumulative_cost_usd` / `cumulative_duration_seconds` and stamps
  `folded_through_re_arm` — read those, say the source is frontmatter, and state
  this pass's own spend as not-yet-written rather than estimating it. (b) A
  `closing_requirements` guard refusal produces an `attempt_outcome` whose `outcome`
  names the guard (e.g. `closing_deliverable_missing`) while `failure_class` and
  `failure_signature` are both **null** and `files_touched` is `[]` — so a
  failure-class breakdown that groups only on `failure_class` silently drops the most
  expensive attempt in the feature. Group on `outcome` too. Here that one refused
  attempt was $5.73 of a $19.87 lifetime, 29%, for a missing `CHANGELOG.md` append.

- [FEAT-LOOP-2026-0057/G1-CLOSE/informational-output-has-no-verdict] **Do not run
  informational captured output through a pass/fail verdict selector — it will
  confidently report that the verdict is missing, and tell the reader to go run the
  command themselves.** `format_oracle_capture` budgets each captured `oracles` entry
  through `select_gate_report_lines`, which was the right budgeting primitive
  (FEAT-LOOP-2026-0068's verdict-aware selection, versus a positional tail) and the wrong
  *semantic* one. An `oracles` entry is informational by construction — `git log
  --oneline -20` has no pass/fail summary and never will — so every captured block,
  including short complete untruncated ones, comes back carrying `NO VERDICT FOUND:
  the gate command produced no recognisable pass/fail summary anywhere in its output —
  the lines above are the tail only, and may be unrelated to the failure. Run the
  command directly.` Both halves are actively harmful: the claim is false for a
  complete capture, and the instruction is the exact re-derivation the injection
  exists to eliminate — and in this repo's case, the reading agent is a close WU whose
  **Do not touch** list forbids running those `git` commands at all. Rule when reusing
  a gate-shaped primitive for a non-gate purpose: check whether its *failure* text is
  addressed to the same reader. Budgeting, truncation, and line selection generalise
  across gate and non-gate output; verdict language does not, and a banner authored
  for "this gate failed and you should investigate" reads as an instruction when it
  lands in a prompt. **Extended by the third close, which measured where the banner
  actually comes from:** `_run_gate_set` composes each result's `report` string from
  `select_gate_report_lines` output *before* returning it, so by the time an
  oracle-specific formatter sees a report the banner is already inside it. Filtering
  it downstream in `format_oracle_capture` therefore edits a copy, not the source —
  see [FEAT-LOOP-2026-0057/G1-CLOSE/fixture-must-come-from-the-real-producer] for how that
  turned a green fix into a live defect.

- [FEAT-LOOP-2026-0057/G1-CLOSE/fixture-must-come-from-the-real-producer] **When a work
  unit fixes a function whose input is produced by other code in the same repo, its
  test must build that input by calling the real producer — a hand-written fixture
  can green a fix that never runs in production.** T06 was armed to stop captured
  oracle blocks carrying a false `NO VERDICT FOUND ... Run the command directly.`
  banner. It shipped in one attempt at $0.68 against a $2.50 estimate, with a new
  named test, every existing test still passing, and the full `code` gate green — and
  the very next close session found the banner in its own injected prompt. The
  fixture was `"\n".join(f"abc{i:04d} commit message {i} " + "x"*40 for i in range(300))`:
  a raw ~18 KB log, hand-built, containing no banner. Production input is
  `_run_gate_set`'s report — a fenced block with the banner already composed in, and
  usually small enough to skip truncation entirely. The test therefore matched
  neither condition under which the defect occurs. Rule at authoring time: for a
  formatter/parser/filter fix, name the producing function in the WU body and require
  at least one criterion whose fixture is obtained by **calling it**, not by writing
  a string that resembles its output. The cheap version is one line — build the input
  with the real producer, assert on the real consumer. Corollary: a suspiciously
  large underspend on a fix unit is worth a second look. T06 was the cheapest unit in
  a seven-unit feature and the only one that did not do its job; the same spec
  precision that makes a unit cheap also makes it possible to satisfy the letter of
  the criteria without meeting them.

- [FEAT-LOOP-2026-0057/G1-CLOSE/name-the-branch-not-just-the-function] **A fix targeting a
  function with an early return must say which branch it lands on, or it will land on
  the wrong one and every oracle will still be green.** `_fit_to_budget` has exactly
  two paths: `if len(raw_bytes) <= budget: return report, 0` and, below it, a
  select-and-trim path. The common case — a capture that fits — takes the early
  return. T06's edit added its filter to the *second* path only, so it applied
  exclusively to reports large enough to need truncation, which is the case that
  matters least. Nothing in the unit's acceptance criteria, grounding-file list, or
  escalation triggers distinguished the branches, and no gate can: both branches are
  covered, and the tests that cover them pass. Rule: when a WU's `produces:` names a
  function the author has read, the body should quote the specific lines the edit is
  expected to change, or state the branch condition in the acceptance criterion
  ("...for a report **within** its budget share as well as one exceeding it"). This
  is the same class as
  [FEAT-LOOP-2026-0057/G1-CLOSE/no-unit-owns-the-seam] one level down: there, no unit
  owned the call site; here, the unit owned the function but not the path through it.

- [FEAT-LOOP-2026-0057/G1-CLOSE/restart-buys-honesty-not-correctness] **Sequencing a
  driver restart around a fix buys you a truthful observation of that fix, not a
  working one — budget for the possibility that the honest observation is
  "still broken".** This gate did the sequencing exactly right: it held its close at
  `blocked_human` through the run that dispatched the fix units, then re-armed it
  under a freshly started driver process so the modules it imported were the
  post-fix ones (the mitigation from
  [FEAT-LOOP-2026-0057/G1-CLOSE/driver-edits-need-a-restart]). The close then read its own
  injected prompt and found the defect the fix was armed to remove, still present.
  The restart worked perfectly and the round still cost a full extra invocation plus
  a hold, because the fix was ineffective for an unrelated reason. Two rules. (a) Do
  not treat "we restarted the driver" as evidence the fix landed — the restart makes
  the observation *valid*, and a valid observation can be negative. (b) When a gate
  is already paying a sequencing tax to prove one unit, that is the cheapest moment
  to also strengthen that unit's own test, because a second sequencing round costs
  the same as the first and the round you are in is already sunk.

- [FEAT-LOOP-2026-0056/G1-CLOSE-INTERMEDIATE/survival-needs-the-whole-path-set] **When a
  work unit's job is to make state survive a retry, enumerate every path that destroys
  that state and test against each — the path the plan names is the one the author
  already thought about, and therefore rarely the one that kills you.** Here the plan
  named `fold_cumulative_on_rearm` and the unit tested it correctly against the real
  function; the property was also unfalsifiable, because the fold rewrites work-unit
  frontmatter and the artifact is a separate file, so no possible fold could have
  touched it. The path that actually deletes the artifact is the per-attempt reset:
  the untracked-file snapshot is taken once per work unit *before* the attempt loop,
  the artifact is created *inside* each attempt, so a failing attempt's cleanup sees
  it as "appeared since the snapshot" and unlinks it — and it stays untracked until a
  passing attempt commits it, meaning the state is wiped on exactly the multi-attempt
  runs it exists to serve. `events.jsonl` survives only because it has an explicit
  hand-written carve-out in that cleanup. Rules. (a) Write the destroyer list before
  the test list: for a file, that is at minimum the hard reset, the untracked clean,
  the regeneration, and any fold; for a field, every writer of its container. (b) Be
  suspicious of a survival test that passes on the first attempt with no scaffolding —
  ask what would have to change for it to fail, and if the answer is "nothing
  reachable", it is a tautology and the real path is untested. (c) An artifact is only
  as durable as its most recent commit; anything created at dispatch and read across
  attempts is untracked for its whole useful life.

- [FEAT-LOOP-2026-0056/G1-CLOSE-INTERMEDIATE/console-script-is-not-the-tree] **A console
  script installed into the environment and the source checkout you are editing are two
  different programs — any sweep, probe, or corpus check must name which one it ran, or
  it is evidence about neither.** A gate-arming baseline and a work unit's
  "reports zero findings across every existing feature" criterion both invoked the
  project's installed CLI entry point, which resolves the package from `site-packages`
  at whatever version was last pip-installed — in this case an older release that did
  not contain the requirement being measured. Both reported the expected zero, and both
  would have reported it had the work unit shipped nothing at all. The repo's own
  script shims path-insert the repo root and do resolve from source, so the correct
  command existed and was one character-class away from the one used. Rules. (a) In a
  repo that both ships a CLI and dogfoods it, prefer the from-source invocation in
  every acceptance criterion, and say in the criterion which one it is. (b) A
  "zero findings over corpus C" criterion needs a positive control: run the check
  against one input you know should fire, and paste that too — a sweep that cannot
  distinguish "correctly silent" from "not running" has measured nothing. This is the
  same shape as [FEAT-LOOP-2026-0055/G1-CLOSE], one layer lower: there the sweep was never
  run, here it was run against the wrong binary.

- [FEAT-LOOP-2026-0056/G2-CLOSE/evidence-clause-needs-its-own-oracle] **When an acceptance
  criterion names both a property and the place that must assert it — "X holds, asserted
  in <module>" — the oracle that runs <module> cannot detect that the assertion is
  missing, because a module with no assertion about X passes whether or not X holds. The
  evidence clause needs an oracle of its own.** Here a unit was required to keep an
  existing carve-out intact "asserted in the same test module"; the carve-out was intact,
  the module was green, and the module contained one test that constructed the relevant
  path, passed it to the function under test, never created the file and never asserted
  on its survival. Every oracle the unit declared reported pass, and so did the driver's
  produces-vs-diff guard, because the source really was edited. Only the close's own
  re-run caught it, and only because it read the test rather than running it. Rules.
  (a) Write two-clause criteria as two criteria, each with its own oracle — the property
  gets a behavioural probe, the evidence clause gets a countable one
  (`grep -c 'def test_'`, an assertion count, a coverage delta on the specific branch).
  (b) Treat "still works / still intact / unchanged" criteria as the high-risk class:
  they are satisfied by the absence of a regression, and absence is what a missing test
  also looks like. (c) A close re-running a producing unit's oracle should ask what the
  oracle would report if the deliverable were absent — if the answer is "the same
  thing", the oracle is measuring nothing.

- [FEAT-LOOP-2026-0056/G2-CLOSE/a-cache-cannot-prove-itself-on-attempt-one] **A feature whose
  value is that a second run is cheaper than the first cannot be demonstrated by its own
  terminal close, because that close is a first run: its carried-forward set is empty by
  construction, not by defect. Plan the gate to measure wiring, and hand the saving to a
  falsifiable prediction instead.** Recorded state, memoized results, incremental
  regeneration, warm caches and skip policies all share this shape — the mechanism reads
  state a *prior attempt* wrote, and on attempt 1 no prior attempt exists, so every
  correct implementation and every broken one produce the identical empty result. Here
  the close's own dispatch was the designed experiment; it received the section, the
  section was correct, and it carried 0 of 44 criteria forward, because the artifact is
  seeded with exactly the fields the carry-forward predicate requires to be absent. Rules.
  (a) Do not write an acceptance criterion asserting a non-empty cache hit in a close
  that will run as attempt 1 — it is unsatisfiable, and a unit that must report "empty"
  to be honest reads as a failure to everyone who skims it. Say in the criterion that an
  empty result is a legitimate answer, and why. (b) Verify the mechanism on synthetic
  state instead: drive the partition and the renderer over hand-built entries covering
  every branch, which *is* checkable at attempt 1. (c) Close with the prediction rather
  than the measurement — record the exact counts the next attempt's prompt must print
  ("37 carried forward, 7 re-verify, 3 oracle groups"). That is a cheap, dated, falsifiable
  claim, and it converts an unmeasurable close into one that a later run either confirms
  or refutes for free.

- [FEAT-LOOP-2026-0075/G1-CLOSE-INTERMEDIATE/a-rule-a-human-must-execute-is-not-a-control] **A
  hazard whose only mitigation is a written instruction that a human must remember to
  execute is unmitigated. Promoting the rule, citing it verbatim in the gate, and
  building the tooling that detects the hazard all leave the failure rate unchanged,
  because none of them is the thing that has to happen at the moment it has to
  happen.** The evidence is the fourth occurrence, and it landed on the close of the
  feature written to fix the first three. `[FEAT-LOOP-2026-0057/G1-CLOSE/driver-edits-need-a-restart]`
  was already in this file. Its gate file quoted it, named the two features it had
  already cost money (a $5.33 close, then three attempts and $3.66 in a
  `spinning_detected` escalation), set the restart in bold as REQUIRED operator
  action, and armed the close's criterion 1 to detect a missed restart. The restart
  still did not happen: the process that dispatched the close was the same process
  that had probed the gate's baseline ninety minutes before the first work unit ran,
  identifiable because the gate's `baseline.probed_at` matched its start time to the
  second. Every producing unit was green, all 31 acceptance criteria passed a fresh
  re-run, and the feature's own detection code — a warning, a gate summary, and a new
  event type — executed exactly zero times, because the process running the gate had
  cached the pre-edit modules at import. The lesson is not "restart the driver"; that
  rule existed and was consumed. It is that **detection and instruction are not
  controls, and a close's criterion that merely *checks* a precondition converts a
  silent wrong answer into an honest blocked one without raising the odds the
  precondition is ever met.** Rules. (a) When a hazard has recurred with the rule
  already promoted, stop writing rule text — the next artifact must be a control that
  fires without anyone remembering it: the driver refusing to dispatch a close whose
  gate contains a work unit that edited the driver after this process started, or
  re-execing itself. Warn-only detection is a diagnostic, and the third recurrence is
  the evidence that diagnostics were never the gap. (b) Do not let a gate's own design
  depend on the operator action the gate exists to make unnecessary. A feature that
  requires a manual restart in order to observe the code that automates away the
  manual restart cannot demonstrate itself; plan the observation on a *separate*
  feature's run, or on a subprocess the gate spawns itself, and say in the gate that
  the in-situ observation is expected to be unavailable. (c) Prefer a precondition the
  process can enforce on itself to one a human must satisfy between two dispatches.
  Where the enforcing change is out of scope, the honest gate output is "unverified in
  situ, predicted as follows" with a falsifiable prediction the next run confirms for
  free — not a claim carried on seam tests that were never composed.

- [FEAT-LOOP-2026-0075/G2-CLOSE/a-control-closes-the-loop-a-diagnostic-cannot-close-its-own] **A
  control that fires without anyone remembering it does close the loop a promoted rule
  leaves open — but it cannot cover the gate that builds it, so the last manual
  execution of the rule is always the one that ships the control. Plan for that
  occurrence instead of hoping it will not happen.** This is the answer to the question
  `[FEAT-LOOP-2026-0075/G1-CLOSE-INTERMEDIATE/a-rule-a-human-must-execute-is-not-a-control]`
  posed, and it carries the negative half. **The positive half.** Replaying five
  recorded occurrences of the same hazard — a work unit editing the driver, then the
  same process dispatching more units that execute the pre-edit modules — through the
  shipped squash-diff halt, all five stop at the *first* driver-editing unit, several
  dispatches ahead of the close where the money was actually lost ($5.33, then $3.66 in
  a spinning escalation, then $9.32). A sweep of 90 gates shows the control silent on
  the 48 that never edit the driver: it costs one re-run of a command the operator
  already ran, and only on gates that would otherwise produce a false verification.
  Detection had been shipped one gate earlier, was correct, and prevented none of them.
  **The negative half, which is the part worth keeping.** The gate that shipped the
  control still required the manual restart, because the halt is not live in the
  process that writes it — and the first attempt at that gate's own close *did* skip
  the restart, burning $9.32 across three attempts that produced nothing but a
  per-criterion state file. Every control of this shape has an irreducible last manual
  occurrence: the one on its own gate. Rules. (a) When planning the gate that ships a
  self-enforcing control, budget for the hazard firing one final time **on that gate**
  and write the recovery into the plan (re-arm, restart, one extra close) rather than
  writing "REQUIRED, operator action" in bold and treating the bold as mitigation —
  that phrasing has now failed twice in this repository with the rule promoted both
  times. (b) A close's precondition check is worth having anyway: it converts a silent
  wrong answer into an honest blocked one, and the blocked answer is what forced the
  restart that made the terminal close truthful. It raises the odds of a correct
  observation not at all — only the odds of an honest one. (c) Do not size the
  shipping gate's budget from the pre-control gate's actuals; the wiring unit at the
  dispatch seam came in at 3.2x its estimate, and the close ran twice.

- [FEAT-LOOP-2026-0075/G2-CLOSE/a-control-retires-the-diagnostic-that-reported-it] **Shipping
  a control that prevents a hazard usually makes the diagnostic that reported it
  unreachable, and nothing tells you — the tests still pass, because they assert the
  diagnostic's behaviour and not its reachability.** Gate 1 shipped a gate-completion
  summary that named every driver-editing unit in a gate plus the units dispatched
  after them, and emitted an event carrying the same. Gate 2 shipped a halt that stops
  the run at the first such unit. The summary's input list is accumulated **per
  process**; once the halt is live, the gate always finishes under a *fresh* process
  whose list is empty, so the summary prints nothing and the event is never emitted.
  Both are now reachable only when the gate's *final* unit edits the driver, or on a
  driver too old to carry the halt. Every test of the summary still passes — they drive
  it with a non-empty list. Rules. (a) When a gate makes an earlier gate's hazard
  impossible, explicitly ask what the earlier gate's *reporting* path now sees, and put
  the answer in the retrospective; it is a question no acceptance criterion asks,
  because each gate's criteria only look forward. (b) State-accumulated-in-a-process is
  the smell: any list built during a run and read at the end of it is silently emptied
  by anything that makes the run restart. Rehydrating from the durable log
  (`events.jsonl`) at read time costs little and survives the restart the control now
  mandates. (c) A superseded diagnostic is not automatically a defect — the halt's own
  event is strictly more informative than the summary — but leaving it undeclared means
  the next reader finds shipped, tested, dead code and cannot tell whether it is
  intentional.

- [FEAT-LOOP-2026-0045/G1-CLOSE/declare-precedence-between-redundant-records] **When one fact
  needs two records — a machine-readable one and a human-visible one — the cheap fix is
  not to cut one, it is to declare which one WINS and make the other a projection of it.**
  The standing objection to storing a fact twice is that the copies drift. The usual
  response is to pick one surface and lose the other's benefit; the better response is
  three declarations made at plan time, before any code: (a) which record is
  authoritative, (b) that the other is a projection re-derived from it, never
  independently authored, and (c) the WRITE ORDER, which follows from (a) rather than
  being a style choice. Worked example: a triaged issue carries both an authoritative body
  marker and a category label. The marker wins on disagreement, the label is a projection,
  and the marker is written first — so a failed label write leaves an issue correctly
  triaged and merely lacking a swatch, while the reverse order would have produced an
  issue that is labelled and still scans as untriaged, i.e. triaged and not-triaged at
  once. Re-labelling then becomes idempotent repair rather than a second source of truth.
  Rules. (a) State precedence and write order in the plan, not in the implementation WU —
  by implementation time it reads as an arbitrary detail and gets reordered. (b) The
  projection's absence must be tolerable by construction: if losing it breaks the
  consumer, it was never a projection. (c) Look for the pattern already in the codebase
  before inventing it — this repository's `autofix_state.has_prior_attempt` had been
  locating an issue by label and then re-checking the body marker client-side, precisely
  so a coincidental label match never reads as a hit, which is this rule with the
  reasoning left implicit.

- [FEAT-LOOP-2026-0045/G1-CLOSE/verb-check-table-earns-its-cost] **A roadmap row's verbs are
  claims about mechanisms that may not exist; grep each one at plan time and put the
  verdicts in a table.** The practice came from `[FEAT-LOOP-2026-0042/G1-CLOSE-INTERMEDIATE/
  roadmap-row-verbs-are-claims]`; this is the measurement of whether it pays. On this
  feature four verbs were checked ("queued for fix-bug", "recognizes harvester-created
  issues", "labeled", "behind an `auto` dial") and **one of the four was backed by nothing
  that exists** — the dial's config file was an unbuilt future feature. Catching it at
  plan time produced a settled design decision (the dial ships as a function argument, and
  the unbuilt feature wires its file to the parameter later); catching it at implementation
  time would have produced a blocked WU and a re-attempt. One in four is a high enough hit
  rate to justify the table's cost on any feature drafted from a roadmap row written more
  than a few weeks earlier. **Recommendation for whoever next edits
  `.specfuse/rules/planning-discipline.md`:** promote the verb-check table from a
  remembered practice to a standard, named section of that rule alongside the existing
  numbered checks, so it is performed by default rather than by whoever happens to recall
  it. That edit is a rule change and is deliberately not made here.

- [FEAT-LOOP-2026-0045/G1-CLOSE/script-produced-paths-are-not-declarable-until-the-script-ran]
  **A path that a helper script generates is not declarable in `files_changed` until you
  have actually run that script in this attempt.** A WU authored a skill at its canonical
  location, correctly declared the canonical path and the vendored copy, and also declared
  the discovery symlink that the repo's sync script creates — without having run the sync
  script. The driver's files-changed guard failed the attempt on an unchanged path, and
  the re-attempt cost 23% of the feature's implementation spend on a deliverable that was
  otherwise finished. Rules. (a) When a WU's `produces:` list mixes hand-authored files
  with script-generated ones, run the generator BEFORE composing the RESULT block, not
  after — the block is a claim about the tree as it stands. (b) A WU body that says "run
  the sync script" should say it in the acceptance criteria, where it is checked, rather
  than only in the prose, where it is read once. (c) The guard is doing its job: the
  alternative to a failed attempt here is a WU reporting `done` on a path that does not
  exist, which is strictly worse and much harder to find later.

- [FEAT-LOOP-2026-0076/G1-CLOSE-INTERMEDIATE/absence-needs-a-two-sided-test] **When "produce
  nothing" is a designed first-class outcome, at least one test must distinguish
  absence-because-there-was-no-evidence from absence-because-the-lookup-failed.** A test
  that only asserts a key is missing passes identically for both, and the second is a
  defect wearing the first's clothes. Worked example: a proposer whose whole premise is
  "propose only what the repository can answer, never a guess" resolved its input path
  after building a scratch directory from it, so for any relative root the evidence walk
  found nothing and every budget proposal was silently withheld — reported as "this
  repository has no history" when the truth was "the code could not see the history."
  Twelve acceptance criteria passed. Rule: pair every absence assertion with a presence
  assertion over the SAME code path differing only in the data (same path shape, history
  vs no history), so the test fails when the mechanism breaks rather than only when the
  policy changes. The general form: an assertion that something is missing is only
  evidence when you have separately shown the same call CAN find it.

- [FEAT-LOOP-2026-0076/G1-CLOSE-INTERMEDIATE/fixtures-that-share-an-incidental-property]
  **A fixture set that unanimously shares a property nobody chose cannot fail on that
  property — enumerate what your fixtures have in common before trusting their green.**
  Every fixture in the case above built its repository under `tempfile.TemporaryDirectory()`
  and passed the resulting ABSOLUTE path in; not one exercised a relative path, a `./`, or
  a `../`, because absolute-tempdir is what the idiom hands you, not a decision anyone
  made. The defect lived exactly in the gap. Rules. (a) At authoring time, list the
  properties every fixture shares (path shape, encoding, ordering, size, clock) and ask
  which of them the code under test actually reads — those are your missing cases. (b)
  Argument-shape variation is cheap and belongs beside data variation: if a parameter
  accepts `str | Path | None`, absolute and relative, at least one fixture should be each.
  (c) A hygiene WU that fixes this costs a fraction of a rewrite — here $0.77, 11% of the
  gate's implementation spend — but only if review catches it before the next WU builds
  prose on top of the wrong behaviour.

- [FEAT-LOOP-2026-0076/G2-CLOSE/a-precedence-computed-summary-field-collapses-combinations]
  **A single summary field computed by precedence over N conditions cannot distinguish the
  cases where two of those conditions hold at once — so a criterion demanding "these
  outcomes must be distinguishable" is met by the whole returned entry, never by the
  summary field alone.** Worked example: a review function classified each key as
  `matches_baseline` / `differs_from_baseline` / `absent_from_file` /
  `baseline_unavailable`, checking baseline-availability first. A key that was *both*
  absent from the file *and* had an unreadable baseline reported `baseline_unavailable`,
  identical to a key that was present with an unreadable baseline; the two are only
  separable by reading the entry's `current.present` field. Every test passed, because
  each test constructed one condition at a time. Rules. (a) When a design says "N
  distinguishable states", enumerate the 2^N *combinations* and ask which ones the
  ranking silently merges — the ones the fixtures never build together are the ones
  nobody checked. (b) Publish the precedence in the consumer-visible contract, since a
  downstream renderer showing only the summary field will collapse what the data kept
  apart. (c) This is the combination-shaped sibling of
  `[FEAT-LOOP-2026-0076/G1-CLOSE-INTERMEDIATE/absence-needs-a-two-sided-test]`: that one is
  about one absence with two causes, this one about two absences with one label.

- [FEAT-LOOP-2026-0076/G2-CLOSE/read-files-touched-before-trusting-failure-signature]
  **A failed attempt's `failure_signature` tells you which oracle went red, not whether
  the work unit did its work — read `files_touched` against the WU's `produces:` list
  first.** Worked example: an attempt was dispatched to write skill prose plus a
  structural test, touched only the test file, and was recorded with a `failure_class:
  tests` and a signature naming a test in an unrelated module (an event-schema pattern
  assertion). Reading the signature first sends the next session hunting a schema
  regression; reading `files_touched` first shows an attempt that wrote its red test and
  stopped, whose own oracle could not have been green. Rules. (a) `files_touched` ∩
  `produces:` = ∅ means the attempt never produced its deliverable, and that is the
  diagnosis regardless of what the signature says. (b) A signature stored alongside the
  driver's own `NO VERDICT FOUND … may be unrelated to the failure` note is a tail
  artifact, not a finding — re-run the gate before treating it as one. (c) A close that
  cannot reproduce a recorded failure should say the root cause is not established
  rather than supply a plausible one; an invented cause in a retrospective outlives the
  event it explains.

- [FEAT-LOOP-2026-0076/G2-CLOSE/the-maturity-discount-applies-to-implementation-only]
  **Implementation WUs whose plan-time existing-mechanism search returns "found and
  reused" land at roughly half their estimate — and closing WUs do not get that discount,
  so applying it uniformly underfunds the close.** Two gates of data on one feature:
  implementation spent $11.86 of $23.00 (52%) across seven units, holding at ~50% even in
  gate 2, whose estimates had *already* been cut on gate 1's evidence. The closing units
  went the other way: the one close that ran a full fresh oracle sweep overran by +62.3%
  ($7.30 against $4.50), and the closing subtotal came in +11.5%. Rules. (a) Discount an
  implementation estimate when the existing-mechanism table says reuse or copy; leave it
  alone when the unit's work is neither (the one gate-1 unit that went over, +27.2%, was
  the only one writing a new invariant into two surfaces). (b) Never discount a close on
  implementation evidence — a close re-runs every oracle, and its cost tracks the size of
  the gate set, not the maturity of the parts. (c) A close reporting its own gate's cost
  analysis is reporting from inside its own unstamped spend, so the closing overrun is
  structurally invisible to it; the *next* gate's close is the first surface that can see
  it, which is an argument for a terminal close reconciling every gate rather than only
  its own.

- [meta/agent-live-runs/a-stub-that-agrees-with-the-code-proves-nothing]
  **Three defects shipped green through a full gate set because a test stub encoded the
  same wrong assumption the production code did — the stub agreed with the code, and
  neither was ever compared to the real tool.** All three were found by running the
  thing for real, not by testing it. (1) `emit_escalation` defaulted its assignee to the
  literal `specfuse-operator`, a username assignable on no repository, and
  `test_escalation_emit.py` asserted `DEFAULT_ASSIGNEE in create_call` — an assertion
  that passed for the whole life of the bug because it pinned the placeholder rather
  than any property anyone wanted. Every escalation failed to file while the run
  reported success (#1762). (2) `pr_ci_conclusion` asked `gh pr checks` for a `--json
  conclusion` field that exists in no version of `gh`; the command exited 1 every time,
  so CI was unreadable on every PR since the bug lane shipped and `rules.bugs.automerge`
  could never fire. Its tests injected `[{"conclusion": "SUCCESS"}]` (#1826). (3) The
  fix for (2)'s *symptom* — polling, on the theory that CI was read too early — passed
  its own tests for the same reason and could not have helped, because it polled a
  command that failed on argument parsing (#1786). Rules. (a) When a module's contract
  is *what an external tool returns*, at least one test must compare the assumption
  against the real tool — assert the requested `--json` field names against the
  binary's own advertised list, `skipTest` where the binary is absent. `gh pr checks
  --json` with no value prints its field list and costs nothing. (b) Capture the real
  output before writing the parser, and paste it into the test module's docstring; a
  fixture built from memory of an API is the defect, not the test of it. (c) A
  placeholder that is valid nowhere is not a safe default — prefer empty and omit the
  flag, so a missing configuration degrades to "unassigned" rather than "the whole
  command fails". (d) When a fix addresses a symptom rather than a reproduced cause,
  say so in the commit; (3) above looked like a clean fix with green tests and was
  treating the wrong defect, and only a live run distinguished them.

- [meta/agent-live-runs/an-outward-failure-that-reports-success-is-the-worst-shape]
  **Every one of those three defects turned a non-zero `gh` exit into a lost
  operator-facing record while the run's own summary read as success.** The bug lane
  fixed a bug, opened a mergeable PR, then died labelling it — `items completed: 0`,
  29.8 minutes discarded, and the escalation carried a `CalledProcessError` repr instead
  of the guardrail verdict, so the operator learned a command failed and never learned
  *why the lane declined to merge* (#1785). Rules. (a) A projection of a verdict — a
  label, an assignee, a comment — must never be able to destroy the verdict it projects;
  record `label_written: False` and continue, as `apply_triage` already did. (b) Two
  consumers of one registry must not disagree about whether a missing entry is
  survivable; that disagreement, not the missing label, was the defect. (c) `registered
  is not provisioned` is a real state — provision on demand at the point of use and
  retry once, rather than assuming an install-time step ran.

- [FEAT-LOOP-2026-0080/G1/a-refusal-message-shorter-than-its-source-means-a-stale-build]
  **When a guard refusal's message names fewer accepted paths than the guard's source
  offers, you are not running that source.** Three close attempts were refused by
  `assert_learnings_appended_or_noop` at $40.27 total. The sessions had complied — each
  committed a populated `LEARNINGS-pending.md` (180, 85, 138 added lines, visible at
  reflog commits `22ff27c`, `bc27b30`, `9292986`). Post-#1582 that guard renders `no
  <LEARNINGS.md> or <staging file> additions in squash` when the staging arm is live;
  the recorded refusals named only `.specfuse/LEARNINGS.md`, which is byte-for-byte what
  `08a2210^` — the revision before the fix — emits. The branch tree carried the fix; the
  *running* build did not. Diagnosis rule: before treating a guard refusal as a content
  defect, check that the message's **shape** matches the guard source you are reading. A
  message missing a clause the current code always emits is evidence of a stale build,
  and no amount of attempt budget will converge against it. Second instance of the
  `build_provenance` hazard (the first cost 14 spurious red results in another close).

- [FEAT-LOOP-2026-0080/G1/an-instruction-naming-a-mechanism-that-cannot-satisfy-it]
  **"An instruction naming a mechanism that cannot satisfy the instruction" is a
  recurring defect shape, and it is invisible to review because both halves read as
  correct in isolation.** Two independent instances in one feature. `/fix-bug` Step 1
  said "Read: title, labels, body, comments" one line under `gh issue view
  <issue-number>`, a command that does not return comments — the intent was right, the
  named mechanism could not deliver it, and it survived undetected long enough to need a
  feature to fix. Then that feature's own close WU criterion 5 told the session to
  promote lessons to `.specfuse/LEARNINGS.md`, the one destination `close-i` forbids
  under `autonomy_default: auto`. Both have the same form: a stated intent, and directly
  beside it a named command/path/destination that provably cannot achieve it. Authoring
  rule: when a work unit names both an intent and the mechanism for it, verify the
  mechanism against the intent — run the command and read its output, or check the named
  path against the guard that governs it. Reviewing the sentence for plausibility does
  not catch this class.

- [FEAT-LOOP-2026-0080/G1/price-a-wu-against-its-declared-acceptance-not-its-runtime-surface]
  **Price a work unit against the acceptance its own plan declares, not against the
  runtime surface it touches.** T01 was estimated at $8.00 and T02 at $3.00 on the
  reasoning that they wire skills driving `gh`; they landed at $2.68 and $0.58 (−66% and
  −81%). PLAN.md had already recorded, in *Verification the loop cannot perform*, that
  their acceptance is structural — unit tests asserting on `SKILL.md` prose, no live API
  call. The estimate contradicted a decision the same document made. Estimating rule: a
  work unit whose oracles are structural asserts on files is priced as a documentation
  unit, whatever runtime surface the shipped artifact eventually drives. Where the plan
  already names the oracle, read it before pricing.

- [FEAT-LOOP-2026-0080/G1/a-recovery-diagnosis-is-a-hypothesis-until-checked-against-the-reflog]
  **A diagnosis written into a commit message or a gate comment becomes durable state,
  and gets read as evidence rather than as a claim.** The recovery commit for this
  feature's spin (`589fd96`) recorded that "Neither RETROSPECTIVE.md nor
  LEARNINGS-pending.md was ever produced" and that the cause was "an authoring defect in
  the work unit, not a tool defect". Both are contradicted by the attempts' own commits,
  which are still in the reflog. That diagnosis had already propagated into
  `GATE-01.md`'s budget-raise rationale and into issue #2173 before anything checked it
  against the artifacts. Rule: a post-mortem written at recovery time is a hypothesis
  until it is checked against the failed attempts' actual diffs; where those attempts
  were rolled back, `git reflog` still holds them. State the evidence you checked
  alongside the conclusion, so the next reader can tell which it is.

- [meta/six-bug-sweep/detecting-a-condition-is-not-handling-it] **A guard that
  detects a condition, reports it accurately, and then proceeds unchanged is not a
  guard — it is a log line with a guard's name.** Six independent defects found in
  one sweep (2026-08-20/21) share exactly this shape, and the two sharpest are the
  ones where the detection was *perfect*. `auto_sync` prints "`.specfuse/VERSION`
  0.13.0 is newer than installed scaffold 0.12.1. Not downgrading. **Update specfuse
  to continue.**" and then `return`s — which exits `auto_sync`, not the run; `main()`
  calls it as a bare statement and dispatches a terminal close against the stale
  scaffold anyway (#2643). Alongside it, `build_provenance` correctly detects that
  the CLI is running the installed build rather than the checkout, prints "results
  can be confidently wrong rather than failing", names the right command to use
  instead — and the driver's own emitted `resume_command` is the wrong one (#2642).
  The other four are the same rule with a quieter failure: an unrecognised failure
  shape degraded to `failure_class: other` instead of failing loudly (#2390, #2557),
  a dedup search that matched nothing was read as "nothing exists" rather than "the
  query is broken" (#2548), a `failure_excerpt` written as `null` left refusals
  retrying blind at $45.79 (#2504), and a restart cap whose docstring says "restart
  me is only progress if something changed" counted restarts without ever checking
  whether anything changed (#2617). Rules. (a) When authoring a check, state what
  happens on the *detecting* branch, and make the message and the control flow agree
  — if the text says "to continue", the code must not continue. (b) A message whose
  imperative describes a stop that does not happen is worse than no message: it
  trains the operator to read a proceed as a halt, which cost a real mis-diagnosis
  in this sweep. (c) Prefer failing loudly on an *unrecognised* input over
  classifying it as a known-benign default; `no_gate_marker` and "search returned
  zero rows" both mean "I could not tell", not "there is nothing there". (d) Where a
  guard legitimately proceeds, say so in the message ("continuing against the
  installed scaffold") so the operator can judge the risk. Distinct from
  [meta/agent-live-runs/an-outward-failure-that-reports-success-is-the-worst-shape],
  which is about a projection destroying the verdict it reports: here the report is
  accurate and complete, and nothing consumes it.

- [FEAT-LOOP-2026-0058/G1-CLOSE/an-exemption-scoped-to-the-wrong-unit-inverts-a-guards-coverage]
  **A guard's exemption is as load-bearing as the guard, and an exemption scoped to
  the wrong unit silently inverts coverage — measure a new check's live coverage over
  the corpus it will guard, not just its red-before fixture.** The non-restatement
  check was the load-bearing half of its feature by that feature's own ratified
  decision: *if artifacts may only cite, there is no second copy to drift.* Its
  legitimate-quotation exemption was correct in intent and was tested — a close WU
  quoting a decision while citing its ID must not be a false positive — but it was
  scoped **per whole artifact file**, and the citation pattern it keyed on was the
  bare token `D3`. So one stray `D3` anywhere exempted an entire document from
  restatement checking. Measured after the fact over the feature's own six graph
  artifacts × four decisions: live on 3 of 24 pairs, 12.5%, with `PLAN.md` — which
  restated two decisions near-verbatim — fully exempt. Every unit test passed, the
  tree was green, and the exact drift the feature existed to remove was present in
  its own dogfood, unflagged. Rules. (a) A WU introducing an exemption must state the
  exemption's **scope unit** — line, paragraph, section, file — as an acceptance
  criterion, because "exempt legitimate quotation" and "exempt any file containing
  the token" are different rules that read identically in prose. (b) It must assert
  **live coverage** — "N of M (subject, rule) pairs are actually checked" — over the
  real corpus, not only that a synthetic positive fires and a synthetic exempt case
  does not. A red-before test proves the check *can* fire; only a coverage
  measurement says how often it *will*.

- [FEAT-LOOP-2026-0058/G1-CLOSE/pin-the-corpus-size-and-expect-it-to-move-both-ways]
  **When a criterion's meaning depends on the corpus being non-trivial, assert the
  corpus size in the test — and write the failure message for shrinkage as well as
  growth.** A sequencing precondition required an upstream feature's decision prose to
  be migrated *before* the gate ran; both the PLAN and the gate file spelled out the
  consequence of skipping it ("the check will find the tree already clean for the
  wrong reason, and its ERROR-on-a-populated-tree claim becomes unfalsifiable") and
  then said "Check before arming." Nothing checked. The migration never happened, the
  upstream feature reached `done` and became permanently exempt as sealed history, and
  the satisfiability sweep ran over a live corpus of exactly one folder — the one the
  feature wrote itself. Green, and proving nothing. A follow-up pinned the count as a
  tripwire, `EXPECTED_IN_SCOPE = 1`. **Then the pin decayed, and caught itself doing
  it**: closing the feature flipped its PLAN to `done`, the sweep skips `done` as
  sealed history, and the corpus's only member removed itself — 0 folders, sweep now
  vacuous, tripwire red on the very commit that closed the feature. Rules. (a) Assert
  the corpus size (`assertGreaterEqual(len(in_scope), 2)`), not only zero findings: a
  sweep returning "clean" over an empty or self-authored corpus is indistinguishable
  from a working check, and that is the one failure a green suite cannot show you.
  (b) A pin whose only member is the feature that authored it **will** decay the moment
  that feature closes — write the both-directions response into the assertion message,
  because a message that says only "if it GREW…" leaves the next reader with a red
  build and no instruction. (c) Prefer asserting membership over size where the real
  claim is membership: "no folder other than the authoring feature is in scope" says
  what the guard is actually for, and survives the corpus emptying. Complements
  [FEAT-LOOP-2026-0055/G1-CLOSE] (make the sweep a driver gate, not a self-report) and
  [FEAT-LOOP-2026-0053/G1-CLOSE] (do not read "no findings across the corpus" as coverage);
  this entry is about the corpus being big enough for the sweep to mean anything.

- [FEAT-LOOP-2026-0058/G1-CLOSE/attempts-lifetime-exceeding-attempts-marks-a-re-armed-unit]
  **Detection heuristic for the re-arm under-count: any unit whose `attempts_lifetime`
  exceeds its `attempts` has been re-armed, and every per-cycle aggregate over it is
  wrong.** The rule itself is already recorded at [FEAT-LOOP-2026-0053/G2-CLOSE] — sum every
  field the lifetime is spread across, and reconcile a close's planned-vs-actual from
  `events.jsonl`, the only surface that never loses a cycle. This is the cheap test for
  *which* units need that treatment, plus a second instance showing the error does not
  merely lose magnitude, it inverts sign: a unit escalated `spinning_detected` after
  three attempts costing $4.95, was re-armed, passed first try at $1.87, and its
  `task_completed` recorded `cumulative_cost_usd: 1.865657`. The gate ledger therefore
  read 31% of a $6.00 plan for a unit that had actually spent $6.82 — 114% of plan.
  Read alone, the ledger turned the feature's largest overrun into its biggest apparent
  saving. A close that reports the ledger figure must report the event-log figure
  beside it and say which is which.

- [FEAT-LOOP-2026-0058/G1-CLOSE/a-close-wus-do-not-touch-must-permit-its-own-binding-obligations]
  **A close WU's "Do not touch" must explicitly permit the surfaces its own binding
  close obligations require, or the obligation is dropped silently by a guard that
  passes on absence.** `close-discipline.md` §3 requires a close to enumerate
  consumer-visible contract changes *and* append them to `CHANGELOG.md`'s `Unreleased`
  section, and `close-k` enforces the link between them. But `close-k` only fires when
  the `## Consumer-visible contract changes` heading is **present** and is not the
  `n/a` line — so a close that omits the heading passes clean. This close's *Do not
  touch* read "any surface outside this feature's folder", which excludes
  `CHANGELOG.md`, leaving exactly three outcomes: violate the scope rule, fail the
  close, or omit the heading and pass. The third is the one an agent under attempt
  pressure takes, and it is invisible afterwards — a passing close with no §3 section
  looks identical to a feature that genuinely had nothing to enumerate. Rules.
  (a) Authoring: when writing a close WU's *Do not touch*, enumerate the closing
  surfaces the binding rules require it to write (`RETROSPECTIVE.md`,
  `LEARNINGS-pending.md` or `.specfuse/LEARNINGS.md`, `CHANGELOG.md`,
  `.specfuse/roadmap.md`) as explicit exceptions. (b) Reviewing: treat a passing close
  with **no** §3 heading as unreviewed, not as `n/a` — the `n/a` line is a claim
  someone made, and absence is not. Sibling of
  [meta/six-bug-sweep/detecting-a-condition-is-not-handling-it]: there the guard
  detects and proceeds; here the guard never fires, because the condition it keys on
  is the thing the omission removed.

## FEAT-LOOP-2026-0084/G1-CLOSE — `produces:` and preservation criteria

- [FEAT-LOOP-2026-0084/G1-CLOSE] A `produces:` path whose only acceptance criterion is a
  **preservation** criterion is an unsatisfiable declaration. The driver's
  `assert_produces_in_diff` guard refuses `complete` when a declared path shows no
  diff (`produces_not_in_diff`), while the criterion says the file must stay as it
  is — so a session that satisfies every criterion correctly is refused, and the
  cheapest way out is to invent an edit. FEAT-LOOP-2026-0084/T01 declared
  `.specfuse/rules/correlation-ids.md` in `produces:` while its only criterion for
  that file read "still carries `CORRELATION_ID_RE`'s pattern in prose"; two
  attempts were refused at $5.64 and $4.64, and the third cleared the guard by
  adding 39 lines of prose no criterion had asked for — on a WU whose objective was
  to *remove* prose. This is the inverse failure of
  [FEAT-LOOP-2026-0022/G1-CLOSE]'s "promote named-file deliverables to `produces:` so
  they are enforced, not attested": that rule is right for deliverables, and
  over-applying it to files the WU must merely not break converts a guard into a
  pressure to fabricate. Rule: `produces:` lists only paths a criterion requires
  **changing**. A path the WU must leave intact belongs in an acceptance criterion
  with its own check, never in `produces:`. Authoring check at arm time — for each
  `produces:` entry, name the criterion that forces a diff on it; if there is none,
  remove the entry. Candidate for `authoring-work-units` §13, which today warns
  about partial bundles but not about this shape.

## FEAT-LOOP-2026-0085/G1-CLOSE — grep-shaped criteria and vendored mirrors

- [FEAT-LOOP-2026-0085/G1-CLOSE] **A "zero matches under `<path>`" acceptance criterion
  must be scoped to the paths the WU is authorized to edit, and in a repo with a
  byte-synced vendored mirror the canonical file and its mirror are one editable
  unit that belongs to one WU.** T01's AC3 required zero `met_locally|partially_met`
  matches under `specfuse/`; the last match was
  `specfuse/loop/data/rules/close-discipline.md`, the shipped mirror of
  `.specfuse/rules/close-discipline.md`, which T01's *Do not touch* reserved for T05.
  `tests/test_scaffold_data_in_sync.py` byte-matches the two trees, so the mirror
  cannot be edited alone — satisfying AC3 required editing the file the WU was
  forbidden to touch, and every escape (edit it anyway, leave the suite red, weaken
  the criterion) is a rule violation. The agent correctly emitted `blocked`; the
  attempt still cost $6.52 and a re-arm. T02 hit the same shape 90 minutes later for
  $1.12 across two attempts: its grep criterion was repo-wide while its authorized
  touch-set was four named functions, and `lint_plan.py`'s reader of the same marker
  was neither named in the four nor listed as untouchable. Rule, at arming time: for
  every criterion phrased as a repo-wide grep, intersect the grep's path set with the
  WU's authorized touch-set and write the intersection into the criterion; each
  remaining hit must be named explicitly as another WU's or as a legacy-tolerance
  surface the criterion tolerates. Corollary: never split a canonical file and its
  vendored mirror across two WUs of the same gate. Distinct from
  [meta/first-live-use]'s "scope criteria to the feature's own footprint", which
  bounds a criterion against the *repo*; this one bounds it against the *sibling WU*,
  and the sibling boundary is the one a single-gate serial chain makes easy to miss.

## FEAT-LOOP-2026-0108/G1-CLOSE — a criterion that injects the value it should compute

- [FEAT-LOOP-2026-0108/G1-CLOSE] **When a gate behaviour spans a producer and a
  renderer split across two work units, at least one unit's acceptance criterion
  must exercise the seam end to end and name the producer call — never a
  constructed intermediate value.** T05 owned reading a PR number out of a
  session's RESULT block; T06 owned rendering it into an escalation. Both passed
  first try, neither hollow-passed, and the behaviour the gate named does not
  exist: no unit owned putting the value on the producer's *escalating* return,
  because T05's criteria covered only the completed path and T06's criteria
  specified the injection — "`outcome=could_not_proceed, pr_number=1532` yields a
  payload containing `PR #1532`". A criterion that hands the renderer the value
  the producer is supposed to compute cannot fail when the producer never
  computes it, so the close's own fixture demonstration was the first thing in
  the feature able to see the gap. T06's *Objective* did name the missing work in
  prose; prose in an objective is not verified by anything. Arming-time check,
  one sentence: for every criterion that **constructs** an input another unit in
  the same gate is supposed to produce, name the producing unit and confirm some
  criterion somewhere exercises that production. Distinct from
  `[FEAT-LOOP-2026-0085/G1-CLOSE]`, which bounds a criterion's *path scope* against a
  sibling WU's authorized touch-set; this one bounds a criterion's *data flow*
  against a sibling WU's output, and a serial single-gate chain makes it easy to
  miss because every unit is green in order. **Validated on the same feature:**
  the gap was closed by one hygiene work unit (`FEAT-LOOP-2026-0108/T05H`, a one-line
  change plus a red-first test through the producer, $0.91) authored from the
  close's own `not_met` finding, and the close's second attempt re-ran the same
  fixture demonstration to exit 0. The rule's cost if applied at arming time is
  one sentence per criterion; its cost when missed was a close re-attempt.

## FEAT-LOOP-2026-0100/G1-CLOSE — a satisfiability answer that was reasoned about instead of run

- [FEAT-LOOP-2026-0100/G1-CLOSE] **When a plan's § Escalation-predicate
  satisfiability answer rests on a claim about the existing corpus, that claim is
  a command with an output: run it at drafting time and paste the output.** A
  plan that reasons its way to "zero" is asserting a measurement it never took.
  `PLAN.md` answered §2's mandatory question — what does the new ERROR-level rule
  report on inputs already in their intended final state? — with "FEAT-LOOP-2026-0082's
  pre-decided hedge, which is `done`, does not fire it." That close WU is
  `status: pending`, `attempts: 0`, so it fires; a one-line `git show` or one
  sweep would have settled it, and the terminal close's fresh re-run of the same
  oracle was the first thing in the feature able to see it. The failure is not
  that the claim was wrong — plans are allowed to be wrong — but that it was
  *checkable and unchecked*, and that being unchecked let it survive two further
  surfaces built to catch exactly this: `GATE-01.md` § Arming discipline asked
  in writing for the sweep and its `## Reflection notes` stayed the unedited
  placeholder, and T05 carried the sweep as an acceptance criterion with a
  matching `blocked` escalation trigger and still reported `done` at one attempt.
  Drafting-time check, mechanical: for every §2 answer containing a count, a
  "zero", or a named existing artifact, the section must show the command and its
  output, not a sentence about them. Distinct from
  `[FEAT-LOOP-2026-0108/G1-CLOSE]`, which bounds a criterion's *data flow* against a
  sibling WU's output; this one bounds a *plan section's* claim against the
  repository it claims something about, and it is easy to miss precisely because
  §2 reads as reasoning rather than as measurement.

## FEAT-LOOP-2026-0102/G1-CLOSE — a stored baseline decays against the set it was measured on

- [FEAT-LOOP-2026-0102/G1-CLOSE] **A recorded measurement that a later feature will use as an
  acceptance threshold must carry the SHAPE it was measured on, and the criterion built on
  it must compare before-vs-after on one tree rather than against the stored absolute.**
  `[FEAT-LOOP-2026-0051/G1-CLOSE]` recorded "118s on this repo's nine `code` gates" precisely so
  the next feature would not re-derive it, which was right and saved real work. But
  FEAT-LOOP-2026-0102's acceptance criterion — "materially below the 118s baseline" — turned out
  to be unsatisfiable by any correct implementation: fifty features later the `code` set
  declares sixteen gates instead of nine and the `tests` gate ALONE costs 148.5s, more than
  the entire nine-gate set did when the number was taken. The feature's real result was a
  45.8% cut (320.2s → 173.4s, both measured in one session on one tree with only the two
  gate declarations differing), and a close reading the criterion literally would have
  blocked on a number that had decayed rather than on work that had failed. Two rules fall
  out. When RECORDING: store the ratio and the shape (gate count, suite size, the per-gate
  breakdown), not just the total — a bare total is a fact about a tree that no longer
  exists. When AUTHORING a criterion against a stored number: cite it for its ratio and its
  shape, and re-measure the absolute yourself, before and after, in the closing session. A
  threshold criterion pinned to an absolute from another era is the same defect class as an
  unsatisfiable escalation predicate (`planning-discipline.md` §2) — it just takes months to
  become one.

## FEAT-LOOP-2026-0101/G1-CLOSE — a guard scoped by parsing an identifier can be silent on every real artifact

- [FEAT-LOOP-2026-0101/G1-CLOSE] **A guard that derives its scope by parsing an identifier or by
  matching a list marker must be tested against a real artifact from the repository it
  guards, not only against a fixture written to match the parser.** FEAT-LOOP-2026-0101's
  guard-wiring audit found two, both passing their own unit tests and both silent on every
  work unit this repository actually produces. `_gate_number_from_wu_id` parses `G(\d+)-`,
  so it resolves `FEAT-LOOP-2026-0101/G1-CLOSE` to `1` and `FEAT-LOOP-2026-0101/T02` to `None`; every
  substantive WU is named `T01`, `T02`, …, so `summarize_attempt_failure_classes(fd,
  gate_n=1, exclude_correlation_id=<the close>)` filters out every implementation unit's
  `attempt_outcome` and then excludes the only IDs that survived. Measured on this feature:
  the gate-scoped call returned `(no non-passing attempts in scope)` while the unscoped call
  returned `tests | 3 | test_package_data_matches_canonical` — three real failed attempts,
  invisible to `close-f` and to `_precreate_retrospective_stub`. Separately,
  `_DEBT_AC_ITEM_RE = r"(?m)^\s*\d+\.\s+(.*)$"` matches only NUMBERED acceptance-criterion
  items while this repo's work units, its own templates and `/authoring-work-units`' house
  style all use `-` bullets, so `extract_wu_criteria` returns `status: ok` with zero
  criteria for every substantive WU, `GATE-NN-CRITERIA.md` is never seeded and `close-l`
  never applies. The shared defect is not the parser being wrong — it is that both fail
  OPEN: they report "nothing to check", which is indistinguishable from "checked and clean"
  in a close's transcript, so a close can honestly record a green guard that never looked at
  anything. Drafting-time check, mechanical: any guard whose scope comes from a regex over
  an ID or a body must carry one test that feeds it a work unit copied from
  `.specfuse/features/`, and any guard whose "nothing matched" path returns success must say
  so in its own output rather than falling through silently. Distinct from
  `[FEAT-LOOP-2026-0070/G2-CLOSE]`, which is about a guard that is inert because nothing it
  applies to exists yet; this one is about a guard that is inert while the artifacts it was
  written for sit on disk in front of it.

## FEAT-LOOP-2026-0101/G1-CLOSE — an acceptance criterion stating an undecidable property can never be met, only re-drafted

- [FEAT-LOOP-2026-0101/G1-CLOSE] **Every bullet of a gate's definition of done must name the
  command that would prove it; a bullet for which no such command can exist is a drafting
  defect, not a hard criterion.** FEAT-LOOP-2026-0101's gate 1 required a declared-but-unrunnable
  `feature_oracle` to be a CONFIGURATION ERROR "before any unit dispatches", for any command
  that "cannot be resolved". The close recorded `met`; the judge lowered it to `not_met` and
  was correct — a `feature_oracle` is an arbitrary shell string, so deciding in advance
  whether it resolves means evaluating pipes, `&&`, shell functions, aliases and `PATH` as
  they will exist at run time. No implementation satisfies that wording, so no amount of
  further work could have closed the gate; the second close cost a full re-run of a terminal
  close plus one new work unit. The fix that is legitimate keeps the PROPERTY and narrows the
  MECHANISM: pre-flight resolution moved explicitly out of scope, run-time attribution by
  exit status 127 shipped instead, and the residual cost — a typo'd oracle now takes one
  dispatch to discover rather than zero — was written down as a known limit. The fix that is
  NOT legitimate is editing the wording down to whatever the code already does, which is the
  `never-touch.md` failure of weakening a gate to make a unit pass; the two are
  distinguishable only if the narrowing is stated explicitly, and it must be stated in
  `## Measurements` — the judge is deliberately not shown the close's `## Verdict` or
  `## Retrospective` prose, so a narrowing announced anywhere else never reaches the reader
  who grades against it. Drafting-time check: for each definition-of-done bullet, write the
  command that proves it. If none can be written, the item belongs in a `## Post-merge
  checklist` line, a `type: human` work unit, or a `PLAN.md` known limit — `close-discipline.md`
  §2 provides all three channels. This is the definition-of-done analogue of
  `planning-discipline.md` §2's satisfiability requirement for escalation predicates: that
  rule is applied to predicates and was applied here, while the document the judge actually
  grades against went unchecked. Cost corollary, observed twice on this feature: a per-unit
  `planned_cost_usd` cannot see run count. One unit needed three attempts; the terminal close
  needed two, because a judge may lower `met` to `not_met` — a structural possibility for
  every judged gate. Do not pad estimates for it; padding feeds `evaluate_auto_close`'s
  per-WU ratio checks and makes gates auto-close that should not.

- [FEAT-LOOP-2026-0109/G1-CLOSE-INTERMEDIATE] **A gate whose feature is "stop doing X when
  nothing is wrong" measures its saving on the common path and its safety nowhere — count
  the rare path's firings as a first-class measurement and report a zero as a zero.** Gate 1
  made the driver's baseline probe lazy. Measured on one tree, the `code`-set wall clock on a
  green gate entry went 169.4s (16 of 16 gates, `failing: []`) to 0.0s (0 of 16) — a 100%
  reduction by construction, worth 8.5 minutes realised across the gate's three driver
  restarts. Attribution, the safety mechanism the whole trade rests on, fired **zero** times:
  all three units passed on attempt 1, so no failure ever reached the retroactive-probe call
  site, and the accepted cost (`PLAN.md`: one dispatch burned on a pre-broken tree, $1–4) was
  never paid either. That is the expected shape — a feature betting failures are rare,
  validated on a run with no failures — and it is exactly why a large saving must not be
  allowed to imply the whole trade was observed. The drafting-time corollary is sharper and
  cost real evidence here: **a unit that hardens the path its sibling unit removes from the
  common case gets no production exercise in its own gate.** T02 (key the record on the tree
  hash) and T03 (record the probe's provenance) both act on the probe that *still* runs;
  T01 deleted the only probe a green gate has. The live `GATE-01.md` record consequently sat
  in its legacy pre-T02/T03 shape — no `tree:`, no `source:` — through all three restarts, so
  the entire measured saving is attributable to T01 alone and both siblings were exercised
  only by their unit tests. When a gate pairs a "stop doing X" unit with a "make X better"
  unit, the second one's evidence lives in the first one's exception path; say so in the gate
  document up front, rather than discovering it in `## What the loop did NOT verify` at close.

- [FEAT-LOOP-2026-0109/G2-CLOSE-INTERMEDIATE] **A helper with no caller passes every test it has,
  and a fail-safe that fires on every attempt is a regression wearing a safety jacket — when
  two units split one mechanism across a "do not touch" boundary, the wiring between them is
  nobody's acceptance criterion.** Gate 2 split verification into a narrow per-attempt tier
  and a once-per-gate broad backstop. Every definition-of-done bullet is demonstrated green,
  and the gate as actually run cost **38.4s more** wall clock than the same gate with no tier
  at all (716.0s over 4 attempts plus one broad run, against a 677.6s counterfactual at
  169.4s × 4). The declared-tests half works: 5.3s–10.2s per attempt against 169.4s, which
  would have been −66.9% in steady state. The changed-file half cancelled it. Its selector,
  builder, staleness check and all five acceptance-criterion tests are green, but
  `write_changed_file_test_map` has exactly one occurrence in the repository — its own `def`
  line. Nothing calls it, no map is ever built, and because an unresolvable changed-file half
  forces the **full** command rather than degrading to the declared set, 6.9s per attempt
  became 172.9s on 2 of the 3 tiered attempts, on top of +13.9s per broad run and a 27×
  larger coverage data file for a map nothing reads. The seam is where it went wrong: the
  producing unit's body said the map "must be written by the broad run" and its **Do not
  touch** list said "the broad-run bookkeeping"; the consuming unit landed 21 minutes later
  saying "the selector is untouched". Both obeyed their boundaries exactly, and the one edit
  that had to cross belonged to neither. The gate's own `feature_oracle` could not catch it
  either — it asserts on which *gates* execute per attempt, which the selector does not
  change, rather than on whether an attempt ran less than the whole suite, which is what the
  feature is for. Three generalizable moves. **(a)** A unit adding a producer/consumer pair
  needs one acceptance criterion asserting the producer is *reachable from the real entry
  point*; `grep -c '<producer_name>'` returning 1 is the cheapest version and would have
  caught this in the producing unit's own close. **(b)** A fail-safe fallback's criteria must
  state its expected *firing rate* in production, not only that it fires correctly —
  "falls back when the map is missing" is satisfied identically by a mechanism that falls
  back once and one that falls back always, and only the rate distinguishes a safety net
  from a bypass. **(c)** For each pair of units in a gate whose bodies name each other in
  **Do not touch**, ask at review time what edit sits between them and which unit's criteria
  would go red if it never happened. Corollary on the safety half, sharper than gate 1's
  version of the same point: broad runs that went red on narrow-tier-passed work was **0**,
  but only one attempt in the gate genuinely narrowed, so that zero is the absence of an
  opportunity rather than evidence of safety — count the *narrowed* attempts, not the
  attempts, before reading a zero as reassurance.

- [FEAT-LOOP-2026-0109/G3] When a driver picks between two behaviours per attempt, the branch it
  took belongs in that attempt's record — and a snapshot of the code is not a substitute for it.
  The tiered-verification feature shipped a per-attempt/per-gate split across two gates and added
  neither a `tier` field nor the resolved selection to `attempt_outcome`. Gate 2's close could
  answer "did this attempt narrow?" only by re-running the predicate against the driver as it
  stood at close time; the first gate-3 close could not answer it for its own unit at all. The
  second gate-3 close *could*, but only because that gate happens to cache the driver source by
  tree hash, so the build that dispatched the later units was still readable on disk — a lucky
  affordance, not a record: the cache lives in `$TMPDIR`, one of that feature's own pins had
  already lost 91 of its 131 files, and the module surviving in it was chance. Reconstructing a
  decision by re-executing the code that made it is strictly weaker than writing the decision
  down, because it can only ever answer for the runs whose code you still have. The drafting-time
  check is one question: **name the command the close will run to count how often each branch
  fired.** If the honest answer involves re-implementing the predicate, or reading a build out of
  a temp directory, the branch is unrecorded, and one field on an event the driver already emits
  fixes it.

- [FEAT-LOOP-2026-0109/G3] A cache keyed on identity must validate its contents, and a negative result
  is never a cache. One gate produced THREE independent instances of this within two days, in code
  written by three different hands on the same feature. The pinned-build cache trusted a marker file
  naming a tree hash and executed a directory that had silently lost 91 of 131 files to the
  platform's `$TMPDIR` reaper — because the package is a namespace package with the working tree
  on `sys.path`, the program resolved back to the tree while the process still emitted "I am
  running build X". The baseline record trusted a tree hash that deliberately excludes the
  scaffold directory — correct for surviving bookkeeping commits — while the gates it summarises
  *read* that directory, so a recorded failure could not be invalidated by the fix that cleared
  it and the gate livelocked: two dispatches, $3.10, 24 minutes, and an attempt counter that never
  moved. The once-per-gate broad-run record then repeated that mistake verbatim in the one cache
  the baseline fix did not cover, and replayed a red verdict without re-running a single gate, for
  a failure the tree no longer had. None failed loudly; each produced a confident wrong answer.
  Two rules and a corollary. **(a)** A
  content-addressed cache's validity check must cover the content, not only the marker naming it —
  a manifest, a file count, or re-materialize-on-mismatch — so a partially reaped entry fails
  loudly instead of degrading into a hybrid of cache and source. **(b)** A cache entry recording a
  *failure* must always be re-derived, never reused, whatever its key says. A green record is a
  real cache: nothing has to be re-checked. A red record is the single case where re-checking is
  the whole point, because someone is presumably fixing it, so reusing it can only ever be
  redundant or wrong. The shape of both: a key that cannot see everything the value depends on is
  not an identity, and the cheapest correct fix is to shrink what you are willing to cache, not to
  widen the key. **(c) The corollary that gate paid for twice more:** when you fix one instance of
  a trusting-the-key cache, fix every sibling cache in the same commit, and ENUMERATE the
  boundaries rather than patching the ones you remember. The third instance existed only because
  the second fix covered one of two identical caches; separately, an environment marker leaking
  across a spawn boundary made a judge lower a correct verdict on five defects that did not exist,
  and the fix that finally held was a test enumerating every spawn site — which immediately found
  a site nobody had reported. Enumerating the boundaries is cheap; rediscovering them one halt at
  a time is not.

- [FEAT-LOOP-2026-0110/G1] A documentation-surface list written from memory misses the surfaces
  that state the *old* rule in their own words, and the new key cannot be grepped for because
  it does not exist yet — grep the behaviour being replaced instead. This feature added an
  optional `narrow_selection` block so a non-Python project can narrow its per-attempt tests
  gate. The doc unit was scoped from a three-surface list in `PLAN.md`: the
  `verification.yml.example` a consumer copies, the dispatched-session prompt text, and a
  vendored rule file (correctly escalated rather than edited). The list was complete for the
  surfaces whose *names* the author remembered and missed
  `plugins/specfuse/skills/verification/SKILL.md` — the verification skill every dispatched
  session is pointed at — which stated "the entries of your `produces:` list under `tests/`,
  as dotted module names" as a universal rule in two places, including a fail-safe bullet
  telling sessions when to run the full suite. The unit passed its own criteria (three greps
  and a `diff`, all against the three named files) and the gate's `feature_oracle` passed, so
  nothing in the loop could see the omission; the terminal close found it and fixed it, which
  is the most expensive place to find a doc defect that a grep would have caught at drafting
  time. **The check, at drafting time, before the doc WU's `produces:` list is fixed:** take
  the sentence the feature makes obsolete — not the key being added — and grep its
  distinguishing phrase across every prose surface in the repo (`docs/`, skills, rules,
  templates, `*.example`, prompt strings in source). Every hit is a candidate surface. A
  surface that repeats the old rule in different words will still be missed, which is why the
  grep is a floor and the enumeration belongs in `PLAN.md` where a reviewer can argue with it.
  Corollary on where to write the fix: when a surface exists in two places, find the canonical
  one first — here `plugins/` is canonical and `.specfuse/skills/` is a `cp -R` of it, the
  opposite direction from `.specfuse/` → `specfuse/loop/data/` in the same repository, and
  editing the derived copy would have been silently reverted by the next sync.

- [FEAT-LOOP-2026-0110/G1] An optional key whose absent-key default reproduces current behaviour
  byte-for-byte is what makes a harness-migrating feature decomposable at all — it is the
  reusable escape from `[FEAT-LOOP-2026-0019/G1]` ("a feature that migrates the verification
  harness the driver itself runs cannot be decomposed into separately-gated WUs, because each
  WU's exit oracle is the very surface being migrated"). This feature changed the driver's own
  per-attempt test selector, which is exactly that hazard, and paid nothing for it: three
  units, three first-attempt passes, no re-arm, no blocked unit, 77.5% under the cost
  estimate. The mechanism is entirely in the defaults. Four keys were added
  (`test_roots`, `format`, `item_template`, `separator`) and each default was chosen so that a
  `verification.yml` declaring none of them resolves to the identical string the pre-feature
  code produced — so the repository's own gate set needed no edit, and every WU kept a working
  exit oracle throughout. Two drafting consequences worth copying. **(a)** State the defaults
  as a table in `GATE-NN.md`, one row per key naming the exact prior behaviour it reproduces,
  and treat it as the contract rather than a summary — the units then have something to assert
  against, and the byte-identity claim gets its own test (here:
  `test_no_narrow_selection_key_is_byte_identical_to_today`, asserting the resolved command
  string, not that some flag is false). **(b)** Resist collapsing the key set to match the
  issue's proposal when the collapse costs expressiveness: the issue asked for `test_roots`
  and `format`, which covers Maven's `-Dtest=A,B` and cannot express Gradle's repeated
  `--tests A --tests B` at all, because no join character produces a repeated flag. Splitting
  the render into a per-item template plus a separator is one extra key and one extra default,
  and it is the difference between covering two ecosystems and covering one.

- [FEAT-LOOP-2026-0104/G1] When a gate's units edit the central dispatch loop, the per-attempt
  narrow tier is not an exit oracle — it is a smoke test, and the plan must say so in each
  unit's **Verification** section. FEAT-LOOP-2026-0109's `narrow_command` selects a unit's own
  `produces:` test modules, so for four units that each rewrote `loop.run()`'s retry path the
  driver's exit oracle ran 1, 6, 13 and 1 tests (`work/gate-logs/tests-*.log`), while the blast
  radius was the 44 test modules that drive `loop.run()`. This gate's first run died exactly
  there: four units passed their narrow tiers, and the first full-suite run — at the fifth
  unit's entry, because that unit's `produces:` named only docs and the empty selection falls
  back to the whole command — hung and never completed, taking the gate with it. The narrowing
  is right for ordinary units and this is not an argument against it; the fix is that a unit
  editing the loop the harness runs carries `python3 -m unittest discover -s tests -b` in its
  own **Verification** text, with the expected test count and wall-clock so the session can
  tell a hang from slowness. Note what that costs you: nothing in `work/gate-logs/` records a
  session-side suite run, so the instruction is an unverifiable self-report, and the only
  artifact confirming it was honoured arrives one unit later. Two consequences for drafting.
  **(a)** Order the gate so at least one unit has an empty narrow selection — a docs unit
  works — because its fallback to the full command is the first driver-run suite of the gate,
  and you want that to happen at unit 5, not at the gate boundary. **(b)** A hang is not a
  failure: it emits no `attempt_outcome`, so it carries no `failure_class` for the learnings
  pass to cluster on and no cost row for the close to reconcile. It is invisible to every
  aggregate the methodology builds, which is why it is worth naming here.

- [FEAT-LOOP-2026-0104/G1] A gate reverted to its plan baseline takes its own spend record with it,
  and the close that follows will report a cost that is confidently wrong. `events.jsonl` is a
  committed artifact, so reverting the gate's commits reverts the `task_started` /
  `attempt_outcome` / `task_completed` events too — this gate's log opens with an orphaned
  `driver_build_pinned` and then jumps three and a half hours to the second run, and the close
  reconciled $8.76 against a $14.50 plan when the true cost of reaching green was roughly
  double that. `work/gate-logs/` is what survives, because it is untracked working-tree state
  the revert does not reach: its per-gate log timestamps reconstruct how many verification
  passes ran and, from the log bodies, which ones failed and where. So the rule for any close
  after a revert is to reconcile against BOTH surfaces and say plainly which numbers came from
  which — a variance explained only from `events.jsonl` after a revert is not an explanation,
  it is the artifact of the discard being read as an estimating win. The generalizable
  drafting move is smaller than a driver change: when a gate is reverted, record the discarded
  run's wall-clock bounds in `PLAN.md` at the same time you write the "what the first attempt
  taught" section, while someone still knows them.

- [FEAT-LOOP-2026-0104/G2] A gate that edits the driver cannot exercise its own edit: the driver
  build is pinned before the gate's units land, so the earliest a gate-N change can run is
  gate N+1. Measured on this feature by grepping each `driver_build_pinned` tree's `loop.py` —
  gate 1's pin had no `should_replan_instead_of_retry`, gate 2's had the trigger but not
  `format_spinout_escalation_brief`, which T06 wrote after that pin was taken. Two consequences
  for drafting a self-hosting feature. **(a)** If you want field evidence of your own change,
  schedule the thing that would produce it at least one gate later; a criterion of the form
  "the new behaviour is observed during this gate" is unsatisfiable by construction and will
  be quietly answered n=0. **(b)** A close must check the pin before writing "ran on a driver
  carrying this code" — the sentence is checkable in one grep and is wrong more often than it
  looks, because `driver_version` in the event payload names the released version, not the
  tree, and both gates here report `0.19.0`.

- [FEAT-LOOP-2026-0104/G2] When a feature's mechanism only fires on failure, its own clean run is
  not evidence and the plan must buy the evidence deliberately. Both gates here passed every
  attempt first try, so the re-plan trigger was never consulted, zero `replan` events exist in
  any feature in the repo, and the success rate of a re-planned unit is n=0 after a whole
  feature was spent building it. The plan's own headline metric moved 2.09 -> 1.92 purely
  because one more zero-escalation feature joined an eleven-feature mean — the numerator never
  moved. So: **(a)** a plan whose goal is a failure-path mechanism should carry a committed,
  re-runnable probe as a work unit with its own `produces:`, not a session-local one a
  `plan-next` runs and pastes into prose (this feature's probe found a real defect — a
  clobbered attempt note — and still left nothing anyone can re-run); and **(b)** a close whose
  criteria name a corpus metric must decompose the delta into numerator and denominator and
  report n, because at n≈10 adding one feature moves a mean by more than most real effects.

- [FEAT-LOOP-2026-0104/G2] A tracer bullet must stub only the parts the plan named as stubbed, and
  the units after it are scoped to that same list — so a part stubbed beyond the licence is
  owned by nobody and ships. Here T06 was licensed to stub "the option text and the
  recommendation" (parts 5 and 6) and also stubbed part 3; T07's criteria named parts 5 and 6,
  so the placeholder "(Full decision text is FEAT-LOOP-2026-0104/T07's; this brief only guarantees
  the decision point exists.)" reached operator-facing output and passed every gate, because
  the contract validator only requires each part to be present and non-empty. The drafting
  move is cheap: the tracer-bullet WU lists the stubs it is allowed to leave, and the
  follow-up units' criteria are written against that list rather than against part numbers
  someone remembers.

- [FEAT-LOOP-2026-0104/G2-CLOSE] A close that finds an operator-facing defect in its own gate's
  deliverable owes the **verdict**, not just a note — "not fixed here" and "gate is done" are
  separate answers to separate questions. This close's attempt 1 found a tracer-bullet
  placeholder in part 3 of the operator escalation brief, wrote it up precisely, correctly
  declined to fix it inside a close (an escalation string is an implementation change with its
  own oracle, and editing it there is the drift `result-contract.md` §2 names) — and then
  recorded `verdict: met`, reasoning that no acceptance criterion asserted on part 3. The judge
  session lowered it (`judged`: `close_verdict: "met"`, `judge_verdict: "not_met"`,
  `lowered: true`, `findings: 1`), the finding was filed as a tracked follow-up, and the gate
  paid a second full close. The per-unit criteria are not the definition of done; the gate's
  is, and a user-visible deliverable shipping a placeholder does not meet it. Two moves follow.
  **(a)** When a close finds a defect in the gate's own output, record `not_met` with the
  follow-up, and leave the fix to a unit or a bug branch — that is what `FOLLOW-UPS.md` and
  `close-discipline.md` §2 are for, and it costs one tracked issue instead of one re-close.
  **(b)** A contract validator that checks a part is *present and non-empty* cannot check that
  it *says* anything, so a placeholder passes it: assert on content — a minimum length, the
  absence of internal `FEAT-`/work-unit IDs in operator-facing text, the specific facts the
  part is supposed to state.

- [FEAT-LOOP-2026-0104/T10] Widening **where** a message is rendered is not the same change as
  widening **what it may claim** — a unit that moves a render site inherits every condition the
  old site guaranteed, and the guarantees that were implicit at the old site become false
  statements at the new ones. T10 moved the six-part escalation brief from one call site (the
  `for-else` that fires when a unit exhausts its attempt budget) to all ten per-unit escalation
  sites, and left part 3's "every attempt its budget allowed has been dispatched and has
  failed" unconditional — while part 4, four lines below and written by an earlier unit, had
  already been gated on exactly the two reasons where that is true. At the other nine sites the
  brief now contradicts its own part 1, which reports the real attempt count correctly. The
  drafting move: when a unit widens a render site, its criteria must enumerate the facts the
  old site made true by construction and assert each one at the new sites — a diff of the
  *conditions*, not of the call graph.

- [FEAT-LOOP-2026-0104/T10] When a deliverable has enumerable parts, **one criterion must assert on
  the enumeration**, not one criterion per part the plan happened to think of. Gate 2 shipped
  the same class of defect three times into the same six-part brief: a tracer bullet stubbed a
  part the plan had not licensed (#3305), the next unit's criteria named parts 5 and 6 so
  nothing owned part 3, and a later unit widened the render site without widening part 3's
  conditional. Each unit met its own criteria; the part nobody's criteria named shipped
  whatever the last unit to touch it left there. Criteria written per unit cannot cover a
  deliverable whose parts outnumber the units, and every checker the gate shipped
  (`validate_escalation_body`, a minimum-length assertion, a leaked-ID assertion) tests the
  brief's *shape* rather than the truth of what it says.

- [FEAT-LOOP-2026-0104/G2-CLOSE] A gate expecting more than one close dispatch should write a
  `GATE-NN-CRITERIA.md`. `close-discipline.md` §5 lets a `narrow` oracle's recorded green carry
  forward across close attempts; with no such artifact there is nothing to carry, so every
  dispatch re-runs the whole oracle set from scratch. This feature's close was dispatched four
  times — twice after a judge lowered the verdict, once after the gate was reopened, once after
  the close recorded its own `not_met` — and re-ran the same twelve oracles every time. The
  closing sequence cost $31.47 over three recorded dispatches against a $5.00 plan line, which
  is 1.8x what all ten implementation units cost together: the feature spent more closing
  itself than building itself. The artifact is cheap to write at the first close and pays for
  itself on the second.

- [FEAT-LOOP-2026-0104/G2-CLOSE] A follow-up's **re-run condition is a specification for the
  discharging change's oracle**, and nothing in the loop ever compares the two. The driver
  files the issue and writes the number back; after that the follow-up entry and the fix that
  clears it never meet again, so a fix can discharge the defect while missing the barrier the
  entry asked for and no surface notices. #3308's condition asked for a test driving a real
  `loop.run()` to a non-exhaustion escalation and asserting part 3 against part 1. What
  shipped was two function-level tests asserting exactly the right property one layer down;
  the end-to-end half was checked by the re-closing session instead, which discharges the
  defect and commits nothing. The drafting move: write the re-run condition as the acceptance
  criterion of the unit that will discharge it, and have the re-closing session diff what
  shipped against the condition rather than against the defect.

- [FEAT-LOOP-2026-0104/operator/asserting-existence-is-not-asserting-truth] **A criterion that
  asserts a thing *exists* is satisfied by a placeholder; only a criterion that asserts what
  it *says* can fail on one.** Four defects in one feature, every one of them passing every
  criterion its unit was given, each caught by something downstream instead of by the
  criterion that should have owned it. (1) "The next dispatch receives a body that differs
  from the one the prior attempt received" was satisfied by a loop that re-planned forever —
  the bodies did differ; nothing asked whether the unit ever *terminated*, and the suite hung.
  (2) "The turn returns a rewritten body … and a byte-identical body is refused" was satisfied
  by `wu.body.strip() + marker`: nine lines, no session dispatched, the feature's entire
  premise unbuilt. (3) `validate_escalation_body` accepts any part that is present, so part 3
  shipped as `"(Full decision text is <work-unit-id>'s …)"` — a placeholder naming an internal
  WU id in operator-facing text, through a green gate whose own close *printed the brief
  verbatim into its retrospective* and still reported `met` (#3305). (4) The replacement part 3
  then claimed "every attempt its budget allowed has been dispatched and has failed" at nine
  sites where the budget was untouched, contradicting part 1 of the same brief — and the test
  written to close (3), which asserts every part is ≥40 characters and leaks no WU id, was
  green throughout, because length and absence are not truth (#3308). The pattern is not
  hollow-passing in the `authoring-work-units` §9 sense: real code shipped every time, and the
  unit's own oracle was honest about what it measured. **Drafting rule: for every criterion of
  the form "X is present / X is returned / X is non-empty", write the second criterion that
  names what X must *say*, and assert it against a value the system computed rather than one
  the test supplied.** Corollary for briefs and generated prose specifically: assert that two
  parts which describe the same fact *agree*, since a contradiction between them is the cheapest
  detectable proof that at least one is asserting rather than reporting. Companion to
  [FEAT-LOOP-2026-0108/G1-CLOSE], which bounds a criterion's data flow across a producer/renderer
  seam; this one bounds a single criterion's strength against its own subject.

- [FEAT-LOOP-2026-0106/G1-CLOSE] **Measure an agent-supplied field from what the agent returned,
  never from the driver's event log, and when a criterion asks a unit to "record" a figure a
  later unit's escalation trigger reads, name the durable surface the figure lands on.** T01
  was asked how often a real agent emits RESULT `summary:`. It counted `summary` on
  `attempt_outcome` events and reported `0/1`, but those events never carry the agent's
  `summary`, and the session transcripts show 5 of 5 attempts emitted one. The plan's 8% corpus
  figure came from the same surface. Worse, T02's escalation trigger ("stop if T01's recorded
  rate says agents rarely emit RESULT fields") could not be evaluated: the figure lived only in
  T01's RESULT block, which nothing persisted, so T02 had nothing to read. Read literally, the
  `0/1` would have fired the trigger. **Drafting rule:** a measurement criterion names both
  its source (the RESULT block, a committed artifact, a specific event field that is known to
  carry the value) and its sink (a file or frontmatter key the downstream unit is told to
  read). A figure that exists only in a RESULT block does not exist for the next unit.

- [FEAT-LOOP-2026-0111/G1-CLOSE] **A sub-budget is only a budget if it fits inside the headroom
  its parent cap leaves; test it on the real tree, not on a fixture holding the child alone.**
  T04 set a 500-word sub-budget for the rules-local distillate inside a 2,500-word block
  whose three fixed rules total 2,404 words, so the real room is 96 words. Its test for
  "exceeding the sub-budget fails before the total does" built a fixture block containing
  only the distillate and passed. On the real block, every distillate from 97 to 500 words
  trips the total cap instead, and the ranked proposal at 96 words selects 0 of 244 entries.
  The docs and README both state the 500-word figure. **Drafting rule:** when a criterion
  orders two limits ("X fails before Y"), assert it on the production tree with an input
  sized between the two, and add a criterion that the child limit is ≤ the parent limit
  minus the parent's other members, as computed at test time.

- [FEAT-LOOP-2026-0111/G1-CLOSE] **A WU body that orders the full suite in-session gets it run in
  the background, and the session can end before emitting RESULT.** T01, T04 and T04H each
  said "the narrow tier is NOT sufficient — run the full suite". T04 and T04H both ended on
  "running in background; will report RESULT once it completes" and emitted no block. The
  driver's own re-verification passed them, but `PROGRESS.md` got the fallback line
  `attempt 1 outcome=passed`. For T04 that is the one unit whose summary carried the
  feature's central number (the 170-word trim), and the close had to recover it by diffing
  a pinned build. **Drafting rule:** do not override the dispatch prompt's tiering in a WU
  body. The driver already runs the broad set once per gate. If a unit genuinely needs a
  wider module set, name the modules for `narrow_command`, not "the full suite".

- [FEAT-LOOP-2026-0111/G1-CLOSE] **"On-plan" in the off-plan signal means "no implementation unit
  overran its estimate", not "the gate went as planned" — check `events.jsonl` before
  trusting a suppressed reflection.** `evaluate_off_plan_signal` returned `reasons=[]` for a
  gate that had a feature-level `human_escalation` (`preexisting_gate_failure`), an
  operator-inserted hygiene unit, a discarded attempt cycle, a `not_met` close and a
  re-scoped definition of done. The halt's `correlation_id` is the feature ID, so
  `blocked_human_events` stayed empty. Close units are skipped by the cost checks. The cost
  checks are one-sided, so units at 0.11–0.39× of estimate read as on-plan exactly as
  accurate ones would. **Drafting rule:** a close whose reflection is waived still greps
  `events.jsonl` for feature-scoped `human_escalation` / `baseline_attribution` events and
  for units absent from `PLAN.baseline.json`. If any exist, write the cost analysis anyway.
  And do not raise estimates on a "touches the driver" label: here that label over-priced
  four units by ~5× while the unit that actually failed twice was priced as routine.

- [FEAT-LOOP-2026-0113/G1-CLOSE-INTERMEDIATE] **Loosening a published marker's reader and making it
  fail closed are the same edit; a gate that asks only for tolerance ships a fail-open sweep.**
  `triage.parse_marker` was positionally anchored, so a marker carrying a third field failed to
  match at all. T01 replaced the anchor with a `key=value` field scan and satisfied every one of
  its seven criteria — including "byte-identical behaviour for a two-field marker". It was not
  byte-identical for a *malformed* one: three shapes the anchor had safely rejected as `None`
  (`category=bug` with no `confidence`, `confidence=` empty, `category=` empty) now raised
  `KeyError`, and `parse_marker` is called on every open issue from six call sites across five
  modules, so one malformed marker raises out of a whole sweep. The malformed literal was
  already in the tree. No criterion asked, and the full suite stayed green because that literal
  is never fed to the reader. It cost a blocked attempt ($0.53, 33% of the gate's
  implementation spend) for the next unit's corpus to find it. **Drafting rule:** when a unit
  widens a parser over a published format, pair every "X still parses" criterion with an
  explicit "a marker the reader cannot fully understand reads as *absent*, and never raises"
  criterion, spelled as a lookup that cannot raise rather than a `try/except` — an exception
  swallowed is a different contract from a value that was never there. And check the caller
  count from the tree, not from the plan: the plan said three, the tree had six.
  **This generalizes past triage.** The codebase ships ten `_MARKER_TEMPLATE`-convention
  published markers (`specfuse:finding`, `specfuse:autofix-attempt`, `specfuse:question`,
  `specfuse:answered-escalation`, `specfuse:promoted`, `specfuse:sla-repinged`,
  `specfuse:escalation`, `specfuse:triage`, `specfuse:followup`, `specfuse:bug-automerge`) and
  after this gate `specfuse:triage` is the only one read by a field scan; the other nine are
  positionally anchored. `specfuse:autofix-attempt` is the one to watch — it is the only other
  multi-field marker (`fingerprint=(?P<fingerprint>\S+) at=(?P<at>[0-9.]+)`) and therefore
  carries triage's exact latent defect: adding a field breaks the match entirely, and every
  issue written under the new shape scans as unseen. Note also that a grep for `parse_marker`
  hits `loop/promotion.py`, which defines its *own* reader over `specfuse:promoted` and is not
  a triage caller — scoping a unit off that grep scopes it wrong.

- [FEAT-LOOP-2026-0113/G2-CLOSE-INTERMEDIATE] **A "we don't touch your X" promise is only worth the
  argv sequence that proves it.** Gate 2 replaced a withdrawn opt-out with a non-interference
  contract — a repository declaring its own `severity:*` labels gets nothing created and no
  description rewritten — and the criterion was written as an assertion over the **whole**
  recorded call sequence (`gh label create` count is 0, no argv anywhere contains
  `--description`), not as "the run behaves equivalently" or "no label appears to change". The
  two are not the same claim: "behaves equivalently" is satisfied by any test that does not
  happen to look, while an argv assertion fails the moment a call appears that the contract
  forbids, including one a future unit adds for an unrelated reason. **Drafting rule:** when a
  feature promises not to touch something an operator owns — their labels, their config file,
  their branch protection, their generated output — write the criterion as an assertion over
  the complete observed call/write sequence with an explicit count of the forbidden operation,
  and drive it from the caller that can actually see both branches. Prose equivalence is not a
  criterion. Also probe the branch predicate directly, not only through the run: here the
  declares-own test is `name.startswith("severity:")`, which is deliberately *wider* than
  membership in the tool's own vocabulary, and only a direct probe of the reader shows that a
  repository whose scheme shares no value with that vocabulary is left inert-but-untouched —
  the correct precedence, and invisible from the run-level test alone.

- [FEAT-LOOP-2026-0113/G2-CLOSE-INTERMEDIATE] **Separate the decision that gates an action from the
  definition it is measured against; a safety constraint stated over the bundle ships a feature
  that is inert by default.** The draft reasoned "severity policy must be the operator's" and
  applied it to the whole bundle, concluding that a repository which had not invented its own
  `severity:*` labels had opted out. That made the feature do nothing for exactly the
  repositories it was built for — the motivating measurement was 31 issues stranded under a
  floor because nothing wrote severity, and every one of those repositories was in the
  opted-out branch. Unpicked, the bundle is two things: **where the floor sits**
  (`rules.bugs.min_severity`, the decision gating unattended merges) must be the operator's,
  and **what `high` means** need not be — every severity scheme in wide use ships vendor
  definitions and lets the operator choose a threshold against them. Only the first is
  load-bearing, and it is untouched either way. **Drafting rule:** when a plan justifies a
  default with "that's the operator's call", name the specific decision that is theirs and
  check whether the constraint you are about to write is wider than it. Then ask the inert-case
  question outright — "what does a repository that did none of the optional setup get?" If the
  answer is "nothing", the constraint is too wide, and no amount of correct implementation
  fixes it. This one was caught at the arm checkpoint by an operator challenging the premise,
  which is the checkpoint working; it was not caught by any criterion, because every criterion
  was written downstream of the premise.

- [FEAT-LOOP-2026-0113/G2-CLOSE-INTERMEDIATE] **A later unit in the same gate can delete an earlier
  unit's assertions, and nothing in the loop notices.** T02H was inserted as the gate's tracer
  bullet and shipped one test pinning the pre-feature `gh` argv sequence, order asserted
  structurally. Its body stated that the unit extending the module "does not rewrite the
  harness". That unit rewrote it: +172/−39, the class renamed, T02H's test name absent at HEAD.
  Most of the substance survived in a replacement test, but the ordering assertion for the
  *severity-free* path — the degradation path an operator on a broken `gh` actually gets — did
  not. Nothing flagged it: T02H's criteria were recorded green at T02H's tree, the suite stayed
  green because the replacement passes, and the `produces:`-vs-diff guard cannot see it because
  the file is legitimately in both units' `produces:` lists. The per-gate criteria artifact then
  records a green with no test behind it. **Drafting rule:** when two units in one gate declare
  the same file in `produces:`, the later unit's body must say which of the earlier unit's
  assertions it is permitted to replace, and the close must diff the shared file between the two
  units' commits rather than trusting "extends, does not rewrite" — that sentence is a wish, not
  a guard. A shared `produces:` entry is the signal; there is no other.

- [FEAT-LOOP-2026-0113/G3-CLOSE] **A walking skeleton is deleted as a *unit*, not as a symbol, and a
  public-symbol ratchet cannot tell you when you have finished.** Gate 3's tracer bullet was one
  public function (`backfill_severity`) plus two private helpers it alone used (`_find_issue`,
  `_STUB_SEVERITY`). The caller ratchet failed the once-per-gate broad run on the public one, a
  hygiene unit was inserted to remove it, that unit checked coverage properly before deleting
  (#3328's ruling) and removed exactly what the ratchet named — and left both private helpers
  behind, dead, in the shipped module. Nothing can catch that: `caller_check` reports public
  symbols whose only callers are tests, by design, so a private helper orphaned by a deletion is
  invisible to it, and coverage stayed above its floor because dead code is simply never
  executed. **Drafting rule:** when a unit's job is "remove the tracer bullet", its criteria name
  the *whole* skeleton — every symbol the walking-skeleton unit introduced and no later unit
  adopted — and assert each one's absence, rather than inheriting the scope from whatever the
  ratchet happened to flag. The tracer-bullet unit is where that list should be written down, at
  the moment it is still obvious which symbols are scaffolding.

- [FEAT-LOOP-2026-0113/G3-CLOSE] **A criterion whose claim is function-scoped and whose oracle is
  module-scoped passes or fails for reasons unrelated to the claim.** T09's criterion 4 read "the
  write path neither lists nor classifies" and proved it with `grep -c '"issue", "list"'` over the
  whole file. The write path genuinely neither lists nor classifies; the grep returned `1`
  anyway, because a sibling function introduced by an earlier unit in the same gate sat next door
  in the same module. The criterion was recorded green by the unit that ran it and measured red by
  the close, and neither reading tells you anything about the write path. **Drafting rule:** scope
  the oracle to the thing the claim is about — a grep bounded to the function body, an argv
  assertion over the call sequence the function actually issues, or an import-graph check — and
  reserve whole-file greps for whole-file claims ("this module defines the classifier exactly
  once"). A file-scoped grep in a module more than one unit writes to is measuring the gate's
  drafting order, not the code.

- [FEAT-LOOP-2026-0113/G3-CLOSE] **An authorised, coverage-checked deletion can still hollow out the
  gate's own `feature_oracle`.** Gate 2's lesson was the unauthorised case: a later unit silently
  deleted an earlier unit's assertions and nothing noticed. Gate 3 did everything that lesson
  asks — the deletion was its own dispatched unit, its body named the surviving assertion, its
  criteria required that survivor to be *shown running* rather than assumed — and the gate's
  `feature_oracle` still ended up passing on two structural tests, with the end-to-end half of the
  milestone its own `GATE-NN.md` declares it drives no longer asserted anywhere in that module.
  The authorisation asked "is this behaviour covered somewhere?", which is the right question for
  deleting a test and the wrong one for deleting *from the module a `feature_oracle` names*.
  **Drafting rule:** a unit that edits or deletes tests in the module a gate's `feature_oracle`
  points at carries one extra criterion — after this unit, the `feature_oracle` still asserts the
  gate's Definition of done, named clause by clause — and the close re-reads the oracle's surviving
  test list against that definition rather than only reading its exit code. A green oracle is not
  evidence that the oracle still asks the question.

- [FEAT-LOOP-2026-0203/G1-CLOSE] **A walking skeleton's oracle must pin the schema unit's field
  shapes, not guess them; its own fixture config is the first thing the lint unit will reject.**
  `FEAT-LOOP-2026-0203/T01` wrote the end-to-end oracle with a literal
  `deploy_signal: {kind: app-version}` config before `T03` had settled how that nested mapping
  was parsed and linted, and T03 then failed twice on its own gate with
  `test_one_deployment_files_one_finding_per_code` red. **Drafting rule:** when a skeleton's
  fixture embeds a new schema field, the schema/lint unit's acceptance criteria name the
  skeleton's fixture as a known-valid input, so the disagreement is caught by the lint unit's own
  narrow tier rather than by the next gate-entry probe's `preexisting_gate_failure`.

- [FEAT-LOOP-2026-0204/G1-CLOSE] **A plan's enumerated deliverable list must be mapped, item by item, into unit
  criteria at arm time, because the feature oracle can only assert what the
  criteria name.** `FEAT-LOOP-2026-0204`'s "Diagnostic context" listed what each check's
  finding must carry; `T08` restated the `heartbeat` and `queue-stalled` entries
  from memory and left out the heartbeat's earliest heartbeat and the queue's last
  completed message. Every unit met every criterion and the oracle was green, and
  only the close's table comparing a rendered fixture against the plan's list
  showed two items missing. Generalizable: when a `PLAN.md` section is a checklist
  the gate's definition of done refers to ("the sections the plan names"), arm time
  should diff that checklist against the criteria and either assert each item or
  record its removal in the plan.

- [FEAT-LOOP-2026-0204/G1-CLOSE] **A unit that changes what an adapter needs to emit a finding can break tests it
  does not own; name the dispatch-level tests in its verification.** `T04` made `heartbeat` need an earlier heartbeat to evaluate, and
  `test_monitor_cli.TestAllCheckTypesDispatch`, whose heartbeat stub had no history,
  went red. The narrow tier ran only the unit's own modules, so the failure surfaced
  at the gate's broad run (the 16:03Z `broad_run_result`) and cost a repair commit
  and a second broad run (`ab4c8b1`).

- [FEAT-LOOP-2026-0204/G1-CLOSE] **A stub-transport oracle proves the shape of a query and a body, never that the
  backend accepts the query, so a feature that writes KQL needs one opt-in live
  render before its close, not only after release.** FEAT-LOOP-2026-0204's `error-logs`
  and `http-5xx` queries passed the checked-in schema reference, the one-query
  assertion and every context test, and still did not parse in App Insights (a `\{`
  inside an ordinary KQL string). Rendering real findings against the consumer's
  workspace with the opt-in live tests also showed "First seen" was the harvest time
  rather than the first occurrence, and a `dlq` exception cut off its handler frame
  behind ten framework frames. None of the three is visible to a fixture-fed test.
  When a unit emits a query or renders evidence a human will read, its close should
  run the opt-in live tests, or name in Deferred verification why not.

- [FEAT-LOOP-2026-0224/G1-CLOSE] **The `judge_editing` arm class cannot fire on a
  single-gate feature, so a plan that expects it to halt has no review gate.** PLAN
  decision 3 expected T01's edit to `arm_eval.py` (a judge module) to trip
  `judge_editing`. It did not: the class reads the *drafted* successor-gate WUs, a
  terminal gate drafts none, and the one `arm_predicate_evaluated` event reported
  `judge_editing: clean — no drafted WU touches judge-path surfaces`. The edit shipped
  with no halt and no review beyond the PR diff. When a single-gate feature (or the
  last gate of any feature) must edit a judge surface, choose `review` autonomy, or put
  the edit in a `type: human` unit the operator marks done. The docs now say this
  (#3544); enforcing it in the driver is FEAT-LOOP-2026-0246.

- [FEAT-LOOP-2026-0224/G1-CLOSE] **A unit that changes a seeded or rendered artifact must
  name every test that asserts the old bytes, not only its own.** T07 changed the
  roadmap template and its seed; every unit passed its narrow tier, and the first broad
  run failed on `test_init_integration.TestInitFullLayout.test_roadmap_seeded_from_template`,
  which compared the seed to the old bytes and sat in no unit's `produces:`. The fix
  was one test, but it cost a failed broad run and a gate returned to `awaiting_review`.
  When the plan edits a template or a seed, grep `tests/` for the artifact's filename
  and list each hit in the unit's `produces:` or its Do-not-touch exceptions.

- [FEAT-LOOP-2026-0246/G1-CLOSE] **A test helper that patches the same module global more
  than once must restore it in reverse order, or from a saved original.** The oracle's
  `_stub_agent()` ran once per autonomy level and `tearDown` undid `self._patches` in
  forward order, so the last restore put back a stub and left `loop.verify` stubbed for the
  rest of the process. Every unit's narrow tier passed; the broad run failed twice on 14
  tests in three modules outside every unit's `produces:`. When a test passes alone and
  fails in the full suite, look for a leaked patch before blaming the environment, and run
  a module that patches shared globals together with its neighbours before calling the
  unit done.

- [FEAT-LOOP-2026-0246/G1-CLOSE] **A halt brief that tells a person what to write needs a
  test that follows its advice and checks the stop clears.** The first
  `judge_editing_terminal` brief said to list "the paths" in `judge_edit_acknowledged`,
  but a `produces_driver_helper` hit is cleared only by that literal key, so an operator
  who listed file paths would have re-fired the stop. The unit tests asserted the brief's
  six parts, not that its example works. Feed the brief's own example back into the check
  in a test.

- [FEAT-LOOP-2026-0247/G1-CLOSE] **A unit that adds a module under `specfuse/loop/` must also
  join the suite-wide registries, and the walking skeleton is where to list them.** The
  new `ids.py` passed every narrow tier, then the broad run failed four checks in modules
  outside every unit's `produces:`: the module was in neither `JUDGE_MODULES` nor
  `NON_JUDGE_MODULES` (`test_judge_path_registry`), two public helpers had no caller
  outside `tests/` (`test_caller_check_ratchet`), and a deliberate template edit left
  `GOLDEN_TEMPLATE_SHA256` stale (`test_layout_no_layout_goldens`). Put "classify the
  module, give each public symbol a real caller, re-record any golden changed on purpose"
  in the tracer-bullet unit's criteria, naming those three test modules.

- [FEAT-LOOP-2026-0247/G1-CLOSE] **Do not promise in PLAN a helper that no unit will call.**
  PLAN's Known limits said a sort key "is available where order matters"; no site called
  `ids.sort_key`, the caller ratchet rejected it, and a later unit deleted it, leaving the
  sentence false. If a limit is "lexical order is good enough", say that and stop; add the
  helper in the unit that first needs it.

- [FEAT-LOOP-2026-0248/G1-CLOSE] **When a unit's acceptance is "this command exits zero on
  the real repository", run the command at planning time and put its output in the unit.**
  T05 was planned with a prose scope nobody had run; two rehearsals showed it rewrote test
  fixtures and vendored files, and T05 blocked three times before passing, adding T06–T08.
  A dry run or rehearsal before drafting would have found all three gaps up front.

- [FEAT-LOOP-2026-0248/G1-CLOSE] **A check of a copied or rewritten tree must run that tree's
  own code, in a fresh process.** The post-rename validation imported the linters into the
  running process, so a rehearsal was judged by the real checkout's modules, whose
  exemption table still held the old folder names, and failed falsely (T06). Run such a
  check as a subprocess with `cwd` and `PYTHONPATH` set to the tree it judges.

- [FEAT-LOOP-2026-0249/T01] **A unit that gives a function its first production caller must
  drop that function from the caller-check ratchet's `BASELINE` in the same unit.** T01 made
  `append_entry` a real caller target, which shrank the baseline, and
  `test_the_baseline_has_not_silently_shrunk` went red. Its narrow tier did not select that
  repo-wide test, so T01 passed and the failure surfaced at T06's baseline probe, attributed to
  T06, as a `preexisting_gate_failure` halt that needed a human. Rule: when a unit wires up
  previously uncalled code, name the ratchet update in its acceptance and run
  `tests.test_caller_check_ratchet` in its verification; a green narrow tier does not cover
  repo-wide ratchets.

- [FEAT-LOOP-2026-0250/T04] **A unit that edits `docs/*.md` must also refresh that file's packaged
  copy under `specfuse/loop/data/docs/` in the same unit.** T04 edited `docs/methodology.md` and
  not its packaged copy; its narrow tier selected no docs-sync test, so it passed, and three
  docs-sync tests went red only in the gate's broad run. Run `scripts/sync-scaffold.sh` before
  reporting, and list the packaged copy in `produces:` so the diff guard sees it.

- [FEAT-LOOP-2026-0250/T01] **A test that validates events through `validate_event` must pin the
  real packaged schemas and clear the validator's module caches.** `test_emitted_events_validate`
  passed alone and failed in the full suite because an earlier test left
  `_DRIVER_EVENT_TYPES_CACHE` empty, dropping every driver event type from the enum. Copy the
  pinning from `tests/test_event_gate_full_envelope.py` when writing the test, not after the broad
  run fails.

- [FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE] **A unit that packages a new doc, or adds a key to
  a driver file that a test compares byte for byte, must name the tests that pin the old shape.**
  T01 added `docs/status-file.md` to `scripts/sync-scaffold-docs.txt` and new keys to STATUS.json.
  Every unit passed its narrow tier. The broad run then failed four tests no unit selected: the
  expected scaffold trees in `tests/test_scaffold_init.py`, `tests/test_scaffold_resources.py` and
  `tests/test_init_integration.py`, and the serial status-file byte oracle in
  `tests/test_parallel_dispatch_oracle.py`. That cost a broad run of 18 minutes and a trip to a
  person. Extends [FEAT-LOOP-2026-0224/G1-CLOSE] (seeds) and [FEAT-LOOP-2026-0250/T04] (edited
  docs): when a plan adds a packaged file, list those three tree tests in the unit's `runs_tests:`;
  when it adds a key to a driver-written file, grep `tests/` for the file's name and list each hit.

- [FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE] **A unit's escalation trigger must tell it to block
  with a fenced ```` ```result ```` block (`status: blocked`), never plain prose.** T03 stopped,
  correctly, on its trigger (the plan's time source was wrong) but wrote the block as plain text.
  The driver could not read it, recorded `no_deliverable_files` twice, and escalated
  `deterministic_refusal_repeat`: two attempts spent on a block it never saw. When drafting an
  escalation trigger, end it with "report the block as a fenced `result` block".

- [FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE] **When a plan fixes an identifier's format and also
  requires it to be unique, check that the format is unique under the oracle's own conditions.**
  Gate 1 specified `run_id` as `<feature>@<UTC start to the second>-<pid>` and "different for two
  runs"; the oracle starts two runs in one process, where that format can repeat within a second.
  T01 silently added microseconds, against the gate's "no reading chosen silently" rule. Either
  state that the ID is opaque and leave the format to the unit, or pick a format that holds in a
  single-process test.

- [FEAT-LOOP-2026-0262/G1-CLOSE-INTERMEDIATE] **A clause that asserts behaviour "while X runs,
  driven through `loop.run()`" must name the test fixture that reaches X.** Gate 1's heartbeat
  clause asked for STATUS.json read live during a broad run, a judge and a batch wait inside
  `run()`. T02's fixture reached none of them, so it tested the helper directly plus an AST check of
  the call sites. Meanwhile T03 used `tests.test_judge_close_path.JudgeClosePathCase`, which does
  reach a broad run and a judge inside `run()`. Name such a fixture in the unit, or accept a
  helper-plus-wiring proof explicitly in the clause.

- [FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE] **Every module a gate's `feature_oracle` names
  must exist from the gate's first unit on, as a skipped placeholder if a later unit fills it.**
  The driver runs the `feature_oracle` as part of every attempt's exit check, not only at the
  close. Gate 2's oracle named `tests.test_status_plan_contract`, which the plan had T06 create;
  T04's first two attempts each died on `ModuleNotFoundError`, the driver escalated
  `spinning_signature_repeat` ($0.95, plus a 20-minute baseline probe between them), and the
  operator moved the skeleton into T04. When drafting a gate whose oracle is "red until the last
  unit", give the first unit the job of creating each named module with `unittest.skip` naming
  its owner.

- [FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE] **A report that predicts the driver's next stop
  must treat a unit that is running as one that will pass.** `halt_at` asks
  `stop_rules.next_stop` about the tree as it is on disk, and the driver writes
  `status: in_progress` to a unit's front matter at dispatch, which refreshes the report. The
  stop rules count only `pending`/`ready` as dispatchable, so for the whole of every attempt
  `halt_at` read `kind: blocked`, `needs_person: true`, `eta: null`, naming the running unit.
  The oracle read STATUS.json only before the first dispatch and after the run, and missed it;
  the close saw it in its own live STATUS.json. Any oracle for a status report should sample
  at least one write taken while an attempt runs.

- [FEAT-LOOP-2026-0262/G2-CLOSE-INTERMEDIATE] **The registry rule of [FEAT-LOOP-2026-0247/G1-CLOSE]
  recurred: a plan that creates a module under `specfuse/loop/` puts its classification in that
  unit's criteria, or the broad run finds it.** T05 created `stop_rules.py` and T07 `eta.py`;
  neither unit classified them in `arm_eval.py`'s `JUDGE_MODULES`/`NON_JUDGE_MODULES`, and T06's
  `progress_outlook_inputs` had no caller outside `tests/` that the caller ratchet could see.
  Every narrow tier was green; the broad run failed `test_judge_path_registry` and
  `test_caller_check_ratchet` after 29 minutes and a person fixed both. The lesson existed in
  LEARNINGS and the planner did not apply it: list `tests.test_judge_path_registry` and
  `tests.test_caller_check_ratchet` in `runs_tests:` of any unit that adds a module or a public
  driver function.

- [FEAT-LOOP-2026-0262/G3-CLOSE] **A test file a unit's criteria require to "pass unedited"
  belongs in `runs_tests:`, never in `produces:`.** `produces:` makes the driver refuse any
  attempt whose diff leaves a listed path untouched (`produces_not_in_diff`). Gate 3 put
  `tests/test_run_progress.py` in T10's `produces:` and `tests/test_herdr.py` in T11's while
  both units' criteria said those files' existing tests must pass unedited; each first attempt
  correctly left the file alone and was refused ($0.81 together, and T11's ran 28 minutes), and
  each second attempt dropped the path with a reason. Gate 2's T07 was refused on the same file
  for the same listing. "Name the tests that pin the old shape" means run them, not produce them.

- [FEAT-LOOP-2026-0262/G3-CLOSE] **A criterion whose evidence is "the result block's `notes`
  says …" is checked by no guard; put durable evidence in an artifact the unit produces.** The
  driver accepts a passing attempt whatever its result block's `notes` holds. Gate 2's T04 and
  gate 3's T12 were both asked to record a measurement in `notes` (T12: a five-run table and
  the branch its rule took); both passed with no `notes`, and each close had to re-measure from
  scratch. Ask for the numbers in a test docstring, a fixture or a file under the feature
  folder, where a reviewer and the close can read them.
