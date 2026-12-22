# Data dictionary

All tables are synthetic. Large files are gzip-compressed CSV; the first 200 rows of each are in [`data/raw/samples`](../raw/samples) for quick viewing.

## Relationships

```mermaid
erDiagram
    LEADS ||--o{ CONTACT_LOG : "is contacted in"
    LEADS ||--o{ TRIAL_BOOKINGS : "books"
    TRIAL_BOOKINGS ||--o{ PAYMENTS : "leads to"
    TUTORS ||--o{ TRIAL_BOOKINGS : "teaches"
    ADVISORS ||--o{ CONTACT_LOG : "makes"
    ADVISORS ||--o{ ADVISOR_ROSTER : "works"
    FX_RATES ||--o{ PAYMENTS : "converts"
    LEADS { text lead_id PK }
    CONTACT_LOG { text attempt_id PK
                  text lead_id FK
                  text advisor_id FK }
    TRIAL_BOOKINGS { text trial_id PK
                     text lead_id FK
                     text tutor_id FK }
    PAYMENTS { text payment_id PK
               text trial_id FK
               text lead_id FK }
    TUTORS { text tutor_id PK }
    ADVISORS { text advisor_id PK }
    ADVISOR_ROSTER { date roster_date_ist PK
                     text advisor_id PK }
    FX_RATES { date rate_month PK
               text currency PK }
```

## Raw tables

### `leads_raw.csv.gz` (56,181 rows)

| Column | Meaning | Known issues |
|---|---|---|
| `lead_id` | Enquiry ID | Repeated on exact duplicate rows |
| `created_at` | When the enquiry arrived | Three formats: `web` is ISO in UTC, `crm_v1` is DD/MM/YYYY in IST, `partner_feed` is MM/DD/YYYY AM/PM in US Eastern |
| `source_system` | `web`, `crm_v1` or `partner_feed` | Decides how `created_at` is read |
| `email_hash` | Anonymous contact key | Same value on resubmissions and on repeat families |
| `email_domain` | Mail provider | `internal-qa.test` marks test leads |
| `country` | Student country | 25 spellings of 7 values |
| `student_timezone` | IANA time zone | None |
| `acquisition_channel` | Marketing channel | 22 spellings of 6 values, 1.9% blank |
| `subject` | Subject requested | 33 spellings of 15 values |
| `learner_type` | K-12, College or Adult | 6.4% blank |
| `device` | Mobile or Desktop | 3.9% blank |
| `entry_point` | Enquiry form, WhatsApp chat or callback request | None |
| `assigned_advisor_id` | First advisor | Blank when the lead was never worked |

### `contact_log_raw.csv.gz` (75,433 rows)

| Column | Meaning | Known issues |
|---|---|---|
| `attempt_id` | Attempt ID | Exact duplicates |
| `lead_id` | Enquiry | 107 IDs do not exist in the leads table |
| `advisor_id` | Who made the attempt | None |
| `attempted_at_utc` | Time of the attempt | Some stamped before the lead existed (dialler clock skew) |
| `contact_mode` | Call, WhatsApp or Email | None |
| `outcome` | Connected, No Answer, Voicemail, Busy, No Reply, Wrong Number | Spelling variants |
| `call_duration_sec` | Call length | 70 values over 4 hours, where the line was not released |

### `trial_bookings_raw.csv.gz` (22,480 rows)

| Column | Meaning | Known issues |
|---|---|---|
| `trial_id` | Trial ID | Exact duplicates |
| `lead_id`, `trial_sequence` | Enquiry, and first or second booking | None |
| `advisor_id`, `tutor_id` | Advisor and tutor | `tutor_id` is blank when no tutor was allotted |
| `booked_at_utc` | When the trial was booked | None |
| `tutor_allotted_at_utc` | When a tutor was assigned | Blank when none |
| `scheduled_start_utc` | Trial start | 34 January trials carry the previous year |
| `reminder_sent_at_utc` | Reminder time | Blank means no reminder |
| `trial_status` | Completed, Student No Show, Tutor No Show, Cancelled by Student, Cancelled by Tutor, No Tutor Allotted | 17 spellings |
| `trial_rating` | 1 to 5 | 0 used for "not rated" |
| `payment_link_sent_at_utc` | When the link was sent | Blank when never sent |

### `payments_raw.csv` (5,609 rows)

| Column | Meaning | Known issues |
|---|---|---|
| `payment_id` | Payment ID | Two IDs can share one gateway reference |
| `trial_id`, `lead_id` | Links to the trial and enquiry | None |
| `paid_at_utc` | Payment time | None |
| `lessons_purchased` | Lessons in the package | None |
| `list_price_per_lesson_usd` | Price before discount | None |
| `discount_pct` | Discount | Mix of `0.10` and `10%` |
| `amount_local` | Amount in local currency | Symbols and commas in some rows, some in cents |
| `currency` | ISO code | 41 blank |
| `gateway`, `gateway_reference` | Stripe, PayPal or Razorpay, and its reference | Repeated webhooks |
| `payment_status` | Paid, Refunded or Failed | Failed rows are not revenue |

### Reference tables

| File | One row is | Columns |
|---|---|---|
| `advisor_roster_raw.csv` | an advisor's shift | `roster_date_ist`, `advisor_id`, `shift_code`, `shift_start_utc`, `shift_end_utc`, `attendance` (8 spellings of 3 values) |
| `advisors.csv` | an advisor | `advisor_id`, `shift_code`, `hire_date`, `exit_date` |
| `tutors.csv` | a tutor | `tutor_id`, `primary_subject`, `tutor_country`, `hourly_rate_usd`, `is_supertutor`, `joined_date`, `avg_rating` |
| `fx_rates.csv` | a month and currency | `rate_month`, `currency`, `usd_per_unit` (illustrative planning rates) |

## Processed tables

| File | One row is | Use |
|---|---|---|
| `lead_funnel.csv.gz` | a genuine lead (54,580) | Source of every KPI |
| `trial_detail.csv.gz` | a trial booking (22,302) | Trial-stage analysis |
| `advisor_roster.csv` | an advisor's shift (9,008) | Cover and capacity |

Fields that are not self-explanatory in `lead_funnel`:

| Column | Meaning |
|---|---|
| `response_min` | Minutes to first attempt. Blank if never contacted or if the clocks disagree |
| `response_band` | Seven bands plus "Time unknown", numbered so they sort correctly |
| `advisors_on_duty` | Advisors present at the moment the lead arrived |
| `hour_ist`, `dow_ist`, `hour_local` | Hour and weekday (1 is Monday) in Bengaluru, hour at the student's location |
| `gross_usd`, `net_usd` | First-package value before and after refunds |

## Planted defects

[`injected_defects.csv`](injected_defects.csv) lists every defect the generator added and how many times. The audit query `dq01` finds them without seeing that file. Small differences are expected: a defect on an orphaned or failed row is removed with the row.
