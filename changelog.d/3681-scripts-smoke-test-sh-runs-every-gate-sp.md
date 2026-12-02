---
class: fixed
trace: #3681
---
scripts/smoke-test.sh runs every gate .specfuse/verification.yml declares: each gate's command now reads /dev/null, so the tests gate no longer drains the gate list from stdin and ends the run after one gate, which had left lint, security, coverage, leak-scan, the lints and every bats gate unrun locally and in CI.
