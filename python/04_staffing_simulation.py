"""
04_staffing_simulation.py
Tests roster options before anyone changes a shift.

Replays the recorded Jul-Sep 2026 lead arrivals through a first-come, first-served queue.
  Arrivals        observed lead timestamps
  Roster          observed advisor shifts (present only)
  Reaction time   sampled from observed responses at 19:00-22:00 IST, when advisors are idle and there is no queue
  Handling time   not recorded in the CRM, so it is calibrated until the replay matches observed performance
Each option changes only the roster. Booking and payment rates by response band come from the observed data.

Run:  python python/04_staffing_simulation.py
"""
import bisect
from pathlib import Path
import numpy as np, pandas as pd
from db import query
OUT = Path(__file__).resolve().parents[1] / "analysis" / "query_results"
REPS, SIGMA = 12, 0.45
leads = query("SELECT extract(epoch FROM created_ts) AS ts, response_min, hour_ist, is_booked::int AS booked, is_paid::int AS paid FROM mart.lead_funnel WHERE created_quarter = '2026-Q3' AND is_contacted ORDER BY created_ts")
roster = query("SELECT advisor_id, shift_code, extract(epoch FROM shift_start) AS s, extract(epoch FROM shift_end) AS e FROM core.roster WHERE attendance = 'Present' AND roster_date_ist BETWEEN '2026-06-28' AND '2026-10-03' ORDER BY shift_start")
bands = query("SELECT response_band, avg(is_booked::int) AS booked, avg(is_paid::int) AS paid FROM mart.lead_funnel WHERE response_band < '7' GROUP BY 1 ORDER BY 1")
n_all = int(query("SELECT count(*) AS n FROM mart.lead_funnel WHERE created_quarter = '2026-Q3'").n[0])
react = leads[(leads.hour_ist.between(19, 21)) & leads.response_min.notna()].response_min.to_numpy()
react = react[react <= np.quantile(react, .9)]
arr = leads.ts.to_numpy()

def replay(shifts, handle_min, seed):
    rng = np.random.default_rng(seed); shifts = sorted(shifts); starts = [s for s, _ in shifts]; free = [s + 300 for s in starts]; out = np.empty(len(arr))
    work = handle_min * 60 * np.exp(rng.normal(0, SIGMA, len(arr))); re = rng.choice(react, len(arr)) * 60
    for i, t in enumerate(arr):
        best, bk = None, None
        for k in range(bisect.bisect_left(starts, t - 9 * 3600), len(shifts)):
            s, e = shifts[k]
            if best is not None and s > best: break
            st = max(t, free[k], s)
            if st < e - 300 and (best is None or st < best): best, bk = st, k
            if best == t: break
        free[bk] = best + work[i]; out[i] = (best - t + re[i]) / 60
    return out

def summary(shifts, handle, reps=REPS):
    r = [replay(shifts, handle, s) for s in range(reps)]
    return np.array(r)

cur = list(zip(roster.s, roster.e))
obs = leads.response_min.dropna(); obs15, obs60 = (obs <= 15).mean(), (obs > 60).mean()
fits = []
for h in range(30, 61, 2):
    r = summary(cur, h, 2); fits.append((abs((r <= 15).mean() - obs15) + abs((r > 60).mean() - obs60), h))
H = min(fits)[1]

def move(codes, start_ist, n=None):
    """Move whole shifts to a new 9-hour window. n = how many advisors from that shift are moved."""
    ids = sorted(roster[roster.shift_code.isin(codes)].advisor_id.unique()); ids = ids if n is None else ids[:n]; old = {"MORNING": 6, "DAY": 13, "NIGHT": 19}
    return [((s + (start_ist - old[c]) * 3600, e + (start_ist - old[c]) * 3600) if a in ids and c in codes else (s, e)) for a, c, s, e in zip(roster.advisor_id, roster.shift_code, roster.s, roster.e)]
def extra(n, start_ist, base):
    days = pd.date_range("2026-06-28", "2026-10-03"); add = []
    for k in range(n):
        for j, d in enumerate(days):
            if (j + k * 2) % 7: s = (d - pd.Timestamp("1970-01-01")).total_seconds() + (start_ist - 5.5) * 3600; add.append((s, s + 9 * 3600))
    return base + add
def combine(m_start, day_n, day_start):
    a = move(["MORNING"], m_start); ids = sorted(roster[roster.shift_code == "DAY"].advisor_id.unique())[:day_n]
    return [((s + (day_start - 13) * 3600, e + (day_start - 13) * 3600) if adv in ids else (s2, e2)) for (s2, e2), adv, s, e in zip(a, roster.advisor_id, roster.s, roster.e)]

options = [("A", "Current roster", 0, cur),
           ("B", "Morning shift starts 04:00 instead of 06:00", 0, move(["MORNING"], 4)),
           ("C", "Three day-shift seats move to a new 02:00-11:00 bridge shift", 0, move(["DAY"], 2, 3)),
           ("D", "Both: morning at 04:00 and three day seats at 02:00", 0, combine(4, 3, 2)),
           ("E", "Current roster plus three new hires at 02:00-11:00", 3, extra(3, 2, cur))]
edges = [-1, 5, 15, 30, 60, 240, 1e9]; rows = []; contact_rate = len(leads) / n_all
for code, name, hires, sh in options:
    r = summary(sh, H); share = np.histogram(r, bins=edges)[0] / r.size
    rows.append(dict(option=code, roster=name, new_hires=hires, median_min=round(float(np.median(r)), 1), within_15_pct=round(100 * (r <= 15).mean(), 1), over_60_pct=round(100 * (r > 60).mean(), 1),
                     _b=contact_rate * float(share @ bands.booked), _p=contact_rate * float(share @ bands.paid)))
# scale so option A equals the observed Q3 2026 rates (the lead mix in Q3 2026 is weaker than the 15-month average)
kb, kp = leads.booked.sum() / n_all / rows[0]["_b"], leads.paid.sum() / n_all / rows[0]["_p"]
for r in rows:
    r["lead_to_booked_pct"] = round(100 * r.pop("_b") * kb, 1); r["lead_to_paid_pct"] = round(100 * r.pop("_p") * kp, 2)
res = pd.DataFrame(rows); res["paid_uplift_pct"] = (100 * (res.lead_to_paid_pct / res.lead_to_paid_pct[0] - 1)).round(1)
res.to_csv(OUT / "py03_roster_options.csv", index=False)
fit = pd.DataFrame([dict(source="Observed Q3 2026", median_min=float(np.floor(obs.median() * 10 + .5 + 1e-9) / 10), within_15_pct=round(100 * obs15, 1), over_60_pct=round(100 * obs60, 1)),
                    dict(source=f"Replay, {H} min per lead", median_min=rows[0]["median_min"], within_15_pct=rows[0]["within_15_pct"], over_60_pct=rows[0]["over_60_pct"])])
fit.to_csv(OUT / "py04_simulation_fit.csv", index=False)
print(fit.to_string(index=False), "\n"); print(res.to_string(index=False)); print("rate scaling booked/paid:", round(kb, 3), round(kp, 3))
