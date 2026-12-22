"""
05_reconcile_pandas.py
Independent check. Rebuilds the headline KPIs from the RAW files in pandas, without using any SQL table,
and compares them with the SQL results. A difference means one of the two is wrong.

Run after 02_run_sql.py:  python python/05_reconcile_pandas.py
"""
import re, sys
from pathlib import Path
import numpy as np, pandas as pd
ROOT = Path(__file__).resolve().parents[1]; RAW, QR = ROOT / "data" / "raw", ROOT / "analysis" / "query_results"
L = pd.read_csv(RAW / "leads_raw.csv.gz", dtype=str).drop_duplicates(); L = L[L.email_domain != "internal-qa.test"].copy()
C = pd.read_csv(RAW / "contact_log_raw.csv.gz", dtype=str, keep_default_na=False).drop_duplicates()
T = pd.read_csv(RAW / "trial_bookings_raw.csv.gz", dtype=str).drop_duplicates()
P = pd.read_csv(RAW / "payments_raw.csv", dtype=str)

def parse(src, s):
    if src == "crm_v1": return pd.to_datetime(s, format="%d/%m/%Y %H:%M").tz_localize("Asia/Kolkata").tz_convert("UTC")
    if src == "partner_feed": return pd.to_datetime(s, format="%m/%d/%Y %I:%M %p").tz_localize("America/New_York", ambiguous=False, nonexistent="shift_forward").tz_convert("UTC")
    return pd.to_datetime(s, utc=True)
L["ts"] = [parse(a, b) for a, b in zip(L.source_system, L.created_at)]; L["ts"] = pd.to_datetime(L.ts, utc=True)
subj = L.subject.str.strip().str.lower().replace({"maths": "math", "mathematics": "math", "cs": "computer science", "comp sci": "computer science", "python coding": "python", "ap calc": "ap calculus", "ap calculus ab": "ap calculus", "esl": "english", "sat prep": "sat", "chem": "chemistry", "vocals": "singing", "bio": "biology"})
L = L.assign(subj=subj).sort_values(["email_hash", "subj", "ts", "lead_id"])
gap = L.groupby(["email_hash", "subj"]).ts.diff(); L["grp"] = (~(gap <= pd.Timedelta(hours=72))).cumsum()
L["primary"] = L.groupby("grp").lead_id.transform("first"); m = dict(zip(L.lead_id, L.primary)); K = L[L.lead_id == L.primary].set_index("lead_id")

C["lead"] = C.lead_id.map(m); C = C.dropna(subset=["lead"]); C["at"] = pd.to_datetime(C.attempted_at_utc, utc=True); C["ok"] = C.outcome.str.strip().str.lower().eq("connected")
first = C.sort_values(["at", "attempt_id"]).groupby("lead").first(); T["lead"] = T.lead_id.map(m)
T["done"] = T.trial_status.str.strip().str.lower().isin(["completed", "done"])
P = P[P.payment_status.isin(["Paid", "Refunded"])].sort_values("payment_id").drop_duplicates("gateway_reference"); P["lead"] = P.lead_id.map(m)
disc = P.discount_pct.map(lambda x: float(x[:-1]) / 100 if x.endswith("%") else float(x)); P["usd"] = P.lessons_purchased.astype(int) * P.list_price_per_lesson_usd.astype(float) * (1 - disc)

K["booked"] = K.index.isin(T.lead); K["attended"] = K.index.isin(T[T.done].lead); K["paid"] = K.index.isin(P.lead)
K["connected"] = K.index.isin(C[C.ok].lead) | K.booked; K["resp"] = (first["at"] - K.ts.reindex(first.index)).dt.total_seconds() / 60
K.loc[K.resp < -1, "resp"] = np.nan; K["resp"] = K.resp.clip(lower=0).round(2); K["q"] = K.ts.dt.year.astype(str) + "-Q" + K.ts.dt.quarter.astype(str)

sql = pd.read_csv(QR / "q01_quarterly_funnel.csv").set_index("created_quarter"); rt = pd.read_csv(QR / "q08_response_time_trend.csv").set_index("created_quarter"); g = K.groupby("q"); out = []
def cmp(name, a, b, tol):
    for q in sql.index: out.append(dict(kpi=name, quarter=q, sql=b[q], pandas=round(float(a[q]), 2), match=abs(float(a[q]) - b[q]) <= tol))
cmp("leads", g.size(), sql.leads, 0)
for c in ["connected", "booked", "attended", "paid"]: cmp(c, g[c].sum(), sql[c], 0)
cmp("first_package_usd", P.groupby(P.lead.map(K.q)).usd.sum(), sql.first_package_usd, 2)
cmp("median_response_min", g.resp.median(), rt.median_min, .06)
cmp("within_15_min_pct", g.resp.apply(lambda s: 100 * (s.dropna() <= 15).mean()), rt.within_15_min_pct, .06)
out = pd.DataFrame(out); out.to_csv(QR / "py05_sql_vs_pandas.csv", index=False)
print(out.pivot(index="kpi", columns="quarter", values="match")); print(f"{out.match.sum()} of {len(out)} KPI values match")
if not out.match.all(): print(out[~out.match]); sys.exit(1)
