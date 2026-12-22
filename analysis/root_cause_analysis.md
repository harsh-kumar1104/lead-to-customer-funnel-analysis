# Root cause analysis

## The question

Lead-to-booked fell 4.4 points in a year. Did the leads change, or did the handling change?

## Method

1. Split the fall by funnel step (`q02`).
2. Split it again into channel mix, response-time mix and everything else (`q13`). Midpoint weights make the parts add up exactly.
3. Check that response time still matters when lead mix is held constant (`q09`, `py02`).
4. Compare demand with staffing hour by hour (`q14` to `q18`).
5. Test the other explanations directly instead of assuming them away.

## Result

![Decomposition](charts/root_cause_decomposition.png)

| Driver | Effect | Share of the fall |
|---|---:|---:|
| More leads in slow response bands | -3.78 pp | 86.4% |
| More Paid Social leads | -1.23 pp | 28.1% |
| Everything else | +0.64 pp | -14.5% |
| **Total** | **-4.38 pp** | **100%** |

The total differs from the headline -4.48 points because leads with an unknown response time are left out here.

## Five whys

1. **Why did fewer leads become customers?** Fewer parents were reached (62.7% to 56.4%).
2. **Why were fewer reached?** They waited longer. Median first response rose from 6.6 to 36.1 minutes.
3. **Why did they wait longer?** The morning team opens with a queue, now 19 leads deep, and it is the only team on duty until 13:00 (`q17`).
4. **Why is there a queue?** The night shift ends at 04:00 IST and the morning shift starts at 06:00. In that gap 12.3% of all leads arrive, and 89.7% of them are from the US and Canada (`q15`).
5. **Why did it get worse this year?** Leads per day in September rose from 125.0 to 162.7. Advisors present stayed at about 17.8 a day (`q18`). The roster was never reviewed against demand by hour.

**Root cause:** a fixed roster planned by headcount, not by when parents get in touch.

## The same team, badly placed

| Time block (IST) | Leads per advisor-hour, Q3 2026 |
|---|---:|
| 04:00 to 06:00 | No advisors |
| 06:00 to 09:00 | 1.38 |
| 22:00 to 04:00 | 0.90 |
| 13:00 to 19:00 | 0.67 |
| 19:00 to 22:00 | 0.55 |

Source: `q16`. From 19:00 to 22:00 IST two shifts overlap and 11 advisors share about 15 leads. This is why moving people beats hiring them.

## Explanations tested and set aside

| Explanation | Test | Verdict |
|---|---|---|
| Trials got worse | Average rating 4.36 to 4.35, attended-to-paid 31.3% in both quarters (`q24`) | Not supported |
| Fewer strong tutors | Supertutor share of completed trials 32.0% to 32.9% (`q24`) | Not supported |
| Advisors stopped trying | Share of leads never contacted 2.8% to 3.1% (`q01`) | Not supported |
| Paid Social is the whole story | It explains 1.2 of 4.4 points (`q13`) | Partly true, not the main cause |
| Seasonality | Same quarter compared in both years (`q03`) | Controlled for |

## Confidence

High that response time worsened and that the roster gap causes the queue: both are direct measurements. Moderate on how many bookings a faster response would recover, because the link is observed, not tested. The pilot in the [recommendations](../reports/recommendations_and_impact.md) is designed to settle that.
