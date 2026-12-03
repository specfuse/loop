---
class: fixed
trace: #3694
---
A feature with initiative: in its PLAN.md frontmatter has no component roadmap row by design: its terminal close skips the roadmap row flip and auto-archive with one line saying so, and the post-pass invariant checks only the terminal gate, so a passing close of an initiative-adopted feature no longer fails roadmap_row_not_done.
