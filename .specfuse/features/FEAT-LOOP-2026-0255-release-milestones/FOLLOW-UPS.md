# Follow-ups — FEAT-LOOP-2026-0255, gate 1

Both entries are missing tests. This close's probes show the shipped code already behaves as the
clauses say (`RETROSPECTIVE.md` § Measurements).

### Clause 1 (dry run): two stated behaviours have no test

**Tracked as #3712.**

**Criterion (verbatim, `GATE-01.md`):** "**Dry run.** `python3 -m specfuse.loop.release_milestone
X.Y.Z --dry-run` finds the release commit (`chore(release): X.Y.Z` or `chore(release): <name>
X.Y.Z (#N)`) and the previous release commit with a different version, prints one line per
candidate issue with the reasons it is linked, prints what it would change, and makes no write
call." With the gate's rule: "Every clause is proven by a class in
`tests/test_release_milestone.py` or `tests/test_feature_tracking.py`".

**Evidence:** in a temporary copy, replacing `elif m.group(1) != version:` with `else:` in
`release_range`, and separately dropping `({reasons})` from the `skip #N:` line, each left
`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` with no newly
failing test.

**Re-run condition:** tests that fail under each substitution: a history with a second release
commit of the same version, asserting which commit is reported after `since`; and an assertion on
a whole `skip #N: <why> (<reasons>)` line.

### Clause 2 (candidates): parts of the link rules have no test

**Tracked as #3713.**

**Criterion (verbatim, `GATE-01.md`):** "a closing keyword (`closes`/`fixes`/`resolves #N`) in
subject or body" and "A bare `(#N)` in any other subject is not one."

**Evidence:** in a temporary copy, each of these left the same command with no newly failing test:
reading `CLOSES_ISSUE` from the body only; removing the `fixes` forms; removing the `resolves`
forms; replacing `if FIX_SUBJECT.match(subject):` with `if True:`. A related gap: with
`refs[:-1] if pr else refs` replaced by `refs[:-1]`, a fix subject with no trailing PR number
loses its issue and no test fails.

**Re-run condition:** `TestCandidates` tests that fail under each substitution: keywords in a
subject, `fixes` and `resolves` forms, a non-fix subject with a `(#N)` before its trailing PR
number, and a fix subject with no trailing PR number. While there, a `FeatureTrackingTest` case
for a feature with no `PLAN.md` would cover clause 6's "when it exists".
