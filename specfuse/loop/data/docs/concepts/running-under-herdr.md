# Running the driver under Herdr

[Herdr](https://herdr.dev) is a terminal multiplexer for coding agents: it keeps
terminals running when its window closes and lists, in a sidebar, which of them
are working, which are blocked on you, and which finished while you were away.
A program joins that list by reporting its state with an OSC 7501 escape
sequence.

`specfuse run` does this on its own when it runs in a Herdr terminal. Nothing
to install or configure.

## What it reports

| When | Herdr state |
|---|---|
| The run starts, and at each agent session and gate | `working` |
| The run stops with the feature complete | `done` |
| Any other stop: gate awaiting review, halted (escalation), error, unarmed gate, Ctrl-C | `blocked` |

A stopped driver does not continue by itself, so every stop except completion
is something for you to act on: review and arm the next gate, answer the
escalation, or fix the error and re-run. A space or tab takes its most urgent
state, so a blocked driver flags its whole space.

`--watch` and `--dry-run` report nothing.

## Keeping the stop visible: `--hold`

Herdr shows a state only while the program that reported it is running. When
the driver exits, its `blocked` disappears with it; what remains is Herdr's
notification ("specfuse-loop needs you"). To keep the feature flagged until you
have looked at it, run the driver with `--hold` (or `SPECFUSE_HERDR_HOLD=1`):
after the stop it stays in the foreground, still blocked or done in Herdr, and
prints `Press Enter to return to the shell.`

Hold only where a person is at the terminal. A script or another driver that
runs `specfuse run --hold` would wait forever, so it is never the default.

## How it decides

- **On** inside a Herdr terminal: `HC_TERMINAL_ID` is set.
- `SPECFUSE_HERDR=0` turns it off; `SPECFUSE_HERDR=1` turns it on outside Herdr
  (for another multiplexer that reads OSC 7501).
- **One reporter per terminal.** The driver records its pid in
  `SPECFUSE_HERDR_OWNER`; gate commands and agent sessions inherit it and stay
  quiet, so a nested run (the loop's own test suite, say) cannot mark the live
  driver as stopped.

The sequence goes to the controlling terminal (`/dev/tty`), never to stdout:
the driver's progress lines stay plain text when piped to a file. With no
controlling terminal nothing is written. Reporting never fails a run, and no
gate, arm, close or merge verdict reads it.

## A layout that works

One Herdr space per repository, and one more per feature worktree (Herdr's
**New worktree** nests it under the repository's space). In a feature's space,
split the first tab: an interactive agent on one side to draft and review gates,
`specfuse run --feature <id> --hold` on the other. The sidebar then shows each feature
as one line that turns blocked when its driver stops at a gate.

This keeps the loop's rule of one driver per checkout: a worktree per feature
means an interactive session and a driver never share a working tree.

Code: `specfuse/loop/herdr.py`, called from `specfuse/loop/progress.py`.
