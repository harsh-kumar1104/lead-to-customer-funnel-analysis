-- 01_schema_and_load.sql
-- Loads every export as plain text. Nothing is fixed here, so the audit sees the data as it arrived.
-- Run from the repository root:  psql -d trial_funnel -f sql/01_schema_and_load.sql

SET timezone = 'UTC';

DROP SCHEMA IF EXISTS raw CASCADE;
CREATE SCHEMA raw;

CREATE TABLE raw.leads (
    lead_id text, created_at text, source_system text, email_hash text, email_domain text, country text,
    student_timezone text, acquisition_channel text, subject text, learner_type text, device text,
    entry_point text, assigned_advisor_id text);

CREATE TABLE raw.contact_log (
    attempt_id text, lead_id text, advisor_id text, attempted_at_utc text, contact_mode text,
    outcome text, call_duration_sec text);

CREATE TABLE raw.trial_bookings (
    trial_id text, lead_id text, trial_sequence text, advisor_id text, tutor_id text, booked_at_utc text,
    tutor_allotted_at_utc text, scheduled_start_utc text, student_timezone text, reminder_sent_at_utc text,
    trial_status text, trial_rating text, payment_link_sent_at_utc text);

CREATE TABLE raw.payments (
    payment_id text, trial_id text, lead_id text, paid_at_utc text, lessons_purchased text,
    list_price_per_lesson_usd text, discount_pct text, amount_local text, currency text, gateway text,
    gateway_reference text, payment_status text);

CREATE TABLE raw.advisors (advisor_id text, shift_code text, hire_date text, exit_date text);
CREATE TABLE raw.advisor_roster (roster_date_ist text, advisor_id text, shift_code text,
    shift_start_utc text, shift_end_utc text, attendance text);
CREATE TABLE raw.tutors (tutor_id text, primary_subject text, tutor_country text, hourly_rate_usd text,
    is_supertutor text, joined_date text, avg_rating text);
CREATE TABLE raw.fx_rates (rate_month text, currency text, usd_per_unit text);

\copy raw.leads          FROM PROGRAM 'gzip -dc data/raw/leads_raw.csv.gz'          WITH (FORMAT csv, HEADER true)
\copy raw.contact_log    FROM PROGRAM 'gzip -dc data/raw/contact_log_raw.csv.gz'    WITH (FORMAT csv, HEADER true)
\copy raw.trial_bookings FROM PROGRAM 'gzip -dc data/raw/trial_bookings_raw.csv.gz' WITH (FORMAT csv, HEADER true)
\copy raw.payments       FROM 'data/raw/payments_raw.csv'                           WITH (FORMAT csv, HEADER true)
\copy raw.advisors       FROM 'data/raw/advisors.csv'                               WITH (FORMAT csv, HEADER true)
\copy raw.advisor_roster FROM 'data/raw/advisor_roster_raw.csv'                     WITH (FORMAT csv, HEADER true)
\copy raw.tutors         FROM 'data/raw/tutors.csv'                                 WITH (FORMAT csv, HEADER true)
\copy raw.fx_rates       FROM 'data/raw/fx_rates.csv'                               WITH (FORMAT csv, HEADER true)
