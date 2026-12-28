---
class: fixed
trace: #3899
---
The terminal judge-editing stop no longer counts a produces_driver_helper declaration as a judge-surface edit, and its suggested judge_edit_acknowledged.paths list holds file paths only. A helper is a symbol: the gate's diff already stops on the file that defines it when that file is a judge path (loop.py is one), so the declaration only added a false stop when the symbol lived elsewhere, and put the field name produces_driver_helper into the paths list. An existing acknowledgement that lists produces_driver_helper still validates; the entry is simply no longer needed.
