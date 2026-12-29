---
class: added
trace: FEAT-LOOP-2026-0264
---
New command `python3 -m specfuse.loop.rearm <WU-ID> --reason "<text>"` re-arms a blocked work unit in one frontmatter write: status `pending`, `attempts: 0`, `re_arm_count` incremented, one `re_arm_history` entry with the reason verbatim (multi-line reasons round-trip), a close's `verdict:` removed, an `awaiting_review` gate reopened, then the feature lint and the resume command. Refuses an empty reason, a `type: human` unit, a status outside `blocked_human` (any non-human type) or `done` (close and close-intermediate), and a spinning-escalated unit without `--reproduced` or `--override`. Flags: `--feature`, `--dry-run`, `--answer-ref`, `--unsandboxed --rationale`. `/unblock-wu` now runs this command instead of describing the hand edit. (#3837)
