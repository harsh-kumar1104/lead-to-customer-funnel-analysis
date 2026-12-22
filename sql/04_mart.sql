-- 04_mart.sql
-- One row per genuine enquiry with its full journey. Every KPI in the project reads from here,
-- so each metric has exactly one definition.

SET timezone = 'UTC';
DROP SCHEMA IF EXISTS mart CASCADE;
CREATE SCHEMA mart;
CREATE INDEX IF NOT EXISTS roster_time_idx ON core.roster (shift_start, shift_end) WHERE attendance = 'Present';

CREATE TABLE mart.lead_funnel AS
WITH contact AS (
    SELECT lead_id, count(*) AS attempts, min(attempted_at) AS first_attempt_at,
           (array_agg(is_clock_skew ORDER BY attempted_at))[1] AS first_is_skewed,
           (array_agg(advisor_id ORDER BY attempted_at))[1] AS first_advisor_id,
           bool_or(outcome = 'Connected') AS connected,
           (array_agg(outcome ORDER BY attempted_at))[1] = 'Connected' AS connected_first_try
    FROM core.contact_attempts GROUP BY lead_id),
trial AS (
    SELECT lead_id, count(*) AS trials_booked, bool_or(trial_status = 'Completed') AS attended,
           min(booked_at) AS first_booked_at, bool_or(payment_link_at IS NOT NULL) AS link_sent
    FROM core.trials GROUP BY lead_id),
duty AS (
    SELECT l.lead_id, count(r.advisor_id) AS advisors_on_duty
    FROM core.leads l LEFT JOIN core.roster r ON r.attendance = 'Present' AND l.created_ts >= r.shift_start AND l.created_ts < r.shift_end
    GROUP BY l.lead_id),
base AS (
    SELECT l.lead_id, l.created_ts, date_trunc('month', l.created_ts)::date AS created_month,
           extract(year FROM l.created_ts) || '-Q' || extract(quarter FROM l.created_ts) AS created_quarter,
           extract(hour FROM l.created_ts AT TIME ZONE 'Asia/Kolkata')::int AS hour_ist,
           extract(isodow FROM l.created_ts AT TIME ZONE 'Asia/Kolkata')::int AS dow_ist,
           extract(hour FROM l.created_ts AT TIME ZONE l.student_timezone)::int AS hour_local,
           l.country, l.channel, l.subject, s.subject_group, l.learner_type, l.device, l.entry_point,
           coalesce(l.assigned_advisor_id, c.first_advisor_id) AS advisor_id, d.advisors_on_duty,
           coalesce(c.attempts, 0) AS attempts, c.connected_first_try,
           -- GREATEST ignores NULLs, so uncontacted leads must be excluded first or they would score 0 minutes.
           CASE WHEN c.first_attempt_at IS NULL OR c.first_is_skewed THEN NULL
                ELSE round(greatest(extract(epoch FROM c.first_attempt_at - l.created_ts), 0) / 60.0, 2) END AS response_min,
           -- A booking proves contact even when the call record itself was lost to an orphaned ID.
           (c.lead_id IS NOT NULL OR t.lead_id IS NOT NULL) AS is_contacted,
           (coalesce(c.connected, false) OR t.lead_id IS NOT NULL) AS is_connected,
           t.lead_id IS NOT NULL AS is_booked, coalesce(t.attended, false) AS is_attended, p.lead_id IS NOT NULL AS is_paid,
           coalesce(p.amount_usd, 0) AS gross_usd,
           CASE WHEN p.payment_status = 'Paid' THEN p.amount_usd ELSE 0 END AS net_usd,
           p.lessons
    FROM core.leads l
    JOIN core.dim_subject s USING (subject) JOIN duty d USING (lead_id)
    LEFT JOIN contact c USING (lead_id) LEFT JOIN trial t USING (lead_id) LEFT JOIN core.payments p USING (lead_id))
SELECT b.*,
       CASE WHEN NOT is_contacted THEN '7 Never contacted' WHEN response_min IS NULL THEN '8 Time unknown'
            WHEN response_min <= 5 THEN '1 Within 5 min' WHEN response_min <= 15 THEN '2 5-15 min' WHEN response_min <= 30 THEN '3 15-30 min'
            WHEN response_min <= 60 THEN '4 30-60 min' WHEN response_min <= 240 THEN '5 1-4 hours' ELSE '6 Over 4 hours' END AS response_band
FROM base b;
ALTER TABLE mart.lead_funnel ADD PRIMARY KEY (lead_id);

CREATE TABLE mart.trial_detail AS
SELECT t.trial_id, t.lead_id, t.trial_sequence, f.created_quarter, f.country, f.channel, f.subject, f.subject_group, f.learner_type,
       t.trial_status, t.trial_rating, tu.is_supertutor, tu.hourly_rate_usd,
       round(extract(epoch FROM t.scheduled_at - t.booked_at) / 3600.0, 1) AS lag_hours,
       round(extract(epoch FROM t.allotted_at - t.booked_at) / 3600.0, 2) AS allotment_hours,
       t.reminder_at IS NOT NULL AS reminder_sent,
       t.payment_link_at IS NOT NULL AS link_sent,
       round(extract(epoch FROM t.payment_link_at - (t.scheduled_at + interval '55 minutes')) / 3600.0, 2) AS link_delay_hours,
       p.payment_id IS NOT NULL AS is_paid, coalesce(p.amount_usd, 0) AS gross_usd
FROM core.trials t JOIN mart.lead_funnel f USING (lead_id)
LEFT JOIN core.tutors tu USING (tutor_id) LEFT JOIN core.payments p USING (trial_id);
ALTER TABLE mart.trial_detail ADD PRIMARY KEY (trial_id);
ANALYZE;
