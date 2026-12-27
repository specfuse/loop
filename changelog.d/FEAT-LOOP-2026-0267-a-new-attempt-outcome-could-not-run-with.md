---
class: added
trace: FEAT-LOOP-2026-0267
---
A new attempt outcome, `could_not_run`, with two failure classes: `sandbox` (the session's sandbox refused an operation the gate needs) and `environment` (something outside the code was unreachable). It is emitted when a verification gate fails and its output matches an environment marker; the `attempt_outcome` event carries `gate`, `command`, `marker` and a one-line `output`. The built-in marker catalogue covers `listen EPERM`, `bind`/`mkdir`/`mktemp` with `Operation not permitted` or `EACCES` (`sandbox`), and a refused connection to `localhost`/`127.0.0.1`/`::1`, `ECONNREFUSED` and `Cannot connect to the Docker daemon` (`environment`). A passing gate is never reclassified. (#3870)
