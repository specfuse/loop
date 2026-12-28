---
class: added
trace: FEAT-LOOP-2026-0269
---
A monitoring check can set `sensitivity: security` (#3920), with the companion keys `report_fields`, `allow_diagnosis` and `allow_public_repo`, all linted. Its finding files a minimal issue — component, check type and position, fingerprint and target, plus only the context entries `report_fields` names, never the observed rows, failure class, signature or instances — carrying a `security` label that must be creatable for the finding to be filed. Autofix, the bug lane and automatic diagnosis never act on it (a `rediagnose` label gets one explaining comment) unless `allow_diagnosis: true`, and the monitor refuses to file it into a public or unreadable-visibility repository unless `allow_public_repo: true`; each refusal is reported. A check without the key behaves as before.
