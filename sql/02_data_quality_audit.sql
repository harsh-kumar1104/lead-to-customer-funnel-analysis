-- 02_data_quality_audit.sql
-- Counts every defect BEFORE anything is changed. The totals are the baseline that
-- 04_validation.sql reconciles against.

SET timezone = 'UTC';

-- name: dq01_defect_summary
-- One row per defect, with the share of the table affected and the planned treatment.
WITH d AS (
    SELECT 1 AS n, 'leads' AS table_name, 'Exact duplicate rows' AS defect,
           (SELECT count(*) - count(DISTINCT l.*) FROM raw.leads l) AS affected, 'Keep one row' AS treatment
    UNION ALL SELECT 2, 'leads', 'Internal QA test records',
           (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE email_domain = 'internal-qa.test'), 'Exclude'
    UNION ALL SELECT 3, 'leads', 'Timestamps in IST, DD/MM/YYYY (crm_v1)',
           (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE source_system = 'crm_v1'), 'Parse, convert Asia/Kolkata to UTC'
    UNION ALL SELECT 4, 'leads', 'Timestamps in US Eastern, MM/DD/YYYY (partner_feed)',
           (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE source_system = 'partner_feed'), 'Parse, convert America/New_York to UTC'
    UNION ALL SELECT 5, 'leads', 'Missing acquisition channel',
           (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE acquisition_channel IS NULL), 'Label "Unattributed", keep'
    UNION ALL SELECT 6, 'leads', 'Missing learner type',
           (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE learner_type IS NULL), 'Label "Unknown", keep'
    UNION ALL SELECT 7, 'leads', 'Missing device',
           (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE device IS NULL), 'Label "Unknown", keep'
    UNION ALL SELECT 8, 'contact_log', 'Exact duplicate rows',
           (SELECT count(*) - count(DISTINCT c.*) FROM raw.contact_log c), 'Keep one row'
    UNION ALL SELECT 9, 'contact_log', 'Lead ID not in leads table (orphan)',
           (SELECT count(DISTINCT attempt_id) FROM raw.contact_log c WHERE NOT EXISTS (SELECT 1 FROM raw.leads l WHERE l.lead_id = c.lead_id)), 'Exclude'
    UNION ALL SELECT 10, 'contact_log', 'Call duration of 4 hours or more',
           (SELECT count(DISTINCT attempt_id) FROM raw.contact_log WHERE call_duration_sec::int >= 14400), 'Set duration to NULL, keep the attempt'
    UNION ALL SELECT 11, 'trial_bookings', 'Exact duplicate rows',
           (SELECT count(*) - count(DISTINCT t.*) FROM raw.trial_bookings t), 'Keep one row'
    UNION ALL SELECT 12, 'trial_bookings', 'Trial scheduled about a year before it was booked',
           (SELECT count(DISTINCT trial_id) FROM raw.trial_bookings WHERE scheduled_start_utc::timestamp < booked_at_utc::timestamp - interval '300 days'), 'Add one year (January rollover typo)'
    UNION ALL SELECT 13, 'trial_bookings', 'Rating stored as 0 on a 1-5 scale',
           (SELECT count(DISTINCT trial_id) FROM raw.trial_bookings WHERE trial_rating = '0'), 'Set to NULL'
    UNION ALL SELECT 14, 'payments', 'Failed attempts',
           (SELECT count(*) FROM raw.payments WHERE payment_status = 'Failed'), 'Exclude from revenue'
    UNION ALL SELECT 15, 'payments', 'Duplicate gateway webhook (same reference, new payment ID)',
           (SELECT count(*) - count(DISTINCT gateway_reference) FROM raw.payments), 'Keep first payment ID per reference'
    UNION ALL SELECT 16, 'payments', 'Missing currency',
           (SELECT count(DISTINCT gateway_reference) FROM raw.payments WHERE currency IS NULL), 'Derive from student country'
    UNION ALL SELECT 17, 'payments', 'Discount stored as percent text',
           (SELECT count(*) FROM raw.payments WHERE discount_pct LIKE '%\%'), 'Convert to a fraction'
), t AS (
    SELECT 'leads' AS table_name, count(*) AS total_rows FROM raw.leads UNION ALL SELECT 'contact_log', count(*) FROM raw.contact_log
    UNION ALL SELECT 'trial_bookings', count(*) FROM raw.trial_bookings UNION ALL SELECT 'payments', count(*) FROM raw.payments
)
SELECT d.n, d.table_name, d.defect, d.affected, t.total_rows, round(100.0 * d.affected / t.total_rows, 2) AS pct_of_table, d.treatment
FROM d JOIN t USING (table_name) ORDER BY d.n;

-- name: dq02_label_variants
-- How many spellings exist for fields that should have a short, fixed list.
SELECT 'country' AS field, count(DISTINCT country) AS distinct_spellings, 7 AS expected_values FROM raw.leads
UNION ALL SELECT 'acquisition_channel', count(DISTINCT acquisition_channel), 6 FROM raw.leads
UNION ALL SELECT 'subject', count(DISTINCT subject), 15 FROM raw.leads
UNION ALL SELECT 'trial_status', count(DISTINCT trial_status), 6 FROM raw.trial_bookings
UNION ALL SELECT 'contact outcome', count(DISTINCT outcome), 6 FROM raw.contact_log
UNION ALL SELECT 'attendance', count(DISTINCT attendance), 3 FROM raw.advisor_roster
ORDER BY 1;
