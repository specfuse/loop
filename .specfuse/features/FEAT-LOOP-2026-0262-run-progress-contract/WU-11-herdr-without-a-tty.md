---
id: FEAT-LOOP-2026-0262/T11
type: implementation
status: done
attempts: 2
planned_cost_usd: 2.50
produces:
  - specfuse/loop/herdr.py
  - docs/concepts/running-under-herdr.md
  - specfuse/loop/data/docs/concepts/running-under-herdr.md
  - tests/test_progress_push_contract.py
runs_tests:
  - tests/test_run_progress.py
  - tests/test_scaffold_data_in_sync.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.37.2
started_at: 2026-12-25T01:53:05.152791+00:00
duration_seconds: 1835.646
cost_usd: 0.525408
input_tokens: 14
output_tokens: 1310
produces_dropped:
  - path: tests/test_herdr.py
    reason: "New hint tests live in tests/test_progress_push_contract.py::TestHerdrWithoutTty (spec's acceptance 1). Acceptance 3 requires test_herdr.py's existing tests pass unedited, and they do, so no edit is needed."
---

# T11 — Herdr state when an agent runs the driver: a documented `hc run` command

**Objective.** Turn `GATE-03.md` clause 4 green: an operator or agent who runs the driver from
a shell with no terminal (an agent's shell tool inside a Herdr tab) has a documented command
that gives the run its own Herdr terminal, and the driver says so when it finds itself in that
situation (handoff item 7; PLAN decision 4).

**Context.** `FEAT-LOOP-2026-0262/T11`; PLAN decision 4 (hub answer, 2026-12-19). `herdr.py`
writes OSC 7501 to `/dev/tty`; with no controlling terminal it writes nothing, so that tab
never shows `blocked` or `done`. The hub probed, from an agent shell with no TTY and
`HC_TERMINAL_ID` set: `hc run --bg --rm --name <n> -- <program>` gave the program its own
terminal under the calling one, and Herdr took its blocked state and notified the parent.

**The choice: document the command; do not relaunch the driver.** Decision 4 left this to gate
3's `plan-next`. Documenting is chosen, for these reasons:

1. **A relaunch changes what `specfuse run` returns.** Under `hc run --bg` the driver would
   return at once, and its caller (an agent, the orchestrator, a script, CI) would get `hc`'s
   exit code and output instead of the run's. Every caller that reads the run's return code
   would change behaviour. Decision 3 says this feature reports only; it does not change how
   a run goes or ends.
2. **It would add a third way the driver starts itself.** `_reexec_pinned` already re-executes
   into the build pin, and the run lock keeps one driver per feature. A relaunch would need a
   guard against relaunching again, a lock hand-off and the right pin, all in `loop.py`, a
   judge module, on the feature's terminal gate.
3. **It would depend on an external tool's flags** (`--bg`, `--rm`, `--name`,
   `--outlive-parent`) with no version contract. A documented command fails in front of the
   person who typed it; a relaunch would fail inside every agent-run driver.
4. **The benefit is unverified.** Whether the parent tab's dot rolls up a sub-terminal's
   `blocked` state is open (check H1 below). If it does not, a relaunch gives each run a
   terminal nobody looks at. Documenting first lets the operator run H1; a relaunch can follow
   in a later feature if H1 passes and the hub asks for it.

**Build.**

- **Doc.** `docs/concepts/running-under-herdr.md` gains a section "When an agent runs the
  driver" with: why the state is missing (no `/dev/tty`); the command
  `hc run --bg --name <feature-id> -- specfuse run --feature <feature-id> --hold`, and what
  each part does (`--hold` keeps the stop state visible in the sub-terminal until Enter;
  `--rm` removes the sub-terminal when the driver exits, which also removes its state;
  `--outlive-parent` keeps the run when the calling tab closes); how the caller follows the run
  and reads its outcome without the return code: `specfuse-loop --watch --json` (T10), the
  `stop_reason` in STATUS.json, or `escalation.event_command` (T09); and the two open checks,
  H1 and H2, stated as unverified. Refresh the packaged copy (`scripts/sync-scaffold.sh`).
- **One line from the driver.** When Herdr reporting is enabled because `HC_TERMINAL_ID` is set
  (not forced by `SPECFUSE_HERDR=1`) and opening `/dev/tty` fails, `herdr.report` writes
  once per process to stderr:
  `specfuse-loop: Herdr cannot show this run's state: no terminal. Run it under "hc run" (docs/concepts/running-under-herdr.md).`
  It never raises and changes nothing else: with a terminal, the bytes written to it are
  unchanged; the owner rule (`SPECFUSE_HERDR_OWNER`) still applies, so a nested process stays
  quiet.

**Named checks (not run by this unit; the operator runs them in Herdr, G3-CLOSE records the
outcome or lists them as not verified).**

- **H1 — roll-up.** From an agent tab with no TTY, run the documented command against a feature
  whose gate stops for review. Does the parent tab's dot (and its space) show `blocked`, or only
  the sub-terminal?
- **H2 — after exit.** With `--hold`, does the sub-terminal keep `blocked` after the run stops,
  and does Herdr's notification reach the parent? Without `--hold` and without `--rm`, what
  does the sub-terminal show after the driver exits?

**Acceptance criteria.**

1. `TestHerdrWithoutTty` (skip removed): with `HC_TERMINAL_ID` set and an opener that raises
   `OSError`, two `report` calls write the hint to stderr exactly once and return `False`;
   with a working opener no hint is written and the sequence bytes are unchanged (positive
   control); with `SPECFUSE_HERDR=1` and no `HC_TERMINAL_ID`, no hint; with
   `SPECFUSE_HERDR_OWNER` set to another pid, no hint.
2. The doc section exists with the command, the three flags, the three ways to read the outcome
   and H1/H2 marked unverified; the packaged copy matches (`tests.test_scaffold_data_in_sync`).
3. `tests/test_herdr.py`'s existing tests pass unedited; new tests for the hint may be added.

**Do not touch.** `specfuse/loop/loop.py` (no relaunch). `herdr.py`'s TTY path: what it writes,
when, and the owner rule. `specfuse/loop/stop_rules.py`. STATUS.json keys. Event payloads.

**Verification.** The narrow tier for `implementation`, plus this command, which passes:
`python3 -m unittest tests.test_progress_push_contract tests.test_herdr tests.test_run_progress tests.test_scaffold_data_in_sync -b`.

**Escalation triggers.** If the hint cannot be emitted without changing what `report` writes
to a terminal, or without editing `loop.py`, report a fenced `result` block
(`status: blocked`) saying why; do not change the TTY path.
