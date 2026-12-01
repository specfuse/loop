---
class: fixed
trace: #3656
---
specfuse monitor run files a finding for a component whose name is longer than 40 characters: its component: label is shortened with a hash suffix to fit GitHub's 50-character limit, and a label that cannot be created is left off instead of failing the filing and holding back the environment's watermark.
