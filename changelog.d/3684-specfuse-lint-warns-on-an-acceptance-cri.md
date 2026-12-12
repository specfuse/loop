---
class: added
trace: #3684
---
specfuse lint warns on an acceptance criterion of a not-yet-done unit that cites the RESULT block as its evidence ('listed in the RESULT', 'RESULT notes'): a passing attempt's RESULT is not retained, so the close and the judge cannot check it. The warning points at a committed evidence file in produces: instead.
