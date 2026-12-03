### T01#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestDryRun -b` fails on HEAD (the module
- **oracle:** python3 -m unittest tests.test_release_milestone.TestDryRun (green half only, exit 0 in the oracle run; red-before half needs the pre-feature tree, not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T01#2

- **criterion:** `TestDryRun` asserts, from the stub runner's recorded calls and the printed output: both
- **oracle:** python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -v -b (class TestDryRun), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T01#3

- **criterion:** `TestDryRun` asserts exit 2 with a one-line message on stderr for: version `1.2`, no release
- **oracle:** same run (TestDryRun exit-2 tests), exit 0; the 'other classes skipped' wording is superseded, no skip remains
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T02#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestCandidates -b` fails on HEAD (skipped
- **oracle:** python3 -m unittest tests.test_release_milestone.TestCandidates (green half only, exit 0; red-before half not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T02#2

- **criterion:** `TestCandidates` asserts each source yields its issue with its reason: a PR closing #21 per
- **oracle:** feature_oracle run (class TestCandidates), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T02#3

- **criterion:** `TestCandidates` asserts a candidate that is a pull request, still open, closed as
- **oracle:** feature_oracle run (class TestCandidates), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T02#4

- **criterion:** `python3 -m unittest tests.test_release_milestone -b` passes.
- **oracle:** feature_oracle run (every tests.test_release_milestone class), exit 0
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T03#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestWrites tests.test_release_milestone.TestWording -b`
- **oracle:** python3 -m unittest tests.test_release_milestone.TestWrites tests.test_release_milestone.TestWording (green half only, exit 0; red-before half not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T03#2

- **criterion:** `TestWrites` asserts, from the recorded calls, in order: milestone created when absent; for
- **oracle:** feature_oracle run (class TestWrites), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T03#3

- **criterion:** `TestWrites` asserts exit 1 with each failure named when the stub fails one issue's comment
- **oracle:** feature_oracle run (class TestWrites), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T03#4

- **criterion:** `TestWording` asserts the comment names `release_name` and links `release_url` with
- **oracle:** feature_oracle run (class TestWording), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T03#5

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b` passes.
- **oracle:** python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b, exit 0, 60 tests
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/release_milestone.py, tests/test_release_milestone.py

### T04#1

- **criterion:** `python3 -m unittest tests.test_release_milestone.TestReleaseWorkflow -b` fails on HEAD and
- **oracle:** python3 -m unittest tests.test_release_milestone.TestReleaseWorkflow (green half only, exit 0; red-before half not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py

### T04#2

- **criterion:** `TestReleaseWorkflow` parses `.github/workflows/release.yml` with
- **oracle:** feature_oracle run (class TestReleaseWorkflow), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py

### T04#3

- **criterion:** `TestReleaseWorkflow` asserts this repository's `.specfuse/release.yml` yields
- **oracle:** feature_oracle run (class TestReleaseWorkflow), exit 0; load_release_config on this repository's file
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py

### T04#4

- **criterion:** `python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b`
- **oracle:** python3 -m unittest tests.test_release_milestone tests.test_changelog_release_wiring tests.test_version_consistency -b, exit 0, 60 tests
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** .github/workflows/release.yml, .specfuse/release.yml, tests/test_release_milestone.py

### T05#1

- **criterion:** `python3 -m unittest tests.test_feature_tracking -b` fails on HEAD (the module does not
- **oracle:** python3 -m unittest tests.test_feature_tracking -b (green half only, exit 0 in the oracle run; red-before half not re-run)
- **kind:** `narrow`
- **state:** `unverified`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md

### T05#2

- **criterion:** `tests/test_feature_tracking.py` asserts, against a temporary roadmap, feature folder and a
- **oracle:** feature_oracle run (class FeatureTrackingTest), exit 0; assertions read
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md

### T05#3

- **criterion:** `diff plugins/specfuse/skills/pick-feature/SKILL.md .specfuse/skills/pick-feature/SKILL.md`
- **oracle:** diff of both skill pairs, exit 0 each; grep finds both strings under each skill's step 6
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md

### T05#4

- **criterion:** `bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats` passes.
- **oracle:** bats tests/sync_scaffold.bats tests/sync_scaffold_symlinks.bats with a mktemp shim into $TMPDIR, exit 0, 27 of 27
- **kind:** `narrow`
- **state:** `pass`
- **proved_at_sha:** `a623526dcab02d9f7b08dea89f11516d3b25e50a`
- **attempt:** `1`
- **covers:** specfuse/loop/feature_tracking.py, tests/test_feature_tracking.py, plugins/specfuse/skills/pick-feature/SKILL.md, .specfuse/skills/pick-feature/SKILL.md, plugins/specfuse/skills/draft-feature/SKILL.md, .specfuse/skills/draft-feature/SKILL.md
