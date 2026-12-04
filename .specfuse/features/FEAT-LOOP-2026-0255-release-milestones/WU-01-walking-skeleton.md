---
id: FEAT-LOOP-2026-0255/T01
type: implementation
status: done
attempts: 2
planned_cost_usd: 3.00
produces:
  - specfuse/loop/release_milestone.py
  - tests/test_release_milestone.py
duration_seconds: 122.438
cost_usd: 0.671494
input_tokens: 28
output_tokens: 17001
---

# T01 — walking skeleton: `release_milestone X.Y.Z --dry-run` lists a release's fix issues

**Objective.** Make the gate's `feature_oracle` runnable and turn Definition-of-done clause 1
green, with the `fix(...)` subject as the only candidate source. This is the tracer bullet:
stubs are allowed here only.

**Context.** `FEAT-LOOP-2026-0255/T01`; PLAN.md decisions 1–3; GATE-01.md clauses 1–4. The rules
being ported are in the generator's `scripts/tag-release-issues.py` (its module docstring states
them all); this repository's conventions for a `gh` runner are in `specfuse/monitor/issues.py`
(`runner` argument, `_default_runner` from `specfuse.loop.escalation`).

- `specfuse/loop/release_milestone.py`, stdlib only, with `main(argv=None, runner=None)`:
  parse `version` (must match `\d+\.\d+\.\d+`, else exit 2), `--dry-run`, `--from` (default
  `HEAD`), `--repo` (default: owner/repo read from `git remote get-url origin`). Find the newest
  first-parent commit whose subject matches `^chore\(release\): (?:\S+ )?v?(\d+\.\d+\.\d+)\b`
  with that version, and the newest one before it with a different version (none: exit 2).
- Walk `git log --first-parent prev..release`; skip release commits; collect `fix(...)`
  subjects' `(#N)` other than the trailing PR number. For each candidate, read the issue with
  `gh api repos/<repo>/issues/<n>` through the runner and print `would tag vX.Y.Z: #N <title>
  (<reasons>)`, then a summary line. No write call in this unit.
- `tests/test_release_milestone.py`: a temporary git repository with release commits in both
  subject shapes, and a stub runner returning canned JSON per `gh api` path and recording every
  call. One class per Definition-of-done clause: `TestDryRun` (live in this unit),
  `TestCandidates`, `TestWrites`, `TestWording`, `TestReleaseWorkflow`, each other class carrying
  `@unittest.skip("owned by FEAT-LOOP-2026-0255/Tnn")` with its owner (T02, T03, T03, T04).

**Acceptance criteria.**

1. `python3 -m unittest tests.test_release_milestone.TestDryRun -b` fails on HEAD (the module
   does not exist) and passes after.
2. `TestDryRun` asserts, from the stub runner's recorded calls and the printed output: both
   release-subject shapes are found; a `fix(scope): x (#12) (#40)` commit in range yields
   candidate #12 and not #40; a `docs(roadmap): y (#13)` commit yields nothing; every recorded
   call is a read (`gh api` with no `-X`/`--method` other than GET); exit 0.
3. `TestDryRun` asserts exit 2 with a one-line message on stderr for: version `1.2`, no release
   commit for the version, no previous release commit; and
   `python3 -m unittest tests.test_release_milestone -b` passes with the other classes skipped.

**Do not touch.** The driver, `scripts/bump_version.py`, `.specfuse/release.yml`
(T04), `.github/workflows/` (T04), skills (T05). The other classes' bodies beyond their skip
decorators.

**Verification.** The narrow tier for `implementation`
(`specfuse run --show-narrow FEAT-LOOP-2026-0255/T01` prints it).

**Escalation triggers.** If the release-range rule cannot be expressed without reading
CHANGELOG.md (the generator's `check-release-changelog.py` does), block and name what is
missing rather than importing that script's changelog logic.
