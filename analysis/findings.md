# Findings

Every figure comes from a named query. The matching file is in [`query_results`](query_results).

## 1. Conversion fell, and the fall is real

| | Q3 2025 | Q3 2026 | Change |
|---|---:|---:|---:|
| Leads | 9,680 | 12,817 | +32.4% |
| Paying customers | 964 | 1,125 | +16.7% |
| Lead to booked | 39.0% | 34.6% | -4.5 pp |
| Lead to paid | 9.96% | 8.78% | -1.18 pp |

The 95% interval on the lead-to-paid change is -1.95 to -0.41 points (`py01`). The two quarters cover the same season, so back-to-school demand does not distort the comparison. At the old rate the business would have won 1,276 customers instead of 1,125, a loss of 151 customers and about $45,600 (`q30`).

## 2. One step explains it

| Step | Q3 2025 | Q3 2026 | Share of the fall |
|---|---:|---:|---:|
| Lead to contacted | 97.2% | 96.9% | 2.9% |
| **Contacted to connected** | **62.7%** | **56.4%** | **83.8%** |
| Connected to booked | 64.0% | 63.2% | 9.8% |
| Booked to attended | 81.4% | 81.0% | 3.2% |
| Attended to paid | 31.3% | 31.3% | 0.3% |

Source: `q02`. Once an advisor reaches a parent, the rest of the funnel works about as well as it did a year ago.

## 3. Waiting costs bookings

| First response | Leads | Lead to booked | Lead to paid |
|---|---:|---:|---:|
| Within 5 min | 20,233 | 46.3% | 11.91% |
| 5 to 15 min | 7,113 | 43.6% | 10.75% |
| 15 to 30 min | 2,979 | 38.9% | 9.97% |
| 30 to 60 min | 3,915 | 35.4% | 9.04% |
| 1 to 4 hours | 16,950 | 27.8% | 6.96% |
| Over 4 hours | 1,520 | 23.0% | 6.18% |

Source: `q09`. Re-weighting every band to the same mix of channel, country and learner type moves these figures by less than one point, so weaker leads arriving at slow hours do not explain the pattern. Logistic regression agrees: the odds of booking after 1 to 4 hours are 0.44 times those within 5 minutes (95% interval 0.42 to 0.46, `py02`).

## 4. Response time got worse everywhere in the distribution

| | Q3 2025 | Q3 2026 |
|---|---:|---:|
| Median | 6.6 min | 36.1 min |
| 90th percentile | 118.5 min | 203.9 min |
| Answered within 15 min | 60.3% | 42.6% |
| Answered after 60 min | 27.1% | 44.3% |

Source: `q08`.

## 5. Country results follow the clock

Advisors answer 77% of UK leads within 15 minutes but only 42% of US leads (`q05`). The US brings 54% of all leads.

## 6. Smaller leaks inside the funnel

| Leak | Evidence |
|---|---|
| Parents dropped after one try | 48% of unsuccessful, callable first attempts get no second. Second attempts connect 25.2% of the time (`q10`) |
| Long waits for a trial | 81.2% of trials are completed when held within 24 hours, 59.3% after 4 days (`q19`) |
| Missing reminders | Only 58% of trials get one. In the 2 to 4 day band, 77.3% complete with a reminder and 70.1% without (`q19`) |
| Late payment links | 34.2% pay when the link arrives within 2 hours, 30.9% at 2 to 12 hours (`q22`) |
| Weekends | 13.6 advisors against 18.7 on weekdays, and 43.2% answered within 15 minutes against 54.9% (`q29`) |

## 7. Channels

Paid Social grew from 14.3% to 24.3% of leads and converts at 5.0%, about half the average. Referral is 8% of leads and 14% of customers (`q04`, `q12`). Whether Paid Social is worth its cost depends on spend data, which this project does not hold.

## 8. Advisors

Night-shift advisors book 45.5% of leads and morning advisors 31.8% (`q26`), but the morning team inherits the overnight queue. Against the rate their own leads predict, four of the top ten advisors are not on the night shift (`q25`). One day-shift advisor, ADV020, books 28.4% against an expected 40.6% over 2,169 leads. That gap is too large to be chance and calls for coaching or a check of how calls are logged.
