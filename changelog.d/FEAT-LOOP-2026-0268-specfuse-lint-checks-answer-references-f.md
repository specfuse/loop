---
class: changed
trace: FEAT-LOOP-2026-0268
---
`specfuse lint` checks answer references, for `INIT-` features only (PLAN.md `feature_id` starting `INIT-`); a feature on the previous scaffold lints as before. A human-only field with text and no `answer_ref` is a `WARN:` line. An error is reported for: a reference that does not match the pattern, one the orchestrator reports as unknown (`specfuse pm answer show --ref <ref> --json --state-root $SPECFUSE_ORCH_STATE` exits 2), a `needs_human` reference whose `answer.text` is not byte-equal to the field, and a `standing` reference that fails its conditions (scope `re-arm-non-code-failure`, recorded at or before the re-arm, not revoked before it, and the unit's last attempt `could_not_run` with class `sandbox` or `environment`). When `SPECFUSE_ORCH_STATE` is unset, `specfuse` is not on PATH, or the command exits other than 0 or 2, resolution is skipped with one `NOTE:` line. (#3869)
