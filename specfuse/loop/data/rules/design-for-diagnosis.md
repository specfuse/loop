<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Rule: design for diagnosis

This rule governs the *target application's* code — not this loop's own
execution. It states what a deployed component must do so the check types a
`monitoring.yml` admits (`backlog-stalled`, `dependency-regression`, `dlq`, `error-logs`, `http-5xx`,
`http-status-regression`, `heartbeat`, `invariant`, `queue-stalled`) produce a diagnosable finding instead of a bare alert. A check that
fires without one of these properties tells an operator only that something is
wrong, not what or where.

This rule is **reference-only**: it is seeded into every scaffolded project but
not `@`-imported into `CLAUDE.md`. Read it when writing or reviewing the
instrumentation of a component that a `monitoring.yml` entry points at. It is
provider-agnostic and language-agnostic on purpose — it states properties, not
implementations. How a project achieves a property (which library, which
platform's native tracing, which log shipper) belongs in that project's
`.specfuse/rules-local/`, never here.

## A component's data store is monitored through the component, never directly

The monitor watches component misbehaviour, not metrics or infrastructure.
A component's data store sits on that boundary, so the line is drawn here once
rather than differently in each project.

**The monitor never connects to a component's data store.** There is no
data-store provider for any engine; the harvester holds telemetry and broker
read access only. Three reasons: credentials (a data store holds production
data, often personal data), schema coupling (a migration silently breaks a check
that reads tables directly), and provider sprawl (one adapter per engine).

**Data-store signals the component owns are in scope, and the component emits
them** as telemetry, the same way it emits everything else this rule covers:

- backlogs in data-store tables — rows waiting past their expected processing
  time — for the planned `backlog-stalled` check type (#3576);
- dependency failures that start after a deployment, including calls to the
  data store, for the planned `dependency-regression` check type (#3577);
- business-state invariants over persisted data — orphaned rows, records stuck
  in a state past their deadline, or migration drift (the running release
  expects migration N while the store reports M). The component computes these
  itself and emits the result; the existing `invariant` check reads that
  telemetry. This is `invariant`'s sanctioned business-state use; a
  rate-shaped signal is not an invariant and belongs to its own check type.

**Data-store platform health is out of scope:** CPU and throughput-unit
consumption, storage, connections, deadlock rate, replication lag, failover.
The fix for these lives in infrastructure, not in the component's repository,
so a finding has nowhere to route and an automated fix cannot act on it. They
belong to the platform's own infrastructure alerting, owned by whoever owns the
infrastructure.

**The test for any future request:** would the fix be a pull request on the
component? If yes, the signal is in scope and the component emits it. If the fix
is a capacity or infrastructure change, it is out of scope.

## Correlation IDs propagate across component boundaries

A single request or message carries one correlation ID from the moment it enters
the system until every component that touched it has finished with it. The ID
must appear in every log line emitted while handling that request, and in the
envelope of every message produced as a result of it — not just at the entry
point.

This is the property an `error-logs` check depends on to be traceable: without
a propagated ID, a check can report that an error occurred, but an operator
cannot join that error line to the request that caused it, to the upstream
component that sent it, or to the downstream messages it produced. The finding
stops at "an error happened somewhere."

This rule is the target application's runtime sibling of
[correlation-ids.md](correlation-ids.md), which governs this loop's own IDs
(features, work units, commits). The two are not the same ID space and this
rule does not restate that file's format — it only asserts the analogous
property must hold in the code the loop's checks monitor.

## Structured logging with a stable field set

Log records are machine-parseable — key-value pairs or an equivalent structured
form, not free-text prose a human composed for other humans. The field set for
a given kind of event (a request handled, an error raised, a message consumed)
is stable across releases: the same event kind uses the same field names every
time it is emitted.

An `error-logs` check fingerprints a finding by grouping repeat occurrences of
the same underlying failure. Fingerprinting on structured fields (an error
code, a component role, a correlation ID) is stable; fingerprinting on prose is
not — a message with an interpolated timestamp, a reordered clause, or a
rephrased sentence looks like a new failure every time, and the check reports
noise instead of one grouped finding.

## Per-component role names match `monitoring.yml`

Every component's logs and metrics self-identify with a role name, and that
name is the same string a `monitoring.yml` entry's `name` field uses to
identify it. A component that does not stamp its own role onto everything it
emits cannot be told apart from its neighbors once findings are harvested.

This matters most in a multi-component `monitoring.yml`: a finding harvested
without a matching role name cannot be attributed to the one component that
produced it, so an operator investigating an alert has no starting point closer
than "somewhere in the system." A single-component project has a weaker version
of the same requirement — the name still anchors the finding to the
`monitoring.yml` entry that defined the check.

For example, an `acme-orders` service and an `acme-billing` service sharing one
log destination must each stamp their own role name on every record; a shared,
unstamped log stream makes the two indistinguishable once findings are
harvested.

## Scheduled work emits one heartbeat event per firing

A component that runs work on a schedule emits a heartbeat each time a schedule
fires, in exactly this shape: one custom event named `ScheduleHeartbeat`,
carrying the schedule's name in a property named `scheduleName`, emitted under
the component's role name (the same role name the previous section requires,
matching the `monitoring.yml` entry). The `scheduleName` value is the same
string as the `name` of the matching `heartbeat` target in `monitoring.yml`.
Emit once per firing — not once per item processed, and not only on success
paths that may never be reached.

A `heartbeat` check finds a silent schedule by the *absence* of this event: it
computes when each target's schedule last should have fired and looks for a
`ScheduleHeartbeat` event with that target's `scheduleName`, under that role
name, at or after that time. A component that emits nothing, emits under a
different event name or property, or emits without its role name is
indistinguishable from one whose schedule has stopped — the check reports every
target as silent from its first run, and the real silence, when it comes, is
lost in that noise.

**Optional outcome values.** The same `ScheduleHeartbeat` event may also carry
four properties describing how the schedule's job has been going:

- `consecutiveFailures` — how many runs in a row have failed;
- `lastSucceededAt` — when the last successful run started;
- `lastFinishedAt` — when a run last finished;
- `lastStartedAt` — when a run last started.

Each is the value from *before* the tick that logs the event, so outcome
findings lag the job by one tick. An empty value means unknown, never zero. An
event without these properties is judged as before, on its presence alone.

## Data-store work queues report a backlog snapshot

A component that keeps a work queue in its own data store — a transactional
outbox table, a job table, a pending-work table drained by a poller loop —
periodically reports the state of each such backlog, in exactly this shape: one
custom event named `BacklogSnapshot` per backlog it owns, emitted under the
component's role name, carrying:

- `backlogName` — a stable identifier for the backlog (for example
  `event-outbox`), the same string as the `name` of the matching
  `backlog-stalled` target in `monitoring.yml`;
- `oldestPendingAgeSeconds` — the age in seconds of the oldest unprocessed
  item, `0` when the backlog is empty;
- `pendingCount` — optional, the number of unprocessed items.

Emit on a fixed interval from the component's own process, independently of
whether the drainer succeeds, so the snapshot keeps arriving while the drainer
is wedged.

A broker-level check cannot see this queue: rows still in an outbox never reach
the broker, so the broker looks quiet and healthy, and a schedule that fires on
time proves nothing about whether the rows it should drain are moving. A
`backlog-stalled` check reads the latest snapshot per backlog and reports when
its oldest pending item is older than the target's `stall_after`, and, when the
target sets `silent_after`, when no snapshot for that backlog arrived within it
— the reporter itself has stopped. `pendingCount` only enriches the finding; it
is never compared against a threshold, because this is a "work is waiting and
not moving" signal, not volume alerting. The component reports its own backlog
so the monitor never needs credentials to, or knowledge of the schema of, the
data store itself.

## A container workload exports its runtime's memory metrics

A component that runs as a container workload exports its language runtime's
memory metrics — managed heap size and garbage-collection counts — to the same
telemetry the monitor reads, under the component's role name. Use the runtime's
own instrumentation rather than inventing a figure:

- .NET: the `System.Runtime` meter (`dotnet.gc.heap.total_allocated`,
  `dotnet.gc.collections`, `dotnet.process.memory.working_set`);
- JVM: the memory pool MXBeans (`MemoryPoolMXBean` usage per pool, plus the
  `GarbageCollectorMXBean` collection count and time);
- Node: `process.memoryUsage()` (`heapUsed`, `heapTotal`, `rss`, `external`)
  and the GC statistics from `perf_hooks`.

The `resource-pressure` check needs them. A container-level memory figure says
only that the pod grew; it cannot say whether a managed heap leaked, a native
buffer grew, or the GC is thrashing. A `resource-pressure` finding whose
workload exports these metrics says what grew; one whose workload does not is
reported as pressure with an undiagnosed cause.

Emit on a fixed interval from the component's own process. Example: a .NET
service registers the `System.Runtime` meter with its OpenTelemetry exporter, so
heap size and gen-2 collection counts arrive beside the pod's working-set
figure.

## DLQ entries carry failure context, not just the payload

A message that lands in a dead-letter queue carries, alongside its original
payload, the context of why it failed: the exception or error that caused the
dead-letter, the correlation ID of the request that produced it, and the
number of delivery attempts made before it was dead-lettered.

A `dlq` check counts entries in a dead-letter queue and reports when the count
crosses a threshold. If an entry carries only the original payload, the check
can report that something failed and how many times, and nothing about why —
an operator has to reproduce the failure from scratch, from a payload alone,
with no error, no attempt count, and no correlation ID to trace back to the
request that produced it. Context captured at dead-letter time is the
difference between a diagnosis and a re-investigation.

## A deployable stamps a version that changes on every deployment

An HTTP-serving component stamps a service version onto the telemetry it emits,
and that version changes on every deployment — the stamp is injected at build or
release time, not a constant in source that survives a release unchanged.

An `http-status-regression` check detects a deployment by the first appearance
of a new version value, then compares the failure rate of newly-seen client-error
and server-error statuses after that point with the rate before it. A component
that stamps no version has no deployment signal at all; one that stamps the same
value every release shows no new version to detect, so the check never opens its
post-deployment window and a regression ships unseen. Either way the check
cannot be evaluated, and discovery reports the gap rather than proposing it.

A `dependency-regression` check reads the same version stamp from the
component's outbound dependency calls — its database first — so the property
applies to any component that calls a data store, HTTP-serving or not. Each
call must be recorded with its dependency type, its target and a success flag
(and the result code where the client has one); a component that catches a
failed query and degrades still records that call as failed, which is exactly
what the check looks for. The check is failures only, by decision (#3577): a
failed call is discrete, while latency is a distribution comparison closer to
metrics. A query that slows down after a deployment surfaces once it times out,
because a timeout is a failed call. An opt-in latency ratio stays a possible
later decision, to be made explicitly rather than by precedent.
