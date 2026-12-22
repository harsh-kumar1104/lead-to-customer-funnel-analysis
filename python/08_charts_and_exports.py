"""
08_charts_and_exports.py
Saves the two static charts used in the README and report, and the processed tables used by Power BI.
Run last:  python python/08_charts_and_exports.py
"""
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, pandas as pd
from matplotlib import font_manager
from db import query
ROOT = Path(__file__).resolve().parents[1]; QR, IMG, PRO = ROOT / "analysis/query_results", ROOT / "analysis/charts", ROOT / "data/processed"
IMG.mkdir(exist_ok=True); PRO.mkdir(exist_ok=True)
INK, INK2, GRID, BLUE, RED, GREY = "#191919", "#666666", "#e7e7e7", "#257de0", "#dc3c3d", "#aab1bb"
have = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({"font.family": [f for f in ("Inter", "Arial", "Helvetica", "DejaVu Sans") if f in have], "font.size": 11, "axes.spines.top": False, "axes.spines.right": False, "axes.edgecolor": "#c2c2c2", "text.color": INK, "axes.labelcolor": INK2, "xtick.color": INK2, "ytick.color": INK2})
def title(fig, t, s):
    h = fig.get_size_inches()[1]; fig.text(.012, 1 - .14 / h, t, fontsize=15, fontweight="bold", va="top"); fig.text(.012, 1 - .45 / h, s, fontsize=11, color=INK2, va="top")

d = pd.read_csv(QR / "q13_joint_decomposition.csv"); fig, ax = plt.subplots(figsize=(10, 4.1)); fig.subplots_adjust(left=.36, right=.95, top=.78, bottom=.13)
lab = ["More leads in slow response bands", "More Paid Social leads", "Everything else", "Total change"]; y = range(4)
ax.barh(list(y), d.effect_pp, height=.46, color=[RED if v < 0 else GREY for v in d.effect_pp[:3]] + [INK]); ax.invert_yaxis(); ax.set_yticks(list(y), lab, color=INK, fontsize=12); ax.tick_params(length=0); ax.axvline(0, color="#c2c2c2", lw=1); ax.spines[["left", "bottom"]].set_visible(False)
ax.grid(axis="x", color=GRID, lw=1); ax.set_axisbelow(True); ax.set_xlim(-5.4, 1.6); ax.set_xlabel("Effect on lead-to-booked rate, percentage points")
for i, v in enumerate(d.effect_pp): ax.text(v + (-.08 if v < 0 else .08), i, f"{v:+.2f}", va="center", ha="right" if v < 0 else "left", fontweight="bold")
title(fig, "Slower response explains most of the drop in trial bookings", "Change in lead-to-booked rate, Q3 2025 to Q3 2026, split by cause"); fig.savefig(IMG / "root_cause_decomposition.png", dpi=160); plt.close(fig)

h = pd.read_csv(QR / "q14_hourly_demand_vs_coverage.csv"); fig, ax = plt.subplots(3, 1, figsize=(10, 7), sharex=True); fig.subplots_adjust(left=.07, right=.985, top=.86, bottom=.08, hspace=.42)
for a, c, t in zip(ax, ["leads_per_day", "avg_advisors_on_duty", "median_response_min"], ["Leads per day in that hour", "Advisors on duty", "Median first response, minutes"]):
    a.axvspan(3.5, 5.5, color=RED, alpha=.10, lw=0); a.bar(h.hour_ist, h[c], width=.62, color=BLUE); a.set_title(t, loc="left", fontsize=12, fontweight="bold"); a.grid(axis="y", color=GRID, lw=1); a.set_axisbelow(True); a.spines["left"].set_visible(False); a.tick_params(length=0)
ax[1].text(4.5, 5.2, "No shift", ha="center", color="#b42318", fontweight="bold", fontsize=10.5); ax[2].set_xticks(range(0, 24, 2), [f"{i:02d}:00" for i in range(0, 24, 2)]); ax[2].set_xlabel("Bengaluru time (IST)")
title(fig, "Nobody is on shift as demand climbs to its daily peak", "04:00 to 06:00 IST is late afternoon and early evening in North America. The queue takes until late morning to clear."); fig.savefig(IMG / "hourly_coverage.png", dpi=160); plt.close(fig)

for name in ["lead_funnel", "trial_detail"]:
    t = query(f"SELECT * FROM mart.{name} ORDER BY lead_id")
    for c in t.columns:                                    # true/false as 1/0 and plain UTC timestamps, so any BI tool can read them
        if t[c].dropna().isin(["t", "f"]).all() and t[c].notna().any(): t[c] = t[c].map({"t": 1, "f": 0}).astype("Int64")
        if c == "created_ts": t[c] = t[c].str.replace(r"\+00$", "", regex=True)
    t.to_csv(PRO / f"{name}.csv.gz", index=False, compression={"method": "gzip", "mtime": 0}); print(name, f"{len(t):,} rows")
query("SELECT roster_date_ist, advisor_id, shift_code, attendance FROM core.roster ORDER BY 1, 2").to_csv(PRO / "advisor_roster.csv", index=False)
