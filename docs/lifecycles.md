<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Lifecycles — how you actually use the loop, day to day

[`skills.md`](skills.md) is the catalog: what each skill does, one entry at a
time. This document is the other half — **which lifecycle you are in, what the
loop does for you inside it, and the specific points where it stops and needs
you.**

There are six ways work moves through a Specfuse project. They are not
variations on one process; they have different entry points, different
guarantees, and different human checkpoints:

| Lifecycle | Entry point | Ceremony | Who drives |
| --- | --- | --- | --- |
| [Feature](#1-the-feature-lifecycle) | a roadmap row | gates, work units, close | driver + you at gate boundaries |
| [Bug](#2-the-bug-lifecycle) | a GitHub issue | none — 1 bug = 1 branch = 1 PR | `/fix-bug`, test-first |
| [Autonomous](#3-the-autonomous-lifecycle) | `queue:` + open issues | inherits whichever lane it selects | `specfuse-agent`, unattended |
| [Escalation](#4-the-escalation-lifecycle) | a `needs-human` issue | none | you, one issue at a time |
| [Maintenance](#5-the-maintenance-lifecycle) | a calendar | none | you, periodically |
| [Monitoring](#6-the-monitoring-lifecycle) | a failure in a deployed component | none — one issue per fingerprint | `specfuse monitor run`, then `specfuse-agent` or you |

> **Interactive version.** [`flows.html`](flows.html), next to this file, walks the same
> lifecycles stage by stage in a browser and simulates where a monitoring finding ends
> up for a given set of dials. In a project it is `.specfuse/docs/flows.html`.

**The one rule that explains all the checkpoints.** The loop automates
execution, not judgment. Every place it stops is a place where proceeding would
mean guessing at something only you can decide — which feature matters, whether
a drafted work unit is right, a step only a person can perform. It halts rather
than guesses, and it says why.

---

## Where to start: the daily check-in

Sitting down to a project, one command answers "what needs me?":

```
/attention
```

Read-only. It sweeps local `.specfuse/` state and the `needs-human` GitHub queue
into one priority-ordered list, so you work top-down instead of remembering
which feature was mid-flight.

```mermaid
flowchart TD
    A["/attention"] --> B{"blocked_human<br/>work units?"}
    B -->|yes| B1["/gate-status &rarr; diagnose<br/>/unblock-wu &rarr; re-arm"]
    B -->|no| C{"gate awaiting_review?"}
    C -->|yes| C1["/arm-gate &rarr; review drafts"]
    C -->|no| D{"needs-human issues?"}
    D -->|yes| D1["/answer-escalation &rarr; one at a time"]
    D -->|no| E{"blocked features?"}
    E -->|yes| E1["clear the named blocker<br/>/block-feature --unblock"]
    E -->|no| F{"stale PRs?"}
    F -->|yes| F1["merge, fix CI, or close"]
    F -->|no| G["nothing parked &mdash;<br/>/pick-feature for the next one"]
```

The priority order is not arbitrary. A `blocked_human` work unit means an agent
already tried and gave up, so the loop is stalled until you act; a stale PR is
merely waiting. Work the list top-down and you clear the most blocking thing
first.

---

## 1. The feature lifecycle

For planned work: anything needing design, multiple work units, or a record of
why it was built. Features get gates, work units, and a close ceremony.

```mermaid
flowchart TD
    R["/roadmap-add<br/><i>reserve a FEAT-ID</i>"] --> P["/pick-feature<br/><i>planned &rarr; active</i>"]
    P --> D["/draft-feature<br/><i>PLAN.md, GATE-NN.md, WUs</i>"]
    D --> A["/arm-gate<br/><i>draft &rarr; pending</i>"]
    A --> RUN["specfuse run --feature FEAT-ID"]

    RUN --> WU{"work unit<br/>outcome"}
    WU -->|passed| WU2["next work unit"]
    WU2 --> WU
    WU -->|blocked_human| BLK["halt &rarr; /gate-status<br/>then /unblock-wu"]
    BLK --> RUN
    WU -->|type: human| HUM["halt &rarr; you perform the step<br/>/unblock-wu --done --evidence"]
    HUM --> RUN
    WU -->|all done| CLOSE["close WU dispatches<br/><i>retro + lessons + docs + verdict</i>"]

    CLOSE --> V{"verdict"}
    V -->|met| FLIP["fire_terminal_flips:<br/>gate passed, PLAN done,<br/>roadmap done, archived"]
    V -->|not_met| REWORK["flips withheld &mdash; FOLLOW-UPS.md<br/>one tracked issue per failed criterion"]
    FLIP --> W["/wrap-feature<br/><i>push, PR, CI</i>"]
    W --> MERGE["merge + promote<br/>LEARNINGS-pending entries"]
```

### The four places it stops for you

**Arming a gate.** The driver never flips a `draft` work unit to `pending`.
Gate 1's units are armed when you draft the feature; every later gate's units
are drafted by the previous gate's `plan-next` and wait for `/arm-gate`. This is
the review checkpoint — you read what the loop proposes to do next *before* it
does it.

**A blocked work unit.** Three failed attempts, a guard refusal that repeats, a
missing credential. The driver halts and files an escalation rather than
burning attempts. Run `/gate-status` for the diagnosis, fix the cause, then
`/unblock-wu` to re-arm.

**A step only you can perform.** A `type: human` work unit — reply on an issue,
sign something, click through a console, run an interactive command — is never
dispatched. The driver prints the operator brief and halts. Do the step, then
`/unblock-wu <WU-ID> --done --evidence "<what you did>"`, and the run resumes;
the close quotes that evidence. Such a unit is placed *before* the close on
purpose, so the human step is recorded as work rather than softened into the
verdict after the fact.

> **A criterion the loop cannot verify is not a verdict problem.** If it needs a
> person, it is a `type: human` unit. If it can only be seen in production, it is
> a `## Post-merge checklist` line in `PLAN.md`, filed as a tracked issue at
> close. If it simply did not get done, the close records `not_met` and writes
> `FOLLOW-UPS.md`. None of the three is a softened verdict.

**A budget ceiling.** `GATE-NN.md`'s optional `cost_budget_usd` halts the gate
between work units once cumulative spend reaches it. Raising it is a deliberate
act — record why in the gate file, not only in a commit message.

### Cost discipline

Each work unit carries `planned_cost_usd`, and the close reconciles plan against
actual from `events.jsonl`. Two failure modes are common enough to name:

- **Pricing a unit for the surface it touches rather than the oracle it is
  judged by.** A work unit whose acceptance is structural — tests asserting on
  file contents — is a documentation unit, whatever the shipped artifact
  eventually drives.
- **Budgeting for retries.** A closing-unit retry is a defect to diagnose, not a
  cost to absorb. If a close spins, find out why before raising the ceiling.

---

## 2. The bug lifecycle

Bugs do **not** use the feature methodology. No `PLAN.md`, no gates, no
retrospective, no roadmap row. The fix shape is known, so the ceremony is
overhead.

**1 bug = 1 branch = 1 PR.** Hard contract.

```mermaid
flowchart LR
    I["GitHub issue"] --> T{"/fix-bug triage"}
    T -->|"&ge;3 files, new abstraction,<br/>contract change, migration"| F["refuse &rarr;<br/>/draft-feature"]
    T -->|bounded| RED["write a FAILING test<br/><i>must fail on HEAD first</i>"]
    RED --> FIX["minimum fix"]
    FIX --> G["run the code gates<br/><i>tests, lint, security, coverage</i>"]
    G --> SC{"diff self-check"}
    SC -->|"indicator fires<br/>against the diff"| F
    SC -->|clean| PR["commit + CHANGELOG<br/>+ PR with 'closes #N'"]
```

**Test-first is not negotiable.** The failing test is the falsifiable claim that
you fixed the right thing. A test written after the fix proves only that the
code does what it does.

**The diff self-check exists because triage runs too early.** Step 2 judges the
issue text, before any code exists. A feature indicator can be invisible then
and obvious in the diff — a fix that turns out to need a new frontmatter field,
say. So the indicators are re-applied to the actual diff before commit, and a
hit stops the branch rather than shipping feature-scoped work as a bug fix.

**The `CHANGELOG.md` entry is written here or nowhere.** Bugs have no close
ceremony to collect through, so `/fix-bug` is the collection point.

`/fix-bug` records the entry with `python3 -m specfuse.loop.changelog_fragments add`
(trace `#<issue-number>`) and commits what it wrote with the fix.

**Opting in to fragments.** By default entries append to `CHANGELOG.md`. To
stop concurrent PRs colliding on that file, set `changelog.mode: fragments` in
`.specfuse/layout.yml`; `add` then writes one `changelog.d/<trace>-<slug>.md`
per entry. Add `python3 -m specfuse.loop.changelog_fragments check` as a gate
in `.specfuse/verification.yml` to fail on malformed fragments. A custom
release script must run `python3 -m specfuse.loop.changelog_fragments collate`
before stamping the release, so fragments fold into `CHANGELOG.md` and are
deleted first.

**What the bug lane skips.** An issue is not dispatched when it carries a
human-owned label, has an open PR, sits below the `rules.bugs.min_severity`
floor, or carries a label listed in `rules.bugs.skip_labels` (fixed, awaiting
verification). Triage intake and the run summary's re-run list skip
`skip_labels` issues too. An issue whose fix already merged since it was
triaged starts no session and escalates once, instead of being re-fixed.

---

## 3. The autonomous lifecycle

`specfuse-agent` is a conductor. It owns no capability of its own — it selects
among lanes that already exist and keeps selecting until the work drains or your
budget does.

```
specfuse-agent [--repo OWNER/NAME] [--max-items N] [--max-minutes M]
```

`--repo` is optional from inside a checkout: it defaults to whatever
`gh repo view` resolves, falling back to the `origin` remote. A run that can
determine no repo exits non-zero rather than draining, because a conductor
with no repo has nothing to select from (#2271).

```mermaid
flowchart TD
    S["gather snapshot<br/><i>issues, PRs, features, queue</i>"] --> SEL{"select by policy,<br/>not judgment"}
    SEL --> P0["escalation-answer<br/><i>tier -1</i>"]
    SEL --> P1["bugs<br/><i>tier 0 if preempt, else 2</i>"]
    SEL --> P2["features<br/><i>tier 1, by queue: order</i>"]
    SEL --> P3["findings + triage<br/><i>tier 3</i>"]
    P0 --> EX["execute one item"]
    P1 --> EX
    P2 --> EX
    P3 --> EX
    EX --> O{"outcome"}
    O -->|completed| SEL
    O -->|escalated| ESC["file/annotate a<br/>needs-human issue"]
    ESC --> SEL
    SEL -->|nothing left| DR["drained"]
```

### What it will and will not do

It **will** advance a feature by invoking `specfuse run`, fix a triaged bug via
headless `/fix-bug`, triage issues, diagnose findings, and fire autofixes.

It **will not** arm a gate, draft a feature, or answer an escalation on your
behalf. Those are the judgment checkpoints, and it escalates instead.

### Feature-lane preconditions

A feature is only picked up when **all** of these hold. Miss one and it is
silently invisible:

1. Its `FEAT-ID` is in `queue:` in `.specfuse/agent-policy.yml`. Disk state is
   not enough — the provider iterates the queue, not the features directory.
2. A feature folder exists with a readable `PLAN.md`.
3. `PLAN.md` `status` is `active` or `planned`.
4. The next un-passed gate has `pending` work units, not `draft`.
5. A WIP slot is free (`rules.features.wip_limit`, default 1).

> **The starvation case worth knowing.** `awaiting_review` does not change
> `PLAN.md` `status`, so a feature parked at a gate boundary keeps consuming the
> only WIP slot indefinitely. The next feature in `queue:` never runs until you
> arm the gate or reorder the queue.

### Budgets and the kill switch

`budgets:` in `agent-policy.yml` caps tokens, items per day, and open PRs. A
`PAUSE` marker is checked each iteration, so you can stop a run without killing
the process. Every run holds `.specfuse/.agent.lock` — one agent per repo.

### Unattended session permissions

Every headless `claude` session an agent run spawns runs in `dontAsk` mode
with `--setting-sources project` and the run's permission profile. Anything the
profile does not allow is denied, never prompted. Your personal `~/.claude`
settings — including a `bypassPermissions` default — do not apply to these
sessions. Read-only commands Claude Code allows by itself still run.

**Where the profile comes from.** `.specfuse/agent-settings.json` when it
exists, else the packaged default (`agent-settings.json.example`). To start a
project profile, copy the example to `.specfuse/agent-settings.json` and edit
it: `permissions.allow` replaces the default allow list, and `permissions.deny`
is kept as written. One `Bash(<command>:*)` rule per `verification.yml` gate
command is appended either way. A file that is not valid JSON, or whose
`permissions.allow` is not a list of strings, stops the run before it starts.

**Tuning.** The run summary ends with a `denied tool calls:` list: each denied
call as `Bash(<first word>)` or `Tool(<path>)`, with a count. Add the rules you
trust to `permissions.allow` in `.specfuse/agent-settings.json`, then re-run.

**Bypass opt-in.** To run sessions without the allow list, set both keys in
`agent-policy.yml`:

```yaml
rules:
  sessions:
    permission_mode: bypassPermissions
    bypass_rationale: "why this repo accepts unrestricted sessions"
```

A non-empty `bypass_rationale` is required. Without it, or with an unknown
`permission_mode`, the opt-in is ignored, the run stays in `dontAsk`, and the
run says why. A bypass is recorded as a `session_profile` event with its
rationale, so the decision stays on the audit trail.

**The feature driver.** `specfuse run` uses the profile when an agent run
launched it; the profile reaches the driver through the run's environment.
Run by hand, the driver does not apply it.

**Merge posture.** `rules.bugs.automerge: off` stops only the lane's own merge.
When it is off, the run reads the default branch's protection and prints one
`merge posture:` line. `not enforced` means the branch accepts direct pushes: a
session can still push to it. `unknown` means the read failed, with the
reason. The check is read-only and never refuses the run. Turn on branch
protection on the host to close the gap.

**Run as a dedicated OS user.** The profile limits tool calls, not what the
account can reach. Run `specfuse-agent` as a dedicated OS user whose home holds
only the credentials the agent needs (a `gh` token, not your SSH keys or cloud
logins). The default profile also denies reads of `~/.ssh`, `~/.aws`,
`~/.azure` and `~/.config/gcloud`; a dedicated user is the stronger boundary.

**Known gap: redaction (#3647).** Diagnose and autofix sessions that query Log
Analytics themselves see unredacted rows. Nothing in the profile redacts query
results. Until a redacting query helper exists, keep sensitive data out of the
workspaces those sessions can reach, or deny the query tool in the profile.

---

## 4. The escalation lifecycle

When any lane cannot proceed, it files a GitHub issue labelled `needs-human`
plus a category. That queue is the authoritative record of what is parked.

```mermaid
flowchart TD
    E["needs-human issue"] --> R["/answer-escalation<br/><i>read + explain</i>"]
    R --> DISP{"disposition"}
    DISP -->|hand off| H["invoke the skill that<br/>owns this category"]
    DISP -->|answer| A["guidance comment<br/>+ marker"]
    DISP -->|close| C["won't fix / obsolete"]
    DISP -->|skip| SK["nothing written &mdash;<br/>labels stay"]
    H --> REL["release needs-human<br/>AND blocked-wu"]
    A --> REL
    REL --> NEXT["the lane re-advertises<br/>on the next run"]
```

Each category has an owning skill:

| Category | Owner |
| --- | --- |
| `gate-review` | `/arm-gate` |
| `drafting-needed` | `/draft-feature` |
| `blocked-wu` | `/unblock-wu`, or `/roadmap-add` to promote |
| `triage-question` | `/triage-issues` |
| `merge-approval` | merge by hand |

**Two details that decide whether this works.**

*Both labels, always.* `BugsProvider` skips an issue carrying `needs-human`
**or** `blocked-wu`. Releasing only one leaves the issue answered and still
parked.

*Guidance, not just an unpark.* Releasing the label alone makes the lane retry
an unchanged problem and collect the same refusal. The comment is the point: it
is what makes the next attempt different from the last.

---

## 5. The maintenance lifecycle

Periodic rituals. Nothing breaks immediately if you skip them; things quietly
degrade.

```mermaid
flowchart LR
    subgraph Weekly
      GB["/groom-backlog<br/><i>re-order queue:</i>"]
      AT["/attention<br/><i>clear the queue</i>"]
    end
    subgraph Occasional
      LS["/learnings-suggest<br/><i>cluster failures</i>"]
      LC["/learnings-curate<br/><i>merge, retire, promote</i>"]
      RA["/roadmap-archive<br/><i>move done detail</i>"]
    end
    subgraph "On release"
      SU["/scaffold-upgrade<br/><i>target projects</i>"]
    end
```

- **`/groom-backlog`** — `queue:` goes stale the week it is written. Features
  complete, blockers clear. A `done` entry sitting at the top means the feature
  lane advertises nothing at all.
- **`/learnings-suggest`** → **`/learnings-curate`** — the first clusters
  non-passing attempts into candidate rules; the second bounds the file. Planning
  loads `LEARNINGS.md`, so its size is a standing cost.
- **Promote `LEARNINGS-pending.md` at PR review.** Under `autonomy_default:
  auto`, lessons stage in the feature folder rather than landing in
  `.specfuse/LEARNINGS.md`, because no human read the gate before they were
  written. **Planning never reads the staging file.** Merging the PR does not
  promote them — copying them across is a human act, and skipping it silently
  discards everything the run learned.

---

## 6. The monitoring lifecycle

Here the work starts in production, not in a roadmap row or a hand-written
issue. `specfuse monitor run` reads each component's checks in
`.specfuse/monitoring.yml` against its telemetry and broker, and files **one
`monitoring-finding` issue per distinct failure** (per fingerprint). From
there, two per-component dials decide how far it goes without you:

```mermaid
flowchart LR
    M["specfuse monitor run"] --> I["finding issue"]
    I -->|"diagnose: manual"| D1["/diagnose-issue N"]
    I -->|"diagnose: auto"| D2["specfuse-agent"]
    D1 --> DG["diagnosis comment"]
    D2 --> DG
    DG -->|"autofix: on, confidence &ge; 0.8,<br/>fix_scope small"| FX["headless /specfuse:fix-bug<br/>&rarr; one PR"]
    DG -->|"otherwise"| H["you"]
    FX --> H
```

### The places it stops for you

- **`diagnose: manual`** — every finding waits for `/diagnose-issue`.
- **A diagnosis routed to a human** — `fix_scope` is `large` or `external`, or
  `confidence` is below 0.8.
- **The pull request** — an autofix opens a pull request and never merges it.

Findings do not go through triage, and the bug lane does not pick them up: they
reach a fix only through the diagnosis and autofix dials. Two processes must
run for this to happen on its own — `specfuse monitor run` files, and
`specfuse-agent` diagnoses and fixes.

The full flow, stage by stage, with what to read before turning each dial up:
[`concepts/monitoring-to-fix.md`](concepts/monitoring-to-fix.md).

---

## Choosing a lifecycle

```mermaid
flowchart TD
    Q{"what have you got?"} -->|"a misbehavior<br/>with a repro"| BUG["/fix-bug"]
    Q -->|"an idea needing<br/>design or many units"| FEAT["/roadmap-add<br/>&rarr; /pick-feature"]
    Q -->|"an inbound issue<br/>you haven't classified"| TRI["/triage-issues"]
    Q -->|"a parked<br/>needs-human issue"| ANS["/answer-escalation"]
    Q -->|"time and a<br/>groomed queue"| AGENT["specfuse-agent"]
    Q -->|"a monitoring-finding<br/>issue"| DIAG["/diagnose-issue"]
    Q -->|"no idea"| ATT["/attention"]

    BUG -->|"refused as<br/>feature-scoped"| FEAT
```

**When `/fix-bug` refuses, believe it.** A refusal means an indicator fired —
three or more files, a new abstraction, a consumer-visible contract change, an
irreversible migration. Forcing a bug-sized fix through produces the worst
outcome: feature-scoped work with no plan, no gates, and no record.

---

## See also

- [`skills.md`](skills.md) — every skill, one entry each, ordered by phase.
- [`getting-started.md`](getting-started.md) — `specfuse init` through a first
  delivered feature.
- [`methodology.md`](methodology.md) — the canonical gate cycle: unit hierarchy,
  the five-section work-unit contract, verification-as-oracle, auto-close.
- [`glossary.md`](glossary.md) — the vocabulary, in the order you meet it.
- [`concepts/autonomy-stop-classes.md`](concepts/autonomy-stop-classes.md) — the
  deterministic classes checked before a gate arms under `auto`.
- [`concepts/adopting-auto-mode.md`](concepts/adopting-auto-mode.md) — moving a
  feature to `autonomy_default: auto`.
- [`concepts/monitoring-to-fix.md`](concepts/monitoring-to-fix.md) — from a
  production failure to a merged fix: detect, file, diagnose, decide, fix.
