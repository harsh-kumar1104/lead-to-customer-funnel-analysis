# Business requirements document

**Project:** Trial funnel conversion analysis
**Sponsor:** Head of Growth (illustrative)
**Scope:** From enquiry to first payment, all countries, 1 July 2025 to 30 September 2026

## 1. Background

The marketplace sells one-to-one online lessons. The first trial lesson is free, and students then buy prepaid lesson packages. Advisors in Bengaluru work three fixed shifts and handle every enquiry: they make first contact, book the trial, support it and send the payment link.

## 2. Problem statement

Leads grew 32.4% between Q3 2025 and Q3 2026. Paying customers grew 16.7%. The business is paying for demand that it does not convert, and teams disagree about the reason.

| Belief | If true, the fix is | Who owns it |
|---|---|---|
| "Paid Social leads are junk" | Move the marketing budget | Growth marketing |
| "Trials have got worse" | Change tutor allotment and training | Tutor operations |
| "Follow-up is too slow" | Change shifts and routing | Sales operations |

## 3. Stakeholders

| Stakeholder | Interest | Decision they own |
|---|---|---|
| Head of Growth | Customers and cost per customer | Sponsor, approves the pilot |
| Sales operations manager | Response time, shift cover | Roster and routing |
| Advisor team leads | Fair targets, coaching | Follow-up rules |
| Growth marketing | Lead quality by channel | Channel targets |
| Tutor operations | Trial attendance, allotment time | Allotment process |
| Finance | Revenue effect, cost of change | Budget |
| HR | Early shift conditions | Shift policy |

## 4. Objectives

| ID | Objective | Done when |
|---|---|---|
| O1 | Establish whether conversion fell | Change reported with a confidence interval |
| O2 | Find the step that failed | Each step's share of the change adds to 100% |
| O3 | Separate lead mix from handling | Both effects reported in percentage points |
| O4 | Explain the operational cause | Demand and staffing shown on the same hourly scale |
| O5 | Size the fixes | Value, cost, payback and break-even for each scenario |

## 5. Business requirements

| ID | Requirement | Priority |
|---|---|---|
| BR1 | One agreed definition for every funnel stage and rate | Must |
| BR2 | Compare like with like: same season, same lead mix | Must |
| BR3 | Show results by country, channel, subject, hour and advisor | Must |
| BR4 | Keep observed results and projections visibly separate | Must |
| BR5 | Judge advisors against the leads they were given | Should |
| BR6 | Give a way to test the main recommendation safely | Must |

## 6. Functional requirements

| ID | Requirement | Delivered in |
|---|---|---|
| FR1 | Convert three timestamp formats and time zones to UTC | `sql/03_cleaning.sql` |
| FR2 | Merge resubmitted enquiries, keep genuine repeat demand | `sql/03_cleaning.sql` |
| FR3 | Stop the pipeline if any validation check fails | `python/02_run_sql.py` |
| FR4 | Filter by period, country, channel and subject | HTML dashboard |
| FR5 | Drill from channel to country to subject | HTML dashboard |
| FR6 | Let a manager change every assumption | Excel, Impact Model sheet |
| FR7 | Rebuild every output with one command | `run_all.sh` |

## 7. Analytical requirements

| ID | Requirement | Method |
|---|---|---|
| AR1 | Attribute the fall to funnel steps | Log decomposition (`q02`) |
| AR2 | Control for lead mix | Direct standardisation (`q09`), logistic regression (`py02`) |
| AR3 | Split mix effects from rate effects | Midpoint decomposition (`q12`, `q13`) |
| AR4 | Measure cover by hour | Shift hours against arrivals (`q14` to `q18`) |
| AR5 | Compare roster options before piloting | Queue replay (`py03`) |

## 8. KPI definitions

| KPI | Definition |
|---|---|
| Lead | A genuine enquiry. Test records are excluded and resubmissions within 72 hours are merged |
| First response time | Minutes from enquiry to first outbound attempt. Blank when never contacted or when clocks disagree |
| Answered within 15 min | Leads answered in 15 minutes ÷ contacted leads with a known response time |
| Connected | At least one two-way contact, or a trial booking |
| Lead to booked | Leads with at least one trial booking ÷ leads |
| Booked to attended | Leads with a completed trial ÷ leads with a booking |
| Attended to paid | Leads with a successful first payment ÷ leads with a completed trial |
| Lead to paid | Leads with a successful first payment ÷ leads |
| First-package value | USD value of the first successful payment, before refunds |

Quarters follow the date of the enquiry, not the date of payment, so each quarter is a closed cohort.

## 9. Deliverables and acceptance

| Deliverable | Accepted when |
|---|---|
| Clean data model | All validation checks pass |
| KPI set | SQL and an independent pandas rebuild agree |
| Dashboard | Its headline figures equal the SQL results |
| Impact model | Recalculates with no formula errors |
| Final report | Every figure can be traced to a named query |

## 10. Out of scope

Renewals and churn, tutor supply, marketing spend and payment operations. These are covered by other projects in the series.
