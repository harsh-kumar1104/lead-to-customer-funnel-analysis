-- 06_funnel_performance.sql
-- Business question: is conversion really falling, and at which step?
-- Q3 2025 and Q3 2026 are compared because they cover the same season (back to school).

-- name: q01_quarterly_funnel
-- Stage counts and step rates for each quarter of lead creation.
SELECT created_quarter, count(*) AS leads,
       count(*) FILTER (WHERE is_contacted) AS contacted, count(*) FILTER (WHERE is_connected) AS connected,
       count(*) FILTER (WHERE is_booked) AS booked, count(*) FILTER (WHERE is_attended) AS attended, count(*) FILTER (WHERE is_paid) AS paid,
       round(100.0 * avg(is_connected::int), 1) AS lead_to_connected_pct,
       round(100.0 * avg(is_booked::int), 1) AS lead_to_booked_pct,
       round(100.0 * sum(is_attended::int) / sum(is_booked::int), 1) AS booked_to_attended_pct,
       round(100.0 * sum(is_paid::int) / sum(is_attended::int), 1) AS attended_to_paid_pct,
       round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct,
       round(sum(gross_usd)) AS first_package_usd, round(sum(gross_usd) / count(*), 2) AS usd_per_lead
FROM mart.lead_funnel GROUP BY created_quarter ORDER BY created_quarter;

-- name: q02_which_step_caused_the_drop
-- Lead-to-paid is the product of five step rates, so ln(change) adds up across steps.
-- contribution_pct says how much of the total decline each step explains.
WITH s AS (
    SELECT created_quarter AS q, count(*)::numeric AS n0, sum(is_contacted::int)::numeric AS n1, sum(is_connected::int)::numeric AS n2,
           sum(is_booked::int)::numeric AS n3, sum(is_attended::int)::numeric AS n4, sum(is_paid::int)::numeric AS n5
    FROM mart.lead_funnel WHERE created_quarter IN ('2025-Q3', '2026-Q3') GROUP BY 1),
r AS (
    SELECT q, step_no, step, rate FROM s CROSS JOIN LATERAL (VALUES
        (1, 'Lead to contacted', n1 / n0), (2, 'Contacted to connected', n2 / n1), (3, 'Connected to trial booked', n3 / n2),
        (4, 'Trial booked to attended', n4 / n3), (5, 'Attended to paid', n5 / n4)) v(step_no, step, rate)),
p AS (
    SELECT step_no, step, max(rate) FILTER (WHERE q = '2025-Q3') AS r0, max(rate) FILTER (WHERE q = '2026-Q3') AS r1 FROM r GROUP BY 1, 2)
SELECT step_no, step, round(100 * r0, 1) AS q3_2025_pct, round(100 * r1, 1) AS q3_2026_pct, round(100 * (r1 - r0), 1) AS change_pp,
       round(100 * ln(r1 / r0) / sum(ln(r1 / r0)) OVER (), 1) AS contribution_pct
FROM p ORDER BY step_no;

-- name: q03_monthly_trend
-- Monthly conversion with a 3-month average and the change on the same month last year.
WITH m AS (
    SELECT created_month, count(*) AS leads, sum(is_paid::int) AS paid, 100.0 * avg(is_paid::int) AS l2p, 100.0 * avg(is_booked::int) AS l2b,
           percentile_cont(0.5) WITHIN GROUP (ORDER BY response_min) AS median_response
    FROM mart.lead_funnel GROUP BY 1)
SELECT created_month, leads, paid, round(l2b, 1) AS lead_to_booked_pct, round(l2p, 2) AS lead_to_paid_pct,
       round(avg(l2p) OVER (ORDER BY created_month ROWS BETWEEN 2 PRECEDING AND CURRENT ROW), 2) AS lead_to_paid_3m_avg,
       round(median_response::numeric, 1) AS median_response_min,
       round(100.0 * (leads - lag(leads, 12) OVER (ORDER BY created_month)) / lag(leads, 12) OVER (ORDER BY created_month), 1) AS leads_yoy_pct,
       round(l2p - lag(l2p, 12) OVER (ORDER BY created_month), 2) AS lead_to_paid_yoy_pp
FROM m ORDER BY created_month;

-- name: q04_channel_performance
-- Share of leads against share of customers: a gap below 1.0 in the index means a weak channel.
SELECT channel, count(*) AS leads, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_of_leads_pct,
       round(100.0 * sum(is_paid::int) / sum(sum(is_paid::int)) OVER (), 1) AS share_of_customers_pct,
       round((1.0 * sum(is_paid::int) / sum(sum(is_paid::int)) OVER ()) / (1.0 * count(*) / sum(count(*)) OVER ()), 2) AS conversion_index,
       round(100.0 * avg(is_booked::int), 1) AS lead_to_booked_pct, round(100.0 * sum(is_attended::int) / sum(is_booked::int), 1) AS booked_to_attended_pct,
       round(100.0 * sum(is_paid::int) / sum(is_attended::int), 1) AS attended_to_paid_pct, round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct,
       round(sum(gross_usd) / count(*), 2) AS usd_per_lead
FROM mart.lead_funnel GROUP BY channel ORDER BY lead_to_paid_pct DESC;

-- name: q05_country_performance
SELECT country, count(*) AS leads, round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_of_leads_pct,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY response_min))::numeric, 1) AS median_response_min,
       round(100.0 * avg((response_min <= 15)::int), 1) AS within_15_min_pct, round(100.0 * avg(is_booked::int), 1) AS lead_to_booked_pct,
       round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct, round(sum(gross_usd) / nullif(sum(is_paid::int), 0), 0) AS avg_first_package_usd,
       rank() OVER (ORDER BY avg(is_paid::int) DESC) AS conversion_rank
FROM mart.lead_funnel GROUP BY country ORDER BY leads DESC;

-- name: q06_subject_performance
-- Best and worst subject inside each group.
SELECT subject_group, subject, count(*) AS leads, round(100.0 * avg(is_booked::int), 1) AS lead_to_booked_pct,
       round(100.0 * sum(is_paid::int) / sum(is_attended::int), 1) AS attended_to_paid_pct, round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct,
       round(sum(gross_usd) / count(*), 2) AS usd_per_lead, rank() OVER (PARTITION BY subject_group ORDER BY sum(gross_usd) / count(*) DESC) AS value_rank_in_group
FROM mart.lead_funnel GROUP BY subject_group, subject ORDER BY subject_group, value_rank_in_group;

-- name: q30_cost_of_the_decline
-- What the lower rate cost in Q3 2026: customers and first-package value lost against the Q3 2025 rate.
WITH q AS (SELECT created_quarter AS q, count(*)::numeric AS leads, sum(is_paid::int)::numeric AS paid, sum(gross_usd) AS usd FROM mart.lead_funnel WHERE created_quarter IN ('2025-Q3', '2026-Q3') GROUP BY 1)
SELECT n.leads AS leads_q3_2026, n.paid AS paid_q3_2026, round(n.leads * b.paid / b.leads) AS paid_at_q3_2025_rate, round(n.leads * b.paid / b.leads - n.paid) AS customers_lost,
       round(n.usd / n.paid, 2) AS usd_per_customer, round((n.leads * b.paid / b.leads - n.paid) * n.usd / n.paid) AS first_package_usd_lost
FROM q n JOIN q b ON n.q = '2026-Q3' AND b.q = '2025-Q3';
