---
class: fixed
trace: #3731
---
The bug lane's rules.bugs.max_diff_lines cap counts production lines only: lines in files under rules.bugs.test_paths no longer count, so a red-test-first fix is not declined diff_too_large for the test the lane asks for. The decline evidence names both figures.
