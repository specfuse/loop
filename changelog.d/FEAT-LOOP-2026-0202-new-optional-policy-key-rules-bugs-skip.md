---
class: added
trace: FEAT-LOOP-2026-0202
---
New optional policy key `rules.bugs.skip_labels`, a list of label names (default: empty, nothing changes). An issue carrying one of them, compared ignoring case, is not advertised by the bug lane (reported as `bug #N skipped — labelled <label>`), is not picked up by triage intake, and is left out of the run summary's "newly triaged as bug and not dispatched" list. `validate_agent_policy` reports an `ERROR:` for a value that is not a list of non-empty strings. Use it for a label such as `status:resolved` that marks an issue fixed and awaiting verification. (#3447)
