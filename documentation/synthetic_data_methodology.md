# How the synthetic data was made

Code: [`python/01_generate_dataset.py`](../python/01_generate_dataset.py). Fixed seed, so every run gives the same files.

## Principle

Behaviour is simulated and the metrics are left to emerge. No KPI is typed in. For example, there is no "response time gets worse" setting. Leads grow about 2% a month, the team does not, and the queue does the rest.

## Steps

1. **Demand.** Daily lead counts follow growth, season and weekday patterns. Each lead gets a country, time zone, channel, subject and learner type, and arrives on an hour curve in the student's local time. Paid Social leads arrive later in the evening.
2. **Staffing.** 22 advisor seats across three fixed shifts, with weekly days off, leave, absence and turnover.
3. **Queue.** Each lead goes to the first free advisor. A lead takes a median of 43 minutes of work, including follow-up and trial support.
4. **Contact.** The chance of reaching a parent falls with waiting time. Later attempts succeed about 27% of the time before adjustments. Advisors differ in persistence and skill.
5. **Trial.** Tutor allotment takes longer in scarce subjects and pushes the trial date out. Attendance falls with the wait and rises with a reminder.
6. **Payment.** Depends on tutor tier, trial rating, channel, price and how soon the payment link arrives.
7. **Mess.** Defects seen in real CRM exports are added and counted in [`injected_defects.csv`](../data/data_dictionary/injected_defects.csv).

## What was built in, and what was not

| Built in | Emerged from the simulation |
|---|---|
| Speed affects contact | How much response time worsened |
| Paid Social has lower intent and a growing share | How the fall splits between mix and speed |
| Shift hours and seat numbers | The size of the 06:00 queue |
| Reminders and quick links help | How much each fix is worth |

Because some relationships were built in, finding them again is not a discovery about the real world. The value of the project is the method: cleaning, measuring, separating causes, testing alternatives and sizing a decision. As a check on the method, the roster replay recovered 42 minutes of work per lead from the data alone. The generator used 43.
