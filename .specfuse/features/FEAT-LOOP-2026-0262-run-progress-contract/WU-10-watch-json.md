---
id: FEAT-LOOP-2026-0262/T10
type: implementation
status: done
attempts: 2
planned_cost_usd: 3.00
produces:
  - specfuse/loop/progress.py
  - specfuse/loop/loop.py
  - docs/status-file.md
  - specfuse/loop/data/docs/status-file.md
  - tests/test_progress_push_contract.py
runs_tests:
  - tests/test_caller_check_ratchet.py
  - tests/test_status_contract.py
  - tests/test_scaffold_data_in_sync.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-25T01:44:48.211451+00:00
duration_seconds: 495.987
cost_usd: 0.559128
input_tokens: 48
output_tokens: 15415
produces_dropped:
  - path: tests/test_run_progress.py
    reason: "TestWatchJson lives in tests/test_progress_push_contract.py. The text --watch output is unchanged, so the existing TestWatch cases in test_run_progress.py pass unedited and need no edit."
---

# T10 — `specfuse-loop --watch --json`: one JSON line per status change

**Objective.** Turn `GATE-03.md` clause 3 green: a coordinator with no terminal (a script, an
agent's shell tool, a CI step) follows a run as JSON lines on stdout instead of polling
STATUS.json itself (handoff item 8).

**Context.** `FEAT-LOOP-2026-0262/T10`; `PLAN.md` Notes, "Gate 3 sketch"; PLAN decision 3.
`progress.watch` (~814) follows the status file today, redrawing one line on a terminal and
printing a text line per change otherwise; `loop.main()` wires `--watch` before the build pin
and auto-sync because the watcher must write nothing. Every `produces:` path exists; this unit
edits them. Depends on T09 only because both edit `progress.py` and the oracle module.

- **The flag.** `--json`, valid only with `--watch`; without it, argparse-style error and
  exit 2. `--watch --json` writes nothing, takes no lock, and runs before the build pin, as
  `--watch` does.
- **The line.** Each line is one JSON object, `{"status": <STATUS.json as read>, "stale":
  <bool>, "age_seconds": <number or null>}`, compact (`separators=(",", ":")`), UTF-8, no ANSI,
  newline-terminated and flushed. Wrapping keeps the file's keys untouched: no key is added to
  the status object, so a reader of STATUS.json and a reader of `--watch --json` see the same
  object.
- **What counts as a change.** A line is printed for the first readable status, then whenever
  any of `wu_id`, `attempt`, `phase`, `activity`, `gate`, `gates_running`, `stop_reason`,
  `halt_at` or `plan` changes, and when the file goes stale or stops being stale (`stale` uses
  `watch`'s existing `_STALE_INTERVALS` rule). `updated_at`, `elapsed_seconds` and `eta`'s
  seconds move on every beat and print nothing on their own. The same on a terminal and off
  one: `--json` never redraws.
- **The end.** After printing the line whose `phase` is `stopped`, exit 0. No status file:
  the existing message on stderr, nothing on stdout, exit 1. Ctrl-C: exit 130 with nothing
  half-written on stdout.
- **Docs.** `docs/status-file.md` documents `--watch --json` (the line shape, what triggers a
  line, exit codes) beside `--watch`; refresh the packaged copy (`scripts/sync-scaffold.sh`).
  LEARNINGS `[FEAT-LOOP-2026-0251/T04]`: run every test module that matches `--watch` output
  (`grep -rln "_watch_line\|progress.watch\|--watch" tests/`), not only your own; name them in
  `notes`.

**Acceptance criteria.**

1. **Live, through a real run.** `TestWatchJson` (skip removed) starts `specfuse-loop --watch
   --json` (as `python -m specfuse.loop.loop --watch --json --feature <id>`, or `progress.watch`
   in a thread with stdout captured) against `tests/test_status_plan_contract.py`'s
   `write_three_gate_feature` while `loop.run()` drives it with passing stub sessions. Every
   stdout line parses as JSON with exactly the keys `status`, `stale`, `age_seconds`; the
   `wu_id` values seen include every dispatched unit in dispatch order; the last line's
   `status.phase` is `stopped` with `status.stop_reason` set; the watcher exits 0.
2. **No line per beat.** With a status file rewritten ten times where only `updated_at`,
   `elapsed_seconds` and `eta.mid_seconds` change, exactly one line is printed; changing
   `halt_at` prints one more (positive control).
3. **Stale.** A status file not rewritten for more than `_STALE_INTERVALS × heartbeat_seconds`
   prints one line with `stale: true` and its age, and one with `stale: false` when the writer
   resumes.
4. **Errors.** `--json` without `--watch` exits 2 with a message naming `--watch`; no status
   file gives exit 1 and empty stdout; the text `--watch` output is byte-identical to before
   for the existing `TestWatch` cases, which pass unedited.

**Do not touch.** STATUS.json's keys and their meaning. `progress_events.py`'s behaviour (T09).
`specfuse/loop/stop_rules.py`. `tests/test_halt_decisions_pinned.py`. The text `--watch` line.

**Verification.** The narrow tier for `implementation`, plus this command, which passes:
`python3 -m unittest tests.test_progress_push_contract tests.test_run_progress tests.test_status_contract tests.test_caller_check_ratchet tests.test_scaffold_data_in_sync -b` (plus every other module the `--watch` grep above finds).

**Escalation triggers.** If a change cannot be detected without a new STATUS.json key, report a
fenced `result` block (`status: blocked`) naming what is missing; do not add the key.
