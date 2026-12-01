---
id: FEAT-LOOP-2026-0254/T12
type: implementation
status: done
attempts: 1
planned_cost_usd: 0.25
produces:
  - tests/test_tiered_verification_e2e.py
runs_tests:
  - tests/test_tiered_verification_e2e.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-30T02:33:33.113882+00:00
duration_seconds: 52.887
cost_usd: 0.171093
input_tokens: 16
output_tokens: 2705
---

# T12 — the tiered-verification test's docstring no longer says the selection is `produces:` only

**Objective.** Discharge #3659 under decision 9b: correct one stale sentence in an existing
test's module docstring, changing no code line.

**Context.** `FEAT-LOOP-2026-0254/T12`; `FOLLOW-UPS.md` "Definition of done 8: a test module
docstring"; decision 9b in `PLAN.md`. This unit edits `tests/test_tiered_verification_e2e.py`;
it does not create it. Its module docstring (around lines 12–16) says a gate may declare
`narrow_command` "to run a cheaper command scoped to the dispatched unit's own declared test
paths (its `produces:` entries under `tests/`) per attempt". Since this feature, the selection
is the union of `produces:` and `runs_tests:` paths under `test_roots`, changed paths under
`test_roots`, the gate's `changed_path_map` and `always`; the full `command` runs when that
union is empty or a changed path is unmapped.

**Acceptance criteria.**

1. `grep -n "its \`produces:\` entries under" tests/test_tiered_verification_e2e.py` exits 1
   (record it in the RESULT's notes), and the docstring's sentence names the union (or says
   only "the unit's selected tests", pointing at `specfuse run --show-narrow <WU-ID>`).
2. Only the module docstring changes. This prints `same` (record it in the RESULT's notes):
   `python3 -c "import ast,subprocess;f='tests/test_tiered_verification_e2e.py';s=lambda t:[(setattr(n,'body',n.body[1:]) if n.body and isinstance(n.body[0],ast.Expr) and isinstance(getattr(n.body[0],'value',None),ast.Constant) and isinstance(n.body[0].value.value,str) else None) for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Module))] and ast.dump(t);a=ast.parse(subprocess.check_output(['git','show','HEAD:'+f],text=True));b=ast.parse(open(f).read());print('same' if s(a)==s(b) else 'DIFFERENT')"`
3. `python3 -m unittest tests.test_tiered_verification_e2e -b` passes.

Red-test exemption (`/authoring-work-units` §12): docstring-only change; AC1's grep is the
falsifiable check and matches on HEAD.

**Do not touch.** Any code line of the test file (AC2). Other files.

**Verification.** The narrow tier for `implementation` (`runs_tests:` narrows the `tests` gate
to this one module), plus AC1's and AC2's commands. Never run the full test command or any
`tier: broad` gate yourself, and run every check in the foreground: a session that ends while
waiting on a background command reports nothing.

**Escalation triggers.** If AC2 prints `DIFFERENT` after a docstring-only edit, block and quote
the output; do not touch code to make it pass.
