---
class: fixed
trace: #3639
---
The judge evidence diff capture no longer exceeds its character cap when the cap leaves less room than the elision marker needs, or when the diff stat itself has to be truncated: the body is dropped instead of appended.
