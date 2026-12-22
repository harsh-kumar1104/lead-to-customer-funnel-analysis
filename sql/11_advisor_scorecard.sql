-- 11_advisor_scorecard.sql
-- Business question: who books more than their leads and shift would predict?
-- A raw ranking punishes advisors who inherit the overnight queue, so each advisor is compared with an expected rate.

-- name: q25_advisor_scorecard
WITH f AS (SELECT * FROM mart.lead_funnel WHERE advisor_id IS NOT NULL AND response_min IS NOT NULL),
bench AS (SELECT channel, response_band, avg(is_booked::int) AS exp_rate FROM f GROUP BY 1, 2),
a AS (
    SELECT f.advisor_id, count(*) AS leads, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY f.response_min))::numeric, 1) AS median_response_min,
           avg(f.is_booked::int) AS actual, avg(b.exp_rate) AS expected, sum(f.gross_usd) AS usd,
           avg((f.attempts > 1)::int) FILTER (WHERE NOT coalesce(f.connected_first_try, false)) AS follow_up
    FROM f JOIN bench b USING (channel, response_band) GROUP BY f.advisor_id)
SELECT a.advisor_id, ad.shift_code, a.leads, a.median_response_min, round(100 * actual, 1) AS booked_pct, round(100 * expected, 1) AS expected_booked_pct,
       round(100 * (actual - expected), 1) AS vs_expected_pp, round((actual - expected) / sqrt(expected * (1 - expected) / a.leads), 1) AS z_score,
       round(100 * follow_up, 1) AS followed_up_after_miss_pct, round(usd / a.leads, 2) AS usd_per_lead,
       rank() OVER (ORDER BY actual DESC) AS raw_rank, rank() OVER (ORDER BY actual - expected DESC) AS fair_rank
FROM a JOIN core.advisors ad USING (advisor_id) WHERE a.leads >= 300 ORDER BY fair_rank;

-- name: q26_shift_comparison
SELECT ad.shift_code, count(DISTINCT f.advisor_id) AS advisors, count(*) AS leads, round((percentile_cont(0.5) WITHIN GROUP (ORDER BY f.response_min))::numeric, 1) AS median_response_min,
       round(100.0 * avg(f.is_booked::int), 1) AS lead_to_booked_pct, round(100.0 * avg(f.is_paid::int), 2) AS lead_to_paid_pct
FROM mart.lead_funnel f JOIN core.advisors ad USING (advisor_id) GROUP BY 1 ORDER BY 4;
