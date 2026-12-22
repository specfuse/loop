### T01#1

- **criterion:** Red first: `tests/test_bug_lane_skip_fixed.py` (new) fails on HEAD. Classes:
- **state:** `unverified`
- **covers:** specfuse/agent/providers/bugs.py, tests/test_bug_lane_skip_fixed.py

### T01#2

- **criterion:** `MergedFixEscalatesTest`: a timeline with `triage:bug` labelled on 2026-11-01 and a merged
- **state:** `unverified`
- **covers:** specfuse/agent/providers/bugs.py, tests/test_bug_lane_skip_fixed.py

### T01#3

- **criterion:** `NotAFixTest`: each of — an open PR, a closed-unmerged PR, an issue (no `pull_request`), a PR
- **state:** `unverified`
- **covers:** specfuse/agent/providers/bugs.py, tests/test_bug_lane_skip_fixed.py

### T01#4

- **criterion:** `TimelineUnreadableTest` and `TimelineCachedTest`: a failing timeline call dispatches the session
- **state:** `unverified`
- **covers:** specfuse/agent/providers/bugs.py, tests/test_bug_lane_skip_fixed.py

### T01#5

- **criterion:** `python3 -m unittest tests.test_bug_lane_skip_fixed -b` passes, and so do, by name:
- **state:** `unverified`
- **covers:** specfuse/agent/providers/bugs.py, tests/test_bug_lane_skip_fixed.py

### T02#1

- **criterion:** Red first: `tests/test_bug_lane_skip_labels.py` (new) fails on HEAD. Classes:
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, specfuse/agent/providers/bugs.py, specfuse/agent/providers/triage.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, docs/lifecycles.md, tests/test_bug_lane_skip_labels.py

### T02#2

- **criterion:** `SkipLabelsValidationTest`: `["status:resolved"]` and an absent key yield no finding; `"x"`,
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, specfuse/agent/providers/bugs.py, specfuse/agent/providers/triage.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, docs/lifecycles.md, tests/test_bug_lane_skip_labels.py

### T02#3

- **criterion:** `TriageIntakeSkipTest` and `SummarySkipTest`: an untriaged issue carrying a skip label gets no
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, specfuse/agent/providers/bugs.py, specfuse/agent/providers/triage.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, docs/lifecycles.md, tests/test_bug_lane_skip_labels.py

### T02#4

- **criterion:** `DocsTest`: the example file mentions `skip_labels` and `docs/lifecycles.md` mentions
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, specfuse/agent/providers/bugs.py, specfuse/agent/providers/triage.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, docs/lifecycles.md, tests/test_bug_lane_skip_labels.py

### T02#5

- **criterion:** `python3 -m unittest tests.test_bug_lane_skip_labels tests.test_bug_lane_skip_fixed -b`
- **state:** `unverified`
- **covers:** specfuse/loop/agent_policy.py, specfuse/agent/providers/bugs.py, specfuse/agent/providers/triage.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, docs/lifecycles.md, tests/test_bug_lane_skip_labels.py
