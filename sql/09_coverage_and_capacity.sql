-- 09_coverage_and_capacity.sql
-- Business question: why did response time get worse? Demand by hour against advisors on duty by hour.

-- name: q14_hourly_demand_vs_coverage
-- Hours are on the Bengaluru clock (IST) because that is how the roster is planned.
WITH d AS (SELECT count(DISTINCT roster_date_ist) AS days FROM core.roster WHERE roster_date_ist BETWEEN '2025-07-01' AND '2026-09-30'),
h AS (SELECT generate_series(0, 23) AS hour_ist),
cov AS (
    -- a night shift runs past midnight, so each rostered hour is generated from the shift itself
    SELECT extract(hour FROM g AT TIME ZONE 'Asia/Kolkata')::int AS hour_ist, count(*) AS advisor_hours
    FROM core.roster r CROSS JOIN LATERAL generate_series(r.shift_start, r.shift_end - interval '1 hour', interval '1 hour') g
    WHERE r.attendance = 'Present' AND r.roster_date_ist BETWEEN '2025-07-01' AND '2026-09-30' GROUP BY 1)
SELECT h.hour_ist, count(f.lead_id) AS leads, round(count(f.lead_id)::numeric / d.days, 1) AS leads_per_day,
       round(coalesce(cov.advisor_hours, 0)::numeric / d.days, 1) AS avg_advisors_on_duty,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY f.response_min))::numeric, 1) AS median_response_min,
       round(100.0 * avg(f.is_booked::int), 1) AS lead_to_booked_pct, round(100.0 * avg(f.is_paid::int), 2) AS lead_to_paid_pct
FROM h CROSS JOIN d LEFT JOIN cov USING (hour_ist) LEFT JOIN mart.lead_funnel f USING (hour_ist)
GROUP BY h.hour_ist, d.days, cov.advisor_hours ORDER BY h.hour_ist;

-- name: q15_uncovered_window
-- Leads that arrive when nobody is rostered, against all other leads.
SELECT CASE WHEN advisors_on_duty = 0 THEN 'No advisor on duty' ELSE 'At least one advisor on duty' END AS coverage, count(*) AS leads,
       round(100.0 * count(*) / sum(count(*)) OVER (), 1) AS share_of_leads_pct,
       round(100.0 * avg((country IN ('United States', 'Canada'))::int), 1) AS north_america_pct,
       round((percentile_cont(0.5) WITHIN GROUP (ORDER BY response_min))::numeric, 1) AS median_response_min,
       round(100.0 * avg(is_booked::int), 1) AS lead_to_booked_pct, round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct
FROM mart.lead_funnel GROUP BY 1 ORDER BY 1;

-- name: q16_shift_load_by_quarter
-- New leads per advisor-hour by time block. The 04:00-09:00 block absorbs the overnight queue.
WITH blocks(block, h_from, h_to) AS (VALUES ('04-06 IST (no shift)', 4, 5), ('06-09 IST (morning only)', 6, 8), ('09-13 IST (morning only)', 9, 12), ('13-19 IST (day, overlap)', 13, 18), ('19-22 IST (day + night)', 19, 21), ('22-04 IST (night only)', 22, 27)),
sup AS (
    SELECT extract(year FROM g) || '-Q' || extract(quarter FROM g) AS q, extract(hour FROM g AT TIME ZONE 'Asia/Kolkata')::int AS h, count(*) AS adv_hours
    FROM core.roster r CROSS JOIN LATERAL generate_series(r.shift_start, r.shift_end - interval '1 hour', interval '1 hour') g WHERE r.attendance = 'Present' GROUP BY 1, 2),
dem AS (SELECT created_quarter AS q, hour_ist AS h, count(*) AS leads FROM mart.lead_funnel GROUP BY 1, 2),
j AS (
    SELECT b.block, d.q, sum(d.leads) AS leads, coalesce(sum(s.adv_hours), 0) AS adv_hours FROM dem d
    JOIN blocks b ON (CASE WHEN d.h < 4 THEN d.h + 24 ELSE d.h END) BETWEEN b.h_from AND b.h_to LEFT JOIN sup s ON s.q = d.q AND s.h = d.h GROUP BY 1, 2)
SELECT block, max(round(leads / nullif(adv_hours, 0), 2)) FILTER (WHERE q = '2025-Q3') AS leads_per_advisor_hour_q3_2025,
       max(round(leads / nullif(adv_hours, 0), 2)) FILTER (WHERE q = '2026-Q3') AS leads_per_advisor_hour_q3_2026,
       max(leads) FILTER (WHERE q = '2025-Q3') AS leads_q3_2025, max(leads) FILTER (WHERE q = '2026-Q3') AS leads_q3_2026,
       round(100.0 * (max(leads) FILTER (WHERE q = '2026-Q3') - max(leads) FILTER (WHERE q = '2025-Q3')) / max(leads) FILTER (WHERE q = '2025-Q3'), 1) AS lead_growth_pct
FROM j GROUP BY block ORDER BY block;

-- name: q17_morning_backlog
-- Leads still waiting for a first response when the morning shift starts at 06:00 IST.
WITH days AS (SELECT g::date AS d, (g::date + time '06:00') AT TIME ZONE 'Asia/Kolkata' AS shift_open FROM generate_series('2025-07-02'::date, '2026-09-30'::date, interval '1 day') g),
wait AS (
    SELECT days.d, count(f.lead_id) AS backlog FROM days
    LEFT JOIN mart.lead_funnel f ON f.response_min IS NOT NULL AND f.created_ts < days.shift_open AND f.created_ts > days.shift_open - interval '24 hours'
         AND f.created_ts + f.response_min * interval '1 minute' > days.shift_open GROUP BY days.d),
staff AS (SELECT roster_date_ist AS d, count(*) FILTER (WHERE attendance = 'Present') AS morning_advisors FROM core.roster WHERE shift_code = 'MORNING' GROUP BY 1)
SELECT extract(year FROM w.d) || '-Q' || extract(quarter FROM w.d) AS quarter, round(avg(w.backlog), 1) AS avg_backlog_at_6am, max(w.backlog) AS worst_day,
       round(avg(s.morning_advisors), 1) AS avg_morning_advisors, round(avg(w.backlog) / avg(s.morning_advisors), 1) AS queued_leads_per_advisor
FROM wait w JOIN staff s USING (d) GROUP BY 1 ORDER BY 1;

-- name: q18_headcount_vs_demand
-- Presence and lead volume indexed to July 2025 = 100.
WITH m AS (
    SELECT date_trunc('month', roster_date_ist)::date AS month, count(*) FILTER (WHERE attendance = 'Present')::numeric / count(DISTINCT roster_date_ist) AS advisors_per_day
    FROM core.roster WHERE roster_date_ist <= '2026-09-30' GROUP BY 1),
l AS (SELECT created_month AS month, count(*)::numeric / extract(day FROM created_month + interval '1 month' - interval '1 day') AS leads_per_day FROM mart.lead_funnel GROUP BY 1)
SELECT month, round(leads_per_day, 1) AS leads_per_day, round(advisors_per_day, 1) AS advisors_present_per_day, round(leads_per_day / advisors_per_day, 2) AS leads_per_advisor_day,
       round(100 * leads_per_day / first_value(leads_per_day) OVER (ORDER BY month)) AS leads_index, round(100 * advisors_per_day / first_value(advisors_per_day) OVER (ORDER BY month)) AS advisors_index
FROM m JOIN l USING (month) ORDER BY month;

-- name: q29_weekend_effect
-- Week-offs are concentrated on Saturday and Sunday, but demand does not fall by as much as staffing.
WITH d AS (SELECT roster_date_ist, extract(isodow FROM roster_date_ist) >= 6 AS is_weekend, count(*) FILTER (WHERE attendance = 'Present') AS present FROM core.roster WHERE roster_date_ist <= '2026-09-30' GROUP BY 1),
s AS (SELECT is_weekend, avg(present) AS advisors, count(*) AS days FROM d GROUP BY 1),
l AS (SELECT dow_ist >= 6 AS is_weekend, count(*) AS leads, avg((response_min <= 15)::int) AS fast, percentile_cont(0.5) WITHIN GROUP (ORDER BY response_min) AS med, avg(is_booked::int) AS booked FROM mart.lead_funnel GROUP BY 1)
SELECT CASE WHEN is_weekend THEN 'Saturday and Sunday (IST)' ELSE 'Monday to Friday (IST)' END AS day_type, round(leads::numeric / days, 1) AS leads_per_day, round(advisors, 1) AS advisors_present,
       round(leads::numeric / days / advisors, 1) AS leads_per_advisor, round(med::numeric, 1) AS median_response_min, round(100 * fast, 1) AS within_15_min_pct, round(100 * booked, 1) AS lead_to_booked_pct
FROM l JOIN s USING (is_weekend) ORDER BY is_weekend;
