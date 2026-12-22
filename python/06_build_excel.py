"""
06_build_excel.py
Builds excel/trial_funnel_model.xlsx. Results are live formulas over the Data sheet, not pasted numbers.
Run after 02_run_sql.py:  python python/06_build_excel.py
"""
from pathlib import Path
import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import BarChart, LineChart, Reference
from openpyxl.chart.shapes import GraphicalProperties
from openpyxl.formatting.rule import CellIsRule, ColorScaleRule, DataBarRule, FormulaRule
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter as CL
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.worksheet.table import Table, TableStyleInfo
from db import query
ROOT = Path(__file__).resolve().parents[1]; QR = ROOT / "analysis" / "query_results"

INK, BLUE, PALE, GRID = "1F2A37", "1B64BE", "EAF2FD", "D5DAE1"
F = lambda **k: Font(name="Arial", size=k.pop("size", 10), **k)
fill = lambda c: PatternFill("solid", fgColor=c); line = Side(style="thin", color=GRID); box = Border(bottom=line)
INPUT = dict(font=F(color="0000FF"), fill=fill("FFFF99"))
wb = Workbook()

def sheet(name, title, sub, widths):
    ws = wb.create_sheet(name); ws.sheet_view.showGridLines = False
    ws["B2"] = title; ws["B2"].font = F(size=16, bold=True, color=INK); ws["B3"] = sub; ws["B3"].font = F(color="666666")
    ws.column_dimensions["A"].width = 2
    for i, w in enumerate(widths): ws.column_dimensions[CL(i + 2)].width = w
    return ws
def head(ws, r, labels, c0=2):
    for i, t in enumerate(labels):
        c = ws.cell(r, c0 + i, t); c.font = F(bold=True, color="FFFFFF"); c.fill = fill(INK); c.alignment = Alignment(horizontal="left" if i == 0 or t in ("Shift", "Roster") else "right", vertical="center", wrap_text=True)
    ws.row_dimensions[r].height = 30
def put(ws, ref, v, fmt=None, **k):
    c = ws[ref]; c.value = v; c.font = k.get("font", F()); c.border = box
    if fmt: c.number_format = fmt
    if "fill" in k: c.fill = k["fill"]
    if "align" in k: c.alignment = k["align"]
    return c

# ------------------------------------------------------------------ Data (flat table, one row per month x country x channel x response band)
data = query("""SELECT to_char(created_month, 'YYYY-MM') AS month, created_quarter AS quarter, country, channel, response_band, count(*) AS leads, sum(is_connected::int) AS connected,
  sum(is_booked::int) AS booked, sum(is_attended::int) AS attended, sum(is_paid::int) AS paid, round(sum(gross_usd), 2) AS usd FROM mart.lead_funnel GROUP BY 1, 2, 3, 4, 5 ORDER BY 1, 3, 4, 5""")
N = len(data) + 1; QS = sorted(data.quarter.unique())
D = {c: f"Data!${CL(i + 1)}$2:${CL(i + 1)}${N}" for i, c in enumerate(data.columns)}

# ------------------------------------------------------------------ Explorer
ws = sheet("Funnel Explorer", "Funnel explorer", "Pick a country and channel in the yellow cells. Everything on this sheet recalculates.", [30] + [13] * 7)
put(ws, "B5", "Country", font=F(bold=True)); put(ws, "C5", "All", **INPUT); put(ws, "B6", "Channel", font=F(bold=True)); put(ws, "C6", "All", **INPUT)
for ref in ("C5", "C6"): ws.merge_cells(f"{ref}:{'D' + ref[1]}")
lists = wb.create_sheet("Lists")
for j, vals in enumerate([["All"] + sorted(data.country.unique()), ["All"] + sorted(data.channel.unique()), ["Conservative", "Base", "Stretch"]]):
    for i, v in enumerate(vals): lists.cell(i + 1, j + 1, v).font = F()
    dv = DataValidation(type="list", formula1=f"=Lists!${CL(j + 1)}$1:${CL(j + 1)}${len(vals)}", allow_blank=False, showErrorMessage=True, error="Choose a value from the list")
    [None, None, None][j]
    if j < 2: ws.add_data_validation(dv); dv.add(["C5", "C6"][j])
crit = f'{D["country"]},IF($C$5="All","*",$C$5),{D["channel"]},IF($C$6="All","*",$C$6)'
head(ws, 8, ["Measure"] + QS + ["Q3 on Q3 change", "Direction"])
rows = [("Leads", "leads"), ("Connected", "connected"), ("Trials booked", "booked"), ("Trials attended", "attended"), ("Paid customers", "paid"), ("First-package value (USD)", "usd")]
for i, (lab, col) in enumerate(rows):
    r = 9 + i; put(ws, f"B{r}", lab)
    for j in range(5): put(ws, f"{CL(3 + j)}{r}", f'=SUMIFS({D[col]},{D["quarter"]},{CL(3 + j)}$8,{crit})', "$#,##0" if col == "usd" else "#,##0")
    put(ws, f"H{r}", f'=IF(C{r}=0,"n/a",G{r}/C{r}-1)', "+0.0%;-0.0%")
rates = [("Lead to connected", 10, 9), ("Lead to booked", 11, 9), ("Booked to attended", 12, 11), ("Attended to paid", 13, 12), ("Lead to paid", 13, 9)]
for i, (lab, a, b) in enumerate(rates):
    r = 16 + i; put(ws, f"B{r}", lab, font=F(bold=lab == "Lead to paid"))
    for j in range(5): c = CL(3 + j); put(ws, f"{c}{r}", f'=IF({c}{b}=0,0,{c}{a}/{c}{b})', "0.0%")
    put(ws, f"H{r}", f"=(G{r}-C{r})*100", '+0.0" pp";-0.0" pp"')
r = 21; put(ws, f"B{r}", "Answered within 15 min")
for j in range(5):
    c = CL(3 + j); base = f'{D["quarter"]},{c}$8,{crit}'
    put(ws, f"{c}{r}", f'=IF({c}9=0,0,(SUMIFS({D["leads"]},{base},{D["response_band"]},"1*")+SUMIFS({D["leads"]},{base},{D["response_band"]},"2*"))/({c}9-SUMIFS({D["leads"]},{base},{D["response_band"]},"7*")-SUMIFS({D["leads"]},{base},{D["response_band"]},"8*")))', "0.0%")
put(ws, f"H{r}", f"=(G{r}-C{r})*100", '+0.0" pp";-0.0" pp"')
for r in list(range(9, 15)) + list(range(16, 22)): put(ws, f"I{r}", f'=IF(ISNUMBER(H{r}),IF(ABS(H{r})<{0.005 if r < 15 else 0.5},"Flat",IF(H{r}>0,"Up","Down")),"n/a")', align=Alignment(horizontal="right"))
ws.conditional_formatting.add("I9:I21", CellIsRule(operator="equal", formula=['"Down"'], font=Font(color="B42318", bold=True)))
ws.conditional_formatting.add("I9:I21", CellIsRule(operator="equal", formula=['"Up"'], font=Font(color="006C10", bold=True)))
ws["B22"] = "Share answered within 15 min is out of contacted leads with a known response time. Source: Data sheet, built from mart.lead_funnel."; ws["B22"].font = F(size=9, color="666666")
ch = LineChart(); ch.title = "Lead to booked and answered within 15 min, by quarter"; ch.height, ch.width = 8.2, 21
for rr, col in ((17, "257DE0"), (21, "F47230")):
    ch.add_data(Reference(ws, min_col=2, max_col=7, min_row=rr), from_rows=True, titles_from_data=True); s = ch.series[-1]; s.graphicalProperties.line.solidFill = col; s.graphicalProperties.line.width = 26000; s.smooth = False
    s.marker.symbol = "circle"; s.marker.size = 7; s.marker.graphicalProperties = GraphicalProperties(solidFill=col); s.marker.graphicalProperties.line.solidFill = col
ch.set_categories(Reference(ws, min_col=3, max_col=7, min_row=8)); ch.y_axis.number_format = "0%"; ch.y_axis.scaling.min = 0; ch.legend.position = "b"
ch.roundedCorners = False; ch.legend.overlay = False; ch.title.overlay = False; ch.x_axis.delete = False; ch.y_axis.delete = False; ch.y_axis.majorGridlines.spPr = GraphicalProperties(ln=None)
ws.add_chart(ch, "B24")

# ------------------------------------------------------------------ Hourly coverage heatmap
hh = query("""SELECT hour_ist, dow_ist, count(*) AS leads, sum((response_min <= 15)::int) AS fast, count(response_min) AS known FROM mart.lead_funnel GROUP BY 1, 2""")
ws = sheet("Hourly Coverage", "When leads arrive and how fast we answer", "Bengaluru time. Left: leads per hour across 15 months. Right: share answered within 15 minutes.", [9] + [8] * 7 + [3] + [9] + [8] * 7)
days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]; head(ws, 5, ["Hour IST"] + days); head(ws, 5, ["Hour IST"] + days, 11)
for h in range(24):
    r = 6 + h; put(ws, f"B{r}", f"{h:02d}:00"); put(ws, f"K{r}", f"{h:02d}:00")
    for d in range(7):
        q = hh[(hh.hour_ist == h) & (hh.dow_ist == d + 1)].iloc[0]; put(ws, f"{CL(3 + d)}{r}", int(q.leads), "#,##0"); put(ws, f"{CL(12 + d)}{r}", round(q.fast / q.known, 4), "0%")
put(ws, "B30", "Total", font=F(bold=True))
for d in range(7): put(ws, f"{CL(3 + d)}30", f"=SUM({CL(3 + d)}6:{CL(3 + d)}29)", "#,##0", font=F(bold=True))
ws.conditional_formatting.add("C6:I29", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="6AABF1"))
ws.conditional_formatting.add("L6:R29", ColorScaleRule(start_type="num", start_value=0, start_color="EC4647", mid_type="num", mid_value=.5, mid_color="FFFFFF", end_type="num", end_value=1, end_color="6AABF1"))
ws["B32"] = "04:00 to 05:59 IST has no rostered shift. Red continues to about 10:00 because the morning team is clearing the overnight queue."; ws["B32"].font = F(bold=True, color=INK)

# ------------------------------------------------------------------ Advisor scorecard with lookup
adv = pd.read_csv(QR / "q25_advisor_scorecard.csv"); ws = sheet("Advisor Scorecard", "Advisor scorecard", "Expected rate = what an average advisor would book with the same channels and response bands. It stops the overnight queue counting against the morning team.", [18, 12, 10, 14, 12, 14, 14, 10, 16, 12, 10, 10, 20])
put(ws, "B5", "Look up advisor", font=F(bold=True)); put(ws, "C5", adv.advisor_id[0], **INPUT)
R0, R1 = 10, 9 + len(adv); dv = DataValidation(type="list", formula1=f"=$B${R0}:$B${R1}"); ws.add_data_validation(dv); dv.add("C5")
for i, (lab, col, fmt) in enumerate([("Shift", "C", None), ("Booked", "F", "0.0%"), ("Expected", "G", "0.0%"), ("Gap (pp)", "H", "+0.0;-0.0"), ("Fair rank", "M", "0"), ("Status", "N", None)]):
    c = CL(5 + i); put(ws, f"{c}5", lab, font=F(color="666666", size=9)); put(ws, f"{c}6", f"=INDEX(${col}${R0}:${col}${R1},MATCH($C$5,$B${R0}:$B${R1},0))", fmt, font=F(bold=True, size=12))
head(ws, 9, ["Advisor", "Shift", "Leads", "Median response (min)", "Booked", "Expected booked", "Gap (pp)", "Z-score", "Followed up after a miss", "USD per lead", "Raw rank", "Fair rank", "Status"])
for i, a in adv.iterrows():
    r = R0 + i
    vals = [a.advisor_id, a.shift_code, a.leads, a.median_response_min, a.booked_pct / 100, a.expected_booked_pct / 100, f"=(F{r}-G{r})*100", f"=(F{r}-G{r})/SQRT(G{r}*(1-G{r})/D{r})", a.followed_up_after_miss_pct / 100, a.usd_per_lead, f"=RANK(F{r},$F${R0}:$F${R1})", f"=RANK(H{r},$H${R0}:$H${R1})", f'=IF(I{r}>=2,"Above expected",IF(I{r}<=-2,"Below expected","In line"))']
    for j, (v, fm) in enumerate(zip(vals, [None, None, "#,##0", "0.0", "0.0%", "0.0%", "+0.0;-0.0", "+0.0;-0.0", "0%", "$0.00", "0", "0", None])): put(ws, f"{CL(2 + j)}{r}", v, fm, align=Alignment(horizontal="left" if j < 2 else "right"))
for txt, fc, bg in (("Above expected", "006C10", "E6F6E8"), ("Below expected", "B42318", "FDECEC")): ws.conditional_formatting.add(f"N{R0}:N{R1}", CellIsRule(operator="equal", formula=[f'"{txt}"'], font=Font(color=fc, bold=True), fill=PatternFill("solid", bgColor=bg)))
ws.freeze_panes = "C10"; ws.auto_filter.ref = f"B9:N{R1}"

# ------------------------------------------------------------------ Impact model
s27, s28 = pd.read_csv(QR / "q27_opportunity_sizing.csv"), pd.read_csv(QR / "q28_baseline_last_12_months.csv").iloc[0]
ws = sheet("Impact Model", "Impact model: what the fixes could be worth in a year", "Projection, not a result. Yellow cells are assumptions you can change. All data is synthetic.", [44, 16, 16, 16, 16, 18, 50])
put(ws, "B5", "Scenario", font=F(bold=True)); put(ws, "C5", "Base", **INPUT); dv = DataValidation(type="list", formula1="=Lists!$C$1:$C$3"); ws.add_data_validation(dv); dv.add("C5")
head(ws, 7, ["Baseline, Oct 2025 to Sep 2026", "Value"]); ws["H7"] = "Source or reasoning"; ws["H7"].font = F(bold=True, color="FFFFFF"); ws["H7"].fill = fill(INK)
for c in "DEFG": ws[f"{c}7"].fill = fill(INK)
base = [("Leads", int(s28.leads), "#,##0", "Observed, query q28"), ("Paid customers", int(s28.paid), "#,##0", "Observed, query q28"), ("First-package value (USD)", float(s28.first_package_usd), "$#,##0", "Observed, query q28"), ("Lead to paid", "=C9/C8", "0.00%", "Calculated"), ("Value per customer (USD)", "=C10/C9", "$#,##0.00", "Calculated")]
for i, (a, b, f, n) in enumerate(base): put(ws, f"B{8 + i}", a); put(ws, f"C{8 + i}", b, f, font=F(color="000000" if str(b).startswith("=") else "0000FF")); put(ws, f"H{8 + i}", n, font=F(color="666666", size=9))
head(ws, 14, ["Share of the observed gap we expect to capture", "Conservative", "Base", "Stretch", "In use"]); real = [(.35, .60, .80), (.30, .50, .70), (.35, .60, .80), (.25, .50, .70)]
note = ["Roster replay supports this: option B alone gives +9.3% customers, base case here is similar", "Second attempts on dropped leads may connect less often than the ones advisors chose to retry", "Reminders were not randomised, so part of the gap is selection", "Keen parents may get links sooner, so part of the gap is selection"]
for i, rr in s27.iterrows():
    r = 15 + i; put(ws, f"B{r}", rr.lever)
    for j in range(3): put(ws, f"{CL(3 + j)}{r}", real[i][j], "0%", **INPUT)
    put(ws, f"F{r}", f"=INDEX(C{r}:E{r},MATCH($C$5,$C$14:$E$14,0))", "0%", font=F(bold=True)); put(ws, f"H{r}", note[i], font=F(color="666666", size=9), align=Alignment(wrap_text=True, vertical="top")); ws.row_dimensions[r].height = 27
head(ws, 20, ["Other assumptions", "Value"]); ws["H20"].fill = fill(INK)
for c in "DEFG": ws[f"{c}20"].fill = fill(INK)
oth = [("Overlap between levers", .15, "0%", "The same lead can benefit twice, so the total is reduced"), ("Platform share of package value after tutor pay", .35, "0%", "ASSUMPTION"), ("Advisors moved to an earlier start", 8, "0", "Morning team size in the roster"),
       ("Early-start allowance per advisor per month (INR)", 5000, "#,##0", "ASSUMPTION. Covers transport and inconvenience"), ("Advisor cost per hour (INR)", 225, "#,##0", "ASSUMPTION. About INR 45,000 a month over 200 hours"), ("Minutes per extra follow-up attempt", 5, "0", "ASSUMPTION"),
       ("Reminder and link automation per month (USD)", 200, "$#,##0", "ASSUMPTION. WhatsApp Business messages plus workflow tool"), ("One-off set-up (USD)", 3000, "$#,##0", "ASSUMPTION"), ("USD per INR", .0115, "0.0000", "Planning rate in data/raw/fx_rates.csv")]
for i, (a, b, f, n) in enumerate(oth): put(ws, f"B{21 + i}", a); put(ws, f"C{21 + i}", b, f, **INPUT); put(ws, f"H{21 + i}", n, font=F(color="666666", size=9))
head(ws, 32, ["Projected gain per year", "Records affected", "Customers if the full gap closed", "Share captured", "Expected extra customers", "Expected package value (USD)"]); ws["H32"].fill = fill(INK)
for i, rr in s27.iterrows():
    r = 33 + i; put(ws, f"B{r}", rr.lever); put(ws, f"C{r}", int(rr.records_affected), "#,##0", font=F(color="0000FF")); put(ws, f"D{r}", int(rr.max_extra_customers), "#,##0", font=F(color="0000FF")); put(ws, f"E{r}", f"=F{15 + i}", "0%")
    put(ws, f"F{r}", f"=D{r}*E{r}", "#,##0"); put(ws, f"G{r}", f"=F{r}*$C$12", "$#,##0"); put(ws, f"H{r}", "Records and full gap: query q27", font=F(color="666666", size=9))
put(ws, "B37", "Less overlap"); put(ws, "F37", "=-SUM(F33:F36)*C21", "#,##0;-#,##0"); put(ws, "G37", "=F37*$C$12", "$#,##0;-$#,##0")
for c in "CDE": put(ws, f"{c}37", None)
put(ws, "B38", "Total", font=F(bold=True)); put(ws, "F38", "=SUM(F33:F37)", "#,##0", font=F(bold=True)); put(ws, "G38", "=SUM(G33:G37)", "$#,##0", font=F(bold=True))
head(ws, 40, ["Business case", "Value"])
bc = [("New lead-to-paid rate", "=(C9+F38)/C8", "0.00%"), ("Growth in paid customers", "=F38/C9", "0.0%"), ("Extra contribution per year (USD)", "=G38*C22", "$#,##0"), ("Early-start allowance (USD)", "=C23*C24*12*C29", "$#,##0"), ("Advisor time for extra attempts (USD)", "=C34*C26/60*C25*C29", "$#,##0"), ("Automation (USD)", "=C27*12", "$#,##0"),
      ("Running cost per year (USD)", "=SUM(C44:C46)", "$#,##0"), ("Net gain, year 1 (USD)", "=C43-C47-C28", "$#,##0;-$#,##0"), ("Payback on set-up (months)", '=IF(C43<=C47,"No payback",C28/((C43-C47)/12))', "0.0"), ("Break-even share of the projected gain", "=(C47+C28)/C43", "0%")]
for i, (a, b, f) in enumerate(bc): put(ws, f"B{41 + i}", a, font=F(bold=i in (7,))); put(ws, f"C{41 + i}", b, f, font=F(bold=i in (7,)))
head(ws, 53, ["Net gain in year 1 (USD) by platform share and share of gain delivered", "50%", "75%", "100%", "125%"])
for j, v in enumerate([.5, .75, 1, 1.25]): c = ws.cell(53, 3 + j, v); c.number_format = "0%"
for i, t in enumerate([.2, .25, .3, .35, .4, .45]):
    r = 54 + i; put(ws, f"B{r}", t, "0%", align=Alignment(horizontal="left"))
    for j in range(4): put(ws, f"{CL(3 + j)}{r}", f"=$G$38*$B{r}*{CL(3 + j)}$53-$C$47-$C$28", "$#,##0;-$#,##0")
ws.conditional_formatting.add("C54:F59", CellIsRule(operator="lessThan", formula=["0"], font=Font(color="B42318", bold=True)))
ws.freeze_panes = "A7"

# ------------------------------------------------------------------ Roster options, Data, Read me
opt = pd.read_csv(QR / "py03_roster_options.csv"); ws = sheet("Roster Options", "Roster options tested on Jul to Sep 2026 leads", "Output of python/04_staffing_simulation.py. Option A is the current roster.", [9, 58, 11, 14, 14, 14, 14, 14, 16])
head(ws, 5, ["Option", "Roster", "New hires", "Median response (min)", "Within 15 min", "Over 60 min", "Lead to booked", "Lead to paid", "Change in paid vs A"])
for i, o in opt.iterrows():
    r = 6 + i
    for j, (v, f) in enumerate([(o.option, None), (o.roster, None), (o.new_hires, "0"), (o.median_min, "0.0"), (o.within_15_pct / 100, "0.0%"), (o.over_60_pct / 100, "0.0%"), (o.lead_to_booked_pct / 100, "0.0%"), (o.lead_to_paid_pct / 100, "0.00%"), (f"=I{r}/$I$6-1", "+0.0%;-0.0%;0.0%")]): put(ws, f"{CL(2 + j)}{r}", v, f, align=Alignment(horizontal="left" if j < 2 else "right"))
ws.conditional_formatting.add("E6:E10", DataBarRule(start_type="num", start_value=0, end_type="max", color="9DC8F7"))
ws = wb.create_sheet("Data")
for j, c in enumerate(data.columns): k = ws.cell(1, j + 1, c); k.font = F(bold=True, color="FFFFFF")
for i, row in enumerate(data.itertuples(index=False)):
    for j, v in enumerate(row): ws.cell(i + 2, j + 1, v)
for j, w in enumerate([10, 10, 22, 16, 18, 9, 11, 9, 10, 8, 12]): ws.column_dimensions[CL(j + 1)].width = w
t = Table(displayName="FunnelData", ref=f"A1:K{N}"); t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=False); ws.add_table(t); ws.freeze_panes = "A2"

ws = wb["Sheet"]; ws.title = "Read Me"; ws.sheet_view.showGridLines = False; ws.column_dimensions["A"].width = 2; ws.column_dimensions["B"].width = 24; ws.column_dimensions["C"].width = 100
ws["B2"] = "Trial funnel model"; ws["B2"].font = F(size=18, bold=True, color=INK); ws["B3"] = "Companion workbook to the trial funnel conversion case study. All data is synthetic."; ws["B3"].font = F(color="666666")
for i, (a, b) in enumerate([("Funnel Explorer", "Quarterly funnel for any country and channel. SUMIFS over the Data sheet, dropdown filters, chart."), ("Hourly Coverage", "Heatmaps of demand and response speed by hour and weekday, Bengaluru time."), ("Advisor Scorecard", "Actual against expected booking rate, with an INDEX/MATCH lookup card and status flags."),
                            ("Impact Model", "Scenario model for the four recommendations: gain, cost, payback, break-even and a sensitivity grid."), ("Roster Options", "Five rosters replayed on the recorded arrivals, including three that need no new hires."), ("Data", f"{len(data):,} rows: month x country x channel x response band. Formatted as an Excel table, ready for a PivotTable."),
                            ("", ""), ("Yellow cell, blue text", "An input. Change it and the workbook recalculates."), ("Black text", "A formula."), ("Blue text, no fill", "A figure observed in the data, with its query number alongside."), ("", ""), ("Disclosure", "All data is synthetic. No figure comes from any company or employer.")]):
    ws[f"B{5 + i}"] = a; ws[f"B{5 + i}"].font = F(bold=True); ws[f"C{5 + i}"] = b; ws[f"C{5 + i}"].font = F(); ws[f"C{5 + i}"].alignment = Alignment(wrap_text=True, vertical="top")
ws["B12"].fill = fill("FFFF99"); ws["B12"].font = F(bold=True, color="0000FF"); ws["B14"].font = F(bold=True, color="0000FF")
wb._sheets = [wb[n] for n in ["Read Me", "Funnel Explorer", "Hourly Coverage", "Advisor Scorecard", "Roster Options", "Impact Model", "Data", "Lists"]]; wb["Lists"].sheet_state = "hidden"
for w in wb.worksheets:
    w.page_setup.orientation = "landscape"; w.page_setup.fitToWidth = 1; w.page_setup.fitToHeight = 0; w.sheet_properties.pageSetUpPr.fitToPage = True
wb.save(ROOT / "excel" / "trial_funnel_model.xlsx"); print("saved", N - 1, "data rows")
