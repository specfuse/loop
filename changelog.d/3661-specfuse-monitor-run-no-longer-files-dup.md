---
class: fixed
trace: #3661
---
specfuse monitor run no longer files duplicate finding issues when gh issue list fails: the lookup raises FindingListingError carrying gh's stderr, the filing is skipped and the window retried, and when duplicates already exist an open issue, then the oldest, is the one a fingerprint resolves to.
