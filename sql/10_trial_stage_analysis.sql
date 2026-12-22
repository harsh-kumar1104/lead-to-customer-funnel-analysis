-- 10_trial_stage_analysis.sql
-- Business question: after a trial is booked, what separates trials that happen and convert from those that do not?

-- name: q19_wait_for_trial_vs_attendance
SELECT CASE WHEN lag_hours <= 24 THEN '1 Within 24 h' WHEN lag_hours <= 48 THEN '2 24-48 h' WHEN lag_hours <= 96 THEN '3 2-4 days' ELSE '4 Over 4 days' END AS wait_band,
       count(*) AS trials, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_pct, round(100.0 * avg((trial_status = 'Completed')::int), 1) AS completed_pct,
       round(100.0 * avg((trial_status IN ('Student No Show', 'Cancelled by Student'))::int), 1) AS student_lost_pct,
       round(100.0 * avg((trial_status = 'Completed')::int) FILTER (WHERE reminder_sent), 1) AS completed_with_reminder_pct,
       round(100.0 * avg((trial_status = 'Completed')::int) FILTER (WHERE NOT reminder_sent), 1) AS completed_without_reminder_pct,
       round(100.0 * avg(reminder_sent::int), 1) AS reminder_coverage_pct
FROM mart.trial_detail WHERE trial_status <> 'No Tutor Allotted' GROUP BY 1 ORDER BY 1;

-- name: q20_trial_status_mix
SELECT trial_status, count(*) AS trials, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_pct FROM mart.trial_detail GROUP BY 1 ORDER BY 2 DESC;

-- name: q21_tutor_allotment_by_subject
-- Slow allotment pushes the trial out, which lowers attendance. This is picked up in Project 2.
SELECT subject, count(*) AS trials, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY allotment_hours))::numeric, 1) AS median_allotment_h,
       round((percentile_cont(0.9) WITHIN GROUP (ORDER BY allotment_hours))::numeric, 1) AS p90_allotment_h, round(100.0 * avg((trial_status = 'No Tutor Allotted')::int), 1) AS no_tutor_pct,
       round(avg(lag_hours), 1) AS avg_wait_h, round(100.0 * avg((trial_status = 'Completed')::int), 1) AS completed_pct
FROM mart.trial_detail GROUP BY subject ORDER BY median_allotment_h DESC;

-- name: q22_payment_link_speed
-- Payment link delay after the trial ends, split by tutor tier so better tutors do not explain the gap.
SELECT CASE WHEN NOT link_sent THEN '5 Never sent' WHEN link_delay_hours <= 2 THEN '1 Within 2 h' WHEN link_delay_hours <= 12 THEN '2 2-12 h' WHEN link_delay_hours <= 24 THEN '3 12-24 h' ELSE '4 Over 24 h' END AS link_band,
       count(*) AS completed_trials, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_pct, round(100.0 * avg(is_paid::int), 1) AS trial_to_paid_pct,
       round(100.0 * avg(is_paid::int) FILTER (WHERE is_supertutor), 1) AS supertutor_pct, round(100.0 * avg(is_paid::int) FILTER (WHERE NOT is_supertutor), 1) AS other_tutor_pct
FROM mart.trial_detail WHERE trial_status = 'Completed' GROUP BY 1 ORDER BY 1;

-- name: q23_rating_and_tier
SELECT coalesce(trial_rating::text, 'Not rated') AS trial_rating, count(*) AS completed_trials, round(100.0 * avg(is_paid::int), 1) AS trial_to_paid_pct,
       round(100.0 * avg(is_supertutor::int), 1) AS supertutor_share_pct
FROM mart.trial_detail WHERE trial_status = 'Completed' GROUP BY 1 ORDER BY 1 DESC;

-- name: q24_trial_quality_over_time
-- Tests the competing explanation "trials got worse". Flat lines here rule it out.
SELECT created_quarter, count(*) AS completed_trials, round(avg(trial_rating), 2) AS avg_rating, round(100.0 * avg((trial_rating <= 3)::int), 1) AS low_rating_pct,
       round(100.0 * avg(is_supertutor::int), 1) AS supertutor_pct, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY link_delay_hours))::numeric, 1) AS median_link_delay_h,
       round(100.0 * avg(is_paid::int), 1) AS trial_to_paid_pct
FROM mart.trial_detail WHERE trial_status = 'Completed' GROUP BY 1 ORDER BY 1;
