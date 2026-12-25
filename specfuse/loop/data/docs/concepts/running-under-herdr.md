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

## When an agent runs the driver

An agent's shell tool inside a Herdr tab has no controlling terminal, so
`/dev/tty` cannot be opened and the driver writes no state: that tab never shows
`blocked` or `done`. When Herdr reporting is on because `HC_TERMINAL_ID` is set
and `/dev/tty` cannot be opened, the driver writes one line to stderr, once per
process, and changes nothing else:

```
specfuse-loop: Herdr cannot show this run's state: no terminal. Run it under "hc run" (docs/concepts/running-under-herdr.md).
```

Give the run its own Herdr terminal with `hc run`:

```
hc run --bg --name <feature-id> -- specfuse run --feature <feature-id> --hold
```

- `--bg` starts the program in a new terminal under the calling one and returns
  at once. The caller gets `hc`'s exit code, not the run's.
- `--hold` keeps the stop state visible in the sub-terminal until Enter.
- `--rm` (optional) removes the sub-terminal when the driver exits, which also
  removes its state.
- `--outlive-parent` (optional) keeps the run when the calling tab closes.

Without the run's return code, read the outcome one of three ways:

- `specfuse-loop --watch --json`: one JSON line per status change.
- `stop_reason` in `STATUS.json`.
- `escalation.event_command`: the project's command is called as the run
  progresses.

Two checks are **unverified**; run them in Herdr before relying on the setup:

- **H1, roll-up.** From an agent tab with no TTY, run the command against a
  feature whose gate stops for review. Does the parent tab's dot (and its space)
  show `blocked`, or only the sub-terminal?
- **H2, after exit.** With `--hold`, does the sub-terminal keep `blocked` after
  the run stops, and does Herdr's notification reach the parent? Without
  `--hold` and without `--rm`, what does the sub-terminal show after the driver
  exits?

The driver does not relaunch itself under `hc run`: that would change what
`specfuse run` returns to its caller.

## A layout that works

One Herdr space per repository, and one more per feature worktree (Herdr's
**New worktree** nests it under the repository's space). In a feature's space,
split the first tab: an interactive agent on one side to draft and review gates,
`specfuse run --feature <id> --hold` on the other. The sidebar then shows each feature
as one line that turns blocked when its driver stops at a gate.

This keeps the loop's rule of one driver per checkout: a worktree per feature
means an interactive session and a driver never share a working tree.

Code: `specfuse/loop/herdr.py`, called from `specfuse/loop/progress.py`.
