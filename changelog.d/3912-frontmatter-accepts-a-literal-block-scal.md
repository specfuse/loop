---
class: fixed
trace: #3912
---
Frontmatter accepts a literal block scalar (`key: |`, `|-`, `|+`) as a mapping value, so multi-line operator evidence recorded by `/unblock-wu --done` round-trips exactly instead of being flattened.
