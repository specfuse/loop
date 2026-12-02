---
class: fixed
trace: #3674
---
The parallel-dispatch oracle's stub sessions wait for a batch to gather before counting, so its concurrency assertions no longer race on slow CI runners.
