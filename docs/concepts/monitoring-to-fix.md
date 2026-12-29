# From finding to fix

How a failure in a deployed component becomes a GitHub issue, a diagnosis, and
— if you let it — a pull request that fixes it. This page follows one failure
through every stage, names the process that runs each stage and the dial that
controls it, and marks the point where each stage stops for a person.

It describes what ships today. Behaviour that is planned rather than shipped is
labelled **planned** with the feature or issue that owns it.

The schema these stages read is [`monitoring-schema.md`](monitoring-schema.md);
where the harvest runs is [`monitoring-runners.md`](monitoring-runners.md).

```mermaid
flowchart TD
    T["telemetry and broker<br/><i>App Insights, Service Bus</i>"] --> H["1. detect<br/><i>specfuse monitor run</i>"]
    H --> F["2. file<br/><i>one issue per fingerprint</i>"]
    F --> DQ{"diagnose dial"}
    DQ -->|manual| DM["3. /diagnose-issue N<br/><i>a person runs it</i>"]
    DQ -->|auto| DA["3. diagnosis<br/><i>specfuse-agent</i>"]
    DM --> DG["diagnosis comment<br/><i>confidence, fix_scope</i>"]
    DA --> DG
    DG --> AQ{"4. decide<br/><i>specfuse-agent</i>"}
    AQ -->|"autofix off, already tried,<br/>or daily cap"| DEC["decline<br/><i>nothing happens</i>"]
    AQ -->|"fix_scope large/external<br/>or confidence below 0.8"| HUM["route to a human<br/><i>escalation on the issue</i>"]
    AQ -->|eligible| FX["5. fix<br/><i>headless /specfuse:fix-bug</i>"]
    FX -->|"PR opened"| PR["6. review and merge<br/><i>a person</i>"]
    FX -->|"refused / could not proceed"| FAIL["auto-fix-attempted-failed<br/><i>escalation on the issue</i>"]
    PR -->|"closes #N"| CL["issue closed"]
```

## 1. Detect — `specfuse monitor run`

**What runs it.** `specfuse monitor run` (also installed as `specfuse-monitor
run`), from `specfuse/monitor/cli.py`. You run it by hand, from cron, or from
the shipped GitHub Actions template — see
[`monitoring-runners.md`](monitoring-runners.md). The loop schedules nothing
itself.

**What it reads.** `.specfuse/monitoring.yml`: each component's checks
(`error-logs`, `http-5xx`, `http-status-regression`, `dependency-regression`, `dlq`, `queue-stalled`,
`backlog-stalled`,
`heartbeat`, `invariant`), each environment's telemetry and broker bindings.
Event-history checks read only what arrived since the previous run (the
watermark in `.specfuse/monitor-watermarks/<env>.json`, or the last 24 hours on
a first run).

**What it produces.** One **finding** per observed failure, identified by a
**fingerprint** (`specfuse/monitor/fingerprint.py`) derived from the component,
the check type and a normalised failure signature, so the same failure seen
twice has the same fingerprint. A check that errors is reported in the run
summary and does not stop the others; the watermark is then left in place so
the window is retried.

**Where it stops for you.** It does not. `--dry-run` prints what it would file
and touches nothing.

## 2. File — one GitHub issue per fingerprint

`specfuse/monitor/issues.py` turns each finding into issue state:

- **A new fingerprint** opens an issue labelled `monitoring-finding`. The body
  carries a hidden `specfuse:finding` marker holding the fingerprint, plus the
  component, check type, failure class and signature, any target (subscription,
  schedule), and the observed text.
- **A fingerprint that already has an open issue** bumps that issue's
  occurrence count — at most once every 6 hours per issue.
- **The same fingerprint several times in one run** is filed once; the summary
  reports the extra rows as repeats.
- **A fingerprint whose issue was closed in the last 90 days** reopens that
  issue with one comment (the new occurrence count, first and last seen), so its
  history and diagnosis stay in one place. An issue closed longer ago than that
  is treated as new.
- **A `dlq` finding is acknowledged by closing it.** A dead-lettered message
  stays in the queue until someone resubmits or purges it, so the issue records
  the message ids it has seen and stays closed while the queue holds only those;
  a new message id reopens it with a comment naming the message.

The monitor may reopen an issue but never closes one. Closing is a human
decision, so a fault that goes quiet for a while keeps its evidence.
A finding unseen for 7 days gets a one-time comment naming it a candidate for
close; you decide.

What the issue body carries for each check type (title, labels, when and where
it was seen, and the per-check evidence) is listed in
[`monitoring-runners.md`](monitoring-runners.md#what-a-finding-contains).

**What a person sees.** An issue per distinct failure, under the
`monitoring-finding` label.

**A security-sensitive finding** (a check with `sensitivity: security`, see
[`monitoring-schema.md`](monitoring-schema.md#keys-every-check-type-accepts)) is
filed differently:

- The title is `<component>: security-sensitive <check type> finding <fingerprint prefix>`.
  The body names the component, check type, the check's position in `checks`, the
  fingerprint and the target. The failure class, signature, observed text and
  instances are **left out**; only the context fields in the check's
  `report_fields` appear. It carries a hidden `specfuse:finding-sensitivity=security` marker.
- The issue gets the `security` label as well as `monitoring-finding`. The label
  is created on first use; if it cannot be created, the finding is not filed.
- **Public repositories are refused.** The monitor reads the repository's
  visibility once per run. A `PUBLIC` repository, or a visibility that cannot be
  read (fail closed), files nothing: the run summary says so and the refusal
  repeats each run until the config or the visibility changes. `allow_public_repo: true`
  on the check overrides it. The dry-run listing names the finding by component,
  check, fingerprint and `sensitivity=security`, never its rows.
- **Edit-history limit.** A recurrence rewrites the issue body, but GitHub keeps
  an issue's earlier body revisions in its edit history. Anything that was ever
  in a body stays readable there by people with access to the repository; the
  sensitive body holds no rows, so keep `report_fields` free of secrets.

## 3. Diagnose — the `diagnose` dial

A **diagnosis** is one comment on the finding issue, rendered by
`specfuse/monitor/diagnosis.py`, carrying a root cause, the evidence trail, a
candidate fix, a `confidence` between 0 and 1, a `fix_scope` of `small`,
`large` or `external`, and a `severity` of `critical`, `high`, `medium` or
`low`. Severity is judged from the evidence against one rubric: `critical` means
users cannot complete a core action or data is lost now, `low` means noise or no
user-visible effect. The finding gets one matching `severity:<value>` label. A
diagnosis without a severity (older comments, or an unrecognised value) reads as
unrated. It does not fix anything; it is what the next stage reads.

- **`diagnose: manual`.** A person runs `/diagnose-issue <N>` in Claude Code.
  The skill reads the finding and the component's source, then posts the
  comment.
- **`diagnose: auto`.** `specfuse-agent` diagnoses for you: its findings-diagnose
  provider (`specfuse/agent/providers/findings_diagnose.py`) offers one item per
  open finding whose component is `auto` and that has no diagnosis yet, runs a
  headless analysis session, and posts the same comment.

Under `auto`, an issue is diagnosed **once**, with two exceptions:

- **The issue was reopened after a fix.** When the monitor reopens a closed
  finding (stage 2), its comment carries a `specfuse:finding-reopened` marker.
  A reopen newer than the latest diagnosis gets one fresh diagnosis: a
  regression after a fix usually means the old root cause was wrong.
- **Someone adds the `rediagnose` label.** The next agent run diagnoses the
  issue again and removes the label.

Nothing else re-diagnoses: not a low `confidence`, not more occurrences. A
session whose output cannot be parsed posts nothing and escalates on the issue
instead.

**Where it stops for you.** Under `manual`, here. Under `auto`, only when the
analysis output is unusable.

**Sensitive findings and diagnosis.** A sensitive finding is not diagnosed
automatically, whatever the `diagnose` dial says, unless every matching sensitive
check sets `allow_diagnosis: true`. The run reports the skip. If someone adds the
`rediagnose` label anyway, the lane posts one comment saying the finding is
security-sensitive and naming `allow_diagnosis: true` or a manual
`/diagnose-issue <N>`, removes the label, and starts no session.

## 4. Decide — the `autofix` dial

Also run by `specfuse-agent`: its findings-autofix provider
(`specfuse/agent/providers/findings_autofix.py`) offers an item for each open
finding that already has a diagnosis. The decision itself is
`specfuse/monitor/autofix.py`, applied in this order:

1. `autofix` is not `"on"` for the component — **decline**.
2. `fix_scope` is `large` or `external` — **route to a human**.
3. `confidence` is below **0.8** — **route to a human**.
4. This fingerprint has already had an automated attempt — **decline**. One try
   per fingerprint.
5. **5** automated attempts have already fired in the last 24 hours — **decline**.
6. Otherwise — **fire**.

The threshold, the cap and the one-try rule are constants in code, not config
values, so they cannot be tuned away from the config file. Anything the
predicate cannot read (a diagnosis that does not parse, a component missing
from the config) declines; it never fires on a guess.

Severity changes no rule above. It only orders the queue: when the daily cap
leaves room for fewer findings than are eligible, the most severe are offered
first and unrated ones last.

**What a person sees.** A decline is silent — the predicate working, not a
failure. A route-to-human raises an escalation for the finding (a
`needs-human` issue or annotation) naming the rule that fired.

**Sensitive findings and autofix.** Autofix declines a sensitive finding with
reason `security_sensitive` before it reads the dial, so no dial value fires it,
and the run reports the refusal naming the issue and the check. The bug lane also
skips an issue labelled both `monitoring-finding` and `security`
(`security_sensitive`), so it is neither fixed nor merged automatically; a
`security` label alone on an ordinary bug is not a refusal.

**`vulnerability` findings.** A `vulnerability` finding is never auto-fixed or
auto-merged: the check is sensitive unless it says `sensitivity: none`, and a
sensitive finding follows the rules above. Automatic diagnosis needs
`allow_diagnosis: true` on the check, and a public repository needs
`allow_public_repo: true`; both default to false. The issue shows only `Cause`
and `Known exploited` unless the check sets `report_fields`.

## 5. Fix — a headless `/specfuse:fix-bug`

When the decision is **fire**, `specfuse/monitor/autofix_run.py` records the
attempt on the issue *before* launching, then starts a headless
`/specfuse:fix-bug` session (`specfuse/monitor/autofix_invoke.py`): the same
bug workflow a person runs — a failing test first, the fix, the project's
gates, one branch and one pull request that says `closes #N`.

If the session cannot finish (the fix is feature-sized, no reproducing test can
be written, a gate fails), it ends with a named outcome, the issue gets the
`auto-fix-attempted-failed` label and an escalation comment, and the one-try
rule keeps it from being retried automatically.

**The autofix path never merges.** The session is instructed it must not merge,
enable auto-merge or push to a protected branch, and `autofix_run.py` has no
merge step. The bug lane's auto-merge (below) only runs on issues the bug lane
itself selected, which are triaged bugs, so as of this version a pull request
opened by autofix waits for a person.

## 6. Review and merge

You review and merge the pull request. Its `closes #N` closes the finding issue.

If the same fingerprint fires again after the fix ships, the closed issue
reopens with a comment naming the new sighting (see stage 2), which is the
regression signal you want. Under `diagnose: auto` the reopened issue gets one
fresh diagnosis (stage 3). Autofix still declines it as already attempted (one
automated try per fingerprint), so the regression comes back to you.

A sensitive finding's fix and merge are always yours: nothing opens a pull
request for it automatically. Closing the issue stays a human decision, as for
any finding.

## What must be scheduled

Two separate processes drive this flow, and both must run for it to move on its
own:

- **`specfuse monitor run`** does stages 1 and 2. It does not diagnose and does
  not fix, whatever the dials say.
- **`specfuse-agent`** does stages 3 (`diagnose: auto`) and 4–5
  (`autofix: "on"`). If nothing runs it, `diagnose: auto` has no effect: findings
  are filed and stay undiagnosed.

`specfuse-agent` is a conductor for every automated lane in the repository, not
only monitoring — it also advances queued features, fixes triaged bugs and
triages issues, according to `.specfuse/agent-policy.yml`. Read
[`../lifecycles.md`](../lifecycles.md#3-the-autonomous-lifecycle) before
scheduling it, and set its budgets. Within one run it picks work by tier:
answered escalations first, then bugs and autofixes together (tier 0 when
`rules.bugs.preempt` is on, otherwise after queued features), then diagnoses,
then triage. Autofixes count against `budgets.max_open_prs` like bug fixes.

Whether `specfuse monitor run` should trigger diagnosis itself is open
(specfuse/loop#3488). Running inside the cluster is **planned** (FEAT-2026-0043).

## Turning the dials up

Start every component at `diagnose: manual`, `autofix: "off"` and move one dial
at a time:

1. **`manual` / `"off"`.** Findings are filed. Run `/diagnose-issue` on a few
   and read the diagnoses: is the root cause right, does the evidence hold up,
   is the `confidence` honest?
2. **`diagnose: auto`.** Once manual diagnoses read well, let `specfuse-agent`
   write them. Keep reading them; this is the evidence the next step depends on.
3. **`autofix: "on"`.** Once diagnoses at `confidence` ≥ 0.8 with
   `fix_scope: small` are reliably right, let them fire. Review the pull
   requests as you would any other.

Each step is reversible by setting the dial back.

## The human-issue path, for comparison

Issues people write take a different route to the same fix workflow:

1. **Triage** (`/triage-issues`, or `specfuse-agent` when `rules.triage.auto` is
   on) gives the issue a category (`bug`, `feature`, `duplicate`, `question`,
   `wontfix`) and a severity.
2. **The bug lane** takes triaged bugs at or above `rules.bugs.min_severity`,
   runs the same headless `/fix-bug`, and — when `rules.bugs.automerge` is on and
   every merge guardrail passes — merges the pull request itself.

**Findings skip triage on purpose.** `list_untriaged` flags any issue carrying a
finding marker as already structured (`specfuse/loop/triage.py`), and the triage
provider skips it (`specfuse/agent/providers/triage.py`): the monitor already
knows a finding is a defect, and the diagnosis and autofix stages gate it on
stronger evidence than a category. As a result a finding has no triage
category, and the bug lane does not pick it up unless a person labels it a bug.
A finding gets its severity from the diagnosis, not from triage, and that
`severity:<value>` label never brings it into the bug lane: the lane selects on
the triage category.

| | Finding | Human-written issue |
| --- | --- | --- |
| Enters by | `specfuse monitor run` | a person opening an issue |
| Classified by | the check that found it; severity from the diagnosis | triage |
| Gated by | diagnosis `confidence` and `fix_scope` (`autofix.py`) | triage category and severity (`min_severity`) |
| Fixed by | headless `/specfuse:fix-bug` | headless `/fix-bug` (bug lane) |
| Merged by | a person | the bug lane, when `rules.bugs.automerge` is on |
