# Query index

Run the files in number order. `python/02_run_sql.py` does this and saves each named query to `analysis/query_results/`.

| File | Purpose |
|---|---|
| `01_schema_and_load.sql` | Loads the exports as plain text |
| `02_data_quality_audit.sql` | Counts every defect before anything is changed |
| `03_cleaning.sql` | Typed, de-duplicated tables with primary and foreign keys |
| `04_mart.sql` | One row per lead with its full journey, one definition per metric |
| `05_validation.sql` | 21 pass or fail checks |
| `06` to `12` | Analysis, listed below |

| Query | Business question |
|---|---|
| `dq01`, `dq02` | How dirty is the data, and how will each defect be treated? |
| `qa01`, `qa02` | Do the clean tables reconcile to the raw files? |
| `q01_quarterly_funnel` | How do stage counts and step rates move by quarter? |
| `q02_which_step_caused_the_drop` | How much of the fall does each step explain? |
| `q03_monthly_trend` | What is the trend once seasonality is allowed for? |
| `q04_channel_performance` | Which channels bring customers, not just leads? |
| `q05_country_performance` | Which countries wait longest and convert least? |
| `q06_subject_performance` | Which subject is worth most per lead in each group? |
| `q07_response_band_funnel` | How does conversion change with waiting time? |
| `q08_response_time_trend` | Is response time worse in the middle, in the tail, or both? |
| `q09_adjusted_speed_effect` | Does the speed effect survive an equal lead mix? |
| `q10_follow_up_persistence` | Do advisors try again, and does it work? |
| `q11_abandoned_after_one_try` | How many leads get one try and nothing else? |
| `q12_channel_mix_vs_rate` | How much of the fall is channel mix? |
| `q13_joint_decomposition` | How much is response time, channel mix, or neither? |
| `q14_hourly_demand_vs_coverage` | Are advisors on duty when leads arrive? |
| `q15_uncovered_window` | What happens to leads that arrive with nobody on duty? |
| `q16_shift_load_by_quarter` | Which time block is overloaded? |
| `q17_morning_backlog` | How big is the queue at 06:00 IST? |
| `q18_headcount_vs_demand` | Did staffing keep up with demand? |
| `q19_wait_for_trial_vs_attendance` | Do long waits and missing reminders lower attendance? |
| `q20_trial_status_mix` | How do trials end? |
| `q21_tutor_allotment_by_subject` | Where is tutor allotment slow? |
| `q22_payment_link_speed` | Does a late payment link cost sales? |
| `q23_rating_and_tier` | Do ratings and tutor tier predict payment? |
| `q24_trial_quality_over_time` | Did trials get worse? |
| `q25_advisor_scorecard` | Who beats the rate their leads predict? |
| `q26_shift_comparison` | How do the three shifts compare? |
| `q27_opportunity_sizing` | What is each fix worth in a year? |
| `q28_baseline_last_12_months` | What is the base for the impact model? |
| `q29_weekend_effect` | Is weekend cover thinner than demand needs? |
| `q30_cost_of_the_decline` | What did the lower rate cost in Q3 2026? |
