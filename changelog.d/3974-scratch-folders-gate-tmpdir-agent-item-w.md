---
class: fixed
trace: #3974
---
Scratch folders (gate TMPDIR, agent item worktrees, red-on-base checkouts) moved from under the git directory to a short private /tmp/sf-<hash>/ root, so Unix sockets fit and Vite and Vitest no longer ignore item worktrees (#3961).
