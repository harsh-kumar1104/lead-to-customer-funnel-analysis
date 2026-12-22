# Power BI build guide

This folder holds what is needed to build the report in Power BI Desktop (Windows). It is a build kit: a finished `.pbix` file is not included. The working dashboard in this repository is [`trial_funnel_dashboard.html`](../trial_funnel_dashboard.html).

| File | Use |
|---|---|
| `power_query.pq` | Loads and types the three processed tables, including the gzip files |
| `measures.dax` | Date table and all measures |
| `theme.json` | Colours that match the HTML dashboard |

## 1. Load the data

1. Get data > Blank query > Advanced editor. Paste one query from `power_query.pq` at a time and name it as shown in the comment.
2. Change the `Folder` line to the full path of `data/processed/` on your computer, with a trailing backslash.

## 2. Build the model

1. Modeling > New table, and paste the `Date` table from `measures.dax`. Mark it as a date table.
2. Create these relationships, all one-to-many and single direction:

| From (one) | To (many) |
|---|---|
| `Date[Date]` | `lead_funnel[created_date]` |
| `lead_funnel[lead_id]` | `trial_detail[lead_id]` |

3. Add the measures. Sort `lead_funnel[response_band]` by itself: the number prefix keeps the order.

## 3. Pages

| Page | Visuals |
|---|---|
| Overview | Six cards (Leads, Median Response, Within 15 Min %, Lead to Booked %, Attended to Paid %, Lead to Paid %) with the year-on-year measure under each. Funnel. Monthly line |
| Speed and cover | Columns of Leads by `hour_ist`, columns of Within 15 Min % by `hour_ist`, matrix of `hour_ist` by `dow_ist` with a colour scale |
| Channel and market | Matrix with a drill-down hierarchy: channel, country, subject |
| Trial stage | Completion Rate by wait, Trial to Paid % by link delay |

Slicers on every page: quarter, country, channel, subject. Sync them in View > Sync slicers.

## 4. Check your build

With the quarter slicer set to `2026-Q3`, the cards must show these values. They come from the SQL results.

| Measure | Expected |
|---|---:|
| Leads | 12,817 |
| Median Response | 36.1 |
| Within 15 Min % | 42.6% |
| Lead to Booked % | 34.6% |
| Attended to Paid % | 31.3% |
| Lead to Paid % | 8.78% |
| First Package USD | 338,715 |
