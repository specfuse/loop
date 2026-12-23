---
class: changed
trace: FEAT-LOOP-2026-0259
---
The feature driver an agent run launches applies the same session profile: work-unit and judge dispatch carry `--permission-mode`, `--setting-sources` and `--settings` when the run set the profile environment (`SPECFUSE_SESSION_PERMISSION_MODE`, `SPECFUSE_SESSION_SETTINGS`), and the gate's own `feature_oracle` is added to the allow list so the judge can re-run it (#3816). A hand-run `specfuse run` is unchanged, and a work unit with `unsandboxed: true` keeps `--dangerously-skip-permissions`. (#3642)
