### T02#1

- **criterion:** Red first: `tests/test_ids_confirm.py` (new) fails on HEAD.
- **oracle:** none run: the red half (the test failing before the change) was not re-run in this close
- **kind:** `narrow`
- **state:** `unverified`
- **covers:** specfuse/loop/ids.py, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, tests/test_ids_confirm.py

### T02#2

- **criterion:** `TakenTest`: one test per source. Each injects a claim for the ID in that one source and asserts
- **oracle:** python3 -m unittest -b tests.test_ids_confirm.TakenTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `d091acd248b7ee391e7d1a9b5eb47fd36e6d42fc`
- **attempt:** `1`
- **covers:** specfuse/loop/ids.py, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, tests/test_ids_confirm.py

### T02#3

- **criterion:** `FreeTest`: an ID claimed nowhere confirms free. The CLI exits 0 for it and 1 for a taken ID,
- **oracle:** python3 -m unittest -b tests.test_ids_confirm.FreeTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `d091acd248b7ee391e7d1a9b5eb47fd36e6d42fc`
- **attempt:** `1`
- **covers:** specfuse/loop/ids.py, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, tests/test_ids_confirm.py

### T02#4

- **criterion:** `DegradeTest`: a failing fetch, a missing `gh` and a gh error each give a warning and a free
- **oracle:** python3 -m unittest -b tests.test_ids_confirm.DegradeTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `d091acd248b7ee391e7d1a9b5eb47fd36e6d42fc`
- **attempt:** `1`
- **covers:** specfuse/loop/ids.py, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, tests/test_ids_confirm.py

### T02#5

- **criterion:** `SkillTest`: both skill copies are identical. Step 6 names `ids confirm`, places it before the
- **oracle:** python3 -m unittest -b tests.test_ids_confirm.SkillTest
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `d091acd248b7ee391e7d1a9b5eb47fd36e6d42fc`
- **attempt:** `1`
- **covers:** specfuse/loop/ids.py, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, tests/test_ids_confirm.py

### T02#6

- **criterion:** `python3 -m unittest tests.test_ids_confirm tests.test_ids -b` passes, and so does the skill-sync
- **oracle:** python3 -m unittest -b tests.test_ids_confirm tests.test_ids tests.test_skills_vendored_in_sync
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `d091acd248b7ee391e7d1a9b5eb47fd36e6d42fc`
- **attempt:** `1`
- **covers:** specfuse/loop/ids.py, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md, tests/test_ids_confirm.py
