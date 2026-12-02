---
name: adopt-regen
description: "Audit a regen in a component repo that receives Specfuse-generated code, before adopting it: find the regen (uncommitted local tree or an open PR), run the component's structural contract, review the rest against its expectations doc, describe the change in plain English, build and test through .specfuse/verification.yml, assign every finding an owner, plan the hand-written work from the pinned generator's release notes, and file generator-owned defects in the generator repo. Use when a generator update or a spec change has been regenerated into this repo and you must decide whether to adopt it; `land` then absorbs it in one PR on explicit approval, `verify` re-checks resolved generator issues."
---

<!--
Copyright 2026 Specfuse Contributors
Licensed under the Apache License, Version 2.0. See LICENSE.
-->

# Adopt a regen (component repo)

*Enforces: .specfuse/authoring/docs/component-repos.md §5–§7; for C#, .specfuse/authoring/docs/csharp-component-guide.md §6 and §9 (both in the spec repo)*

Run this in a **component repo**: a repo that receives generated code from a spec repo's `generate.sh`. It answers one question, "can this repo adopt this regen, and what will it cost?", and produces the evidence for the answer.

**Arguments:** `$ARGUMENTS`

- `$0`, the command:
  - `check` (default): audit the regen. Never commits, branches or pushes.
  - `land`: absorb an audited regen in one PR. Only after `check` and the user's explicit go-ahead.
  - `verify`: re-check generator issues marked resolved against a fresh regen.
- `--scope <glob>`: narrow Steps 3 and 6 to part of the generated tree (for C#, `HelloOrders.Domain/gen-src/*`). Step 5's contract always runs over the whole tree.
- `--expect "<sentence>"` (repeatable): what the regen was supposed to do. Asked for in Step 1 when missing.

**The one rule that holds throughout:** never edit a generated file to make the audit pass. A defect in generated code is a generator issue (Step 10), a spec issue, or, when it cannot wait, a tracked temporary patch the user approves (`csharp-component-guide.md` §9.1).

## How to write the output

Everything this skill prints is read by a person deciding whether to adopt a regen, so `.specfuse/rules/human-output.md` governs the language and the length when the repo carries the loop's rules: the verdict first, the derivation on request, and plain words over identifiers. The two halts, "adopt or not" at the end of `check` and the go-ahead `land` waits for, are framed as `.specfuse/rules/operator-escalation.md` says: what was found, what it needs from the person, and the options, not which check fired.

## GitHub API access

Use `curl` against the GitHub REST API rather than `gh`: in a sandboxed Claude Code session `gh` can fail on TLS verification. Resolve once:

```bash
GH_TOKEN="${GH_TOKEN:-$(gh auth token 2>/dev/null || echo '')}"
GENERATOR_REPO="${GENERATOR_REPO:-}"      # <owner>/<repo>; needed only to file or verify generator issues
H=(-H "Authorization: Bearer $GH_TOKEN" -H "Accept: application/vnd.github+json")
```

## Step 0 — Orient

Collect these once. Say which ones you could not determine; never guess a version.

| Fact | How |
|---|---|
| **Language** | `*.csproj` / `*.sln` → C#; `pubspec.yaml` → Dart; `pyproject.toml` → Python; `package.json` with generated `src/` → TypeScript. A repo can hold more than one; audit each language's tree separately. |
| **Generated tree** | C#: `*/gen-src/`. Other languages: the destination paths in the spec repo's project file, and the `<Group>.generated-paths.json` manifests the generator writes beside them. |
| **Spec repo** | The sibling checkout holding `.specfuse/authoring/`, whose `*-project.json` has a group whose `destination` resolves into this repo. Ask if there is more than one candidate. |
| **New generator version** | The jar that produced this regen. In order: the `Running generator: specfuse-generator-<X>.jar` line of the generate run, if the user has it; the spec repo's `.specfuse/generator.lock` (a project pin overrides the kit's); otherwise the kit version in the spec repo's `.specfuse/authoring/VERSION`, mapped to a generator version through the "Pinned by kit `vN`" line of `.specfuse/authoring/docs/generator-releases.md`. |
| **Previous generator version** | The version this repo's default branch was generated with: `git log origin/HEAD -1 --format='%(trailers:key=Generator-Version,valueonly)' --grep 'Generator-Version:'` (written by `land`, Step 13). If absent, ask the user. |
| **Contract** | `gen-contract.yml` + `scripts/check-gen-contract.sh` at the repo root, and `docs/generated-code-expectations.md`. The kit ships a starter for C# at `.specfuse/authoring/templates/component-contract/csharp/` in the spec repo. Other languages have none yet. |
| **Gates** | The `code:` gate set in `.specfuse/verification.yml`. |

Then set the shell variables the steps below use:

```bash
SPEC=../<spec-repo>                 # the spec repo checkout
GEN_GLOB='*/gen-src/*'              # C#; for other languages, the generated paths from the manifests
GEN_REGEX='/gen-src/'               # the same, as a regex over PR file names
COMMENT_RE='///|//|\*|/\*|\*/'      # see the table in Step 3
```

The kit documents cited below (`component-repos.md`, `csharp-component-guide.md`, `generator-releases.md`) are in the spec repo at `$SPEC/.specfuse/authoring/docs/`, refreshed on every `specfuse authoring upgrade`.

A repo with no contract and no `code:` gates can still be audited, but say plainly in the report that the structural step and the build gate were improvised, and recommend seeding the contract.

## Step 1 — Find the regen, pick a mode

Check the working tree **first**. The usual case is a local regen run to vet a generator change or a spec change before anything is committed, so there is often no PR at all.

```bash
git status --porcelain -- "$GEN_GLOB" | head -20
echo "uncommitted generated files: $(git status --porcelain -- "$GEN_GLOB" | wc -l)"
git log --oneline origin/HEAD..HEAD -- "$GEN_GLOB" | head     # committed, not pushed
```

Any output means `MODE=local`. Otherwise look for an open PR that touches the generated tree. Filter on the files, never on a branch prefix: regen PRs arrive on any branch name.

```bash
REPO=$(git remote get-url origin | sed -E 's#.*github.com[:/]##; s#\.git$##')
for N in $(curl -s "${H[@]}" "https://api.github.com/repos/$REPO/pulls?state=open&per_page=50" | jq -r '.[].number'); do
  HIT=$(curl -s "${H[@]}" "https://api.github.com/repos/$REPO/pulls/$N/files?per_page=100" \
        | jq --arg g "$GEN_REGEX" '[.[] | select(.filename | test($g))] | length')
  [ "$HIT" -gt 0 ] && echo "PR #$N touches generated files"
done
```

`MODE=pr` if one qualifies; ask which if several. If neither exists, report "No local regen and no regen PR" and stop.

**Ask what is being validated** unless `--expect` was given: a generator PR or release, a spec change, or a pin bump. Record it as one or more `--expect` sentences ("every response omits members the schema does not declare", "no code outside doc comments changed"). A review with no stated expectation degrades into confirming that the code compiles, which Step 8 answers anyway.

## Step 2 — Prepare the tree

- **`MODE=local`: touch nothing.** The uncommitted generated files are the subject of the audit. No `git checkout -- .`, `git stash`, `git clean` or branch switch. Changes outside the generated tree are the developer's work in progress; note them and leave them alone.
- **`MODE=pr`:** record `ORIGINAL_BRANCH=$(git rev-parse --abbrev-ref HEAD)`, inspect `git status` first, discard only generated files (`git checkout -- "$GEN_GLOB"`), then fetch and check out the PR branch. Changes outside the generated tree: stop and ask.

## Step 3 — What changed

```bash
BASE=''                          # local: working tree against HEAD
# BASE='origin/HEAD...HEAD'      # pr, or local but committed
git diff $BASE --stat -- "$GEN_GLOB" | tail -1
git diff $BASE --name-status -- "$GEN_GLOB" | grep -E '^(D|R)' | head -40   # deletions and renames first
git status --porcelain -- "$GEN_GLOB" | grep '^??' | head                   # new files, local mode
```

A regen that rewrites hundreds of files is normal: `cleanGenerated` deletes and rewrites the whole group. Size is not a finding. What matters is whether anything outside comments changed:

```bash
git diff $BASE -U0 -- "$GEN_GLOB" | grep -E '^[+-]' | grep -vE '^(\+\+\+|---)' \
  | grep -vE "^[+-][[:space:]]*($COMMENT_RE)" | head -40
```

| Language | Lines `COMMENT_RE` must match |
|---|---|
| C#, Dart, TypeScript | `///`, `//`, `*`, `/*` or `*/`: the value set in Step 0 |
| Python | `#` or a docstring quote (`"""`, `'''`) |

An empty result means the diff is comment-only, and Step 6 can be brief. Also read each group's `CHANGELOG.md` when the generator writes one: it lists the declared Breaking and Additive changes over the surface it tracks, and its header says which surfaces it does **not** track. `Breaking: 0` is not a statement about the rest.

## Step 4 — What the release notes say to expect

This is the step that turns a release into a work plan. Skip it only when the generator version did not change (a spec-only regen).

Read `$SPEC/.specfuse/authoring/docs/generator-releases.md`, **every entry newer than the previous version up to and including the new one**, in order. From each, take:

- **Before you regenerate**, the part for this component's language and role (spec authors, API clients, component repos). Each item is either already handled, a hand-written change this repo needs, or not applicable. Decide which, with evidence (a grep, a file).
- **Component repos**, which names the language guide's upgrade section (for C#, `csharp-component-guide.md` §9.N). Read that section: it lists migrations and the compile errors that are fixed upstream.
- **Known issues**, so a known generator defect is cited, not rediscovered and re-filed.
- **Tracked issues**: issues fixed in this release. Any `gen-patches/` entry or `// Workaround for <generator issue>` comment naming one of them should now report `already present` and can be retired.

Each applicable item becomes a row of the **adoption plan** (area, change, size S/M/L) and, where it predicts a diff, an extra `--expect`. A predicted change that is absent from the diff is a finding too.

## Step 5 — Structural contract (do not hand-check what it covers)

```bash
./scripts/check-gen-contract.sh                       # every rule
./scripts/check-gen-contract.sh --json "$TMPDIR/gen-contract.json"
./scripts/check-gen-contract.sh --explain <RULE-ID>
```

Exit `0` clean, `1` violations, `2` the checker could not run. Every violation carries a rule ID, a `file:line` and the rule's `why`. A violation in generated code is a generator issue already phrased for one: quote those three, and do not reconstruct actual/expected by hand. A violation in hand-written code is this repo's. A rule whose `waived_until` count reached zero prints a request to delete the waiver: a change for **this** repo.

If the repo has tracked patches: `./scripts/apply-gen-patches.sh --check`. `already present` on a patch whose issue Step 4 listed as fixed means retire it in `land`; `applied` on such a patch means the fix did not cover this case, so comment on or reopen the issue.

No contract in the repo: say so, and note in the report which of these the review did not cover.

## Step 6 — Semantic review (only what the contract cannot judge)

`docs/generated-code-expectations.md` states the semantic bar in prose. Review against it, plus the `--expect` sentences, **in a fresh context**: dispatch a subagent with the expectations doc, the expectations list, the comment-stripped diff (or a sample of it, by file name, when it is large) and the deletion list from Step 3. Do not review inline: an agent that has spent the session reasoning about why a change is right is the worst-placed judge of it.

Ask the reviewer to concentrate on:

- **Deletions and renames.** A file or member that disappeared with no spec change is the highest-value find, and nothing mechanical catches it.
- **Changed contracts**: base classes, interfaces, method signatures, enum **values**, nullability that disagrees with the spec's optionality.
- **Persistence shape**: column types and lengths, keys, foreign keys and their delete behaviour, indexes.
- **Wire shape**: members a response now carries or drops, serialization of numbers and dates.
- **Unrequested changes**: anything the expectations and release notes do not explain.

Every finding gets an **owner** before it is written down:

| Owner | Examples | Action |
|---|---|---|
| generator | the output has the wrong shape for a correct spec | Step 10 |
| specs | the spec says the wrong thing; generated prose copied from a `description` | `specfuse:spec-issue` in the spec repo, not here |
| consumer | hand-written code, a waiver, a coverage floor | fix in this repo, in `land` |

A finding the generator cannot act on is never filed against it. For each generator-owned finding at error severity, record **actual vs expected** with ten or more lines of context and the rationale.

## Step 7 — Describe the regen in plain English

Write it for someone who knows what they asked for and has not read the diff. Show it to the user **before** Step 8: it is the cheapest point to reject a wrong regen.

- No identifiers as the subject of a sentence: "every order now carries a payment reference", not "`Order.PaymentId` added".
- Group by behaviour, not by file. Two hundred files changing the same way is one bullet with a count.
- Lead with what a caller would notice, then internal shape, then cosmetics.
- Say what did **not** change when the diff is large and mostly inert, using Step 3's comment-stripped diff as evidence.
- List everything unrequested, and every removal by name.

```markdown
## What this regen changed

**Asked for:** {one line}  ·  **Generator:** {previous} → {new}

### Behaviour changes callers will notice
### Internal shape
### Cosmetic only
### Not asked for — please confirm these are intended
### Removed
### Hand-written work this regen needs   (the adoption plan from Step 4)
```

## Step 8 — Build and test

Run the repo's own `code:` gates from `.specfuse/verification.yml`, in `needs:` order, skipping the ones Step 5 already ran. These are the same gates CI and the Specfuse loop run, so a green result means the same thing everywhere. Without a `verification.yml`, use the language's defaults and say so:

| Language | Build | Tests |
|---|---|---|
| C# | `dotnet build --nologo` | `dotnet test --no-build --nologo --filter "Category!=Integration"` |
| Dart / Flutter | `dart analyze --fatal-warnings` | `flutter test` |
| Python | `uv sync` (or the repo's installer), then import every generated module | `uv run pytest -q` |
| TypeScript | `npx tsc --noEmit` | the repo's `test` script |

`dotnet`, `flutter` and package installers often fail or hang inside the sandbox for reasons unrelated to the code; rerun those outside it rather than reading the failure as a regression. Tests that need external services (a database server, a cloud emulator, a real identity provider) are out of scope for an audit unless the repo's gates include them.

Classify every failure:

- compile error or test failure **in generated code** → generator (Step 10)
- compile error in hand-written code that **references a changed generated symbol** → a surface change; check that Step 4 or the `CHANGELOG.md` predicted it, and add it to the adoption plan
- failure in hand-written tests, or a coverage floor → consumer

## Step 9 — Report

Print the summary table (see **Output**) and the Step 7 summary, then write the machine-readable result.

- **`MODE=local`:** lead with the verdict the audit exists for — "**Adopt / do not adopt** {what was validated}: {one line why}" — then generator-owned findings, then the adoption plan. **Stop and wait.** Nothing is committed without `land`. If the audit vetted a specific generator PR, offer to post the verdict there (on `GENERATOR_REPO`); post only on a yes.
- **`MODE=pr`:** post the report on the PR. If you authored the PR, GitHub's review endpoint returns 200 and posts nothing, so use the issue-comment endpoint (`/issues/<N>/comments`) instead of `/pulls/<N>/reviews`, and re-read the PR to confirm it landed. Use `REQUEST_CHANGES` when any generator-owned finding, build error or test failure stands; `APPROVE` otherwise.

## Step 10 — File generator issues

One issue per generator-owned finding, in `GENERATOR_REPO`. Report the symptom, never a proposed template change: the generator's maintainers locate the template from the output shape.

1. **Check it is not already known.** Look in the release's **Known issues** (Step 4), then search the open issues:
   ```bash
   curl -s "${H[@]}" "https://api.github.com/search/issues?q=repo:$GENERATOR_REPO+is:issue+is:open+$(printf %s "<key words>" | jq -sRr @uri)" \
     | jq '[.items[] | {number, title}]'
   ```
   On a match, add your evidence as a comment on that issue instead of filing a second one.
2. **File it**, with the body written to a file first so it can be reviewed and reused:
   ~~~bash
   cat > "$TMPDIR/issue.md" <<'BODY'
   ## Description
   <the symptom, in one paragraph>

   ## Language / artifact
   - **Language:** <csharp | dart | python | typescript | markdown>
   - **Generated file:** <path, line>
   - **Generator version:** <new version>  ·  **Spec commit:** <sha>  ·  **Regen:** <local | PR #N>

   ## Spec snippet
   ```yaml
   <the part of the spec that produced it>
   ```

   ## Actual output
   ```
   <ten or more lines of context, or the whole file if short>
   ```

   ## Expected output
   ```
   <what correct output looks like>
   ```

   ## Workaround applied
   <a gen-patches entry, a src/ workaround, or "None">
   BODY
   curl -s -X POST "${H[@]}" "https://api.github.com/repos/$GENERATOR_REPO/issues" \
     -d "$(jq -n --arg t "[BUG] <short title>" --rawfile b "$TMPDIR/issue.md" '{title: $t, body: $b, labels: ["bug"]}')" \
     | jq '{number, html_url}'
   ~~~
   If the repo rejects the `bug` label, file without it.

In `MODE=local`, the body must say the output came from a local regen at a named generator version and spec commit: nobody else can reproduce your tree. If the user cannot file against the generator repo (no access, `GENERATOR_REPO` unset), keep the body file, list its path in the result, and let them hand it over. In a spec repo, the `specfuse-authoring` plugin's `/file-generator-issue` does the same job and also watches the issue for a fix.

## Step 11 — `verify`: re-check resolved issues

Generator fixes arrive as a new generator version, so `verify` starts from a regen made with it (Step 1 must find one).

```bash
curl -s "${H[@]}" "https://api.github.com/repos/$GENERATOR_REPO/issues?state=all&labels=status:resolved&per_page=100" \
  | jq '[.[] | {number, title, state}]'
```

Label names vary by generator repo; if `status:resolved` matches nothing, ask the user how resolved issues are marked. Check **every** resolved issue for this language, not only the ones this repo filed: one generator feeds every component, so another consumer's fix can change this output. Then, per issue: fixed and filed by you, close it with the evidence; fixed and filed by someone else, comment with your result and leave the close to them; still broken, comment with evidence and reopen if you filed it.

## Step 12 — Return to where you started

`MODE=local`: do nothing; the working tree is the deliverable. `MODE=pr`: `git checkout -- "$GEN_GLOB"`, then `git checkout "$ORIGINAL_BRANCH"`.

## Step 13 — `land`: absorb the regen

Everything here is gated on the user's explicit go-ahead, given after they have seen Step 7's summary, the summary table and the adoption plan. A green audit is a recommendation, not authorization. If they approve only part (the migration but no merge), do only that part.

1. **Hand-written code.** Work through the adoption plan. Find call sites by grepping for each changed symbol rather than waiting for the compiler: a removed member breaks the build, but one whose meaning changed compiles clean. Extend generated types through the language's extension points (C#: `partial` classes and overrides in `src/`), never by editing generated files. Every new or changed method gets a test.
2. **Tracked patches.** Retire each patch Step 5 found `already present` for a fixed issue: delete it, move its index row to Retired, remove its expectations entry and any workaround tied to it.
3. **Persistence migration**, only if the regen changed the persistence model (new entity or property, changed type or length, new index, changed key or foreign key). Scaffold with the repo's tool (C#: `dotnet ef migrations add <Name>`), then **read it before applying**: an unintended drop (data loss), a narrowing that truncates, a new non-null column with no default on a populated table, a unique constraint existing rows may violate, and a drop-and-add where a rename was meant (it loses the data, including encrypted columns). Apply it to every database the repo's tests use, and prove it replays from empty. If the default branch moved since scaffolding, re-scaffold on the new base rather than merging a migration that collides.
4. **One PR** with the regen, the hand-written changes and the migration together. The commit message carries the trailer `Generator-Version: <new version>` (Step 0 reads it next time) and the PR body is the Step 7 summary. Run the gates before pushing. Merge only when the repo's required checks are green, with the repo's merge method.
5. **Re-baseline the spec repo**, right after the merge. Each group's `.specfuse/state/<Group>.json` in the spec repo is what the next regen's `CHANGELOG.md` diffs against, so it must describe the code that shipped (`component-repos.md` §6):
   ```bash
   git checkout main && git pull --ff-only            # this repo: clean, level with origin
   cd ../<spec-repo> && git checkout main && git pull --ff-only
   ./scripts/specfuse/advance-state.sh --repo <this-repo-dir> --dry-run
   ./scripts/specfuse/advance-state.sh --repo <this-repo-dir>
   ```
   The dry run must report this repo as captured; a skip names its reason (dirty, off the default branch, behind origin): fix it and rerun, never work around it. If it reports nothing to commit, stop. Otherwise open a spec-repo PR with **only** the changed `.specfuse/state/*.json` files, citing this repo's merged PR.

## Machine-readable result

After Step 9, for `check` and `verify` (including runs that found nothing), write the result with a script, never by hand, to `.specfuse/regen-check/latest.json` and a timestamped copy `.specfuse/regen-check/<YYYYMMDDTHHMMSSZ>.json`. Keep `.specfuse/regen-check/` git-ignored. A release dashboard, or the loop, can then collect every component's verdict without reading a conversation.

```json
{
  "schema": 1,
  "component": "<repo dir name>",
  "language": "csharp | dart | python | typescript",
  "command": "check | verify",
  "mode": "local | pr",
  "ran_at": "2026-12-02T14:03:00Z",
  "generator": { "previous": "0.27.0 or null", "version": "0.28.0 or null" },
  "specs": { "commit": "spec repo HEAD the regen came from, or null" },
  "expectations": ["the --expect sentences"],
  "changed_files": 0,
  "comment_only": false,
  "verdict": "pass | fail | no-changes | incomplete",
  "verdict_reason": "one sentence",
  "findings": { "generator": 0, "specs": 0, "consumer": 0 },
  "contract": { "ran": true, "violations": 0 },
  "build_errors": 0,
  "test_failures": 0,
  "issues_filed": [],
  "issues_verified": [],
  "adoption_plan": [ { "area": "path or layer", "change": "hand-written change needed", "size": "S | M | L", "source": "release note, CHANGELOG or finding" } ],
  "pr": null
}
```

`verdict` is `pass` when nothing is owned by the generator (no generator findings, no build or test failures rooted in generated code), `fail` otherwise, `no-changes` when there was nothing to audit, `incomplete` when the run stopped before building and testing. Use `null` for anything you could not determine.

## Output

```
| Category            | Count | Notes                                   |
|---------------------|-------|-----------------------------------------|
| Generator           |   —   | previous → new                          |
| Changed files       | N     | in the generated tree                   |
| Comment-only        | Y/N   | non-comment lines in the diff           |
| Contract            | N     | rule violations (rule IDs), or "none"   |
| Tracked patches     | N     | to retire / still needed                |
| Semantic findings   | N     | owner: generator                        |
| Deferred findings   | N     | owner: specs / consumer                 |
| Build errors        | N     | rooted in generated code                |
| Test failures       | N     | rooted in generated code                |
| Adoption plan       | N     | hand-written changes (S/M/L)            |
| Issues filed        | N     |                                         |
| Issues verified     | N     | closed / reopened / commented           |
```

State the owner split explicitly. A run whose findings are all owned by specs or by this repo is a **pass** for the generator, and saying so keeps the next regen from re-arguing them.

When a semantic finding recurs across regens, propose promoting it into a `gen-contract.yml` rule rather than reviewing for it forever; the bar for a new rule is in the contract template's README.

