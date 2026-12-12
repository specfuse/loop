---
class: fixed
trace: #3651
---
The terminal judge-editing stop reads the gate's own diff (gate entry to HEAD) as well as the units' produces: lists, so a unit that edits a judge-surface file it did not declare (a rule, a template, a judge module) now halts the close and must be named in judge_edit_acknowledged.paths, instead of closing unreviewed.
