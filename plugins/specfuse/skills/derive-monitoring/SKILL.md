---
name: derive-monitoring
description: "Interactively draft a target project's `.specfuse/monitoring.yml` — plus a drafted `.specfuse/monitoring.overrides.yml` and a filled-in reading of `monitoring-secrets-checklist.md` — by discovering deployable components from repo evidence, auditing them against the design-for-diagnosis rule, and asking the user only what evidence cannot resolve. Drafts; never auto-writes. Use this once a project has real deployed components to monitor and gate 1's monitoring.yml schema is already in place."
---

<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Derive monitoring (interactive)

This skill is `derive-verification`'s post-deploy sibling: where `derive-verification`
drafts how a change is proven correct **before** it merges, this skill drafts how a
project notices that a deployed component is misbehaving **after** it ships. It
combines **evidence in the target repo** — deployment manifests, entrypoints,
process definitions — with **a small batched round of questions only the operator
can answer**, and produces a candidate `.specfuse/monitoring.yml`. The output is
always *proposed*; the operator reviews it before it lands on disk. Posture mirrors
`plan-next`: draft, then arm.

**Run interactively.** The skill's whole value is the batched question round in
Step 3 (which environments exist, each environment's provider bindings, credential
env-var names, `invariant` queries, per-component dial loosening), so it needs an
operator it can ask. A non-interactive `[gap]` fallback is documented below for
when no human is reachable (CI, a dispatched session, no stdin) — it is a degraded
mode, not the intended path. Piping `PROMPT.md` via `claude -p < PROMPT.md`
consumes stdin and silently degrades to gap-mode; use an interactive `claude`
session and ask it to run this skill instead.

The companion `PROMPT.md` is what the operator pipes to `claude -p` or pastes into
a session. This SKILL.md is the method that prompt operationalizes — read it as the
contract.

## Why this exists

A deployed system's components, their evidence of being HTTP-serving or
message-consuming, and the deployment manifests that describe them already sit in
the repo. Hand-writing `monitoring.yml` against that evidence is mechanical work
that mostly duplicates what the tree already says. The error-prone parts are (a)
noticing which components exist without asking the operator to enumerate them by
hand, and (b) never inventing the parts only the operator can supply — a credential
value, an `invariant` query, which environments are real.

The single guarantee the skill makes: **every produced line traces to evidence the
user can audit, or to a question the user explicitly answered.** No silent
invention.

## Hard rules

- **Draft, do not write.** The produced YAML is printed and discussed with the
  user. It lands at `.specfuse/monitoring.yml` only after the user explicitly says
  so, and only if the existing file is absent or backed up. This matches
  `plan-next`'s "drafts but never arms" posture — see `docs/methodology.md` §7.
- **Infer first, ask last.** A question is legitimate only if no file in the repo
  could have answered it. Asking which components exist when deployment manifests
  are sitting in the tree is a skill bug, not a clarification.
- **Credentials by environment-variable name only.** An inline connection string or
  key is a validator finding, not a style preference — gate 1's
  `lint_monitoring._CREDENTIAL_KEY_RE` / `_ENV_VAR_NAME_RE` enforce it. This skill
  never asks the user for a credential *value* and never writes one; it only asks
  for the environment-variable *name* that holds it.
- **`provider` is an opaque string.** The skill does not interpret it and must not
  branch on it. Adapters that give it meaning are FEAT-2026-0040's scope.
- **Never invent an `invariant` query.** Its `query` is operator-supplied by
  definition; fabricating one would be the skill inventing evidence. If no
  `invariant` check is answered for a component, the drafted config simply omits
  one for that component.
- **Conservative defaults.** Every drafted component starts at `runner: local`,
  `diagnose: manual`, `autofix: "off"`, loosened one dial at a time as confidence
  builds. `autofix` is **quoted** — `_miniyaml` does not accept the bare
  `off`/`on` spellings.
- **The draft must validate.** The closing step tells the operator to run
  `specfuse monitor-lint .specfuse/monitoring.yml`. A
  non-empty finding list means the draft is wrong, not the validator — the
  validator is gate 1's shipped oracle, never loosened to fit an example.
- **Uncomment the gate afterwards.** `.specfuse/verification.yml.example` carries a
  commented-out `monitoring-example-lint`-shaped gate pointed at the project's own
  `monitoring.yml`. The skill's closing step tells the operator to uncomment it
  once the draft is accepted.
- **The `.claude/skills/derive-monitoring` discovery symlink is an operator
  prerequisite, not agent work.** Claude Code's sandbox lists `.claude/skills`
  under `denyWithinAllow` — a deny rule nested inside an allow scope that survives
  `unsandboxed: true`. This skill does not attempt to create that symlink and does
  not instruct an agent session to create it; the operator runs, once, before
  dispatching anything that needs `/derive-monitoring` interactively:
  `ln -s ../../.specfuse/skills/derive-monitoring .claude/skills/derive-monitoring`.

## The method (in strict order)

This ordering is the whole point. Infer first, ask last.

### Step 1 — Evidence gathering → component discovery

**A component is a deployable, keyed on deployment evidence: it exists because
a deployment artifact names it.** A trigger registration — an HTTP route, a
subscription binding, a schedule entry — is evidence of that deployable's
type and the source of its target list; it is never a component in its own
right. The reason this ordering is decisive, not stylistic: the role name a
telemetry backend reports is **per-process**, so a host running N trigger
registrations still reports one role name. Keying discovery on triggers
instead of deployables would mint N components sharing that one role name,
and each would carry the same role-name-keyed `error-logs` and `heartbeat`
query — N duplicate findings per exception. Keying on the deployment artifact
first avoids this by construction.

Read what's in the target repo: deployment manifests, container/process
definitions, entrypoint scripts, and CI deploy workflows — whatever names a
candidate as deployed. Then, scoped to each candidate found that way, read
its HTTP routing, consumer/subscription registration, and schedule
definitions — whatever the project actually uses — to learn what triggers
feed it.

**The algorithm is not reinvented here — it is pointed at.** The deterministic
core this step follows is `tests/test_derive_monitoring_discovery.py`'s three pure
functions: `discover_components(tree, patterns)` takes two injected, per-stack
tables — `patterns["components"]`, deployment markers plus a `scope_prefix` per
candidate, and `patterns["triggers"]`, a sibling table of HTTP, subscription,
and schedule markers matched inside that same scope — and returns sorted, neutral
component records, one per deployable, not one per trigger: `name`, `type`,
`http_serving`, `message_consuming`, `subscriptions`, `schedules`, `evidence`.
`http_serving` and `message_consuming` are **derived** from matched triggers,
never declared inputs; `subscriptions` and `schedules` are the neutral
`{subscription, function}` / `{name, cron, timezone, dialect}` lists
`suggest_checks(component)` renders into `dlq` and `heartbeat` targets — a
generated heartbeat target carries the `dialect` its discovered schedule
trigger implies, never inferred from the `cron` expression's field count.
`suggest_checks` maps a neutral
record to a conservative check list (never `invariant`). Reading that
test module alongside this section keeps the prose and the tested algorithm from
diverging into two different things.

### Step 2 — Diagnosability audit

Audit the discovered components against
`.specfuse/rules/design-for-diagnosis.md` (T04)'s properties: correlation-ID
propagation, structured logging, per-component role names matching
`monitoring.yml`, heartbeat emission, DLQ failure-context capture, version
stamping, data-store signals, and backlog-snapshot emission. The per-component
ones are detailed below. The
`heartbeat-emission` property is per-component: any component Step 1 gives
`heartbeat` targets (it has discovered schedules) must show, in its own code,
an emission of the rule's heartbeat event — a `ScheduleHeartbeat` custom event
carrying the schedule's name in a `scheduleName` property, under the
component's role name. The marker to search for is that event name unless the
project's pattern table names its own emitter. A component with heartbeat
targets and no emission gets a `heartbeat-emission` finding: without it, every
target reports as a silent schedule from the check's first run. Where the
emission is found, read what the event carries at that site: an emission with
none of the rule's four outcome values (`consecutiveFailures`,
`lastSucceededAt`, `lastFinishedAt`, `lastStartedAt` — the rule's
**Optional outcome values**) gets one `heartbeat-outcome` finding, naming the four values
and that section. Without them the check sees only that the schedule fired, so
a job that fires on time and fails every time still passes; with them the
check can file `failing-schedule`, `stuck-tick` and `no-recent-success`. An
emission carrying any of the four gets no finding: each value is optional. The `version-stamping` property is per-component: an HTTP-serving component must
show, in its own scope, evidence of a service version that changes on every
deployment (the markers come from the project's `version_stamping_markers`
pattern table; discovery cannot tell a build-injected stamp from a constant
string, so the table must name only per-deployment stamp mechanisms). With
evidence, Step 2's mapping also proposes `http-status-regression` with
`deploy_signal: {kind: app-version}` and a `window_after_deploy`; without it, no
check is proposed and the component gets one `version-stamping` finding.

The `data-store-signals` property is per-component and applies to any component
whose own scope shows a data store — a connection setting, a data-access
library, a migrations directory. **The monitor never connects to a data store**
(the rule's data-store section): never propose a direct database check, a
data-store provider, or an `invariant` whose `query` reads the store. Instead,
check the component's code for the owned signals it should emit as telemetry —
backlogs in its tables (for the planned `backlog-stalled` check type, #3576),
business-state invariants over its persisted data (orphaned rows, records stuck
past a deadline), and migration state (the migration the release expects versus
the one the store reports, both read by the existing `invariant` check). Where
the evidence cannot say, ask (Step 3, question 6). Each owned signal the
component does not emit is a `data-store-signals` finding — a design-for-diagnosis
gap the component closes by emitting it, not a check to draft. Platform-health
signals (CPU and throughput units, storage, connections, deadlocks, replication
lag, failover) are **out of scope**: list each one the operator raises, or the
component's evidence suggests, under the report's out-of-scope section so the
operator routes it to infrastructure alerting. The test is whether the fix would
be a pull request on the component. **Findings are reported as
`WARN`, never `ERROR`.** A populated codebase that predates the design-for-diagnosis
rule violates it everywhere by construction, so an `ERROR` predicate would be
unsatisfiable on real input and would force the operator to fix unrelated
instrumentation gaps before they could even see a draft. The audit informs the
operator about diagnosability gaps; it never blocks the draft from being produced.

**Data-store work queues and `backlog-emission` (#3576).** Step 1 also looks,
inside each deployable's scope, for work queues the component keeps in its own
data store rather than in a broker: a transactional outbox table, a job or
pending-work table, a poller loop draining one. Each is a `backlog` trigger in
the project's pattern table and becomes one entry in the record's `backlogs`
list. `dlq` and `queue-stalled` cannot see such a queue (its rows never reach
the broker), and `heartbeat` only proves the poller fired. For each component
with backlogs, check its own code for the rule's backlog-snapshot emission — a
`BacklogSnapshot` custom event per backlog, carrying `backlogName`,
`oldestPendingAgeSeconds` and optionally `pendingCount`, under the component's
role name (the marker is that event name unless the pattern table names the
project's own emitter). With the emission, propose one `backlog-stalled` check
with one target per backlog, `name` set to the emitted `backlogName` and
`stall_after: 15m` as a starting value. Without it, propose no check and report
one `backlog-emission` finding naming the backlogs: a target over telemetry
nothing emits would never fire. The reference behaviour is
`suggest_checks` / `audit_diagnosability` in
`tests/test_derive_monitoring_discovery.py`.

**Dependency regression.** A component — HTTP-serving or not — that shows both
a per-deployment version stamp and a recorded data-store dependency (a client
of the store it owns, matched in its own scope by the project's
`data_store_markers` pattern table; the record's `data_store` field) also gets
`dependency-regression` with `deploy_signal: {kind: app-version}` and a
`window_after_deploy`. Leave `dependency_types` at its default (every type the
component records) unless the operator narrows it: the store's type name is
whatever the telemetry records, not something discovery can know. A component
with a data store and no version stamp gets no check and a `version-stamping`
finding naming `dependency-regression`. The check is failures only, by
decision (#3577): never propose a latency threshold for it.

### Step 3 — Ask only what the repo cannot answer

The legitimate question set is small and is batched into **one round**, presented
together with the evidence that motivated each:

1. **Which environments exist** (staging, production, ...) — the repo's deploy
   config often names them, but the operator confirms which are real.
2. **Each environment's telemetry and broker `provider` string.** Opaque to this
   skill; the operator names whatever their telemetry/broker vendor calls itself.
3. **The credential environment-variable *names*** for each environment's
   `telemetry`/`broker` bindings — never a value.
3a. **Any additional *connection coordinates* each binding needs beyond
   credentials** — the values a provider's client requires to know *which*
   instance it is talking to. Ask it open, per binding: "besides credentials,
   what does your telemetry/broker client need in order to connect?"

   These are **not** credentials, so they are inline values rather than env-var
   names — addresses, not secrets. They are also **not schema-declared**: the
   harvester forwards every binding key that is not `provider` or `credentials`
   straight to the provider's transport factory, so `lint_monitoring` cannot
   check them and a missing one is a **runtime** failure
   (`cannot call <factory>: missing required argument(s) [...]`), never a lint
   error. Tracked in specfuse/loop#302; until that closes, this question is the
   only thing between a config that validates and a config that works.

   Stay provider-agnostic when asking — this skill names a symptom, never a
   vendor. The coordinates for the two providers that ship today, as a worked
   example rather than a menu:

   | provider | coordinates |
   |---|---|
   | `azure-service-bus` | `fully_qualified_namespace`, `topic_name` |
   | `azure-app-insights` | `workspace_id` |

   For any other provider the operator names them, and if they do not know, emit
   a `[gap]` line rather than inventing an address.
4. **Any `invariant` check's `query` and `fingerprint_by`.** Operator-supplied by
   definition; never inferred or invented.
5. **Per-component dial loosening** beyond the conservative defaults
   (`runner`/`diagnose`/`autofix`), if the operator already has enough confidence
   in a check to loosen it.
6. **For a component with a data store, which owned signals it emits** —
   backlogs, business-state invariants, migration state — when Step 2's evidence
   could not tell. An answer of "none" is a `data-store-signals` finding, never
   a prompt to draft a check that reads the store.
7. **Each proposed `backlog-stalled` target's thresholds** — confirm or change
   the starting `stall_after: 15m` (how old the oldest pending item may get
   before it counts as stalled), and whether to add a `silent_after` (how long
   without any snapshot before the reporter counts as dead; a few times the
   emission interval). How long is too long is operator judgement, not
   evidence.

**Forbidden questions** — anything answerable by reading a file. "What components
does this project deploy?" when a deployment manifest names every one is a skill
bug, not a clarification. A `dlq` or `heartbeat` check's `targets[]` is one such
case: it is derived from Step 1's `subscriptions`/`schedules` evidence and is
never an operator question — asking the operator to enumerate subscriptions by
hand would be a Forbidden question by this same rule. If discovery cannot name a
target, the check is omitted, the same rule §4a already states for `dlq`; it is
never asked about.

**Non-interactive fallback.** If the skill runs where the operator cannot answer
(CI invocation, dispatched session, no stdin), it still produces a draft — every
would-be question becomes an explicit `[gap]` line in the reconciliation report
rather than a guess. Silence is never permission to invent an environment, a
provider name, a credential name, or an `invariant` query.

### Step 3b — Credential reuse audit

Once Step 3 has produced the credential environment-variable names for every
binding, check each one against the target repo for a `credential-reuse`
finding: **the monitor is a separate process and must not reuse the
application's own credentials.** An application's broker connection string
typically carries send and manage rights where a monitor that peeks a DLQ needs
listen only; a monitor pointed at the application's variable inherits all of
it.

For each name, search the target repo — excluding `.specfuse/` itself — for the
application reading the same variable:

- code env reads: `os.environ` / `os.getenv`, `process.env`,
  `Environment.GetEnvironmentVariable`, `System.getenv`;
- `.env` files, compose `environment:` blocks, Helm / Kubernetes `env:` blocks;
- Bicep / Terraform app settings;
- for a `Section__Key` name, the `Section` → `Key` path in `appsettings*.json`
  (the `__` separator is how .NET configuration spells `Section:Key` in an
  environment variable, so the application reads it without ever naming the
  variable).

Each hit is a `credential-reuse` finding in the reconciliation report, with the
`file:line` evidence, a suggested monitor-only variable name (e.g.
`MONITOR_<NAME>`), and a pointer to `.specfuse/monitoring-secrets-checklist.md`
for provisioning a separate read-only credential under it (e.g. a Listen-only
shared access policy on a Service Bus namespace). **This is a heuristic.** It
matches the name as written; it misses indirect reads — a name built at runtime,
a prefix-stripping configuration provider, a secret mounted under another name —
so a clean result is not proof the credential is monitor-only. Like the
diagnosability audit, every finding is **`WARN`, never `ERROR`**: a project that
predates this advice reuses its application credentials by construction, and
the point is to surface the choice at authoring time, while the operator can
still pick a different variable — never to block the draft. The reference
behaviour is `audit_credential_reuse(tree, credential_names, patterns)` in
`tests/test_derive_monitoring_discovery.py`.

### Step 4 — Output

Four artifacts, in this order:

#### 4a. The proposed `.specfuse/monitoring.yml`

A complete YAML file printed to stdout, in the same shape as
`.specfuse/monitoring.yml.example`:

```yaml
environments:
  staging:
    telemetry:
      provider: acme-telemetry
      # Connection coordinates (Step 3, question 3a): inline values, not env-var
      # names — addresses, not secrets. Forwarded verbatim to the provider's
      # transport factory and unvalidated by lint_monitoring (specfuse/loop#302),
      # so a missing one fails at runtime rather than at lint time.
      workspace_id: 00000000-0000-0000-0000-000000000000
      credentials:
        api_key: ACME_TELEMETRY_STAGING_API_KEY
    broker:
      provider: acme-broker
      fully_qualified_namespace: acme-staging.servicebus.windows.net
      topic_name: acme-orders
      credentials:
        connection_string: ACME_BROKER_STAGING_CONNECTION_STRING

components:
  - name: acme-web-api
    type: http-service
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
      - type: http-5xx
      - type: heartbeat
      - type: error-logs

  - name: acme-order-worker
    type: queue-consumer
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
      - type: dlq
        harvest_mode: peek
        targets:
          - subscription: acme-orders-created-sub
            function: ProcessOrderCreated
          - subscription: acme-orders-cancelled-sub
            function: ProcessOrderCancelled
      - type: heartbeat
      - type: error-logs
```

`targets[]` is the enumeration axis the schema doc's "Check targets" section
documents. It is **required on every `dlq` and `queue-stalled` check**, whether
the deployable carries one subscription or twenty — a single-subscription
consumer still names its subscription and its handler function, because
`subscription` is what the harvester queries and `function` is what a human
diagnoses by, and neither is recoverable from the component name. On
`heartbeat` the list is optional and worth emitting wherever discovery found
more than one schedule feeding one deployable; on `error-logs` and `http-5xx`
it is rejected outright.

If discovery cannot name a real subscription, emit **no `dlq` check at all**
rather than a target-less or fabricated one. A missing check is a visible gap
the operator can fill; an invented coordinate is a wrong answer that validates.

#### 4b. The proposed `.specfuse/monitoring.overrides.yml`

Derived from `.specfuse/monitoring.overrides.yml.example` (T06), the
machine-local slice with every component's `runner` forced to `local`:

```yaml
environments:
  staging:
    telemetry:
      provider: acme-telemetry
      credentials:
        api_key: ACME_TELEMETRY_STAGING_API_KEY
    broker:
      provider: acme-broker
      credentials:
        connection_string: ACME_BROKER_STAGING_CONNECTION_STRING

components:
  - name: acme-web-api
    type: http-service
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
      - type: heartbeat
      - type: error-logs

  - name: acme-order-worker
    type: queue-consumer
    runner: local
    diagnose: manual
    autofix: "off"
    checks:
      - type: dlq
        harvest_mode: peek
        targets:
          - subscription: acme-orders-dlq-sub
            function: ProcessOrder
```

#### 4c. A filled-in reading of `monitoring-secrets-checklist.md`

One line per credential environment-variable name used above, naming where
the operator obtains its value. Names only, never values. A name with a
`credential-reuse` finding (Step 3b) says so on its line and points at the
suggested monitor-only name and its separately provisioned read-only
credential.

#### 4d. The reconciliation report

A per-component, per-check readout stating whether each line came from
evidence (naming the file) or from an answer to one of Step 3's questions,
plus the diagnosability audit's and the credential reuse audit's `WARN`
findings:

```
# Reconciliation report for <target-repo-name>

## Components discovered
- acme-web-api (http-service) — evidence: <file:line>
- acme-order-worker (queue-consumer) — evidence: <file:line>

## Diagnosability audit (WARN only)
- <component>: <property> — <finding, or "none">

## Out of scope (route to infrastructure alerting)
- <component>: <platform-health signal, e.g. replication lag> — not a component
  fix; route to the platform's infrastructure alerting — or "none raised"

## Credential reuse (WARN only, heuristic)
- <ENV_VAR_NAME>: credential-reuse — read by the application at <file:line>[, ...];
  suggest <MONITOR_ENV_VAR_NAME>, provisioned read-only per
  .specfuse/monitoring-secrets-checklist.md — or "none found (heuristic;
  indirect reads are not detected)"

## Questions and answers
- Q1: <question> → A: <answer> → shaped <field>.

## Recommended next step
- Review the draft above. If accepted, copy it to
  `.specfuse/monitoring.yml`, run
  `specfuse monitor-lint .specfuse/monitoring.yml`,
  and uncomment the `monitoring-example-lint`-shaped gate in
  `.specfuse/verification.yml.example` once satisfied.
```

## Seams

The skill separates "discover candidate components from evidence" from "reconcile
against the schema and ask what's missing," the same seam `derive-verification`
holds for CI discovery:

| Step | Generic | Stack-specific |
|------|---------|-----------------|
| 1 component discovery | `discover_components(tree, patterns)` — generic matcher | `patterns["components"]`: deployment markers + `scope_prefix` per candidate; `patterns["triggers"]`: the sibling trigger table |
| 1 check suggestion | `suggest_checks(component)` — generic, conservative | none — the function takes no stack input |
| 2 diagnosability audit | `audit_diagnosability(tree, components, patterns)` — generic | the `patterns["diagnosability"]` marker table |
| 3 ask | Generic | — |
| 3b credential reuse audit | `audit_credential_reuse(tree, credential_names, patterns)` — generic | `patterns["credential_reuse"]`: the hierarchical config files to resolve `Section__Key` names in |
| 4 output | Generic | — |

Adding a new stack's evidence vocabulary is a new pattern table, never a change to
`discover_components`, `suggest_checks`, `audit_diagnosability`, or
`audit_credential_reuse` themselves —
see `tests/test_derive_monitoring_discovery.py`'s boundary tests.

## What this skill does *not* do

- It does not write `.specfuse/monitoring.yml`, `.specfuse/monitoring.overrides.yml`,
  or `monitoring-secrets-checklist.md` to disk on its own. It is an authoring aid;
  the operator copies the accepted draft themselves.
- It does not run any of the checks it drafts, and it does not invoke
  `specfuse monitor run` — that CLI is FEAT-2026-0040's scope.
- It does not modify `specfuse/loop/lint_monitoring.py`,
  `.specfuse/monitoring.yml.example`, or `.specfuse/rules/design-for-diagnosis.md`.
  If applying this skill reveals that those need to change, the skill stops and
  reports the need — it never edits them as part of its work.
- It does not invent an `invariant` query, a credential value, or a component the
  repo has no evidence for.
- It does not draft a check that connects to a component's data store. Data-store
  signals the component owns are reported as `data-store-signals` gaps for the
  component to emit; data-store platform health is named as out of scope.
- It does not create the `.claude/skills/derive-monitoring` discovery symlink —
  that is the documented operator prerequisite above.
- It does not auto-run from `init.sh`. `init.sh` stays deterministic and
  agent-free; the closing instructions of gate 1's monitoring scaffolding point at
  this skill as an optional next step.

## Worked example

A target repo with an `acme-web-api` HTTP service and an `acme-order-worker` queue
consumer — the same shape `tests/test_derive_monitoring_discovery.py`'s Stack A
fixture models. Evidence gathering finds a route registration for `acme-web-api`
and a consumer registration for `acme-order-worker`; `suggest_checks` proposes
`http-5xx`/`heartbeat`/`error-logs` for the first and `dlq`/`heartbeat`/`error-logs`
for the second. The diagnosability audit finds no correlation-ID propagation
evidence and reports it `WARN`. Step 3 asks which environments are real (operator
answers "staging only"), the telemetry/broker provider strings, and the two
credential env-var names — no `invariant` question, because the operator has no
query ready yet. Step 4 prints the two YAML drafts above (component list narrowed
to what was actually discovered) and the reconciliation report, then stops.
