---
class: changed
trace: #3673
---
In an unpinned run, a parallel batch member whose session edits a driver module it does not declare in produces: is refused (attempt_outcome undeclared_driver_edit): its squash is rolled back with its work kept at refs/specfuse/attempts/<WU-ID>/1, the rest of the batch is judged by unchanged modules, the run halts before the next dispatch, and later runs keep the unit out of any batch so its retry is serial. Pinned and serial runs are unchanged.
