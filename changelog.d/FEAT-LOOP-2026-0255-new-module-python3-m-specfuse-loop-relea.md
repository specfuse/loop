---
class: added
trace: FEAT-LOOP-2026-0255
---
New module `python3 -m specfuse.loop.release_milestone X.Y.Z` (with `--dry-run`, `--from`, `--repo`) puts the issues a release shipped on its `vX.Y.Z` milestone, comments the release link on each, closes the milestone and keeps a next one open. Exit 0, 1 (a GitHub call failed) or 2 (usage or setup).
