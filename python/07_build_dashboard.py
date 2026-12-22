"""
07_build_dashboard.py
Packs one compact record per lead into a single self-contained HTML dashboard. No server, no libraries.
Run after 02_run_sql.py and 04_staffing_simulation.py:  python python/07_build_dashboard.py
"""
import base64, json
from pathlib import Path
import numpy as np, pandas as pd
from db import query
ROOT = Path(__file__).resolve().parents[1]; QR = ROOT / "analysis" / "query_results"
f = query("""SELECT to_char(created_month, 'YYYY-MM') AS month, country, channel, subject, response_band AS band, hour_ist AS hour, response_min, gross_usd,
    CASE WHEN is_paid THEN 5 WHEN is_attended THEN 4 WHEN is_booked THEN 3 WHEN is_connected THEN 2 WHEN is_contacted THEN 1 ELSE 0 END AS stage FROM mart.lead_funnel ORDER BY lead_id""")
b64 = lambda a: base64.b64encode(a.tobytes()).decode()
dims, cols = {}, {}
for c in ["month", "country", "channel", "subject", "band"]:
    vals = sorted(f[c].unique()) if c in ("month", "band") else list(f[c].value_counts().index)
    dims[c] = vals; cols[c] = b64(f[c].map({v: i for i, v in enumerate(vals)}).to_numpy(np.uint8))
cols["hour"], cols["stage"] = b64(f.hour.to_numpy(np.uint8)), b64(f.stage.to_numpy(np.uint8))
# tenths of a minute; anything between 15.0 and 15.1 must not round into the 15-minute group
m = f.response_min.fillna(0); tenths = np.floor(m * 10 + 0.5 + 1e-6)          # round half up, the same way SQL does
t = np.where(f.response_min.isna(), 65535, np.minimum(np.where(m <= 15, np.minimum(tenths, 150), np.maximum(tenths, 151)), 65534)).astype("<u2")
payload = dict(n=len(f), dims=dims, cols=cols, resp=b64(t), usd=b64(f.gross_usd.to_numpy("<f4")), duty=pd.read_csv(QR / "q14_hourly_demand_vs_coverage.csv").avg_advisors_on_duty.tolist(),
               roster=pd.read_csv(QR / "py03_roster_options.csv").to_dict("records"))
html = (ROOT / "dashboards" / "dashboard_template.html").read_text().replace("/*DATA*/", json.dumps(payload))
(ROOT / "dashboards" / "trial_funnel_dashboard.html").write_text(html); print(f"dashboard {len(html) / 1024:.0f} KB, {len(f):,} leads")
