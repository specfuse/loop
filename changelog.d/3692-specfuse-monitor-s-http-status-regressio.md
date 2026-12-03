---
class: changed
trace: #3692
---
specfuse monitor's http-status-regression and dependency-regression checks file one finding per pattern instead of one per release: the signature drops the deployment version (code for http-status; type, target and top code for dependency), the newest regressing deployment is the one reported, and each deployment is evaluated once, in the cycle its after-window ends, instead of every cycle for the 7-day lookback. Existing per-version issues no longer match, so each pattern opens one fresh issue after the upgrade.
