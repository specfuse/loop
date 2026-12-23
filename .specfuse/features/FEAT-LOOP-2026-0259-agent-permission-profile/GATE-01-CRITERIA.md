### T01#1

- **criterion:** Red, then green: `tests/test_session_profile.py` (new, classes `SessionArgvTest`,
- **oracle:** python3 -m unittest tests.test_session_profile -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, specfuse/agent/invoke.py, specfuse/agent/run.py, tests/test_session_profile.py

### T01#2

- **criterion:** `SessionArgvTest`: with both variables set, `session_argv` returns the six elements in order
- **oracle:** python3 -m unittest tests.test_session_profile -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, specfuse/agent/invoke.py, specfuse/agent/run.py, tests/test_session_profile.py

### T01#3

- **criterion:** `RunCarriesProfileTest` and `OutsideRunUnchangedTest` (clause 1): a `run_agent` call whose
- **oracle:** python3 -m unittest tests.test_session_profile -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, specfuse/agent/invoke.py, specfuse/agent/run.py, tests/test_session_profile.py

### T02#1

- **criterion:** Red, then green: `tests/test_session_profile_content.py` (new, classes `DefaultProfileTest`,
- **oracle:** python3 -m unittest tests.test_session_profile_content -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, .specfuse/agent-settings.json.example, specfuse/loop/data/agent-settings.json.example, scripts/sync-scaffold.sh, tests/test_session_profile_content.py

### T02#2

- **criterion:** `DefaultProfileTest` and `ProjectProfileTest` (clause 2): with no project file the allow list
- **oracle:** python3 -m unittest tests.test_session_profile_content -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, .specfuse/agent-settings.json.example, specfuse/loop/data/agent-settings.json.example, scripts/sync-scaffold.sh, tests/test_session_profile_content.py

### T02#3

- **criterion:** `MalformedProfileTest` and `PackagedCopyTest` (clause 2): invalid JSON, and `"allow": "Read"`,
- **oracle:** python3 -m unittest tests.test_session_profile_content -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, .specfuse/agent-settings.json.example, specfuse/loop/data/agent-settings.json.example, scripts/sync-scaffold.sh, tests/test_session_profile_content.py

### T03#1

- **criterion:** Red, then green: `tests/test_session_profile_policy.py` (new, classes `ResolvePermissionTest`,
- **oracle:** python3 -m unittest tests.test_session_profile_policy -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/agent_policy.py, specfuse/loop/session_profile.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, tests/test_session_profile_policy.py

### T03#2

- **criterion:** `ResolvePermissionTest` and `ValidationTest` (clause 3): absent block, bypass with rationale,
- **oracle:** python3 -m unittest tests.test_session_profile_policy -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/agent_policy.py, specfuse/loop/session_profile.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, tests/test_session_profile_policy.py

### T03#3

- **criterion:** `RunReportsModeTest` (clause 3): with a valid bypass, session argvs carry `--permission-mode
- **oracle:** python3 -m unittest tests.test_session_profile_policy -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/agent_policy.py, specfuse/loop/session_profile.py, specfuse/agent/run.py, .specfuse/agent-policy.yml.example, tests/test_session_profile_policy.py

### T04#1

- **criterion:** Red, then green: `tests/test_session_profile_denials.py` (new, classes `DenialLabelTest`,
- **oracle:** python3 -m unittest tests.test_session_profile_denials -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, specfuse/agent/invoke.py, specfuse/loop/loop.py, specfuse/agent/run.py, tests/test_session_profile_denials.py

### T04#2

- **criterion:** `DenialLabelTest` and `ParsersCarryDenialsTest` (clause 4): `Bash` with `curl -s https://x`
- **oracle:** python3 -m unittest tests.test_session_profile_denials -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, specfuse/agent/invoke.py, specfuse/loop/loop.py, specfuse/agent/run.py, tests/test_session_profile_denials.py

### T04#3

- **criterion:** `SummaryListsDenialsTest` (clause 4): a run whose stub sessions deny `curl` twice and one
- **oracle:** python3 -m unittest tests.test_session_profile_denials -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/session_profile.py, specfuse/agent/invoke.py, specfuse/loop/loop.py, specfuse/agent/run.py, tests/test_session_profile_denials.py

### T05#1

- **criterion:** Red, then green: `tests/test_merge_posture.py` (new, classes `PostureReadTest`,
- **oracle:** python3 -m unittest tests.test_merge_posture -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/agent/merge_posture.py, specfuse/agent/run.py, tests/test_merge_posture.py

### T05#2

- **criterion:** `PostureReadTest` (clause 5), with a stub runner: protection with
- **oracle:** python3 -m unittest tests.test_merge_posture -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/agent/merge_posture.py, specfuse/agent/run.py, tests/test_merge_posture.py

### T05#3

- **criterion:** `RunReportsPostureTest` (clause 5): automerge off with `not_enforced` puts the warning in the
- **oracle:** python3 -m unittest tests.test_merge_posture -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/agent/merge_posture.py, specfuse/agent/run.py, tests/test_merge_posture.py

### T06#1

- **criterion:** Red, then green: `tests/test_session_profile_driver.py` (new, classes `DispatchArgvTest`,
- **oracle:** python3 -m unittest tests.test_session_profile_driver -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_session_profile_driver.py

### T06#2

- **criterion:** `DispatchArgvTest`, `JudgeArgvTest` and `UnsandboxedUnitTest` (clause 6): with the variables
- **oracle:** python3 -m unittest tests.test_session_profile_driver -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_session_profile_driver.py

### T06#3

- **criterion:** `DriverInvokeEnvTest` and `DenialsReachEventsTest` (clause 6): the runner `driver_invoke`
- **oracle:** python3 -m unittest tests.test_session_profile_driver -b
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** specfuse/loop/loop.py, tests/test_session_profile_driver.py

### T07#1

- **criterion:** Red, then green: `tests/test_session_profile_docs.py` (new) fails on HEAD before the docs and
- **oracle:** python3 -m unittest tests.test_session_profile_docs -b (passing half only; the pre-change failure was not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `ac6d9464`
- **attempt:** `1`
- **covers:** docs/lifecycles.md, specfuse/loop/data/docs/lifecycles.md, tests/test_session_profile_docs.py
