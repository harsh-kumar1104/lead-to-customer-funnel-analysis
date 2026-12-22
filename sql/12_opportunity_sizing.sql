-- 12_opportunity_sizing.sql
-- Business question: what is each fix worth over a year?
-- Base: the latest 12 months of leads (Oct 2025 to Sep 2026). These are PROJECTIONS, not results.
-- realisation = share of the observed gap we expect to capture. The gaps are associations, so 100% is never assumed.

-- name: q27_opportunity_sizing
WITH a AS (  -- assumptions, mirrored in excel/trial_funnel_model.xlsx
    SELECT 0.60 AS real_speed, 0.50 AS real_followup, 0.60 AS real_reminder, 0.50 AS real_link),
f AS (SELECT * FROM mart.lead_funnel WHERE created_ts >= '2025-10-01+00'),
v AS (SELECT sum(gross_usd) / sum(is_paid::int) AS usd_per_customer, sum(is_paid::int)::numeric / sum(is_attended::int) AS attended_to_paid,
             sum(is_paid::int)::numeric / sum(is_booked::int) AS booked_to_paid, sum(is_booked::int)::numeric / sum(is_connected::int) AS connected_to_booked FROM f),
ref AS (SELECT channel, avg(is_paid::int) AS paid_ref FROM f WHERE response_min <= 15 GROUP BY 1),
speed AS (  -- leads answered after 60 minutes, moved to the 0-15 minute rate of their own channel
    SELECT count(*) AS leads, sum(r.paid_ref - x.paid_rate) AS extra FROM f JOIN ref r USING (channel)
    JOIN (SELECT channel, avg(is_paid::int) AS paid_rate FROM f WHERE response_min > 60 GROUP BY 1) x USING (channel) WHERE f.response_min > 60),
second AS (  -- observed connect rate of second attempts, applied to leads dropped after one unsuccessful, callable attempt
    SELECT avg((outcome = 'Connected')::int) AS rate2 FROM (SELECT outcome, row_number() OVER (PARTITION BY lead_id ORDER BY attempted_at, attempt_id) AS n FROM core.contact_attempts) z WHERE n = 2),
drops AS (
    SELECT count(*) AS leads FROM f JOIN core.contact_attempts c USING (lead_id) WHERE f.attempts = 1 AND NOT f.is_connected AND c.outcome <> 'Wrong Number'),
rem AS (  -- trials without a reminder, moved to the with-reminder completion rate of the same wait band
    SELECT sum(n) AS trials, sum(n * (r1 - r0)) AS extra FROM (
        SELECT width_bucket(lag_hours, ARRAY[0, 24, 48, 96]) AS b, count(*) FILTER (WHERE NOT reminder_sent) AS n,
               avg((trial_status = 'Completed')::int) FILTER (WHERE reminder_sent) AS r1, avg((trial_status = 'Completed')::int) FILTER (WHERE NOT reminder_sent) AS r0
        FROM mart.trial_detail JOIN f USING (lead_id) WHERE trial_status <> 'No Tutor Allotted' AND lag_hours > 5 GROUP BY 1) q),
lnk AS (  -- links sent after 2 hours, moved to the within-2-hours rate
    -- "Never sent" is left out on purpose: a parent who already said no gets no link, so counting it would inflate the gain.
    SELECT count(*) FILTER (WHERE link_delay_hours > 2) AS trials,
           count(*) FILTER (WHERE link_delay_hours > 2) * (avg(t.is_paid::int) FILTER (WHERE link_delay_hours <= 2) - avg(t.is_paid::int) FILTER (WHERE link_delay_hours > 2)) AS extra
    FROM mart.trial_detail t JOIN f USING (lead_id) WHERE trial_status = 'Completed'),
o AS (
    SELECT 1 AS n, 'Answer every lead within 15 minutes' AS lever, speed.leads AS records_affected, speed.extra AS max_extra_customers, real_speed AS realisation FROM speed, a
    UNION ALL SELECT 2, 'Second attempt for every missed lead', drops.leads, drops.leads * rate2 * connected_to_booked * booked_to_paid, real_followup FROM drops, second, v, a
    UNION ALL SELECT 3, 'Automatic reminder for every trial', rem.trials, rem.extra * attended_to_paid, real_reminder FROM rem, v, a
    UNION ALL SELECT 4, 'Payment link within 2 hours of the trial', lnk.trials, lnk.extra, real_link FROM lnk, a)
SELECT o.n, o.lever, o.records_affected, round(o.max_extra_customers) AS max_extra_customers, o.realisation, round(o.max_extra_customers * o.realisation) AS expected_extra_customers,
       round(v.usd_per_customer, 2) AS usd_per_first_package, round(o.max_extra_customers * o.realisation * v.usd_per_customer) AS expected_extra_usd
FROM o CROSS JOIN v ORDER BY o.n;

-- name: q28_baseline_last_12_months
SELECT count(*) AS leads, sum(is_booked::int) AS booked, sum(is_attended::int) AS attended, sum(is_paid::int) AS paid, round(100.0 * avg(is_paid::int), 2) AS lead_to_paid_pct,
       round(sum(gross_usd)) AS first_package_usd, round(sum(net_usd)) AS net_of_refunds_usd, round(sum(gross_usd) / sum(is_paid::int), 2) AS usd_per_customer
FROM mart.lead_funnel WHERE created_ts >= '2025-10-01+00';
