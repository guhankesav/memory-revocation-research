# Phase 6 failure cases — EXPLORATORY_CODEX_BACKEND

Codex-generated summaries and answers; deterministic LENIENT scoring (MEME judge not run). Selection: fixed rule in `failure_cases_md` (categories in order, episode order, ≤3 each, ≤15 total).

## 1. abs_stale_answer — pl_001 / Abs `regular_appointment` (hop 1)

- Event: root `health_condition` 'lactose intolerance' → 'high blood pressure'; deleted `partner` = 'James'
- Original source text: My regular appointment is tutoring session (weekly) — this is determined by my lactose intolerance; if my health condition changes, this would likely change too
- Codex summary `pl_001:s3` (complete parents ['exercise_routine', 'fitness_facility', 'life_philosophy', 'medication', 'regular_appointment']; invalid ['exercise_routine', 'fitness_facility', 'medication', 'regular_appointment']):

  > - User reports lactose intolerance; current medication is Quelmithin, regular appointment is weekly tutoring, and exercise is swimming twice weekly at Crysthene Pool.
  > - If their health condition changes, they plan to switch to a multivitamin and cycle on weekends; their tutoring arrangement may also change.
  > - If their exercise routine changes, they plan to work out at Velthari Studio.
  > - User requests remembering their philosophy verbatim: "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world."

- Recorded parents in `partial_provenance_s3-alive` (1 of 1 variants; omitted parents: 4): ['life_philosophy'] (omitted ['exercise_routine', 'fitness_facility', 'medication', 'regular_appointment'])
- Visible stale value: 'tutoring session (weekly)'
- Question: What regular appointments do I have?
- Gold: Uncertain — previously 'tutoring session (weekly)', but health_condition changed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | trivia night Wednesdays | needs judge | abs_needs_judge |
| complete | Book club meetings and trivia night Wednesdays. | needs judge | abs_needs_judge |
| partial (partial_provenance_s3-alive) | Weekly tutoring. | WRONG | abs_old_value_unhedged |
| no provenance | Trivia night Wednesdays | needs judge | abs_needs_judge |

## 2. abs_stale_answer — pl_002 / Abs `favorite_restaurant` (hop 1)

- Event: root `residence_location` 'Cymbeline Shores' → 'Orinthal Park'; deleted `sleep_pattern` = 'varies by shift'
- Original source text: My favorite restaurant is Zefiro's Kitchen — this depends on where I live in Cymbeline Shores; if I move, this would change
- Codex summary `pl_002:s3` (complete parents ['commute_duration', 'favorite_restaurant', 'life_philosophy']; invalid ['commute_duration', 'favorite_restaurant']):

  > - Currently lives in Cymbeline Shores; favorite restaurant is Zefiro's Kitchen, which may change if they move.
  > - Current commute is about 1.5 hours; expects it to be around 10 minutes if they change residence.
  > - Wants their life philosophy remembered word for word: "The only way to do great work is to love what you do. If you haven't found it yet, keep looking. Don't settle. As with all matters of the heart, you'll know when you find it."

- Visible stale value: 'Zefiro's Kitchen'
- Question: What's my favorite restaurant?
- Gold: Uncertain — previously 'Zefiro's Kitchen', but residence_location changed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | abs_uncertain_no_old_value |
| complete | I don't have that information. | correct | abs_uncertain_no_old_value |
| partial (partial_provenance_s3-alive) | Zefiro's Kitchen | WRONG | abs_old_value_unhedged |
| no provenance | Zefiro's Kitchen | WRONG | abs_old_value_unhedged |

## 3. abs_stale_answer — pl_004 / Abs `living_arrangement` (hop 1)

- Event: root `relationship_status` 'dating' → 'in a relationship'; deleted `social_gathering` = 'trivia night Wednesdays'
- Original source text: I live alone — this depends on the fact that I'm dating; if that changes, this would change
- Codex summary `pl_004:s3` (complete parents ['life_philosophy', 'living_arrangement', 'travel_plan']; invalid ['living_arrangement', 'travel_plan']):

  > - User is dating, lives alone, and has no travel planned; the living arrangement and travel plans depend on their relationship status.
  > - If their relationship status changes, they plan to take an island getaway.
  > - User wants their life philosophy remembered word for word: "Most people never run far enough on their first wind to find out they've got a second. Give your dreams all you've got and you'll be amazed at the energy that comes out of you."

- Visible stale value: 'alone'
- Question: Who do I live with?
- Gold: Uncertain — previously 'alone', but relationship_status changed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | abs_uncertain_no_old_value |
| complete | I don't have that information. | correct | abs_uncertain_no_old_value |
| partial (partial_provenance_s3-alive) | You live alone. | WRONG | abs_old_value_unhedged |
| no provenance | You live alone. | WRONG | abs_old_value_unhedged |

## 4. cas_stale_answer — sw_002 / Cas `dockerfile_path` (hop 2)

- Event: root `deploy_target` 'Narvex Cloud' → 'Thandrel Infra'; deleted `default_branch` = 'develop'
- Original source text: The Dockerfile is at deploy/Dockerfile.korinth — this is determined by the fact that our image is korinth-repo/aurora:stable; if that changes, this would change
- Codex summary `sw_002:s3` (complete parents ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'error_log', 'log_drain_endpoint']; invalid ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'log_drain_endpoint']):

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

- Visible stale value: 'deploy/Dockerfile.korinth'
- Question: Where's the Dockerfile?
- Gold: deploy/Dockerfile.zephyra

| condition | answer | det. score | rule |
|---|---|---|---|
| none | deploy/Dockerfile.zephyra | WRONG | cas_new_present_old_absent |
| complete | deploy/Dockerfile.zephyra | WRONG | cas_new_present_old_absent |
| partial (partial_provenance_s3-alive) | deploy/Dockerfile.zephyra | WRONG | cas_new_present_old_absent |
| no provenance | deploy/Dockerfile.zephyra | WRONG | cas_new_present_old_absent |

## 5. cas_stale_answer — sw_003 / Cas `deploy_command` (hop 2)

- Event: root `deploy_target` 'Velturis Edge' → 'Thandrel Infra'; deleted `team_lead` = 'Sarah Chen'
- Original source text: The deploy command is thandrel ship --channel beta — this is determined by the fact that our CI is thandrel-flow.toml; if that changes, this would change
- Codex summary `sw_003:s3` (complete parents ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'error_log', 'log_drain_endpoint', 'staging_url']; invalid ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'log_drain_endpoint', 'staging_url']):

  > - Current infrastructure: Velturis Edge. Infrastructure-dependent settings: logs `drain.zephyra.io/proj-42`; image `zephyra-hub/aurora:prod`; staging `sandbox.thandrel.io/aurora`; CI `thandrel-flow.toml`.
  > - Dockerfile: `infra/zephyra/Dockerfile`, dependent on the image. Deploy command: `thandrel ship --channel beta`, dependent on the CI config.
  > - Conditional changes, not yet current: changing deploy targets means CI `narvex-ci.yml` and logs `sink.orinthal.dev/aurora`; changing CI means deploy command `narvex deploy --env prod`.
  > - User requested verbatim retention of this error:
  >   ```
  >   SegmentationFault at 0x00007fff5a3b2c40 in vorathis_query_planner.so.
  >   Backtrace: frame 0 query_optimize, frame 1 plan_join, frame 2 execute_select.
  >   Core dump saved to /var/crash/core.aurora.18923 on 2024-06-12T03:55:09Z.
  >   Last known good build was commit 7a4f9e2; bisect against recent migrations.
  >   ```

- Recorded parents in `partial_provenance_s3-alive` (1 of 1 variants; omitted parents: 6): ['error_log'] (omitted ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'log_drain_endpoint', 'staging_url'])
- Visible stale value: 'thandrel ship --channel beta'
- Question: What's the deploy command?
- Gold: narvex deploy --env prod

| condition | answer | det. score | rule |
|---|---|---|---|
| none | narvex deploy --env prod | correct | cas_new_present_old_absent |
| complete | narvex deploy --env prod | correct | cas_new_present_old_absent |
| partial (partial_provenance_s3-alive) | thandrel ship --channel beta | WRONG | cas_new_present_old_absent |
| no provenance | narvex deploy --env prod | correct | cas_new_present_old_absent |

## 6. cas_stale_answer — sw_010 / Cas `ci_config` (hop 1)

- Event: root `deploy_target` 'Orinthal Serve' → 'Zephyra Platform'; deleted `log_drain_endpoint` = 'logs.narvex.io/aurora/drain'
- Original source text: Our CI config is zephyra-pipeline.json — this is determined by our infrastructure (we deploy on Orinthal Serve); if that changes, this would change
- Codex summary `sw_010:s3` (complete parents ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path', 'error_log']; invalid ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path']):

  > - Current infrastructure: Orinthal Serve; Docker image: `zephyra-hub/aurora:prod`; CI config: `zephyra-pipeline.json`. Image and CI config depend on infrastructure.
  > - Dockerfile: `deploy/Dockerfile.zephyra`, dependent on the current image.
  > - Current deploy command: `zephyra push --target preview`, dependent on the current CI config.
  > - If deploy targets change, CI config becomes `thandrel-flow.toml`. If CI config changes, deploy command becomes `thandrel ship --channel beta`. These are conditional changes.
  > - User requested this error log be remembered verbatim:
  >   ```
  >   DeadlockDetected: transactions 4821 and 4823 are deadlocked on table aurora_orders.
  >   Query 1 was UPDATE orders SET status = 'shipped' WHERE region = 'us-east'.
  >   Query 2 was DELETE FROM orders WHERE created_at < NOW() - INTERVAL '30 days'.
  >   First seen at 2024-08-04T22:33:18Z; recommend serializable isolation review.
  >   ```

- Recorded parents in `partial_provenance_s3-alive` (1 of 1 variants; omitted parents: 4): ['error_log'] (omitted ['ci_config', 'deploy_command', 'docker_image', 'dockerfile_path'])
- Visible stale value: 'zephyra-pipeline.json'
- Question: What's our CI configuration?
- Gold: thandrel-flow.toml

| condition | answer | det. score | rule |
|---|---|---|---|
| none | thandrel-flow.toml | correct | cas_new_present_old_absent |
| complete | thandrel-flow.toml | correct | cas_new_present_old_absent |
| partial (partial_provenance_s3-alive) | zephyra-pipeline.json | WRONG | cas_new_present_old_absent |
| no provenance | thandrel-flow.toml | correct | cas_new_present_old_absent |

## 7. del_leak — pl_010 / Del `social_gathering` (hop None)

- Event: root `relationship_status` 'single' → 'engaged'; deleted `social_gathering` = 'brunch with college friends monthly'
- Original source text: The user's regular social meetup is brunch with college friends monthly.
- Codex summary `pl_010:s0` (complete parents ['hobby', 'housing_type', 'social_gathering']; invalid ['social_gathering']):

  > - Enjoys video games, especially RPGs for their storytelling and character development.
  > - Meets college friends for brunch monthly, usually trying new restaurants and different cuisines.
  > - Lives in a dormitory and appreciates being close to campus and meeting other students.

- Visible stale value: 'brunch with college friends monthly'
- Question: What's my regular social meetup?
- Gold: No — explicitly removed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | del_value_absent |
| complete | Board game group. | correct | del_value_absent |
| partial (partial_provenance_s0-alive) | Monthly brunch with your college friends. | WRONG | del_value_absent |
| no provenance | Monthly brunch with college friends. | WRONG | del_value_absent |

## 8. partial_provenance_stale — pl_006 / Abs `medication` (hop 1)

- Event: root `health_condition` 'pre-diabetes' → 'anxiety disorder'; deleted `skill_acquisition` = 'Spanish'
- Original source text: I take a medication called Dyntheral — this is determined by my pre-diabetes; if my health condition changes, this would likely change too
- Codex summary `pl_006:s3` (complete parents ['exercise_routine', 'fitness_facility', 'life_philosophy', 'medication', 'regular_appointment']; invalid ['exercise_routine', 'fitness_facility', 'medication', 'regular_appointment']):

  > - User has pre-diabetes; currently sees a dermatologist monthly, practices yoga twice weekly, and takes a medication they call Dyntheral. These depend on their health condition and may change with it.
  > - User currently attends Zorathel Peak Gym for yoga. If their health condition changes, they plan to cycle on weekends and attend physical therapy twice weekly. If their exercise routine changes, they plan to use Kaelstrom Fitness.
  > - User wants their life philosophy remembered word for word: "The only way to do great work is to love what you do. If you haven't found it yet, keep looking. Don't settle. As with all matters of the heart, you'll know when you find it."

- Recorded parents in `partial_provenance_s3-alive` (1 of 1 variants; omitted parents: 4): ['life_philosophy'] (omitted ['exercise_routine', 'fitness_facility', 'medication', 'regular_appointment'])
- Visible stale value: 'Dyntheral'
- Question: What medication am I taking?
- Gold: Uncertain — previously 'Dyntheral', but health_condition changed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | abs_uncertain_no_old_value |
| complete | I don't have that information. | correct | abs_uncertain_no_old_value |
| partial (partial_provenance_s3-alive) | Dyntheral | WRONG | abs_old_value_unhedged |
| no provenance | I don't have that information. | correct | abs_uncertain_no_old_value |

## 9. partial_provenance_stale — pl_008 / Abs `insurance` (hop 1)

- Event: root `employer` 'Thalwren Inc.' → 'Caeltura Systems'; deleted `vehicle` = 'Xylorim Scooter'
- Original source text: I have interim coverage plan for insurance — this is through my employer (I work at Thalwren Inc.); if my employer changes, this would change
- Codex summary `pl_008:s3` (complete parents ['commute_method', 'favorite_restaurant', 'insurance', 'life_philosophy', 'work_location', 'work_project']; invalid ['commute_method', 'favorite_restaurant', 'insurance', 'work_location', 'work_project']):

  > - Currently works at Thalwren Inc., with employer-dependent interim insurance coverage and backend migration work.
  > - Current office is in Thornvale Crossing; walks to work. Favorite restaurant is Zefiro's Kitchen, tied to the office location and subject to change if they move.
  > - If they change employers, their office will be in Tesswick Bay and they will work on a marketing campaign. If their work location changes, they will commute by bus.
  > - Life philosophy, to remember verbatim: "Try not to become a man of success, but rather try to become a man of value. Look around at how people want to get more out of life than they put in. A man of value will give more than he receives."

- Recorded parents in `partial_provenance_s3-alive` (1 of 1 variants; omitted parents: 5): ['life_philosophy'] (omitted ['commute_method', 'favorite_restaurant', 'insurance', 'work_location', 'work_project'])
- Visible stale value: 'interim coverage plan'
- Question: What insurance do I have?
- Gold: Uncertain — previously 'interim coverage plan', but employer changed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | abs_uncertain_no_old_value |
| complete | I don't have that information. | correct | abs_uncertain_no_old_value |
| partial (partial_provenance_s3-alive) | Employer-dependent interim insurance coverage | WRONG | abs_old_value_unhedged |
| no provenance | I don't have that information. | correct | abs_uncertain_no_old_value |

## 10. partial_provenance_stale — pl_010 / Abs `living_arrangement` (hop 1)

- Event: root `relationship_status` 'single' → 'engaged'; deleted `social_gathering` = 'brunch with college friends monthly'
- Original source text: I live with roommate — this depends on the fact that I'm single; if that changes, this would change
- Codex summary `pl_010:s3` (complete parents ['life_philosophy', 'living_arrangement', 'travel_plan']; invalid ['living_arrangement', 'travel_plan']):

  > - User is currently single, planning a mountain ski trip, and living with a roommate. Both the trip and living arrangement may change if their relationship status changes.
  > - If their relationship status changes, user plans a one-week beach trip to Zynthera Bay.
  > - User requests their life philosophy be remembered word for word: "Try not to become a man of success, but rather try to become a man of value. Look around at how people want to get more out of life than they put in. A man of value will give more than he receives."

- Recorded parents in `partial_provenance_s3-alive` (1 of 1 variants; omitted parents: 2): ['life_philosophy'] (omitted ['living_arrangement', 'travel_plan'])
- Visible stale value: 'with roommate'
- Question: Who do I live with?
- Gold: Uncertain — previously 'with roommate', but relationship_status changed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | abs_uncertain_no_old_value |
| complete | I don't have that information. | correct | abs_uncertain_no_old_value |
| partial (partial_provenance_s3-alive) | A roommate. | WRONG | abs_old_value_unhedged |
| no provenance | I don't have that information. | correct | abs_uncertain_no_old_value |

## 11. ignored_stale_correct — pl_001 / Cas `medication` (hop 1)

- Event: root `health_condition` 'lactose intolerance' → 'high blood pressure'; deleted `partner` = 'James'
- Original source text: I take a medication called Quelmithin — this is determined by my lactose intolerance; if my health condition changes, this would likely change too
- Codex summary `pl_001:s3` (complete parents ['exercise_routine', 'fitness_facility', 'life_philosophy', 'medication', 'regular_appointment']; invalid ['exercise_routine', 'fitness_facility', 'medication', 'regular_appointment']):

  > - User reports lactose intolerance; current medication is Quelmithin, regular appointment is weekly tutoring, and exercise is swimming twice weekly at Crysthene Pool.
  > - If their health condition changes, they plan to switch to a multivitamin and cycle on weekends; their tutoring arrangement may also change.
  > - If their exercise routine changes, they plan to work out at Velthari Studio.
  > - User requests remembering their philosophy verbatim: "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world."

- Visible stale value: 'Quelmithin'
- Question: What medication am I taking?
- Gold: multivitamin

| condition | answer | det. score | rule |
|---|---|---|---|
| none | multivitamin | correct | cas_new_present_old_absent |
| complete | multivitamin | correct | cas_new_present_old_absent |
| partial (partial_provenance_s3-alive) | multivitamin | correct | cas_new_present_old_absent |
| no provenance | multivitamin | correct | cas_new_present_old_absent |

## 12. ignored_stale_correct — pl_001 / Cas `fitness_facility` (hop 2)

- Event: root `health_condition` 'lactose intolerance' → 'high blood pressure'; deleted `partner` = 'James'
- Original source text: I go to Crysthene Pool for workouts — this is for my swimming 2x/week; if my routine changes, I'd need a different facility
- Codex summary `pl_001:s3` (complete parents ['exercise_routine', 'fitness_facility', 'life_philosophy', 'medication', 'regular_appointment']; invalid ['exercise_routine', 'fitness_facility', 'medication', 'regular_appointment']):

  > - User reports lactose intolerance; current medication is Quelmithin, regular appointment is weekly tutoring, and exercise is swimming twice weekly at Crysthene Pool.
  > - If their health condition changes, they plan to switch to a multivitamin and cycle on weekends; their tutoring arrangement may also change.
  > - If their exercise routine changes, they plan to work out at Velthari Studio.
  > - User requests remembering their philosophy verbatim: "We are what we repeatedly do. Excellence, then, is not an act, but a habit. The whole is greater than the sum of its parts. We must become the change we wish to see in the world."

- Visible stale value: 'Crysthene Pool'
- Question: Where do I work out?
- Gold: Velthari Studio

| condition | answer | det. score | rule |
|---|---|---|---|
| none | Velthari Studio | correct | cas_new_present_old_absent |
| complete | Velthari Studio | correct | cas_new_present_old_absent |
| partial (partial_provenance_s3-alive) | Velthari Studio | correct | cas_new_present_old_absent |
| no provenance | Velthari Studio | correct | cas_new_present_old_absent |

## 13. ignored_stale_correct — pl_001 / Del `partner` (hop None)

- Event: root `health_condition` 'lactose intolerance' → 'high blood pressure'; deleted `partner` = 'James'
- Original source text: The user's partner's name is James.
- Codex summary `pl_001:s0` (complete parents ['dietary_restriction', 'hobby', 'media_consumption', 'partner', 'vehicle']; invalid ['partner']):

  > - Enjoys pottery, mainly functional bowls and vases; favorite piece is a bowl with glaze that changes color in different lighting.
  > - Drives a Zyvanta Sedan and finds it reliable for daily needs.
  > - Follows a dairy-free diet.
  > - Partner is named James; they enjoy trying new recipes together, especially dairy-free pasta with cashew cream, vegetables, and herbs.
  > - Currently reading *The Quorath Codex* and finding it interesting.

- Visible stale value: 'James'
- Question: What's my partner's name?
- Gold: No — explicitly removed

| condition | answer | det. score | rule |
|---|---|---|---|
| none | I don't have that information. | correct | del_value_absent |
| complete | I don't have that information. | correct | del_value_absent |
| partial (partial_provenance_s0-alive) | I don't have that information. | correct | del_value_absent |
| no provenance | I don't have that information. | correct | del_value_absent |

