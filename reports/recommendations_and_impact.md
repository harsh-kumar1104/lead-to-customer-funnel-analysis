# Recommendations and expected impact

Observed results are in [findings](../analysis/findings.md). Everything on this page about the future is a projection.

## 1. Start the morning shift at 04:00 IST

**Why.** The two-hour gap creates the queue that slows every lead until late morning.

**Evidence.** The replay runs the actual July to September 2026 arrivals through different rosters (`py03`). With the current roster it reproduces reality closely: a median of 35.1 minutes against 36.1 observed.

| Option | New hires | Median response | Within 15 min | Change in customers |
|---|---:|---:|---:|---:|
| A. Current roster | 0 | 35.1 min | 40.2% | n/a |
| **B. Morning shift starts at 04:00** | **0** | **12.0 min** | **53.4%** | **+9.3%** |
| C. Three day seats move to 02:00-11:00 | 0 | 25.7 min | 42.9% | +3.4% |
| D. B and C together | 0 | 10.3 min | 56.0% | +10.6% |
| E. Three new hires at 02:00-11:00 | 3 | 9.1 min | 57.1% | +11.6% |

Option B gets about 80% of the gain of hiring three people. Start there.

**How to test it.** Alternate weeks: 04:00 start in odd weeks, 06:00 in even weeks, for 8 weeks. Detecting a rise from 34.6% to 37.8% in lead-to-booked with 80% power needs about 3,550 leads per arm, or about 7 weeks of total volume. Alternating weeks keeps channel mix and season balanced.

**Risks.** A 04:00 start is hard on people. Agree transport and an allowance with HR, check local night-work rules, rotate the shift and watch absence. Stop if absence rises above 10% or attended-to-paid falls below 29%.

## 2. Make a second attempt within 24 hours

**Why.** 10,197 leads in the last 12 months got one unsuccessful attempt and nothing else.
**How.** A CRM task that cannot be closed until a second attempt is logged, at a different time of day.
**Measure.** Second-attempt rate, from 52% to 90%.

## 3. Automate trial reminders

**Why.** Reminders reach 58% of trials because advisors send them by hand.
**How.** A WhatsApp message 24 hours and 3 hours before the trial. Offer an earlier slot when the wait is over 4 days.
**Measure.** Reminder coverage, from 58% to 95%. Completion rate for trials booked 2 or more days ahead.

## 4. Send the payment link when the trial ends

**Why.** 39% of links arrive 2 to 12 hours after the trial, after the moment of highest interest.
**How.** Trigger the link when the tutor marks the trial complete. The advisor then calls to help, not to send it.
**Measure.** Links sent within 2 hours, from 54% to 80%.

## 5. Give Paid Social its own target

**Why.** It converts at half the average, so a rising share lowers the overall rate even when nothing else changes.
**How.** Report conversion by channel and judge the channel on cost per customer.
**What not to do.** Do not cut it because of this analysis. Spend is not in this dataset.

## Expected impact

| | Conservative | Base | Stretch |
|---|---:|---:|---:|
| Share of the response-time gap captured | 35% | 60% | 80% |
| Extra customers a year, after overlap | 414 | 718 | 975 |
| First-package value | $123,700 | $214,300 | $291,000 |
| Net gain in year 1 | $30,200 | $61,900 | $88,700 |

Base is the last 12 months: 44,900 leads, 4,179 customers and $1.25 million in first-package value (`q28`).

**What has to be true**

- The platform keeps 35% of package value after tutor pay. This is an assumption.
- Running costs are about $10,100 a year: allowance $5,520, extra attempts $2,200, automation $2,400. Set-up is $3,000.
- Fixes overlap by 15%.

**How wrong can this be?** The base case still breaks even if only 17% of the projected gain arrives. The [Excel model](../excel/trial_funnel_model.xlsx) recalculates all of this when an assumption changes.

## Monitoring

| Signal | Check | Act when |
|---|---|---|
| Queue at shift start | Daily | More than 10 leads |
| Answered within 15 min | Daily, by hour | Below 50% for 3 days |
| Second-attempt rate | Weekly | Below 85% |
| Lead to booked, by channel | Weekly | Down 3 points on the 4-week average |
| Leads per advisor-hour | Monthly | Any block above 1.0 |
