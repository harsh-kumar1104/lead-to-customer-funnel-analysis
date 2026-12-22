-- 03_cleaning.sql
-- Builds typed, de-duplicated tables with primary and foreign keys in schema core.
-- Rule: raw data is never updated. Every fix is a visible transformation here.

SET timezone = 'UTC';

DROP SCHEMA IF EXISTS core CASCADE;
CREATE SCHEMA core;

-- ---------------------------------------------------------------- reference tables
CREATE TABLE core.advisors AS
SELECT advisor_id, shift_code, hire_date::date, exit_date::date FROM raw.advisors;
ALTER TABLE core.advisors ADD PRIMARY KEY (advisor_id);

CREATE TABLE core.tutors AS
SELECT tutor_id, primary_subject, tutor_country, hourly_rate_usd::numeric AS hourly_rate_usd,
       is_supertutor = 'Y' AS is_supertutor, joined_date::date, avg_rating::numeric AS avg_rating
FROM raw.tutors;
ALTER TABLE core.tutors ADD PRIMARY KEY (tutor_id);

CREATE TABLE core.fx_rates AS
SELECT rate_month::date, currency, usd_per_unit::numeric AS usd_per_unit FROM raw.fx_rates;
ALTER TABLE core.fx_rates ADD PRIMARY KEY (rate_month, currency);

CREATE TABLE core.roster AS
SELECT roster_date_ist::date, advisor_id, shift_code,
       shift_start_utc::timestamp AT TIME ZONE 'UTC' AS shift_start, shift_end_utc::timestamp AT TIME ZONE 'UTC' AS shift_end,
       CASE left(lower(attendance), 1) WHEN 'p' THEN 'Present' WHEN 'l' THEN 'Leave' WHEN 'a' THEN 'Absent' END AS attendance
FROM raw.advisor_roster;
ALTER TABLE core.roster ADD PRIMARY KEY (roster_date_ist, advisor_id),
    ADD FOREIGN KEY (advisor_id) REFERENCES core.advisors;

-- Label maps: one place to read, one place to change.
CREATE TABLE core.map_label (field text, raw_value text, clean_value text, PRIMARY KEY (field, raw_value));
INSERT INTO core.map_label VALUES
 ('country','united states','United States'),('country','usa','United States'),('country','us','United States'),('country','u.s.','United States'),
 ('country','united kingdom','United Kingdom'),('country','uk','United Kingdom'),('country','gb','United Kingdom'),
 ('country','united arab emirates','United Arab Emirates'),('country','uae','United Arab Emirates'),('country','u.a.e.','United Arab Emirates'),('country','dubai','United Arab Emirates'),
 ('country','canada','Canada'),('country','ca','Canada'),('country','australia','Australia'),('country','au','Australia'),('country','aus','Australia'),
 ('country','india','India'),('country','in','India'),('country','singapore','Singapore'),('country','sg','Singapore'),
 ('channel','organic search','Organic Search'),('channel','seo','Organic Search'),('channel','organic','Organic Search'),
 ('channel','paid search','Paid Search'),('channel','google ads','Paid Search'),('channel','google_ads','Paid Search'),
 ('channel','paid social','Paid Social'),('channel','meta ads','Paid Social'),('channel','facebook','Paid Social'),('channel','fb_ads','Paid Social'),('channel','instagram','Paid Social'),
 ('channel','referral','Referral'),('channel','refer a friend','Referral'),('channel','direct','Direct'),('channel','(direct)','Direct'),
 ('channel','affiliate','Affiliate'),('channel','partner','Affiliate'),
 ('subject','math','Math'),('subject','maths','Math'),('subject','mathematics','Math'),('subject','computer science','Computer Science'),('subject','cs','Computer Science'),('subject','comp sci','Computer Science'),
 ('subject','python','Python'),('subject','python coding','Python'),('subject','ap calculus','AP Calculus'),('subject','ap calc','AP Calculus'),('subject','ap calculus ab','AP Calculus'),
 ('subject','english','English'),('subject','esl','English'),('subject','sat','SAT'),('subject','sat prep','SAT'),('subject','act','ACT'),
 ('subject','chemistry','Chemistry'),('subject','chem','Chemistry'),('subject','physics','Physics'),('subject','biology','Biology'),('subject','bio','Biology'),
 ('subject','spanish','Spanish'),('subject','french','French'),('subject','guitar','Guitar'),('subject','piano','Piano'),('subject','singing','Singing'),('subject','vocals','Singing'),
 ('trial_status','completed','Completed'),('trial_status','done','Completed'),('trial_status','student no show','Student No Show'),('trial_status','sns','Student No Show'),('trial_status','student no-show','Student No Show'),
 ('trial_status','tutor no show','Tutor No Show'),('trial_status','tns','Tutor No Show'),
 ('trial_status','cancelled by student','Cancelled by Student'),('trial_status','canceled by student','Cancelled by Student'),('trial_status','cancelled_student','Cancelled by Student'),
 ('trial_status','cancelled by tutor','Cancelled by Tutor'),('trial_status','canceled by tutor','Cancelled by Tutor'),
 ('trial_status','no tutor allotted','No Tutor Allotted'),('trial_status','missed','No Tutor Allotted'),('trial_status','unallotted','No Tutor Allotted'),
 ('outcome','connected','Connected'),('outcome','no answer','No Answer'),('outcome','no_answer','No Answer'),('outcome','na','No Answer'),('outcome','voicemail','Voicemail'),('outcome','vm','Voicemail'),
 ('outcome','busy','Busy'),('outcome','wrong number','Wrong Number'),('outcome','wrong no.','Wrong Number'),('outcome','no reply','No Reply');

CREATE TABLE core.dim_subject (subject text PRIMARY KEY, subject_group text NOT NULL);
INSERT INTO core.dim_subject VALUES ('Math','Math'),('Physics','Sciences'),('Chemistry','Sciences'),('Biology','Sciences'),('Computer Science','Coding'),('Python','Coding'),
 ('SAT','Test Prep'),('ACT','Test Prep'),('AP Calculus','Test Prep'),('English','Languages'),('Spanish','Languages'),('French','Languages'),('Guitar','Music'),('Piano','Music'),('Singing','Music');

CREATE TABLE core.dim_country (country text PRIMARY KEY, currency text NOT NULL);
INSERT INTO core.dim_country VALUES ('United States','USD'),('Canada','CAD'),('United Kingdom','GBP'),('Australia','AUD'),('India','INR'),('United Arab Emirates','AED'),('Singapore','SGD');

-- ---------------------------------------------------------------- leads
-- Three source systems use three formats and three time zones. Getting this wrong would
-- shift crm_v1 leads by 5.5 hours and corrupt every response-time number.
CREATE TABLE core.leads_all AS
WITH dedup AS (SELECT DISTINCT * FROM raw.leads WHERE email_domain <> 'internal-qa.test'),
typed AS (
    SELECT d.*,
           CASE source_system
                WHEN 'web'          THEN created_at::timestamptz
                WHEN 'crm_v1'       THEN to_timestamp(created_at, 'DD/MM/YYYY HH24:MI')::timestamp AT TIME ZONE 'Asia/Kolkata'
                WHEN 'partner_feed' THEN to_timestamp(created_at, 'MM/DD/YYYY HH12:MI AM')::timestamp AT TIME ZONE 'America/New_York'
           END AS created_ts
    FROM dedup d)
SELECT t.lead_id, t.created_ts, t.source_system, t.email_hash, c.clean_value AS country, t.student_timezone,
       coalesce(ch.clean_value, 'Unattributed') AS channel, s.clean_value AS subject,
       coalesce(t.learner_type, 'Unknown') AS learner_type, coalesce(t.device, 'Unknown') AS device,
       t.entry_point, t.assigned_advisor_id
FROM typed t
LEFT JOIN core.map_label c  ON c.field = 'country'  AND c.raw_value  = lower(trim(t.country))
LEFT JOIN core.map_label ch ON ch.field = 'channel' AND ch.raw_value = lower(trim(t.acquisition_channel))
LEFT JOIN core.map_label s  ON s.field = 'subject'  AND s.raw_value  = lower(trim(t.subject));

-- A resubmission is the same email asking for the same subject within 72 hours of the previous enquiry.
-- It is merged into the first enquiry. The same family asking about a DIFFERENT subject is new demand and is kept.
CREATE TABLE core.lead_merge_map AS
WITH gaps AS (
    SELECT lead_id, email_hash, subject, created_ts,
           CASE WHEN created_ts - lag(created_ts) OVER w <= interval '72 hours' THEN 0 ELSE 1 END AS starts_new
    FROM core.leads_all WINDOW w AS (PARTITION BY email_hash, subject ORDER BY created_ts, lead_id)),
grp AS (
    SELECT *, sum(starts_new) OVER (PARTITION BY email_hash, subject ORDER BY created_ts, lead_id) AS enquiry_no FROM gaps)
SELECT lead_id AS raw_lead_id,
       first_value(lead_id) OVER (PARTITION BY email_hash, subject, enquiry_no ORDER BY created_ts, lead_id) AS lead_id
FROM grp;
ALTER TABLE core.lead_merge_map ADD PRIMARY KEY (raw_lead_id);

CREATE TABLE core.leads AS
SELECT l.* FROM core.leads_all l JOIN core.lead_merge_map m ON m.raw_lead_id = l.lead_id AND m.lead_id = l.lead_id;
ALTER TABLE core.leads ADD PRIMARY KEY (lead_id), ALTER COLUMN created_ts SET NOT NULL,
    ALTER COLUMN country SET NOT NULL, ALTER COLUMN subject SET NOT NULL,
    ADD FOREIGN KEY (country) REFERENCES core.dim_country, ADD FOREIGN KEY (subject) REFERENCES core.dim_subject,
    ADD FOREIGN KEY (assigned_advisor_id) REFERENCES core.advisors;

-- ---------------------------------------------------------------- contact attempts
CREATE TABLE core.contact_attempts AS
SELECT c.attempt_id, m.lead_id, c.advisor_id, c.attempted_at_utc::timestamp AT TIME ZONE 'UTC' AS attempted_at,
       c.contact_mode, o.clean_value AS outcome,
       CASE WHEN c.call_duration_sec::int < 14400 THEN c.call_duration_sec::int END AS call_duration_sec,
       -- more than 60 seconds before creation means clock skew (minute-level sources can look up to 59 s early)
       c.attempted_at_utc::timestamp AT TIME ZONE 'UTC' < l.created_ts - interval '60 seconds' AS is_clock_skew
FROM (SELECT DISTINCT * FROM raw.contact_log) c
JOIN core.lead_merge_map m ON m.raw_lead_id = c.lead_id                 -- drops orphans and test leads
JOIN core.leads l ON l.lead_id = m.lead_id
LEFT JOIN core.map_label o ON o.field = 'outcome' AND o.raw_value = lower(trim(c.outcome));
ALTER TABLE core.contact_attempts ADD PRIMARY KEY (attempt_id), ALTER COLUMN outcome SET NOT NULL,
    ADD FOREIGN KEY (lead_id) REFERENCES core.leads, ADD FOREIGN KEY (advisor_id) REFERENCES core.advisors;
CREATE INDEX ON core.contact_attempts (lead_id, attempted_at);

-- ---------------------------------------------------------------- trials
CREATE TABLE core.trials AS
SELECT t.trial_id, m.lead_id, t.trial_sequence::int, t.advisor_id, t.tutor_id,
       t.booked_at_utc::timestamp AT TIME ZONE 'UTC' AS booked_at,
       t.tutor_allotted_at_utc::timestamp AT TIME ZONE 'UTC' AS allotted_at,
       (t.scheduled_start_utc::timestamp + CASE WHEN t.scheduled_start_utc::timestamp < t.booked_at_utc::timestamp - interval '300 days'
                                                THEN interval '1 year' ELSE interval '0' END) AT TIME ZONE 'UTC' AS scheduled_at,
       t.reminder_sent_at_utc::timestamp AT TIME ZONE 'UTC' AS reminder_at, s.clean_value AS trial_status,
       nullif(t.trial_rating::int, 0) AS trial_rating,
       t.payment_link_sent_at_utc::timestamp AT TIME ZONE 'UTC' AS payment_link_at
FROM (SELECT DISTINCT * FROM raw.trial_bookings) t
JOIN core.lead_merge_map m ON m.raw_lead_id = t.lead_id
LEFT JOIN core.map_label s ON s.field = 'trial_status' AND s.raw_value = lower(trim(t.trial_status));
ALTER TABLE core.trials ADD PRIMARY KEY (trial_id), ALTER COLUMN trial_status SET NOT NULL,
    ADD FOREIGN KEY (lead_id) REFERENCES core.leads, ADD FOREIGN KEY (tutor_id) REFERENCES core.tutors, ADD UNIQUE (lead_id, trial_sequence);

-- ---------------------------------------------------------------- payments (first purchase after a trial)
-- The amount is converted to USD, then checked against lessons x price x (1 - discount).
-- Rows about 100x too large were captured in minor units (cents) and are divided by 100.
CREATE TABLE core.payments AS
WITH ok AS (
    SELECT DISTINCT ON (gateway_reference) * FROM raw.payments
    WHERE payment_status IN ('Paid', 'Refunded') ORDER BY gateway_reference, payment_id),
typed AS (
    SELECT p.payment_id, p.trial_id, l.lead_id, p.paid_at_utc::timestamp AT TIME ZONE 'UTC' AS paid_at, p.lessons_purchased::int AS lessons,
           p.list_price_per_lesson_usd::numeric AS list_price_usd,
           CASE WHEN p.discount_pct LIKE '%\%' THEN rtrim(p.discount_pct, '%')::numeric / 100 ELSE p.discount_pct::numeric END AS discount,
           regexp_replace(p.amount_local, '[^0-9.]', '', 'g')::numeric AS amount_local_raw,
           coalesce(p.currency, c.currency) AS currency, p.gateway, p.gateway_reference, p.payment_status
    FROM ok p JOIN core.lead_merge_map m ON m.raw_lead_id = p.lead_id JOIN core.leads l ON l.lead_id = m.lead_id JOIN core.dim_country c ON c.country = l.country),
usd AS (
    SELECT t.*, t.lessons * t.list_price_usd * (1 - t.discount) AS expected_usd, t.amount_local_raw * f.usd_per_unit AS raw_usd
    FROM typed t JOIN core.fx_rates f ON f.currency = t.currency AND f.rate_month = date_trunc('month', t.paid_at AT TIME ZONE 'UTC')::date)
SELECT payment_id, trial_id, lead_id, paid_at, lessons, list_price_usd, discount, currency, gateway, gateway_reference, payment_status,
       raw_usd / nullif(expected_usd, 0) > 50 AS was_minor_units, round(expected_usd, 2) AS expected_usd,
       round(CASE WHEN raw_usd / nullif(expected_usd, 0) > 50 THEN raw_usd / 100 ELSE raw_usd END, 2) AS amount_usd
FROM usd;
ALTER TABLE core.payments ADD PRIMARY KEY (payment_id), ADD UNIQUE (gateway_reference), ADD UNIQUE (trial_id),
    ADD FOREIGN KEY (trial_id) REFERENCES core.trials, ADD FOREIGN KEY (lead_id) REFERENCES core.leads;

ANALYZE;
