---
id: FEAT-LOOP-2026-0255/T04
type: implementation
status: done
attempts: 1
planned_cost_usd: 1.50
produces:
  - .github/workflows/release.yml
  - .specfuse/release.yml
  - tests/test_release_milestone.py
model: sonnet
effort: medium
gate_set: code
driver_version: 0.35.0
started_at: 2026-12-03T13:57:03.104710+00:00
duration_seconds: 67.399
cost_usd: 0.291624
input_tokens: 16
output_tokens: 5637
---

# T04 — the release workflow tags the milestone; this repository's wording

**Objective.** Turn Definition-of-done clause 5 green, and give this repository its
`release_name` and `release_url` (clause 4's repository values).

**Context.** `FEAT-LOOP-2026-0255/T04`; PLAN.md decisions 4 and 6; GATE-01.md clauses 4–5.
`.github/workflows/release.yml` runs on `v*` tags: `build-test`, then `publish` (PyPI), then
`notify-marketplace`. Its "Tag/version agreement check" step shows how the job reads the tag's
version.

- Add a job `tag-milestone`: `needs: publish`, the same `if:` as `publish`, `runs-on:
  ubuntu-latest`, `permissions: { contents: read, issues: write, pull-requests: read }`,
  `actions/checkout` with `fetch-depth: 0`, Python set up as in `build-test`, `GH_TOKEN: ${{
  github.token }}`, and one step running `python3 -m specfuse.loop.release_milestone
  "${GITHUB_REF_NAME#v}"`. A comment above it says the release is already published when it
  runs and a re-run is safe.
- `.specfuse/release.yml`: add `release_name: specfuse-loop` and
  `release_url: https://pypi.org/project/specfuse-loop/{version}/`, with a comment naming
  `specfuse.loop.release_milestone` as their reader.
- Remove the `TestReleaseWorkflow` skip.

**Acceptance criteria.**

1. `python3 -m unittest tests.test_release_milestone.TestReleaseWorkflow -b` fails on HEAD and
   passes after.
2. `TestReleaseWorkflow` parses `.github/workflows/release.yml` with
   `specfuse.loop._miniyaml` (or reads it as text where the parser cannot) and asserts the
   `tag-milestone` job needs `publish`, grants `issues: write`, checks out with
   `fetch-depth: 0`, and runs `specfuse.loop.release_milestone` with the tag's version.
3. `TestReleaseWorkflow` asserts this repository's `.specfuse/release.yml` yields
   `release_name == "specfuse-loop"` and a `release_url` that renders to
   `https://pypi.org/project/specfuse-loop/0.36.0/` for version `0.36.0`, and that
   `python3 scripts/bump_version.py --help` still exits 0.
4. `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b`
   passes.

**Do not touch.** The `build-test`, `publish` and `notify-marketplace` jobs' existing steps.
`specfuse/loop/release_milestone.py` beyond what AC3 needs. The driver, skills.

**Verification.** The narrow tier for `implementation`, plus AC4's command.

**Escalation triggers.** If a workflow change trips a guard that treats `.github/workflows/` as
never-touch, block and name the guard: the job is the feature's delivery path, not an
incidental edit.
