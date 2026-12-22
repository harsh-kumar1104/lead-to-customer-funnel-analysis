-- 05_validation.sql
-- 21 checks on keys, reconciliation and business logic. The pipeline stops if any check fails.

-- name: qa01_validation_checks
WITH c AS (
    SELECT 1 AS n, 'Reconciliation' AS area, 'Raw lead rows = genuine leads + duplicates + test leads + resubmissions' AS check_name,
        (SELECT count(*) FROM raw.leads)::numeric AS expected,
        ((SELECT count(*) FROM core.leads) + (SELECT count(*) - count(DISTINCT l.*) FROM raw.leads l)
         + (SELECT count(DISTINCT lead_id) FROM raw.leads WHERE email_domain = 'internal-qa.test')
         + (SELECT count(*) FROM core.lead_merge_map WHERE raw_lead_id <> lead_id))::numeric AS actual
    UNION ALL SELECT 2, 'Reconciliation', 'Unique raw trials = clean trials', (SELECT count(DISTINCT trial_id) FROM raw.trial_bookings), (SELECT count(*) FROM core.trials)
    UNION ALL SELECT 3, 'Reconciliation', 'Unique successful gateway references = clean payments', (SELECT count(DISTINCT gateway_reference) FROM raw.payments WHERE payment_status <> 'Failed'), (SELECT count(*) FROM core.payments)
    UNION ALL SELECT 4, 'Reconciliation', 'Contact attempts in mart = contact attempts in core', (SELECT count(*) FROM core.contact_attempts), (SELECT sum(attempts) FROM mart.lead_funnel)
    UNION ALL SELECT 5, 'Reconciliation', 'Gross USD in mart = gross USD in core.payments', (SELECT sum(amount_usd) FROM core.payments), (SELECT sum(gross_usd) FROM mart.lead_funnel)
    UNION ALL SELECT 6, 'Reconciliation', 'Payments that differ from lessons x price x (1 - discount) by more than 5 cents', 0, (SELECT count(*) FROM core.payments WHERE abs(amount_usd - expected_usd) > 0.05)
    UNION ALL SELECT 7, 'Labels', 'Leads with an unmapped country or subject', 0, (SELECT count(*) FROM core.leads WHERE country IS NULL OR subject IS NULL)
    UNION ALL SELECT 8, 'Labels', 'Channel labels present but not mapped', 0, (SELECT count(*) FROM raw.leads r WHERE acquisition_channel IS NOT NULL AND NOT EXISTS (SELECT 1 FROM core.map_label m WHERE m.field = 'channel' AND m.raw_value = lower(trim(r.acquisition_channel))))
    UNION ALL SELECT 9, 'Labels', 'Roster rows with an unreadable attendance code', 0, (SELECT count(*) FROM core.roster WHERE attendance IS NULL)
    UNION ALL SELECT 10, 'Dates', 'Leads outside 1 Jul 2025 to 30 Sep 2026 (UTC)', 0, (SELECT count(*) FROM core.leads WHERE created_ts < '2025-07-01+00' OR created_ts >= '2026-10-01+00')
    UNION ALL SELECT 11, 'Dates', 'Trials scheduled before they were booked', 0, (SELECT count(*) FROM core.trials WHERE scheduled_at < booked_at)
    UNION ALL SELECT 12, 'Dates', 'Payment links sent before the trial ended', 0, (SELECT count(*) FROM mart.trial_detail WHERE link_delay_hours < 0)
    UNION ALL SELECT 13, 'Dates', 'Payments made before the trial started', 0, (SELECT count(*) FROM core.payments p JOIN core.trials t USING (trial_id) WHERE p.paid_at < t.scheduled_at)
    UNION ALL SELECT 14, 'Logic', 'Paid leads without a completed trial', 0, (SELECT count(*) FROM mart.lead_funnel WHERE is_paid AND NOT is_attended)
    UNION ALL SELECT 15, 'Logic', 'Attended leads without a booking', 0, (SELECT count(*) FROM mart.lead_funnel WHERE is_attended AND NOT is_booked)
    UNION ALL SELECT 16, 'Logic', 'Booked leads that were never connected', 0, (SELECT count(*) FROM mart.lead_funnel WHERE is_booked AND NOT is_connected)
    UNION ALL SELECT 17, 'Logic', 'Payments linked to a trial that was not completed', 0, (SELECT count(*) FROM core.payments p JOIN core.trials t USING (trial_id) WHERE t.trial_status <> 'Completed')
    UNION ALL SELECT 18, 'Logic', 'Trial and payment disagree on the lead', 0, (SELECT count(*) FROM core.payments p JOIN core.trials t USING (trial_id) WHERE p.lead_id <> t.lead_id)
    UNION ALL SELECT 19, 'Logic', 'Ratings outside 1-5', 0, (SELECT count(*) FROM core.trials WHERE trial_rating NOT BETWEEN 1 AND 5)
    UNION ALL SELECT 20, 'Logic', 'Negative response times', 0, (SELECT count(*) FROM mart.lead_funnel WHERE response_min < 0)
    UNION ALL SELECT 21, 'Logic', 'Never-contacted leads that carry a response time', 0, (SELECT count(*) FROM mart.lead_funnel WHERE NOT is_contacted AND response_min IS NOT NULL)
)
SELECT n, area, check_name, expected, actual, CASE WHEN expected = actual THEN 'PASS' ELSE 'FAIL' END AS result FROM c ORDER BY n;

-- name: qa02_row_flow
-- How many raw rows survive each cleaning step.
SELECT 'leads' AS table_name, (SELECT count(*) FROM raw.leads) AS raw_rows, (SELECT count(*) FROM core.leads) AS clean_rows
UNION ALL SELECT 'contact_log', (SELECT count(*) FROM raw.contact_log), (SELECT count(*) FROM core.contact_attempts)
UNION ALL SELECT 'trial_bookings', (SELECT count(*) FROM raw.trial_bookings), (SELECT count(*) FROM core.trials)
UNION ALL SELECT 'payments', (SELECT count(*) FROM raw.payments), (SELECT count(*) FROM core.payments)
UNION ALL SELECT 'advisor_roster', (SELECT count(*) FROM raw.advisor_roster), (SELECT count(*) FROM core.roster);
