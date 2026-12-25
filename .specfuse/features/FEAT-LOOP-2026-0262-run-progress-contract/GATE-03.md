---
gate: 3
status: awaiting_review
feature_oracle: "python3 -m unittest tests.test_progress_push_contract tests.test_status_plan_contract tests.test_halt_decisions_pinned tests.test_status_contract -v -b"
cost_budget_usd: 27.00
broad_run:
  tree: 12064a6191eeb830a9826d911a8543fbaba3da75:1708cae6e4e555e1afd15d6256117a03824d67ab:27968248a450a842ccd187b7dce0fb0ded934866:376d225b072f93f846fbc4a1cad02c4fdcfe8d99:3ccc913cc30525dc2076d4a7ff46f0248d078e28:42796ea0e0a6c03811b0e4bc9dbd3b5ee62dd2e4:4acc6dfc5e8cece358c167d876515eba4a39a500:834d9d9c16094a386cd9b5a6f9ced9a3a9b4e7fb:96d553d4c432986fc79b9bbf5d20174c7eb1034d:a5bf303abcfec967f6f95ad499d946ce6d526342:b5313a99438bb2adbb451b2b603f7a5e82e045ab:bbd1aea514612d76722a18c7aece7c767cf1a076:c23b62e87f1ae3890c6f9e3d8c7ca7ec9225ed81:c5da5172b936da760e581296ec8c480a195d037e:caffe2d63ceacde448842a91bc7a12c206a67523:e3b0de29b81a6c8e0abeacb3898519b98014b9ef:f8952cb8448e1b69aef85dd38509a0a71d644cf6:fa2f4f88657587b6e3b560977858810846b1d366:fb41a38a6c91d2ed0a88769e82c9015b794e0aff
  ran_at: 2026-12-25T03:00:23.532734+00:00
  ok: true
  failing: []
---

# Gate 3 — a coordinator hears about a run as it happens

Drafted by `FEAT-LOOP-2026-0262/G2-PLAN` from `PLAN.md` Notes, "Gate 3 sketch", and gate 2's
retrospective. That retrospective found no pinned decision changed and no existing STATUS.json
key or event payload field changed meaning, so gate 3 builds on gates 1 and 2. It also found
`halt_at` wrong for the whole of every attempt (Finding 1); gate 3 fixes that first (T08),
because its notifications report `halt_at`.

## Definition of done

**Stated as an outcome.** In temporary feature folders, with stubbed agent sessions and stub
gate commands, driven through `loop.run()` (or `loop.main()` where the stop is involved):

1. **`halt_at` is right while a unit runs.** STATUS.json sampled from inside a stub agent
   session, on `write_three_gate_feature` under `review`, says `halt_at` = gate 2, `gate_end`,
   `arms_next: false`, `needs_person: true`, with `units_left` counting the running unit, and a
   non-null `eta`; that test fails on the tree before T08. The fix is inside
   `stop_rules.next_stop`, which the driver does not call; `tests/test_halt_decisions_pinned.py`
   passes unedited (T08).
2. **`escalation.event_command`.** A configured command runs, as an argument list with
   `SPECFUSE_*` environment, on `unit_started`, `retry`, `unit_completed`, `unit_blocked`,
   `gate_reached` and `stop`, each proven through the real driver on a named fixture. Where the
   run stops next (`SPECFUSE_HALT_*`, `SPECFUSE_UNITS_LEFT`) is copied from `halt_at`: a
   monkeypatched `stop_rules.next_stop` moves it, and `progress_events.py` neither imports
   `stop_rules` nor compares a status literal. `stop` carries the actual stop reason. A failing,
   missing or hung command leaves the run's return code and its `events.jsonl` sequence as with
   no command; hooks only enqueue; bursts coalesce; `stop` is delivered within a bound
   (T09).
3. **`--watch --json`.** One JSON line per status change, `{status, stale, age_seconds}`,
   where `status` is STATUS.json as read; no line for a beat that moves only `updated_at`,
   `elapsed_seconds` or the ETA's seconds; ends with the `stopped` line and exit 0; writes
   nothing; the text `--watch` is unchanged (T10).
4. **Herdr without a TTY.** `docs/concepts/running-under-herdr.md` documents the `hc run`
   command, its flags and how a caller reads the outcome; the driver prints one hint on stderr
   when `HC_TERMINAL_ID` is set and `/dev/tty` cannot be opened, and writes the same bytes as
   before when it can. The driver is not relaunched (T11 says why). Checks H1 and H2 below are
   run by the operator in Herdr, or listed by `G3-CLOSE` as not verified.
5. **Report only, nothing else changes.** No gate, arm, close or merge verdict reads
   anything this feature writes (`TestReportOnly`, with `progress_events` added). No
   STATUS.json key and no event payload field is added, renamed or changes meaning in this gate,
   apart from `halt_at.units_left` now counting a running unit, which the doc states. Every
   existing test passes unchanged, apart from edits each unit names in its result block
   (T12's `TestObservable` bounds, if its rule allows them).

The `feature_oracle` proves 1–5 with gates 1 and 2's modules re-run beside the new one. It is
red on the current tree: `tests/test_progress_push_contract.py` does not exist. T08 creates it
with `TestHaltAtDuringAttempt` green and the three other classes skipped by owner (T09, T10,
T11); each owner removes its skip. A skip surviving to the close is a hollow oracle.

## Named checks for the operator (Herdr; not runnable in a test)

- **H1 — roll-up.** From an agent tab with no TTY, run T11's documented command against a
  feature whose gate stops for review. Does the parent tab's dot (and its space) show
  `blocked`, or only the sub-terminal? (PLAN decision 4's open question.)
- **H2 — after exit.** With `--hold`, does the sub-terminal keep `blocked` after the stop, and
  does the parent get Herdr's notification? Without `--hold` and `--rm`, what does it show?

`G3-CLOSE` records what was observed, by whom and when, or lists each under "not verified".

## Arming discipline (see `.specfuse/rules/planning-discipline.md`)

- **Fix before consumers.** T08 lands before T09: a notification sent mid-attempt on today's
  tree would say `blocked`.
- **One copy of the rules.** Where the run stops next is `halt_at`, which is
  `stop_rules.next_stop`. No unit in this gate decides a stop; a unit that finds it needs to
  blocks.
- **Pins stay unedited.** `tests/test_halt_decisions_pinned.py` is in every unit's
  Do-not-touch; T08 records its SHA-256 before and after.
- **Live, not after the fact.** T08's oracle samples STATUS.json inside a session; T09's
  compares the environment with STATUS.json at the same moment; T10 runs the watcher against a
  running driver.
- **Name the fixture.** `write_three_gate_feature` and `seed_completions`
  (`tests/test_status_plan_contract.py`), `_blocked_session` and `_Notified`
  (`tests/test_run_progress.py`), `TestObservable`'s batch (`tests/test_parallel_dispatch_oracle.py`).
- **Positive controls.** A test that fails before T08's fix; a monkeypatched `next_stop`
  moving `SPECFUSE_HALT_KIND`; the AST scan flagging a planted comparison; a `halt_at` change
  printing a `--watch --json` line; a working TTY opener getting no hint.
- **Registries.** T09 adds a module and public functions and lists
  `tests/test_judge_path_registry.py` and `tests/test_caller_check_ratchet.py` in
  `runs_tests:` (gate 2 Finding 3).
- **Docs ship packaged.** Every unit that edits `docs/*.md` refreshes
  `specfuse/loop/data/docs/` in the same unit.
- **Blocks are fenced `result` blocks.** Every escalation trigger says so.
- **Expected self-halts.** T08 edits `stop_rules.py` and T09 edits `loop.py` and
  `agent_policy.py`, all judge modules. This is the terminal gate, so the
  `judge_editing_terminal` stop fires before `G3-CLOSE`; acknowledge it in the close unit's
  `judge_edit_acknowledged` with your own reason (PLAN decision 7 expected this).
- **No reading chosen silently; report only.** Carried forward from gates 1 and 2.

## Runtime probe

n/a: no default value or severity flips. `event_command` is off unless configured; `--json`
is a new flag; the Herdr hint is printed only where Herdr shows nothing today. T08 changes a
report-only composer, and the 18 pins are its probe that no driver decision moved.

## Open questions carried forward

From gate 2 (`RETROSPECTIVE.md`, "Open questions from `GATE-02.md`"):

1. **Should `wall_seconds` feed the ETA?** `insufficient (n=3)` at gate 2's close. `G3-CLOSE`
   re-runs `scripts/eta_backtest.py` and reports the count; the decision stays on the PLAN
   post-merge checklist until 30 points exist.
2. **"This run's stop" or "the next person's turn" across gates?** Still the hub's call after
   it reads gate 2. Gate 3 reports `halt_at` as is; it adds no cross-gate field.
3. **Unforeseeable stops.** Answered by T09: `stop` carries `SPECFUSE_STOP_REASON` (halted,
   error, awaiting_review, complete, stopped) whether or not `halt_at` predicted it.
4. **The doc's reverse direction for gate 1's keys** (`batch_sessions`, a non-null
   `stop_reason`). Owned by T12.
5. **`TestObservable.test_clause` is load-flaky** (gate 2 Finding 5). Owned by T12, which
   measures what this feature adds to a batch and either blocks with the numbers or rescales
   the bounds by a stated rule.
6. **`eta` accuracy on a real run** (gate 2 "did NOT verify" 7). Not observable until T08 lands;
   `G3-CLOSE` reads its own STATUS.json `eta` mid-attempt against the outcome.

New in gate 3:

7. **H1 and H2** (above): whether a documented `hc run` gives the parent tab the blocked state.
   If H1 fails, the hub decides whether a relaunch or a Herdr change is worth a follow-up.
8. **The policy key's spelling.** `escalation.event_command` instead of the sketch's
   `progress.event_command` (see `GATE-03-REVIEW.md`).

## Reflection notes

Armed 2026-12-24 as drafted. Open question 8: `escalation.event_command` accepted (the skill
already owns `escalation`, and `notify_command` works the same way). `halt_at.units_left`
counting the running unit accepted. T11 documents `hc run` rather than relaunching the driver
(decision 3, report only). `planned_cost_usd` raised to 70.00.
