---
class: added
trace: FEAT-LOOP-2026-0261
---
New optional gate key `oracle_env` in `GATE-NN.md` frontmatter, beside `feature_oracle`: a non-empty string naming where the gate's oracle runs (`macos_local`, `linux_docker`, `github_actions_ci`). Absent changes nothing. Only `macos_local` and `linux_docker` make the terminal judge take the driver's own run of the oracle as evidence (see the next entry); `GATE.template.md` and `docs/methodology.md` document it. (#3768)
