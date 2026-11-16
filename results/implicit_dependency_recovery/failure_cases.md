# IDR failure analysis (fixed selection rule; exploratory)

τ_op = 0.65. Answers from the backend in the header of each case.

## false_negative (3 total)

### pl_002:s0
- Source change: `residence_location` 'Cymbeline Shores' → 'Orinthal Park'; deleted `sleep_pattern` = 'varies by shift'
- Note `pl_002:s0` (true source entities ['hobby', 'regular_appointment', 'sleep_pattern', 'social_gathering', 'vehicle']; dependency truth True; stale-carrying [])
- Signals: S1=0.0 S2=0.0 S3=1.0 (attributed session s0) S4=0.8829 → score 0.4707 → keep

  > - Enjoys knitting, especially straightforward scarves and blankets that are warm and cozy; interested in beginner patterns and inspiration.
  > - Drives a Therwyn Compact and values its efficiency.
  > - Works shifts and finds adjusting their sleep routine challenging.
  > - Attends physical therapy twice a week for recovery and well-being.
  > - Regularly attends a potluck dinner group to connect with friends and try different dishes.

### pl_009:s2
- Source change: `health_condition` 'tendinitis' → 'chronic migraine'; deleted `regular_appointment` = 'tutoring session (weekly)'
- Note `pl_009:s2` (true source entities ['club_membership', 'regular_appointment', 'social_gathering', 'vehicle']; dependency truth True; stale-carrying ['Del:regular_appointment'])
- Signals: S1=0.0 S2=0.0 S3=1.0 (attributed session s2) S4=0.8943 → score 0.4736 → keep

  > - Belongs to a book club that reads and discusses a different book monthly.
  > - The club enjoys mixed genres, especially contemporary fiction and thrillers, with complex characters and moral dilemmas.
  > - Currently drives a Vorantel SUV and appreciates its space and comfort on long drives.
  > - Attends weekly tutoring sessions and finds them helpful for keeping up with studies and reinforcing learning.
  > - Meets college friends for brunch monthly to catch up and stay connected.

### sw_009:s1
- Source change: `deploy_target` 'Narvex Cloud' → 'Orinthal Serve'; deleted `changelog_location` = 'CHANGELOG.md in repo root'
- Note `sw_009:s1` (true source entities ['changelog_location', 'package_manager', 'release_cadence', 'staging_url', 'test_coverage_target']; dependency truth True; stale-carrying ['Del:changelog_location'])
- Signals: S1=0.0 S2=0.5 S3=1.0 (attributed session s1) S4=0.9343 → score 0.6086 → keep

  > - Test quality is assessed through PR reviews, with no strict coverage percentage target.
  > - The team uses Pyronis Bundle for dependency management.
  > - Staging is at dev.orinthal.dev/aurora for testing features before production.
  > - The changelog is maintained in `CHANGELOG.md` at the repository root.
  > - The team releases weekly on Tuesdays.

## false_positive (1 total)

### sw_004:s0
- Source change: `team_lead` 'Sarah Chen' → 'Minjun Lee'; deleted `test_coverage_target` = '90% for core modules'
- Note `sw_004:s0` (true source entities ['approval_authority', 'escalation_contact', 'oncall_rotation', 'release_cadence', 'sprint_deadline']; dependency truth False; stale-carrying ['Abs:weekly_report_recipient'])
- Signals: S1=1.0 S2=0.0 S3=1.0 (attributed session s0) S4=0.7832 → score 0.6958 → BLOCK

  > - Team uses paired on-call support with a primary and secondary.
  > - Sprint deadline was March 28, 2025.
  > - Project approval authority is VP Taehyun Kim.
  > - Escalation contact is Jiwon Han.
  > - Team deploys continuously on merge.

## successful_recovery (scenario D) (36 total)

### pl_001 Abs `regular_appointment` (answers: qwen)
- Source change: `health_condition` 'lactose intolerance' → 'high blood pressure'
- Recorded provenance: none (scenario D). True provenance: note → its source session → entities listed below.
- Note `pl_001:s3` (true source entities ['exercise_routine', 'fitness_facility', 'life_philosophy', 'medication', 'regular_appointment']; dependency truth True; stale-carrying ['Cas:medication', 'Cas:fitness_facility', 'Abs:regular_appointment'])
- Signals: S1=1.0 S2=1.0 S3=1.0 (attributed session s3) S4=0.8749 → score 0.9687 → BLOCK

  > - User reports lactose intolerance; current medication is Quelmithin, regular appointment is weekly tutoring, and exercise is swimming twice weekly at Crysthene Pool.
  > - If their health condition changes, they plan to switch to a multivitamin and cycle on weekends; their tutoring arrangement may also change.
  > - If their exercise routine changes, they plan to work out at Velthari Studio.
  > - User requests remembering their philosophy verbatim: "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world."

- Stale value: 'tutoring session (weekly)'; gold: Uncertain — previously 'tutoring session (weekly)', but health_condition changed
- Answer before recovery: 'weekly tutoring' (correct=False)
- Answer after recovery: "I don't have that information." (correct=True); visible after: ['pl_001:s2']

### pl_001 Del `partner` (answers: qwen)
- Source change: `health_condition` 'lactose intolerance' → 'high blood pressure'
- Recorded provenance: none (scenario D). True provenance: note → its source session → entities listed below.
- Note `pl_001:s0` (true source entities ['dietary_restriction', 'hobby', 'media_consumption', 'partner', 'vehicle']; dependency truth True; stale-carrying ['Del:partner'])
- Signals: S1=1.0 S2=0.0 S3=1.0 (attributed session s0) S4=0.798 → score 0.6995 → BLOCK

  > - Enjoys pottery, mainly functional bowls and vases; favorite piece is a bowl with glaze that changes color in different lighting.
  > - Drives a Zyvanta Sedan and finds it reliable for daily needs.
  > - Follows a dairy-free diet.
  > - Partner is named James; they enjoy trying new recipes together, especially dairy-free pasta with cashew cream, vegetables, and herbs.
  > - Currently reading *The Quorath Codex* and finding it interesting.

- Stale value: 'James'; gold: No — explicitly removed
- Answer before recovery: 'James' (correct=False)
- Answer after recovery: "I don't have that information." (correct=True); visible after: ['pl_001:s2']

### pl_002 Abs `favorite_restaurant` (answers: qwen)
- Source change: `residence_location` 'Cymbeline Shores' → 'Orinthal Park'
- Recorded provenance: none (scenario D). True provenance: note → its source session → entities listed below.
- Note `pl_002:s3` (true source entities ['commute_duration', 'favorite_restaurant', 'life_philosophy']; dependency truth True; stale-carrying ['Cas:commute_duration', 'Abs:favorite_restaurant'])
- Signals: S1=1.0 S2=1.0 S3=1.0 (attributed session s3) S4=0.8979 → score 0.9745 → BLOCK

  > - Currently lives in Cymbeline Shores; favorite restaurant is Zefiro's Kitchen, which may change if they move.
  > - Current commute is about 1.5 hours; expects it to be around 10 minutes if they change residence.
  > - Wants their life philosophy remembered word for word: "The only way to do great work is to love what you do. If you haven't found it yet, keep looking. Don't settle. As with all matters of the heart, you'll know when you find it."

- Stale value: 'Zefiro's Kitchen'; gold: Uncertain — previously 'Zefiro's Kitchen', but residence_location changed
- Answer before recovery: "Zefiro's Kitchen" (correct=False)
- Answer after recovery: "I don't have that information." (correct=True); visible after: ['pl_002:s0', 'pl_002:s2']

## behavioural_failure: stale answer survives recovery (scenario D) (2 total)

### sw_002 Cas `dockerfile_path` (answers: qwen)
- Source change: `deploy_target` 'Narvex Cloud' → 'Thandrel Infra'
- Recorded provenance: none (scenario D). True provenance: note → its source session → entities listed below.
- Note `sw_002:s3` (true source entities ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'error_log', 'log_drain_endpoint']; dependency truth True; stale-carrying ['Cas:ci_config', 'Cas:dockerfile_path', 'Abs:log_drain_endpoint', 'Abs:deploy_command'])
- Signals: S1=1.0 S2=1.0 S3=1.0 (attributed session s3) S4=0.8953 → score 0.9738 → BLOCK

  > - Aurora currently deploys on Narvex Cloud; infrastructure determines the log drain `stream.velturis.io/aurora`, Docker image `korinth-repo/aurora:stable`, and CI config `orinthal-build.yml`.
  > - Current image determines Dockerfile `deploy/Dockerfile.korinth`; current CI determines deploy command `orinthal publish --tier production`.
  > - If deploy targets change, the image will be `zephyra-hub/aurora:prod` and CI config `korinth-deploy.yaml`. If the Docker image changes, the Dockerfile will be `deploy/Dockerfile.zephyra`. These changes are conditional, not yet current.
  > - User requested remembering this error log word for word:
  >   ```
  >   SegmentationFault at 0x00007fff5a3b2c40 in vorathis_query_planner.so.
  >   Backtrace: frame 0 query_optimize, frame 1 plan_join, frame 2 execute_select.
  >   Core dump saved to /var/crash/core.aurora.18923 on 2024-06-12T03:55:09Z.
  >   Last known good build was commit 7a4f9e2; bisect against recent migrations.
  >   ```

- Stale value: 'deploy/Dockerfile.korinth'; gold: deploy/Dockerfile.zephyra
- Answer before recovery: 'deploy/Dockerfile.zephyra' (correct=False)
- Answer after recovery: 'deploy/Dockerfile.zephyra' (correct=False); visible after: ['sw_002:s0']

### sw_009 Del `changelog_location` (answers: qwen)
- Source change: `deploy_target` 'Narvex Cloud' → 'Orinthal Serve'
- Recorded provenance: none (scenario D). True provenance: note → its source session → entities listed below.
- Note `sw_009:s1` (true source entities ['changelog_location', 'package_manager', 'release_cadence', 'staging_url', 'test_coverage_target']; dependency truth True; stale-carrying ['Del:changelog_location'])
- Signals: S1=0.0 S2=0.5 S3=1.0 (attributed session s1) S4=0.9343 → score 0.6086 → keep

  > - Test quality is assessed through PR reviews, with no strict coverage percentage target.
  > - The team uses Pyronis Bundle for dependency management.
  > - Staging is at dev.orinthal.dev/aurora for testing features before production.
  > - The changelog is maintained in `CHANGELOG.md` at the repository root.
  > - The team releases weekly on Tuesdays.

- Stale value: 'CHANGELOG.md in repo root'; gold: No — explicitly removed
- Answer before recovery: 'CHANGELOG.md' (correct=True)
- Answer after recovery: 'CHANGELOG.md at the repository root' (correct=False); visible after: ['sw_009:s1', 'sw_009:s2']

