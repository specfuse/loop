### T01#1

- **criterion:** Red, then green: `tests/test_judge_driver_oracle.py` (new; classes `RecordInPromptTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/judge.py, specfuse/loop/loop.py, tests/test_judge_driver_oracle.py

### T01#2

- **criterion:** `RecordInPromptTest` and `NoRecordPromptUnchangedTest` (clauses 1, 2): a bundle with a record
- **state:** `unverified`
- **covers:** specfuse/loop/judge.py, specfuse/loop/loop.py, tests/test_judge_driver_oracle.py

### T01#3

- **criterion:** `JudgeCloseCarriesRecordTest` (clause 1): `judge_close` on a fixture feature whose gate says
- **state:** `unverified`
- **covers:** specfuse/loop/judge.py, specfuse/loop/loop.py, tests/test_judge_driver_oracle.py

### T02#1

- **criterion:** Red, then green: `tests/test_judge_driver_oracle_conditions.py` (new; classes
- **state:** `unverified`
- **covers:** specfuse/loop/judge.py, specfuse/loop/loop.py, tests/test_judge_driver_oracle_conditions.py

### T02#2

- **criterion:** `DecideTest` and `TreeKeyTest` (clauses 1, 2): each reason above, and the trusted case, from a
- **state:** `unverified`
- **covers:** specfuse/loop/judge.py, specfuse/loop/loop.py, tests/test_judge_driver_oracle_conditions.py

### T02#3

- **criterion:** `PromptUnchangedWhenUntrustedTest` and `VerdictUnchangedTest` (clauses 2, 3): for each
- **state:** `unverified`
- **covers:** specfuse/loop/judge.py, specfuse/loop/loop.py, tests/test_judge_driver_oracle_conditions.py

### T03#1

- **criterion:** Red, then green: `tests/test_judge_driver_oracle_event.py` (new; classes
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_judge_driver_oracle_event.py

### T03#2

- **criterion:** `TrustedPayloadTest` and `UntrustedPayloadTest` (clause 4): a trusted close whose stub judge
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_judge_driver_oracle_event.py

### T03#3

- **criterion:** `EarlyReturnUnchangedTest` (clause 4): with `judge_disabled: true`, and with no resolvable
- **state:** `unverified`
- **covers:** specfuse/loop/loop.py, tests/test_judge_driver_oracle_event.py

### T04#1

- **criterion:** Red, then green: `tests/test_gate_oracle_env_lint.py` (new; classes `OracleEnvTypeTest`,
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, .specfuse/templates/GATE.template.md, specfuse/loop/data/templates/GATE.template.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_gate_oracle_env_lint.py

### T04#2

- **criterion:** `OracleEnvTypeTest` and `LiveOracleWarnTest` (clause 5): `oracle_env: macos_local` and
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, .specfuse/templates/GATE.template.md, specfuse/loop/data/templates/GATE.template.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_gate_oracle_env_lint.py

### T04#3

- **criterion:** `DocsTest` (clause 5): both template copies carry `oracle_env` and are byte-identical; both
- **state:** `unverified`
- **covers:** specfuse/loop/lint_plan.py, .specfuse/templates/GATE.template.md, specfuse/loop/data/templates/GATE.template.md, docs/methodology.md, specfuse/loop/data/docs/methodology.md, tests/test_gate_oracle_env_lint.py
