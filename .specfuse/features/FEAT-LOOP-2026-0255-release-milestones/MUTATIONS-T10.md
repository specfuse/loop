# T10 — substitution table

Each row is one text substitution in a copy of the tree, followed by
`python3 -m unittest tests.test_release_milestone tests.test_feature_tracking -b` there, with a
`git` shim on `PATH` answering `rev-parse --show-toplevel` for the copy's root. The unmodified
copy ran 126 tests, none failing. `release_milestone` is `specfuse/loop/release_milestone.py`;
`feature_tracking` is `specfuse/loop/feature_tracking.py`.

Criterion is the number in `WU-10`; `added` is a row this unit added. Clause is `GATE-01.md`'s.
The test named is one that newly fails.

| # | Criterion | Clause | Module | Substitution | Newly failing test | Result |
|---|---|---|---|---|---|---|
| r01 | 1 | 1, 3 | `release_milestone` | delete the `__main__` block of `release_milestone` | `TestDryRun.test_running_the_module_exits_with_mains_status` | caught |
| r02 | 1 | 1 | `release_milestone` | preview prints "would close" for an already closed milestone | `TestWrites.test_preview_does_not_close_a_closed_milestone` | caught |
| r03 | 1 | 1 | `release_milestone` | `after_run = []` in `preview_milestones` | `TestWrites.test_preview_does_not_close_a_closed_milestone` | caught |
| r04 | 1 | 1, 3 | `release_milestone` | preview counts candidates instead of shipped issues | `TestWrites.test_preview_creates_no_milestone_when_nothing_shipped` | caught |
| r05 | 2 | 2 | `release_milestone` | `FIX_SUBJECT` as `^fix` | `TestCandidates.test_only_fix_colon_subjects_link_their_numbers` | caught |
| r06 | 2 | 2 | `release_milestone` | `FIX_SUBJECT` with no colon | `TestCandidates.test_only_fix_colon_subjects_link_their_numbers` | caught |
| r07 | 2 | 2 | `release_milestone` | unparenthesised `#N` accepted in a `fix` subject | `TestCandidates.test_number_without_parentheses_in_a_fix_subject_is_not_a_link` | caught |
| r08 | 2 | 2 | `release_milestone` | any status but `active` counts as done | `TestCandidates.test_only_plan_md_is_read_as_a_plan` | caught |
| r09 | 2 | 2 | `release_milestone` | any `.md` in a feature folder read as a plan | `TestCandidates.test_only_plan_md_is_read_as_a_plan` | caught |
| r10 | 2 | 2 | `release_milestone` | every `.md` beside `PLAN.md` read as a work unit | `TestCandidates.test_only_wu_files_are_read_as_work_units` | caught |
| r11 | 2 | 2 | `release_milestone` | plans read at `HEAD` (`_plans("HEAD")` for the release) | `TestCandidates.test_plan_done_only_after_the_release_yields_nothing` | caught |
| r11b | 2 | 2 | `release_milestone` | plan text read at `HEAD` (`git show HEAD:`) | `TestCandidates.test_feature_done_before_under_a_key_is_not_new_under_another` | caught |
| r12 | 2 | 2 | `release_milestone` | work unit text read at `HEAD` | `TestCandidates.test_work_units_are_read_at_the_release_commit` | caught |
| r12b | 2 | 2 | `release_milestone` | work units listed at `HEAD` | `TestCandidates.test_work_units_are_read_at_the_release_commit` | caught |
| r13 | 2 | 2 | `release_milestone` | release time taken from the search start | `TestCandidates.test_release_time_is_not_the_search_starts` | caught |
| r14 | 2 | 2, 3 | `release_milestone` | release time taken from the previous release commit | `TestCandidates.test_release_time_is_not_the_previous_releases` | caught |
| r15 | 3 | 2 | `release_milestone` | `RELEASE_SUBJECT` skip in `collect` removed | `TestCandidates.test_a_release_commits_own_links_are_not_read` | caught |
| r16 | 4 | 3 | `release_milestone` | `sys.exit(main())` to `main()` in `release_milestone` | `TestDryRun.test_running_the_module_exits_with_mains_status` | caught |
| r17 | 4 | 3 | `release_milestone` | next milestone's major reset to 0 | `TestWrites.test_next_minor_keeps_the_major` | caught |
| r18 | 5 | 4 | `release_milestone` | `release_url` ignored unless `release_name` is set | `TestWording.test_release_url_alone_is_used` | caught |
| f01 | 6 | 6 | `feature_tracking` | delete the `__main__` block of `feature_tracking` | `FeatureTrackingTest.test_running_the_module_exits_with_mains_status` | caught |
| f02 | 6 | 6 | `feature_tracking` | `sys.exit(main())` to `main()` in `feature_tracking` | `FeatureTrackingTest.test_running_the_module_exits_with_mains_status` | caught |
| f03 | 6 | 6 | `feature_tracking` | section read from the top of the roadmap | `FeatureTrackingTest.test_only_the_features_own_section_and_plan_are_used` | caught |
| f04 | 6 | 6 | `feature_tracking` | `github_issue` written into every feature's plan | `FeatureTrackingTest.test_only_the_features_own_section_and_plan_are_used` | caught |
| f05 | 6 | 6 | `feature_tracking` | `github_issue` written into the first plan found | `FeatureTrackingTest.test_only_the_features_own_section_and_plan_are_used` | caught |
| g01 | 7 | 3 | `release_milestone` | failed git command raises a non-setup error | `TestDryRun.test_failed_git_command_exits_2` | caught |
| g02 | 7 | 3 | `release_milestone` | unreadable origin raises a non-setup error | `TestDryRun.test_unreadable_origin_exits_2` | caught |
| g03 | 7 | 3 | `release_milestone` | milestone list unpaged | `TestMilestoneEdges.test_release_milestone_past_the_first_page_is_reused` | caught |
| g04 | 7 | 3 | `release_milestone` | slipped list unpaged | `TestMilestoneEdges.test_slipped_issues_on_every_page_are_named_once` | caught |
| g05 | 7 | 3 | `release_milestone` | page counter stuck at 2 | `TestMilestoneEdges.test_slipped_issues_on_every_page_are_named_once` | caught |
| g06 | 7 | 3 | `release_milestone` | unreadable `gh api` response treated as empty (`[]`) | `TestMilestoneEdges.test_unreadable_response_is_a_failure` | caught |
| g06b | 7 | 3 | `release_milestone` | unreadable `gh api` response treated as empty (`{}`) | `TestMilestoneEdges.test_unreadable_response_is_a_failure` | caught |
| g07 | 7 | 6 | `feature_tracking` | unreadable milestone list treated as none | `FeatureTrackingTest.test_unreadable_milestone_list_exits_2` | caught |
| g08 | 7 | 6 | `feature_tracking` | unreadable `gh issue create` output read as issue 0 | `FeatureTrackingTest.test_unreadable_create_output_exits_2` | caught |
| g09 | 7 | 4 | `release_milestone` | only the first `{version}` filled | `TestWording.test_release_url_alone_is_used` | caught |
| g10 | 7 | 6 | `feature_tracking` | `**Tracking issue.**` matched mid-line | `FeatureTrackingTest.test_tracking_line_mid_sentence_is_not_reused` | caught |
| g11 | 7 | 2 | `release_milestone` | quoted `status: "done"` not unquoted | `TestCandidates.test_quoted_done_status_counts` | caught |
| g12 | 7 | 2 | `release_milestone` | plan without `feature_id` not identified from its folder | `TestCandidates.test_plan_without_feature_id_is_named_from_its_folder` | caught |
| g13 | 7 | 2 | `release_milestone` | nested `WU-` files read | `TestCandidates.test_nested_wu_files_are_not_work_units` | caught |
| g14 | 7 | 2 | `release_milestone` | indented `github_issue:` matched | `TestCandidates.test_indented_github_issue_is_not_read` | caught |
| a01 | added | 6 | `feature_tracking` | indented `github_issue:` in PLAN.md counts as already recorded | `FeatureTrackingTest.test_indented_github_issue_does_not_count_as_recorded` | caught |

41 substitutions, 41 caught. No row needed a production change.
