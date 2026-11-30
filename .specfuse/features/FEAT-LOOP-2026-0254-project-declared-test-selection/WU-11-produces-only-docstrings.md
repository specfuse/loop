---
id: FEAT-LOOP-2026-0254/T11
type: implementation
status: done
attempts: 1
planned_cost_usd: 0.75
produces:
  - specfuse/loop/loop.py
runs_tests:
  - tests/test_declared_test_selection.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.34.0
started_at: 2026-11-30T01:49:07.650812+00:00
duration_seconds: 55.4
cost_usd: 0.169573
input_tokens: 12
output_tokens: 2829
---

# T11 — no `loop.py` docstring still says the narrow selection is `produces:` only

**Objective.** Discharge #3658: turn Definition-of-done clause 8's "no prose surface still
states that the selection is `produces:` only" green for the loop's own docstrings.

**Context.** `FEAT-LOOP-2026-0254/T11`; `FOLLOW-UPS.md` "Definition of done 8: two `loop.py`
docstrings". This unit edits two docstrings in `specfuse/loop/loop.py`; it does not create the
file.

- `verify()`'s docstring (around line 8731) says a gate runs its narrow command "when the WU's
  `produces:` selects at least one test path".
- `select_narrow_test_modules`'s docstring (around lines 7897–7901) ends with a paragraph saying
  that a unit whose `produces:` names no test path makes `resolve_narrow_command` fall back to
  the full command. Its first paragraph, about this function's own `produces:` half, is
  accurate and stays.

The true rule: the selection is the union of `produces:` and `runs_tests:` paths under
`test_roots`, changed paths under `test_roots`, the gate's `changed_path_map` and `always`; the
gate runs its full command when that union is empty or a changed path is unmapped
(`resolve_narrow_selection`). A search of `specfuse/loop/*.py` at drafting time found no other
sentence stating the `produces:`-only rule; the dispatch prompt (around line 5809) is already
correct.

**Acceptance criteria.**

1. Each of these exits 1 (no match), recorded in the RESULT's notes:
   - `grep -n "of its full one when the WU's \`produces:\` selects" specfuse/loop/loop.py`
   - `grep -n "whose \`produces:\` names no test path selects nothing here" specfuse/loop/loop.py`
2. `verify()`'s docstring states the union and the fallback (or points at
   `resolve_narrow_selection` for them); `select_narrow_test_modules`'s says it is the
   `produces:` half only and that `resolve_narrow_selection` unions the other sources.
3. Only docstrings change. This prints `same` (record it in the RESULT's notes):
   `python3 -c "import ast,subprocess;s=lambda t:[(setattr(n,'body',n.body[1:]) if n.body and isinstance(n.body[0],ast.Expr) and isinstance(getattr(n.body[0],'value',None),ast.Constant) and isinstance(n.body[0].value.value,str) else None) for n in ast.walk(t) if isinstance(n,(ast.FunctionDef,ast.AsyncFunctionDef,ast.ClassDef,ast.Module))] and ast.dump(t);a=ast.parse(subprocess.check_output(['git','show','HEAD:specfuse/loop/loop.py'],text=True));b=ast.parse(open('specfuse/loop/loop.py').read());print('same' if s(a)==s(b) else 'DIFFERENT')"`
4. `python3 -m unittest tests.test_declared_test_selection -b` passes.

Red-test exemption (`/authoring-work-units` §12): docstring-only change; AC1's greps are the
falsifiable check and match on HEAD.

**Do not touch.** Any code line of `loop.py` (AC3). Other files.

**Verification.** The narrow tier for `implementation` (`runs_tests:` narrows the `tests` gate
to one module), plus AC1's and AC3's commands. Never run the full test command or any
`tier: broad` gate yourself, and run every check in the foreground: a session that ends while
waiting on a background command reports nothing.

**Escalation triggers.** If AC3 prints `DIFFERENT` after only docstring edits, block and quote
the output; do not touch code to make it pass.
