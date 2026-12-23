---
class: changed
trace: FEAT-LOOP-2026-0261
---
The terminal judge now takes the driver's passing `feature_oracle` run as evidence, instead of re-running the oracle, when the gate declares `oracle_env: macos_local` or `linux_docker`, the close attempt's `feature_oracle` exited 0, and the working tree (HEAD plus uncommitted changes outside `.specfuse/`) is unchanged between that run and the judge dispatch. The judge's prompt then carries the command, exit code, environment and tree key, and the judge lists the criteria it settled that way on a `settled_by_driver_record:` line of its result block. In every other case (no `oracle_env`, another environment, a failed run, a changed tree) the prompt is unchanged. Lets a gate whose oracle needs a live local stack pass a judged close without `judge_disabled`. (#3768)
