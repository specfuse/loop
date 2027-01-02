# The monitoring.yml schema

`verification.yml` declares how a change is proven correct before it merges.
`monitoring.yml` is the post-deploy counterpart: it declares how a project
notices that a deployed component is misbehaving *after* it ships.

**Monitoring is opt-in.** An absent `.specfuse/monitoring.yml` is a correct,
valid final state — `validate_monitoring` returns no findings for a missing
file, and the shipped gate does not fail on it. Add the file only once you
have real components to watch; a fresh scaffold ships with a commented-out
gate and `.specfuse/monitoring.yml.example` to copy from.

The structural validator is `specfuse/loop/lint_monitoring.py`
(`validate_monitoring`); its tests in `tests/test_lint_monitoring.py` are the
authoritative enumeration of what is accepted. This document is a reference
alongside that validator, not a replacement for it — where the two disagree,
the validator wins.

**Consumer.** FEAT-2026-0040's harvester CLI is the thing that reads this
schema at runtime, dispatching each `environments.*.telemetry`/`broker`
`provider` name to a provider-specific adapter and each component's checks to
the harvesting logic for that check type. **Provider names are opaque
strings this layer does not interpret** — `lint_monitoring.py` accepts any
non-empty `provider` value. The absence of telemetry/broker adapters in this
feature is not an omission; adapters are FEAT-2026-0040's scope, built against
the contract this schema fixes.

## Top-level keys

| Key | Required | Shape |
|---|---|---|
| `environments` | yes | mapping of environment name (e.g. `staging`, `production`) to its provider bindings |
| `components` | yes | list of component mappings |

Both keys are required once the file exists at all; there is no valid
half-populated `monitoring.yml` (missing either key is a validator finding).

## `environments.<name>`

Each environment must declare both provider bindings:

| Binding | Required | Shape |
|---|---|---|
| `telemetry` | yes | mapping with a non-empty `provider` string |
| `broker` | yes | mapping with a non-empty `provider` string |

Either binding may additionally carry a `credentials` mapping (or any
nested structure) whose credential-shaped keys (`*_key`, `*_token`,
`*_secret`, `*_password`, `*_credential`, `*_connection_string`, matched
case-insensitively) must hold an **environment-variable name**
(`^[A-Za-z_][A-Za-z0-9_]*$`), never an inline literal. This is the same rule the
validator enforces everywhere a credential-shaped key appears, at any
nesting depth, in a list or a mapping.

Both `UPPER_SNAKE_CASE` and the `Section__Key` form are accepted — case is not
constrained. `UPPER_SNAKE_CASE` is a convention, not a rule: POSIX permits
lowercase, and `Section__Key` is the canonical environment-variable spelling for
hierarchical configuration in .NET, Spring, and other stacks, so an operator
naming a variable their application actually reads must be able to write its
true name (#246).

The property enforced is **"this is a variable name, not a secret value."** It is
a structural shape check, not a secret detector — a value that happens to be
name-shaped is indistinguishable from a name here. Secret detection belongs to
the `leak-scan` gate; this check catches the common authoring slip of pasting a
connection string where a variable name belongs, which every marker a literal
carries (whitespace, `=`, `;`, `://`, `.`, `,`) still trips.

## `components[]`

Each component is a mapping with five required fields:

| Field | Required | Notes |
|---|---|---|
| `name` | yes | free-form string; used in validator findings and issue titles |
| `type` | yes | free-form string describing the component's shape (e.g. `http-service`, `queue-consumer`) — not enum-constrained |
| `runner` | yes | one of `local`, `gh-actions`, `in-cluster` — where diagnosis/autofix executes |
| `diagnose` | yes | one of `manual`, `auto` — whether a harvested finding is investigated automatically. `auto` takes effect through `specfuse-agent`, not `specfuse monitor run`; see [`monitoring-to-fix.md`](monitoring-to-fix.md) |
| `autofix` | yes | one of `"off"`, `"on"` — whether a diagnosed finding may trigger an automated fix. Must be quoted in YAML; the bare `off`/`on` spellings are rejected (the "Norway problem"). Takes effect through `specfuse-agent`; the rules a diagnosis must pass before a fix fires are in [`monitoring-to-fix.md`](monitoring-to-fix.md) |
| `checks` | yes | list of check mappings |
| `issue_cap` | no | integer >= 1, default `10` — the most new issues one run files for this component. Findings past the cap go into one summary issue per component, labelled `monitoring-finding-rollup`, updated by later runs. The summary holds its fingerprints, so those findings are not re-filed while it is open; closing the summary releases its fingerprints. Once one issue body is full the summary continues on further pages (more summary issues for the same component); closing a page releases only that page's fingerprints, the other pages keep theirs. A dry run reports `would create N, would roll up M`. Lint rejects `0`, negatives, booleans, floats and strings |

Recommended starting posture for a new component: `runner: local`,
`diagnose: manual`, `autofix: "off"` — loosen one dial at a time as
confidence in the checks grows.

## Check types

Every check has a required `type`, one of the neutral values in the table below. This set is
provider-agnostic by construction: a check type names a concept
(a dead-letter queue, a heartbeat), never a vendor.

| Type | Extra required fields | Meaning |
|---|---|---|
| `backlog-stalled` | `targets` | Alerts when a work queue the component keeps in its **own data store** (a transactional outbox, a job table drained by a poller) stops draining. Its rows never reach a broker, so `dlq` and `queue-stalled` cannot see it, and `heartbeat` only proves the poller fired. The component reports each backlog itself as a `BacklogSnapshot` event (the emission contract is in `.specfuse/rules/design-for-diagnosis.md`); the monitor never reads the data store. One finding per (component, backlog `name`) while the latest snapshot's oldest pending item is older than `stall_after`, failure class `stalled-backlog`; with `silent_after` set, a separate `silent-backlog` finding when no snapshot for that backlog arrived within it (the reporter died). The backlog name is the signature, so a stall that lasts many runs stays one issue. `pendingCount` appears in the finding but is never compared against a threshold: this is not volume alerting. A component that has emitted no snapshot at all in the last 7 days yields nothing, since a never-deployed reporter and a dead one look the same. |
| `dlq` | `harvest_mode` (`peek` or `quarantine`), `targets` | Alerts on messages landing in this component's dead-letter queue. `peek` reads without removing; `quarantine` removes after reading. `targets` is **required**: a dead-lettered message is attributed to a subscription, and a target-less `dlq` check on a multi-subscription host cannot say which one. |
| `error-logs` | none | Scans structured application logs for error-level entries. One failing operation files one finding: within one operation id, a row whose message repeats or wraps another row's message is merged into that row, and the finding names the merged exception types under "Also logged as". Rows with different messages, or with no operation id, are never merged (#3980). |
| `http-5xx` | none | Alerts when the rolling 5xx rate crosses a threshold. For HTTP-serving components. |
| `http-status-regression` | `deploy_signal`, `window_after_deploy` | Alerts when a deployment raises the rate of server-fault 4xx responses compared with the window before it. For HTTP-serving components that stamp a version on every deployment. `deploy_signal` is a mapping with a required `kind`; the only accepted `kind` is `app-version`. `window_after_deploy` is a duration (`<integer><unit>`, e.g. `30m`). `codes` is optional: a non-empty list of unique integers in 400–499, defaulting to `[403, 405, 415]`. Other codes are opt-in: `401` because a 401 wave is as often expired client tokens as a broken deployment, and `410`, `412`, `428` because few services return them. A code fires when its **share of the component's requests** in the window after the deployment is at least 3× its share in the equal window before, and it occurs at least 10 times after; both thresholds are fixed constants, not fields, and comparing shares keeps a traffic ramp from reading as a regression. One finding per code, whatever the release: a code that regresses on every release stays one issue, updated once per regressing release and naming the newest one, and each deployment is evaluated once, in the cycle its after-window ends (#3692). Each finding states both shares and counts, the deployment's first-seen time, the code's top five operations by after-window count, up to three sample operation ids, and a Log Analytics query covering both windows. |
| `dependency-regression` | `deploy_signal`, `window_after_deploy` | Alerts when a deployment makes the component's calls to one of its dependencies — its own database first — start failing. For components that stamp a version on every deployment and call a data store or another dependency the telemetry records. `deploy_signal` and `window_after_deploy` are the same block `http-status-regression` takes, validated by the same rules. `dependency_types` is optional: a non-empty list of unique dependency type names as the telemetry records them (e.g. `[SQL]`, matched case-insensitively), defaulting to every type the component records. `min_failures` is optional: an integer of at least 1, defaulting to `5`, so one transient failure is not a regression. A (dependency type, target) pair fires when, in the window after the deployment, it has at least `min_failures` failed calls **and** its failure rate (failed calls ÷ all calls to that pair) is at least 3× its rate in the equal window before — the same fixed factor as `http-status-regression`. A pair with no calls or no failures before the deployment has a before-rate of 0, so a new query that fails, or a target that never failed before, fires on the floor alone; comparing rates keeps a traffic ramp from reading as a regression. One finding per (type, target), whatever the release; its signature is the type, target and the top failing result code, so a pair that regresses on every release stays one issue, updated once per regressing release and naming the newest one, and each deployment is evaluated once, in the cycle its after-window ends (#3692). Each finding states both rates and counts, the deployment's first-seen time, the failing result codes, up to three sample operation ids, and a Log Analytics query covering both windows. **Failures only, by decision (#3577):** a failed call is discrete, while latency is a distribution comparison closer to metrics; a latency regression surfaces here once it becomes a timeout, which is a failed call. An opt-in `latency_ratio` remains a possible later decision, to be made explicitly rather than by precedent. |
| `memory-regression` | `deploy_signal`, `window_after_deploy` | Alerts when a release makes the component's pods use more memory than the release before it, compared **at equal age**: a pod's working set is read in the 15 minutes starting `at_age` after the pod was created, so a new version whose pods merely start higher than the previous version's (start-up and cache warm-up) but match them at that age files nothing. A pod's version comes from the role instance in the component's App Insights telemetry (the Kubernetes default for the SDKs): the role instances and versions in `AppRequests`, `AppDependencies` and `AppTraces` are matched to `KubePodInventory` pods by name, and to their `Perf` working-set samples by pod UID. When the component has versions but no pod matches any of its role instances (the SDK reports a role instance that is not the pod name), the run summary carries a skip line naming that cause, and no finding is filed. A pod whose telemetry reports two versions is left out. `deploy_signal` and `window_after_deploy` are the same block `http-status-regression` takes, validated by the same rules; the new version is evaluated once, in the first run after `window_after_deploy` has elapsed since its first sighting, against the latest earlier version that has a measured pod. Versions are read from the last 7 days of telemetry; working-set samples from the last 30 days (Log Analytics' default retention), so a previous release deployed up to about 30 days earlier is still measured, and one whose pods' at-age slice is older than the workspace keeps is not. Optional keys: `at_age` (duration, default `2h`, not longer than `window_after_deploy`); `ratio` (a number greater than 1, default `1.3`); `min_delta` (a non-negative integer of bytes or a `<integer>Ki|Mi|Gi` quantity, default `64Mi`); `container` (a non-empty string; default: the working sets of all a pod's containers summed). A pod's value is the median of its samples in the slice, a version's value the median of its pods' values. **Firing rule:** the new median is at least `ratio` × the previous median **and** at least `min_delta` more; both boundaries are inclusive. One finding per component, naming the newest regressing release; its signature carries no version, so successive regressing releases of one component update one issue. The finding states both versions, the new one's first sighting, `at_age`, each version's median in MiB and pod count, the ratio and delta against their thresholds, up to five new-version pods with their values, and a Log Analytics query; no severity is set. **Data sources:** the component's existing Log Analytics workspace (Container Insights and App Insights tables); no new credential. **Out of scope:** leak detection over a pod's life (a slope), OOM kills and restarts (see `resource-pressure`), limits and requests, CPU, and comparison across more than two versions. |
| `vulnerability` | `report_command` | Alerts when a version the component currently runs has an advisory. The live versions are the distinct `AppVersion` values the component reported in `AppRequests`, `AppDependencies` and `AppTraces` within `version_window` (default `24h`); `report_command` (containing `{version}`, replaced by the shell-quoted version) is run once per version and must print CycloneDX JSON. One finding per component, advisory id and package; the fingerprint carries no version. A `vulnerability` check is security-sensitive unless it says otherwise: its issue is the minimal, `security`-labelled issue. |
| `heartbeat` | none | Alerts when the component stops reporting in at all. |
| `resource-pressure` | `targets` | Alerts when a workload is short of memory or crash-looping. Three failure classes: `oom-killed` (a container last terminated with OOMKilled), `memory-near-limit` (working set stayed at or above `memory_ratio` of its memory limit for the whole `sustain` period) and `restart-loop` (restarts rose by `max_restarts` within `window`, or the container is in a crash-loop state). The data is Container Insights in the component's own workspace, so no new credential is needed. CPU and node pressure are out of scope. Four optional keys, set on the check and overridable per target: `window` (default `1h`) and `sustain` (default `30m`) are durations (`<integer><unit>`, unit `s`/`m`/`h`/`d`); `memory_ratio` (default `0.85`) is a number above 0 and at most 1; `max_restarts` (default `3`) is an integer of at least 1. |
| `invariant` | `query`, `fingerprint_by` | Runs an operator-supplied query (opaque to this schema — not parsed or executed here) and alerts on unexpected rows. `fingerprint_by` names the field used to dedupe repeat findings into one issue. |
| `queue-stalled` | `targets` | Alerts when a consumer stops consuming from a subscription — no message failed (so `dlq` sees nothing), the host is still alive (so `heartbeat` sees nothing), and the symptom is a broker coordinate (queue depth / age of oldest message), not a telemetry query, so `invariant` cannot express it either. `targets` is required from birth: a wedged consumer on a multi-subscription host raises the identical "which one" question `dlq`/`heartbeat` targets already answer. |

A check `type` outside this set is a validator finding.

On Azure, the App Insights adapters query the Log Analytics workspace named by
`workspace_id`, so an `invariant` `query` must be written in the workspace
schema (`AppRequests`, `AppExceptions`, `AppEvents`, with `AppRoleName`,
`TimeGenerated`, `Properties`), not the classic App Insights names
(`requests`, `exceptions`, `customEvents`, `cloud_RoleName`, `timestamp`,
`customDimensions`), which a workspace does not resolve.

## Keys every check type accepts

Four optional keys mark a check security-sensitive and tune how a sensitive
finding is handled. They are **additive**: a check without them behaves exactly
as before, and any check type may carry them.

| Key | Values | Default | Meaning |
|---|---|---|---|
| `sensitivity` | `security`, or `none` (see [the `vulnerability` check](#the-vulnerability-check)) | absent | Marks the check's findings as security-sensitive: the issue omits the observed rows, failure class, signature and instances; it gets the `security` label; it is never filed into a public repository (unless `allow_public_repo`); and autofix, automatic merge and automatic diagnosis are off (unless `allow_diagnosis`). |
| `report_fields` | list of non-empty strings | none | Names of finding context fields the issue may still show, in that order. A name the finding lacks is left out. Values are redacted like every other field. With none, the issue names only the component, check, fingerprint and target. |
| `allow_diagnosis` | `true` or `false` (a YAML boolean) | `false` | `true` lets the `diagnose` dial diagnose this check's findings automatically. |
| `allow_public_repo` | `true` or `false` (a YAML boolean) | `false` | `true` lets the finding be filed into a public repository. |

The validator reports a finding when `sensitivity` is anything but `security` or `none`,
when `report_fields` is not a list of non-empty strings, when `allow_diagnosis`
or `allow_public_repo` is not a boolean, and when any of the three companion
keys appears on a check without `sensitivity: security`. What each key does to
the issue and to the fix path is in
[`monitoring-to-fix.md`](monitoring-to-fix.md).

## The `vulnerability` check

A `vulnerability` check runs your own scanner against the SBOM of each version
the component currently runs, and files one finding per advisory and package.
The loop bundles no scanner and no advisory matching.

| Key | Default | Meaning |
|---|---|---|
| `report_command` | required | Your scanner command. Must contain `{version}`, replaced by the shell-quoted version; other braces are literal. Its stdout must be CycloneDX JSON. |
| `version_window` | `24h` | The component's live versions are the distinct `AppVersion` values it reported in `AppRequests`, `AppDependencies` and `AppTraces` within this window. |
| `report_timeout` | `10m` | The command is killed, with its whole process group, after this long. |
| `min_severity` | `high` | One of `critical`, `high`, `medium`, `low`, `info`, `none`. An advisory with no rating is reported whatever this says. |
| `include_unfixed` | `false` | `true` also reports advisories with no fixed version. |
| `kev_file` | none | Path to a local copy of the CISA Known Exploited Vulnerabilities catalog. Without it the loop fetches the catalog over HTTPS from `www.cisa.gov`. |
| `kev_max_age` | `30d` | Only with `kev_file`: the file's `dateReleased` older than this is `kev-stale`. A live fetch is never aged. |

**Identity.** One finding per component, advisory id and package. The identity
carries no version: a release that does not fix the advisory files no duplicate,
and the deployed versions are context.

**Silence is a failure.** Each cause below is its own finding with its own
fingerprint, never "no findings":

| Cause | Meaning |
|---|---|
| `version-unresolved` | No version reported within `version_window`. |
| `version-rejected` | A version does not match `^[A-Za-z0-9][A-Za-z0-9._+-]{0,127}$` and is never run. |
| `command-failed` | `report_command` exited non-zero or could not be started. |
| `command-timed-out` | It ran past `report_timeout`. |
| `report-invalid` | Its output is not CycloneDX JSON. A document with no `vulnerabilities` key is a valid clean scan. |
| `kev-unavailable` | The KEV catalog could not be read; advisories still file, unmarked. |
| `kev-stale` | `kev_file` is older than `kev_max_age`; advisories still file, unmarked. |

**Known exploited.** An advisory listed in the CISA catalog is filed first,
carries the `known-exploited` label and a `Known exploited` entry (`yes (CISA
KEV)`), and bypasses `min_severity` and `include_unfixed`. The label can lag a
listing by the finding throttle: it is added on create and on the next body edit.

**Sensitive by default.** A `vulnerability` check is security-sensitive unless
it says `sensitivity: none`: its issue is minimal and `security`-labelled, with
every 0269 guarantee. With no `report_fields` the issue shows two fields,
`Cause` and `Known exploited`; an explicit list, `[]` included, replaces that.
On a private tracker, to see the finding itself, set
`report_fields: [Advisory, Package, Severity, Fixed in, Deployed versions]`.
`sensitivity: none` files a full issue with no `security` label and rejects the
companion keys; any other value is treated as sensitive. Flipping an existing
check to `none` leaves an existing `security` label on its issues: remove it by
hand. On any other check type `none` equals no key.

**Running it.** The command runs through the shell with the monitor's working
directory, stdin closed. On Windows it runs under `cmd.exe`, so a POSIX-shell
command needs Git-Bash. The scanner runs once per live version per run: cache
its database and keep `version_window` short. Setup of the scanner and the
per-version SBOM is in [`monitoring-runners.md`](monitoring-runners.md#scanner-and-sbom-for-the-vulnerability-check).

## Scope: a component's data store is monitored through the component, never directly

The monitor watches component misbehaviour, not metrics or infrastructure.
A component's data store sits on that boundary; this is where the line falls
(#3578, also stated in `.specfuse/rules/design-for-diagnosis.md`).

**The monitor never connects to a component's data store.** There is no SQL,
document-store or cache provider, and none will be added: the harvester holds
telemetry and broker read access only. A data-store connection would mean
holding credentials to production (often personal) data, coupling a check to a
schema that a migration can silently break, and adding one provider per engine.

**Data-store signals the component owns are in scope, and the component emits
them as telemetry:**

| Signal | Read by |
|---|---|
| Backlogs in data-store tables (rows waiting past their expected processing time) | the planned `backlog-stalled` check type (#3576) |
| Dependency failures that start after a deployment, including data-store calls | the planned `dependency-regression` check type (#3577) |
| Business-state invariants over persisted data: orphaned rows, records stuck in a state past their deadline, migration drift (the release expects migration N, the store reports M) | the existing `invariant` check |

The component computes each invariant itself and emits the result; `invariant`
queries that telemetry, never the store. This is `invariant`'s sanctioned
business-state use, not the rate-shaped use FEAT-2026-0069 ruled out.

**Data-store platform health is out of scope:** CPU and throughput-unit
consumption, storage, connections, deadlock rate, replication lag, failover. The
fix for these lives in infrastructure, not the component's repository, so a
finding has nowhere to route and autofix cannot act on it. They belong to the
platform's own infrastructure alerting, owned by whoever owns the
infrastructure.

**The test for any future request:** would the fix be a pull request on the
component? If yes, it is in scope and the component emits the signal. If the
fix is a capacity or infrastructure change, it is out of scope. `monitor-lint`
needs no rule for this: a data-store provider does not exist to be configured.

## Check targets

`component` and check `targets` are two different axes, and the schema keeps
them separate on purpose:

- **Component** is the unit of deployment and attribution — the redeploy
  boundary, the `runner`/`diagnose`/`autofix` dials, the thing whose name
  should match the role name it reports at runtime.
- **Check target** is the unit of failure-artifact enumeration — what a
  single check counts findings *per*, when one deployable produces more than
  one of the thing a check is about (a subscription, a schedule).

Those two coincide only when a deployable carries exactly one trigger. A
functions host with 3 queue subscriptions and 2 timer schedules is still
**one component** — one process, one role name — but its `dlq` check needs
per-subscription attribution and its `heartbeat` check needs per-schedule
attribution. `targets[]` is the list on a check that expresses that — required on
some check types, optional on others, and forbidden on the rest (see the matrix
below).

**Why N components per trigger is not the fix.** `cloud_RoleName` (and its
equivalent in every other telemetry backend) is reported **per process**, not
per trigger. Splitting one host into N components — one per subscription or
schedule — would not give each component a distinct role name; all N would
still report the same one. Each of those N components would then carry its
own `error-logs`/`heartbeat` check running the literal same role-name-scoped
query, producing N duplicate findings for a single exception. Worse, the
design-for-diagnosis property "a component's `monitoring.yml` `name` matches
the role name it reports" becomes unsatisfiable by construction — N names
cannot all equal one runtime identity. Keeping one component and enumerating
triggers as `targets[]` is what keeps that property satisfiable.

**Per-type matrix — is `targets` required, optional, or forbidden:**

| Check type | `targets` | Target coordinates | Notes |
|---|---|---|---|
| `dlq` | **required** | `subscription` (required), `function` (required) | `subscription` is what the harvester queries; `function` is what a human diagnoses by — a subscription name alone rarely tells an on-call engineer which handler failed. |
| `queue-stalled` | **required** | `subscription` (required), `function` (required), `stall_after` (optional, `<integer><unit>` with unit `s`/`m`/`h`/`d`, e.g. `15m`) | Same `subscription`/`function` coordinates as `dlq` — same subscription, same on-call-facing handler name. `stall_after` (how long is too long since the last message) must match `<integer><unit>` with unit `s`, `m`, `h` or `d` (e.g. `15m`, `90s`, `2h`, `1d`); the linter rejects any other value — the harvester would refuse it on its first poll. A target with no `stall_after` is skipped and recorded at runtime. Only the grammar is checked, not a range. |
| `backlog-stalled` | **required** | `name` (required), `stall_after` (required), `silent_after` (optional) | `name` is the `backlogName` the component emits. Both durations use the `<integer><unit>` grammar (unit `s`/`m`/`h`/`d`, e.g. `15m`); the linter rejects any other value. Only the grammar is checked, not a range. |
| `heartbeat` | optional | `name` (required), `cron` (optional), `dialect` (required when `cron` present), `timezone` (optional), `ingestion_lag` (optional, default `5m`), `max_consecutive_failures` (optional, default `1`; `0` turns `failing-schedule` off), `success_within` (optional, no default) | One target per schedule, so a single silent timer among several stays individually visible. A single-schedule component may omit the list. `ingestion_lag` is how long after a firing it is judged; it and `success_within` are durations (`<integer><unit>`, unit `s`/`m`/`h`/`d`), and `max_consecutive_failures` is an integer of at least 0. |
| `resource-pressure` | **required** | `namespace` (required), `name` (required), plus optional `window`, `sustain`, `memory_ratio`, `max_restarts` | `namespace` and `name` identify the workload. The four optional keys may also sit on the check; a target value wins. Malformed values are linter findings naming the key. |
| `invariant` | **forbidden** | — | `fingerprint_by` is already this check type's enumeration key; permitting `targets` too would give it two competing enumeration keys. |
| `error-logs` | **forbidden** | — | Role-name keyed and genuinely component-scoped; the validator rejects `targets` here. |
| `http-5xx` | **forbidden** | — | Same reason as `error-logs`. |
| `http-status-regression` | **forbidden** | — | Per-component, like `http-5xx`: the deployment it compares across is a component-wide event. |
| `dependency-regression` | **forbidden** | — | Same reason as `http-status-regression`; the (dependency type, target) pair a finding names comes from the telemetry, not from configuration. |
| `memory-regression` | **forbidden** | — | Per-component, like `http-status-regression`: the release it compares across is a component-wide event, and the pods come from the telemetry, not from configuration. |
| `vulnerability` | **forbidden** | — | Per-component: the live versions come from the telemetry, not from configuration. |

Where `targets` is present it must be a non-empty list of mappings, and every
entry must carry that check type's required coordinates. An empty list is a
finding — omit the key to mean "none". Coordinate *contents* are opaque, with
one exception: a `heartbeat` target's `cron` expression has its *field count*
checked against its declared `dialect` (below); its field *values* are never
parsed. An IANA timezone name is checked only for presence, never parsed, the
same way `invariant.query` is.

**`heartbeat`'s outcome findings.** Besides `silent-schedule`, a target may
yield three finding classes, judged from the optional outcome values on the
`ScheduleHeartbeat` event (the emission contract is in
`.specfuse/rules/design-for-diagnosis.md`). The values lag the job by one tick,
and an empty value means unknown.

- `failing-schedule` — fires when `consecutiveFailures` is at or above `max_consecutive_failures`.
- `stuck-tick` — fires when the last tick started, did not finish, and a later firing of the target's `cron` was due by the event's time (needs `cron`).
- `no-recent-success` — off by default; with `success_within` set, fires when `lastSucceededAt` is older than that at the event's time.

**`heartbeat`'s `dialect` field.** A `heartbeat` target that carries `cron`
must also carry `dialect`, naming which cron dialect the expression is
written in. A 5-field standard cron and a 6-field seconds-first cron are both
well-formed and mean different things, and cannot be told apart by field
count alone once a second dialect exists — inferring from arity degrades
silently the moment a new dialect arrives, which is the worst time for a
monitoring tool to start guessing. The dialect is declared, not inferred, so
a mismatch is a validation error at lint time instead of a wrong verdict at
3am.

| `dialect` value | fields | field order |
|---|---|---|
| `standard-5` | 5 | minute hour day-of-month month day-of-week |
| `seconds-first-6` | 6 | second minute hour day-of-month month day-of-week |

A `dialect` declared with no `cron` is itself a finding — a dialect for no
expression means the expression was dropped, not that the dialect means
nothing. A `heartbeat` target with only `name` stays valid and needs no
`dialect`; `cron` remains optional.

Both rules key off whether `cron` holds a **value**, not whether the key is
present, so an empty `cron: ""` beside a `dialect` reports the
*dialect-declared-without-cron* finding rather than an empty-expression one —
an empty string is read as a dropped expression, which is the same author
mistake. A whitespace-only `cron` does carry a value and is reported against
its arity instead (`'cron' expression has 0 field(s), dialect 'standard-5'
requires 5`). Field *count* is all that is checked: extra spaces between
fields, and leading or trailing whitespace, are not findings.

**`targets` is required on `dlq`.** A `dlq` check with no `targets` key is a
validator finding. This tightened in this repo's FEAT-2026-0069 gate 1: the
field was introduced permissive, every shipped surface was migrated to carry it,
and the requirement was flipped once nothing target-less remained. `dlq` is the
only check type that had a permissive window — `queue-stalled` shipped with
`targets` required from birth. Existing configs carrying a target-less `dlq`
check must add the list; the finding message names the required coordinates
inline.

`specfuse/loop/lint_monitoring.py`'s `_check_checks` and `_check_targets` are the
executable form of the matrix above.

## Example

See `.specfuse/monitoring.yml.example` for a fully-commented example that
exercises every check type across three components of different types (an
HTTP-serving component, a single-subscription message-consuming component,
and a multi-trigger functions host demonstrating `targets[]`). It is
validated by this repo's own `code` gate, so it cannot silently drift from
the schema above.
