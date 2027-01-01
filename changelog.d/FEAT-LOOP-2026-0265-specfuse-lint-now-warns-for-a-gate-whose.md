---
class: added
trace: FEAT-LOOP-2026-0265
---
`specfuse lint` now warns, for a gate whose `feature_oracle` names a file that a later unit produces, which units would face the oracle without it and how to fix it (#3839). `specfuse lint --arming` turns each definite finding into an `ERROR:` and exits 1 (probable findings stay WARN), and a definite finding on a `plan-next`-drafted gate now withholds the `auto` arm.
