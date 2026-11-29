---
class: added
trace: FEAT-LOOP-2026-0254
---
A gate's `narrow_selection.changed_path_map` maps changed paths to the tests they call for, and a changed path that matches no key and does not select itself makes the gate run its full command. Known limit: verification.yml currently accepts only plain-name keys (letters, digits, underscore, hyphen), so a key containing a slash, dot or glob makes the file fail to load, including the keys in the shipped commented example.
