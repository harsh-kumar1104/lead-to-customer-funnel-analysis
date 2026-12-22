"""
03_driver_model.py
Two statistical checks on the SQL findings.
  1. Is the fall in lead-to-paid conversion larger than chance would produce?
  2. Does slow response still predict fewer bookings when channel, country, subject, learner type,
     entry point and season are held constant? (logistic regression, robust standard errors)
This is a control for confounding, not a prediction model.

Run:  python python/03_driver_model.py
"""
import numpy as np, pandas as pd, statsmodels.formula.api as smf
from pathlib import Path
from db import query
OUT = Path(__file__).resolve().parents[1] / "analysis" / "query_results"
f = query("SELECT created_quarter, channel, country, subject_group, learner_type, entry_point, response_band, is_booked::int AS booked, is_paid::int AS paid FROM mart.lead_funnel")

rows = []
for m in ["booked", "paid"]:
    a, b = f[f.created_quarter == "2025-Q3"][m], f[f.created_quarter == "2026-Q3"][m]
    d = b.mean() - a.mean(); se = np.sqrt(a.mean() * (1 - a.mean()) / len(a) + b.mean() * (1 - b.mean()) / len(b))
    rows.append(dict(metric=f"lead_to_{m}", q3_2025_pct=round(100 * a.mean(), 2), q3_2026_pct=round(100 * b.mean(), 2), change_pp=round(100 * d, 2),
                     ci95_low_pp=round(100 * (d - 1.96 * se), 2), ci95_high_pp=round(100 * (d + 1.96 * se), 2), z=round(d / se, 2)))
sig = pd.DataFrame(rows); sig.to_csv(OUT / "py01_significance.csv", index=False); print(sig.to_string(index=False), "\n")

d = f[~f.response_band.isin(["7 Never contacted", "8 Time unknown"])]
m = smf.logit("booked ~ C(response_band) + C(channel, Treatment('Organic Search')) + C(country, Treatment('United States')) + C(subject_group) + C(learner_type) + C(entry_point) + C(created_quarter)", d).fit(disp=0, cov_type="HC1")
base = d.copy(); res = []
for band in sorted(d.response_band.unique()):
    base["response_band"] = band                                  # everyone is given this band, everything else stays as observed
    k = f"C(response_band)[T.{band}]"; ci = m.conf_int().loc[k] if k in m.params else (0, 0)
    res.append(dict(response_band=band, leads=int((d.response_band == band).sum()), odds_ratio=round(float(np.exp(m.params.get(k, 0))), 2),
                    ci95_low=round(float(np.exp(ci[0])), 2), ci95_high=round(float(np.exp(ci[1])), 2), adjusted_booking_pct=round(100 * m.predict(base).mean(), 1),
                    observed_booking_pct=round(100 * d[d.response_band == band].booked.mean(), 1)))
res = pd.DataFrame(res); res.to_csv(OUT / "py02_adjusted_response_effect.csv", index=False); print(res.to_string(index=False)); print("n =", int(m.nobs))
