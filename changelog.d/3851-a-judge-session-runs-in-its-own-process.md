---
class: fixed
trace: #3851
---
A judge session runs in its own process group, and a judge timeout kills the whole group, so a test suite the judge started no longer keeps running after the session is gone.
