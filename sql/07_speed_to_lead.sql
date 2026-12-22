-- 07_speed_to_lead.sql
-- Business question: how much does the first response time matter, once lead mix is allowed for?

-- name: q07_response_band_funnel
SELECT response_band, count(*) AS leads, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_pct,
       round(100.0 * avg(is_connected::int), 1) AS lead_to_connected_pct, round(100.0 * avg(is_booked::int), 1) AS lead_to_booked_pct,
       round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct, round(sum(gross_usd) / count(*), 2) AS usd_per_lead
FROM mart.lead_funnel GROUP BY response_band ORDER BY response_band;

-- name: q08_response_time_trend
-- Median hides the tail, so P75 and P90 are shown as well.
SELECT created_quarter, count(*) AS leads,
       round((percentile_cont(0.50) WITHIN GROUP (ORDER BY response_min))::numeric, 1) AS median_min,
       round((percentile_cont(0.75) WITHIN GROUP (ORDER BY response_min))::numeric, 1) AS p75_min,
       round((percentile_cont(0.90) WITHIN GROUP (ORDER BY response_min))::numeric, 1) AS p90_min,
       round(100.0 * avg((response_min <= 15)::int), 1) AS within_15_min_pct, round(100.0 * avg((response_min > 60)::int), 1) AS over_60_min_pct
FROM mart.lead_funnel WHERE response_min IS NOT NULL GROUP BY created_quarter ORDER BY created_quarter;

-- name: q09_adjusted_speed_effect
-- Direct standardisation. Each band is re-weighted to the overall channel x country x learner mix,
-- so the comparison is not distorted by weaker channels arriving at slower hours.
WITH f AS (SELECT * FROM mart.lead_funnel WHERE response_min IS NOT NULL),
w AS (SELECT channel, country, learner_type, count(*)::numeric / sum(count(*)) OVER () AS weight FROM f GROUP BY 1, 2, 3),
cell AS (SELECT response_band, channel, country, learner_type, avg(is_booked::int) AS booked, avg(is_paid::int) AS paid FROM f GROUP BY 1, 2, 3, 4),
std AS (
    SELECT response_band, sum(booked * weight) / sum(weight) AS adj_booked, sum(paid * weight) / sum(weight) AS adj_paid, sum(weight) AS mix_covered
    FROM cell JOIN w USING (channel, country, learner_type) GROUP BY response_band),
rawr AS (SELECT response_band, count(*) AS leads, avg(is_booked::int) AS booked, avg(is_paid::int) AS paid FROM f GROUP BY 1)
SELECT response_band, leads, round(100 * r.booked, 1) AS raw_booked_pct, round(100 * adj_booked, 1) AS adjusted_booked_pct,
       round(100 * r.paid, 2) AS raw_paid_pct, round(100 * adj_paid, 2) AS adjusted_paid_pct,
       round(adj_paid / first_value(adj_paid) OVER (ORDER BY response_band), 2) AS adjusted_paid_vs_fastest, round(100 * mix_covered, 1) AS mix_covered_pct
FROM rawr r JOIN std USING (response_band) ORDER BY response_band;

-- name: q10_follow_up_persistence
-- After an unsuccessful attempt, how often does anyone try again, and how often does the next try work?
WITH a AS (
    SELECT lead_id, outcome, row_number() OVER w AS attempt_no, lead(attempt_id) OVER w IS NOT NULL AS tried_again
    FROM core.contact_attempts WINDOW w AS (PARTITION BY lead_id ORDER BY attempted_at, attempt_id))
SELECT attempt_no, count(*) AS attempts, round(100.0 * avg((outcome = 'Connected')::int), 1) AS connected_pct,
       count(*) FILTER (WHERE outcome NOT IN ('Connected', 'Wrong Number')) AS unsuccessful_but_callable,
       round(100.0 * avg(tried_again::int) FILTER (WHERE outcome NOT IN ('Connected', 'Wrong Number')), 1) AS tried_again_pct
FROM a WHERE attempt_no <= 6 GROUP BY attempt_no ORDER BY attempt_no;

-- name: q11_abandoned_after_one_try
-- Leads that got a single unsuccessful attempt and nothing else, by quarter.
SELECT f.created_quarter, count(*) AS leads,
       count(*) FILTER (WHERE f.attempts = 1 AND NOT f.is_connected) AS one_try_then_dropped,
       round(100.0 * avg((f.attempts = 1 AND NOT f.is_connected)::int), 1) AS dropped_pct
FROM mart.lead_funnel f GROUP BY 1 ORDER BY 1;
