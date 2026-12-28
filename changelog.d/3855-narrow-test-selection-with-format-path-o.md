---
class: fixed
trace: #3855
---
Narrow test selection with `format: path` or `format: class_name` no longer hands data files a unit produces under a test root (golden images, JSON fixtures) to the test runner; only test source files and directories are passed.
