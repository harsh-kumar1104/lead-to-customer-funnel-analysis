"""
01_generate_dataset.py
Builds the synthetic raw data for the trial funnel case study.

Nothing here comes from any company or employer. Public pages about tutoring services were
used to shape the process (free trial, tutor allotment, prepaid packages, gateways). Every rate
is an assumption and is listed in documentation/synthetic_data_methodology.md.

Response time is NOT drawn from a distribution. It comes out of a queue simulation:
leads arrive on each country's local clock, and a Bengaluru advisor team works fixed shifts.

Run:  python python/01_generate_dataset.py
"""
from __future__ import annotations
import csv, gzip, math, bisect, json
from datetime import datetime, timedelta, date, timezone
from pathlib import Path
from zoneinfo import ZoneInfo
import numpy as np

SEED = 20260930
rng = np.random.default_rng(SEED)
ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data" / "raw"
RAW.mkdir(parents=True, exist_ok=True)
UTC = timezone.utc
IST = ZoneInfo("Asia/Kolkata")

START, END = date(2025, 7, 1), date(2026, 9, 30)      # lead creation window (UTC)
EXTRACT = datetime(2026, 10, 31, 23, 59, tzinfo=UTC)  # every lead has 31+ days to convert

# ------------------------------------------------------------------ assumptions
BASE_LEADS_PER_DAY, MONTHLY_GROWTH = 101, 0.0215
SEASON = {1: 1.08, 2: 1.02, 3: 1.00, 4: 1.06, 5: 1.02, 6: 0.84, 7: 0.86, 8: 1.05, 9: 1.18, 10: 1.12, 11: 1.00, 12: 0.78}
DOW = [1.08, 1.10, 1.07, 1.02, 0.86, 0.87, 1.00]       # Mon..Sun

COUNTRY = {  # share, currency, price factor, time zones
    "United States":        (0.545, "USD", 1.00, [("America/New_York", .49), ("America/Chicago", .28), ("America/Denver", .06), ("America/Los_Angeles", .17)]),
    "Canada":               (0.110, "CAD", 0.98, [("America/Toronto", .62), ("America/Vancouver", .22), ("America/Edmonton", .16)]),
    "United Kingdom":       (0.110, "GBP", 1.02, [("Europe/London", 1.0)]),
    "Australia":            (0.080, "AUD", 1.02, [("Australia/Sydney", .60), ("Australia/Melbourne", .30), ("Australia/Perth", .10)]),
    "India":                (0.070, "INR", 0.46, [("Asia/Kolkata", 1.0)]),
    "United Arab Emirates": (0.050, "AED", 0.92, [("Asia/Dubai", 1.0)]),
    "Singapore":            (0.035, "SGD", 1.00, [("Asia/Singapore", 1.0)]),
}
FX = {"USD": 1.0, "CAD": 0.73, "GBP": 1.33, "AUD": 0.66, "INR": 0.0115, "AED": 0.2723, "SGD": 0.77}  # planning rates

CHANNEL_START = {"Organic Search": .335, "Paid Search": .250, "Paid Social": .135, "Referral": .095, "Direct": .105, "Affiliate": .080}
CHANNEL_END   = {"Organic Search": .285, "Paid Search": .235, "Paid Social": .250, "Referral": .075, "Direct": .085, "Affiliate": .070}
INTENT = {"Referral": .60, "Direct": .32, "Organic Search": .16, "Paid Search": .02, "Affiliate": -.36, "Paid Social": -.62}

SUBJECT = {  # share, group, base hourly USD, median hours to allot a tutor
    "Math": (.215, "Math", 29, 1.6), "Physics": (.070, "Sciences", 33, 6.0), "Chemistry": (.065, "Sciences", 32, 3.4),
    "Biology": (.040, "Sciences", 30, 2.8), "Computer Science": (.105, "Coding", 38, 5.0), "Python": (.060, "Coding", 37, 3.6),
    "SAT": (.075, "Test Prep", 43, 5.2), "ACT": (.025, "Test Prep", 42, 5.6), "AP Calculus": (.035, "Test Prep", 41, 6.2),
    "English": (.080, "Languages", 27, 1.7), "Spanish": (.075, "Languages", 26, 1.6), "French": (.035, "Languages", 27, 2.2),
    "Guitar": (.045, "Music", 30, 2.4), "Piano": (.050, "Music", 32, 2.6), "Singing": (.025, "Music", 32, 3.0),
}
SUBJ_PAY = {"Math": .10, "Sciences": .02, "Coding": -.02, "Test Prep": .18, "Languages": -.06, "Music": -.14}

LOCAL_HOUR = np.array([1.1,.6,.35,.25,.25,.4,.9,1.7,2.6,3.2,3.6,3.8,3.9,3.9,4.2,5.2,6.6,7.6,8.4,9.0,9.2,8.2,5.6,2.9])
LOCAL_HOUR_SOCIAL = np.array([2.1,1.2,.6,.4,.3,.4,.8,1.4,2.0,2.4,2.7,3.0,3.4,3.3,3.4,4.0,5.0,6.2,7.8,9.4,10.8,10.6,8.4,4.8])
LOCAL_HOUR /= LOCAL_HOUR.sum(); LOCAL_HOUR_SOCIAL /= LOCAL_HOUR_SOCIAL.sum()

# Shifts are fixed on the Bengaluru clock. Nobody is rostered 04:00-06:00 IST (22:30-00:30 UTC).
SHIFT = {"MORNING": (6, 15), "DAY": (13, 22), "NIGHT": (19, 28)}
SHIFT_HEADS = {"MORNING": 8, "DAY": 5, "NIGHT": 9}
HANDLE_MEDIAN_MIN, HANDLE_SIGMA = 43.0, 0.45           # first touch plus wrap-up, follow-ups and trial support

sig = lambda x: 1 / (1 + math.exp(-x))
lognorm = lambda med, s: float(med * math.exp(rng.normal(0, s)))
pick = lambda d: list(d)[int(rng.choice(len(d), p=np.array(list(d.values())) / sum(d.values())))]
def months_since_start(d): return (d.year - START.year) * 12 + d.month - START.month
iso = lambda t: t.astimezone(UTC).strftime("%Y-%m-%d %H:%M:%S") if t else ""

# ------------------------------------------------------------------ advisors and roster
advisors, roster, shifts_by_adv = [], [], {}
n = 0
for sh, heads in SHIFT_HEADS.items():
    for slot in range(heads):
        d0 = START
        while d0 <= EXTRACT.date():                    # each seat can turn over
            n += 1
            aid = f"ADV{n:03d}"
            tenure_days = int(rng.exponential(420)) + 120
            leave = d0 + timedelta(days=tenure_days)
            hire = d0 - timedelta(days=int(rng.integers(30, 700))) if d0 == START else d0
            gone = leave if leave <= EXTRACT.date() else None
            advisors.append(dict(advisor_id=aid, shift_code=sh, hire_date=hire, exit_date=gone,
                                 skill=float(rng.normal(0, .20)), persist=float(np.clip(rng.normal(.53, .09), .25, .8))))
            week_off = int(rng.choice(7, p=[.09, .09, .09, .10, .11, .24, .28]))  # weekend-heavy week-offs
            d = d0
            while d <= min(leave, EXTRACT.date()):
                if d.weekday() != week_off:
                    s_h, e_h = SHIFT[sh]
                    s = datetime(d.year, d.month, d.day, tzinfo=IST) + timedelta(hours=s_h)
                    e = datetime(d.year, d.month, d.day, tzinfo=IST) + timedelta(hours=e_h)
                    u = rng.random()
                    att = "Leave" if u < .045 else ("Absent" if u < .065 else "Present")
                    roster.append([d, aid, sh, s, e, att])
                    if att == "Present":
                        shifts_by_adv.setdefault(aid, []).append((s.timestamp(), e.timestamp()))
                d += timedelta(days=1)
            d0 = leave + timedelta(days=int(rng.integers(8, 35)))  # vacancy before the replacement starts
ADV = {a["advisor_id"]: a for a in advisors}
instances = sorted((s, e, aid) for aid, L in shifts_by_adv.items() for s, e in L)
inst_start = [i[0] for i in instances]
free_at = [i[0] + 300 for i in instances]              # five minutes to log in

def next_shift_time(aid, ts, min_gap):
    """A moment inside the advisor's own shift at least min_gap seconds after ts."""
    L = shifts_by_adv[aid]; t0 = ts + min_gap
    for s, e in L[bisect.bisect_left(L, (t0 - 9 * 3600, 0)):]:
        a = max(s, t0)
        if e - a > 900:
            return a + rng.random() * min(e - a - 600, 3 * 3600)
    return None

all_starts = inst_start
def covered(ts):
    j = bisect.bisect_right(all_starts, ts)
    return any(instances[k][1] > ts for k in range(max(0, j - 40), j))
def next_covered(ts):
    if covered(ts): return ts
    j = bisect.bisect_right(all_starts, ts)
    return instances[j][0] if j < len(instances) else ts + 7200

# ------------------------------------------------------------------ tutors
tutors, tut_by_subj = [], {}
for i in range(1380):
    sj = pick({k: v[0] / v[3] ** .35 for k, v in SUBJECT.items()})
    sup = bool(rng.random() < .22)
    t = dict(tutor_id=f"TUT{i+1:05d}", primary_subject=sj, tutor_country=pick({"India": .46, "United States": .20, "United Kingdom": .08, "Canada": .07, "Philippines": .06, "South Africa": .05, "Spain": .04, "Mexico": .04}),
             hourly_rate_usd=round(float(SUBJECT[sj][2] * np.clip(rng.normal(1.06 if sup else .99, .13), .65, 1.6)), 0),
             is_supertutor=sup, joined_date=START - timedelta(days=int(rng.integers(-300, 900))),
             avg_rating=round(float(np.clip(rng.normal(4.88 if sup else 4.62, .05 if sup else .19), 3.4, 5)), 2))
    tutors.append(t); tut_by_subj.setdefault(sj, []).append(t)

# ------------------------------------------------------------------ leads
leads = []
d = START
total_m = months_since_start(END)
while d <= END:
    m = months_since_start(d) + d.day / 31
    lam = BASE_LEADS_PER_DAY * (1 + MONTHLY_GROWTH) ** m * SEASON[d.month] * DOW[d.weekday()]
    for _ in range(rng.poisson(lam)):
        w = min(m / total_m, 1)
        ch = pick({k: CHANNEL_START[k] * (1 - w) + CHANNEL_END[k] * w for k in CHANNEL_START})
        c = pick({k: v[0] for k, v in COUNTRY.items()})
        z = pick(dict(COUNTRY[c][3]))
        h = int(rng.choice(24, p=LOCAL_HOUR_SOCIAL if ch == "Paid Social" else LOCAL_HOUR))
        t = datetime(d.year, d.month, d.day, h, int(rng.integers(60)), int(rng.integers(60)), tzinfo=ZoneInfo(z))
        sj = pick({k: v[0] for k, v in SUBJECT.items()})
        g = SUBJECT[sj][1]
        lt = pick({"K-12": .74, "College": .17, "Adult": .09} if g in ("Math", "Sciences") else {"K-12": .93, "College": .06, "Adult": .01} if g == "Test Prep"
                  else {"K-12": .42, "College": .28, "Adult": .30} if g == "Coding" else {"K-12": .45, "College": .10, "Adult": .45})
        leads.append(dict(ts=t.timestamp(), tz=z, country=c, channel=ch, subject=sj, group=g, learner=lt,
                          device="Mobile" if rng.random() < (.86 if ch == "Paid Social" else .61) else "Desktop",
                          entry=pick({"Enquiry form": .68, "WhatsApp chat": .24, "Callback request": .08})))
    d += timedelta(days=1)
leads = [l for l in leads if START <= datetime.fromtimestamp(l["ts"], UTC).date() <= END]
leads.sort(key=lambda l: l["ts"])
for i, l in enumerate(leads): l["lead_id"] = f"L{i+1:06d}"; l["email"] = f"{rng.integers(16**12):012x}"

# ------------------------------------------------------------------ queue: who picks up each lead, and when
for l in leads:
    if rng.random() < .028: l["first"] = None; l["adv"] = None; continue       # never worked
    t = l["ts"]
    lo = bisect.bisect_left(inst_start, t - 9 * 3600); best = None
    for k in range(lo, len(instances)):
        s, e, aid = instances[k]
        if best and s > best[0]: break
        st = max(t, free_at[k], s)
        if st < e - 300 and (best is None or st < best[0]): best = (st, k)
        if best and best[0] == t: pass
    st, k = best
    # idle advisors: spread work rather than always the same person
    ties = [j for j in range(lo, min(lo + 60, len(instances))) if instances[j][0] <= st and free_at[j] <= st and instances[j][1] - 300 > st]
    if ties: k = int(rng.choice(ties))
    free_at[k] = st + lognorm(HANDLE_MEDIAN_MIN, HANDLE_SIGMA) * 60
    l["adv"] = instances[k][2]
    l["first"] = st + min(lognorm(2.6, .85), 45) * 60

# ------------------------------------------------------------------ contact attempts, trials, payments
attempts, trials, pays = [], [], []
def p_connect(first_attempt, rt_min):
    if not first_attempt: return .27
    return .22 + .43 * math.exp(-rt_min / 75) + .06 * math.exp(-rt_min / 8)

for l in leads:
    l["connect"] = None
    if not l["first"]: continue
    a = ADV[l["adv"]]; t = l["first"]; rt = (t - l["ts"]) / 60; k = 0
    dead = rng.random() < (.075 if l["channel"] in ("Paid Social", "Affiliate") else .035)   # wrong number
    while t:
        k += 1
        mode = pick({"Call": .66, "WhatsApp": .28, "Email": .06} if k == 1 else {"Call": .52, "WhatsApp": .36, "Email": .12})
        ok = (not dead) and rng.random() < min(p_connect(k == 1, rt) * (1 + .16 * INTENT[l["channel"]]) * (.96 ** (k - 2) if k > 2 else 1), .9)
        out = "Connected" if ok else ("Wrong Number" if dead and mode == "Call" and rng.random() < .6 else pick({"No Answer": .70, "Voicemail": .18, "Busy": .12}) if mode == "Call" else "No Reply")
        dur = int(max(45, lognorm(410, .5))) if ok and mode == "Call" else (int(rng.integers(0, 32)) if mode == "Call" else None)
        attempts.append(dict(lead_id=l["lead_id"], advisor_id=l["adv"], ts=t, mode=mode, outcome=out, dur=dur))
        if ok: l["connect"] = t + (dur or 300); break
        if out == "Wrong Number" or k >= 7 or rng.random() > a["persist"]: break
        t = next_shift_time(l["adv"], t, lognorm(5.0, .7) * 3600)
        if t and t - l["ts"] > 14 * 86400: break
    if not l["connect"]: continue
    x = .57 + .95 * INTENT[l["channel"]] + a["skill"] - .10 * math.log1p(rt / 60) + (.12 if l["learner"] == "K-12" else -.12) + (.10 if l["entry"] != "Enquiry form" else 0)
    if rng.random() > sig(x): continue

    # trial booking, allotment, attendance (a missed trial can be rebooked once)
    bk = l["connect"]
    for seq in (1, 2):
        allot_h = lognorm(SUBJECT[l["subject"]][3], .95)
        if rng.random() < .012 + .006 * min(SUBJECT[l["subject"]][3], 6): allot_h = None
        z = ZoneInfo(l["tz"])
        tgt = datetime.fromtimestamp(bk + (lognorm(34, .75) + (allot_h or 0)) * 3600, z)
        hr = int(rng.choice(np.arange(9, 22), p=np.array([2,2.4,2.4,2,2,2.5,5,8,10,10,8,5,2]) / 61.3)) if tgt.weekday() < 5 else int(rng.integers(9, 20))
        sch = tgt.replace(hour=hr, minute=int(rng.choice([0, 30])), second=0)
        while sch.timestamp() < bk + max(3, (allot_h or 0) + 1.5) * 3600: sch += timedelta(days=1)
        sch_ts = sch.timestamp(); lag = (sch_ts - bk) / 3600
        tu = None
        if allot_h is not None:
            pool = tut_by_subj[l["subject"]]; w = np.array([1.75 if p["is_supertutor"] else 1.0 for p in pool])
            tu = pool[int(rng.choice(len(pool), p=w / w.sum()))]
        rem = bool(lag > 5 and rng.random() < .60 and covered(sch_ts - 4 * 3600))
        rem_ts = sch_ts - float(rng.uniform(2, 5)) * 3600 if rem else None
        rec = dict(lead_id=l["lead_id"], seq=seq, booked=bk, sched=sch_ts, tz=l["tz"], advisor_id=l["adv"], tutor=tu,
                   allot=bk + allot_h * 3600 if allot_h is not None else None, rem=rem_ts, rating=None, link=None)
        if tu is None: rec["status"] = "No Tutor Allotted"
        else:
            u = rng.random()
            if u < .014: rec["status"] = "Tutor No Show"
            elif u < .029: rec["status"] = "Cancelled by Tutor"
            else:
                show = sig(1.55 - .0100 * min(lag, 240) + .46 * rem + .42 * INTENT[l["channel"]] + (.10 if l["learner"] == "K-12" else 0))
                rec["status"] = "Completed" if rng.random() < show else ("Student No Show" if rng.random() < .68 else "Cancelled by Student")
        trials.append(rec)
        if rec["status"] == "Completed":
            if rng.random() < .71: rec["rating"] = int(rng.choice([5, 4, 3, 2, 1], p=[.70, .20, .06, .03, .01] if tu["is_supertutor"] else [.56, .26, .11, .05, .02]))
            end = sch_ts + 55 * 60
            if rng.random() < .955:
                rec["link"] = next_covered(end) + lognorm(1.5, 1.15) * 3600
            wait = (rec["link"] - end) / 3600 if rec["link"] else None
            f = -2.2 if wait is None else (0 if wait <= 2 else -.16 if wait <= 12 else -.42 if wait <= 24 else -.78)
            rate = tu["hourly_rate_usd"] * COUNTRY[l["country"]][2]
            y = -.80 + f + (.42 if tu["is_supertutor"] else 0) + .62 * INTENT[l["channel"]] + SUBJ_PAY[l["group"]] - .012 * (rate - 31) + .35 * a["skill"]
            y += {5: .15, 4: -.05, 3: -.75, 2: -1.6, 1: -2.4, None: -.05}[rec["rating"]]
            if rng.random() < sig(y):
                pay_ts = (rec["link"] or end + 86400) + min(lognorm(13, 1.2), 24 * 21) * 3600
                if pay_ts < EXTRACT.timestamp() - 86400:
                    n_les = int(rng.choice([4, 8, 12, 20, 40], p=[.31, .35, .20, .10, .04]))
                    disc = {4: 0, 8: float(rng.choice([0, .05], p=[.6, .4])), 12: float(rng.choice([.05, .10])), 20: .10, 40: .15}[n_les]
                    pays.append(dict(trial=rec, lead=l, ts=pay_ts, n=n_les, disc=disc, rate=rate))
            break
        if rec["status"] == "Completed" or rng.random() > (.62 if rec["status"] in ("Tutor No Show", "Cancelled by Tutor", "No Tutor Allotted") else .33): break
        nb = next_shift_time(l["adv"], sch_ts, 1800)
        if not nb or nb - l["ts"] > 25 * 86400: break
        bk = nb
trials.sort(key=lambda r: r["booked"])
for i, r in enumerate(trials): r["trial_id"] = f"TR{i+1:06d}"


# ------------------------------------------------------------------ messy exports
# Every defect is counted, so the cleaning step can be tested against a known answer.
defects = {}
def hit(name, k=1): defects[name] = defects.get(name, 0) + k
def variant(v, table, rate):
    if rng.random() < rate and v in table:
        return str(rng.choice(table[v]))
    return v

COUNTRY_VAR = {"United States": ["USA", "US", "U.S.", "united states"], "United Kingdom": ["UK", "GB", "united kingdom "], "United Arab Emirates": ["UAE", "U.A.E.", "Dubai"],
               "Canada": ["CA", "canada"], "Australia": ["AU", "AUS"], "India": ["IN", "india "], "Singapore": ["SG", "singapore"]}
CHANNEL_VAR = {"Paid Search": ["Google Ads", "google_ads", "PAID SEARCH"], "Paid Social": ["Meta Ads", "facebook", "fb_ads", "Instagram"], "Organic Search": ["SEO", "organic", "Organic search "],
               "Referral": ["Refer a friend", "referral"], "Direct": ["direct", "(direct)"], "Affiliate": ["affiliate", "Partner"]}
SUBJECT_VAR = {"Math": ["Maths", "Mathematics", "math "], "Computer Science": ["CS", "Comp Sci", "computer science"], "Python": ["python", "Python Coding"], "AP Calculus": ["AP Calc", "AP Calculus AB"],
               "English": ["ESL", "english"], "SAT": ["SAT Prep", "sat"], "Chemistry": ["Chem"], "Physics": ["physics "], "Singing": ["Vocals"], "Biology": ["Bio"]}
STATUS_VAR = {"Completed": ["completed", "COMPLETED", "Done"], "Student No Show": ["SNS", "student no-show"], "Tutor No Show": ["TNS"], "Cancelled by Student": ["Canceled by student", "cancelled_student"],
              "Cancelled by Tutor": ["Canceled by tutor"], "No Tutor Allotted": ["Missed", "Unallotted"]}
OUT_VAR = {"Connected": ["connected", "CONNECTED "], "No Answer": ["no_answer", "NA"], "Voicemail": ["VM"], "Wrong Number": ["wrong no."], "No Reply": ["no reply"]}
CUTOVER = datetime(2025, 9, 15, tzinfo=UTC).timestamp()        # CRM migration date

def write(name, header, rows, gz=False):
    path = RAW / (name + (".csv.gz" if gz else ".csv"))
    if gz:
        with open(path, "wb") as fh, gzip.GzipFile(fileobj=fh, mode="wb", mtime=0, filename="") as z:
            z.write(("\n".join([",".join(header)] + [",".join(csv_cell(c) for c in r) for r in rows]) + "\n").encode())
        (RAW / "samples").mkdir(exist_ok=True)
        with open(RAW / "samples" / f"{name}_first_200_rows.csv", "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n"); w.writerow(header); w.writerows(rows[:200])
    else:
        with open(path, "w", newline="") as fh:
            w = csv.writer(fh, lineterminator="\n"); w.writerow(header); w.writerows(rows)
    print(f"{path.name:28s}{len(rows):>8,} rows")
def csv_cell(c):
    c = "" if c is None else str(c)
    return '"' + c.replace('"', '""') + '"' if any(x in c for x in ',"\n') else c

def main():
    # repeat enquiries by the same family for another subject: genuine, must survive de-duplication
    for i in rng.choice(np.arange(2000, len(leads)), size=int(.03 * len(leads)), replace=False):
        j = int(rng.integers(0, i))
        if leads[j]["subject"] != leads[i]["subject"]: leads[i]["email"] = leads[j]["email"]; leads[i]["country"], leads[i]["tz"] = leads[i]["country"], leads[i]["tz"]
    # resubmitted forms: same person, same subject, within hours. These are not new demand.
    resub = []
    for i in rng.choice(len(leads), size=int(.019 * len(leads)), replace=False):
        o = leads[i]; r = dict(o); r["ts"] = o["ts"] + min(60 + rng.exponential(5 * 3600), 60 * 3600)
        r["orig"] = o["lead_id"]; r["lead_id"] = None; r["connect"] = None; r["channel"] = o["channel"] if rng.random() < .7 else "Direct"
        if datetime.fromtimestamp(r["ts"], UTC).date() <= END: resub.append(r); hit("leads: resubmitted enquiries (same email + subject within 72h)")
    tests = []
    for _ in range(64):
        o = dict(leads[int(rng.integers(len(leads)))]); o.update(ts=o["ts"] + 7, lead_id=None, test=True, email=f"{rng.integers(16**12):012x}"); tests.append(o); hit("leads: internal QA test records")
    allL = sorted(leads + resub + tests, key=lambda l: l["ts"])
    new = {}
    for k, l in enumerate(allL):
        l["new_id"] = f"L{k+1:06d}"
        if l["lead_id"]: new[l["lead_id"]] = l["new_id"]

    rows = []
    for l in allL:
        t = datetime.fromtimestamp(int(l["ts"]), UTC); src = "web"
        if l["channel"] == "Affiliate" and not l.get("orig"): src = "partner_feed"
        elif l["entry"] != "Enquiry form" and l["ts"] < CUTOVER: src = "crm_v1"
        if src == "crm_v1": ts = t.astimezone(IST).strftime("%d/%m/%Y %H:%M"); hit("leads: timestamps in IST, DD/MM/YYYY (crm_v1)")
        elif src == "partner_feed": ts = t.astimezone(ZoneInfo("America/New_York")).strftime("%m/%d/%Y %I:%M %p"); hit("leads: timestamps in US Eastern, MM/DD/YYYY (partner_feed)")
        else: ts = t.strftime("%Y-%m-%dT%H:%M:%SZ")
        ch = variant(l["channel"], CHANNEL_VAR, .13)
        if rng.random() < .021 and src != "partner_feed": ch = ""; hit("leads: missing channel")
        lt = l["learner"]
        if rng.random() < .063: lt = ""; hit("leads: missing learner type")
        dev = l["device"]
        if rng.random() < .04: dev = ""; hit("leads: missing device")
        dom = "internal-qa.test" if l.get("test") else pick({"gmail.com": .71, "yahoo.com": .09, "outlook.com": .08, "icloud.com": .07, "hotmail.com": .05})
        rows.append([l["new_id"], ts, src, l["email"], dom, variant(l["country"], COUNTRY_VAR, .12), l["tz"], ch, variant(l["subject"], SUBJECT_VAR, .11), lt, dev, l["entry"], l["adv"] or ""])
    for i in sorted(rng.choice(len(rows), size=int(.009 * len(rows)), replace=False), reverse=True): rows.insert(i + 1, list(rows[i])); hit("leads: exact duplicate rows")
    write("leads_raw", ["lead_id", "created_at", "source_system", "email_hash", "email_domain", "country", "student_timezone", "acquisition_channel", "subject", "learner_type", "device", "entry_point", "assigned_advisor_id"], rows, gz=True)

    lead_ts = {l["new_id"]: l["ts"] for l in allL}
    log = [dict(a, lead_id=new[a["lead_id"]]) for a in attempts]
    for r in resub:                                                      # a second advisor sometimes works the duplicate
        if r["adv"] and rng.random() < .25: log.append(dict(lead_id=r["new_id"], advisor_id=r["adv"], ts=r["ts"] + float(rng.uniform(300, 5400)), mode="Call", outcome="No Answer", dur=int(rng.integers(0, 30))))
    log.sort(key=lambda a: a["ts"]); rows, seen = [], set()
    for k, a in enumerate(log):
        ts, dur, lid = a["ts"], a["dur"], a["lead_id"]
        if lid not in seen and rng.random() < .005: ts = lead_ts[lid] - float(rng.uniform(65, 480)); hit("contact_log: attempt stamped before lead creation (dialler clock skew)")
        seen.add(lid)
        if dur and dur > 40 and rng.random() < .0035: dur = int(rng.integers(14400, 40000)); hit("contact_log: call duration over 4 hours (line not released)")
        if rng.random() < .0016: lid = f"L9{int(rng.integers(10**5)):05d}"; hit("contact_log: orphan lead_id")
        rows.append([f"CA{k+1:07d}", lid, a["advisor_id"], iso(datetime.fromtimestamp(ts, UTC)), a["mode"], variant(a["outcome"], OUT_VAR, .10), "" if dur is None else dur])
    for i in sorted(rng.choice(len(rows), size=int(.007 * len(rows)), replace=False), reverse=True): rows.insert(i + 1, list(rows[i])); hit("contact_log: exact duplicate rows")
    write("contact_log_raw", ["attempt_id", "lead_id", "advisor_id", "attempted_at_utc", "contact_mode", "outcome", "call_duration_sec"], rows, gz=True)

    rows = []; f = lambda x: iso(datetime.fromtimestamp(x, UTC)) if x else ""
    for r in trials:
        bk, sc = datetime.fromtimestamp(r["booked"], UTC), datetime.fromtimestamp(r["sched"], UTC); s_txt = iso(sc)
        if bk.year < sc.year and rng.random() < .30: s_txt = iso(sc.replace(year=bk.year)); hit("trials: scheduled year not rolled over in January")
        rat = r["rating"]
        if rat is None and r["status"] == "Completed" and rng.random() < .08: rat = 0; hit("trials: rating stored as 0 instead of blank")
        rows.append([r["trial_id"], new[r["lead_id"]], r["seq"], r["advisor_id"], r["tutor"]["tutor_id"] if r["tutor"] else "", f(r["booked"]), f(r["allot"]), s_txt, r["tz"], f(r["rem"]),
                     variant(r["status"], STATUS_VAR, .11), "" if rat is None else rat, f(r["link"])])
    for i in sorted(rng.choice(len(rows), size=int(.008 * len(rows)), replace=False), reverse=True): rows.insert(i + 1, list(rows[i])); hit("trials: exact duplicate rows")
    write("trial_bookings_raw", ["trial_id", "lead_id", "trial_sequence", "advisor_id", "tutor_id", "booked_at_utc", "tutor_allotted_at_utc", "scheduled_start_utc", "student_timezone", "reminder_sent_at_utc", "trial_status", "trial_rating", "payment_link_sent_at_utc"], rows, gz=True)

    fx_rows, fx = [], {}
    for m in range(17):
        y, mo = START.year + (START.month - 1 + m) // 12, (START.month - 1 + m) % 12 + 1
        for cur, v in FX.items():
            r = v if cur == "USD" else float(f"{v * (1 + rng.normal(0, .011)):.4g}"); fx[(y, mo, cur)] = r; fx_rows.append([f"{y}-{mo:02d}-01", cur, r])
    write("fx_rates", ["rate_month", "currency", "usd_per_unit"], fx_rows)

    rows = []; SYM = {"USD": "$", "CAD": "C$", "GBP": "GBP ", "AUD": "A$", "INR": "INR ", "AED": "AED ", "SGD": "S$"}
    for p in sorted(pays, key=lambda p: p["ts"]):
        c = p["lead"]["country"]; cur = COUNTRY[c][1]; dt = datetime.fromtimestamp(p["ts"], UTC); rate = fx[(dt.year, dt.month, cur)]
        price = round(p["rate"], 2); usd = p["n"] * price * (1 - p["disc"]); loc = round(usd / rate, 2)
        gw = "Razorpay" if c == "India" else pick({"Stripe": .77, "PayPal": .23}); ref = f"{gw[:2].lower()}_{rng.integers(16**10):010x}"
        def amt(v):
            u = rng.random()
            if u < .006: hit("payments: amount captured in minor units (x100)"); return f"{v * 100:.0f}"
            if u < .06: hit("payments: amount stored as text with symbol or commas"); return f"{SYM[cur]}{v:,.2f}"
            return f"{v:.2f}"
        def disc(v):
            u = rng.random()
            if v and u < .10: hit("payments: discount stored as percent text"); return f"{v * 100:.0f}%"
            return f"{v:.2f}"
        base = [p["trial"]["trial_id"], new[p["lead"]["lead_id"]]]
        if rng.random() < .065:
            for _ in range(1 + int(rng.random() < .2)):
                rows.append([p["ts"] - float(rng.uniform(120, 40000))] + base + [p["n"], f"{price:.2f}", disc(p["disc"]), amt(loc), cur, gw, f"{gw[:2].lower()}_{rng.integers(16**10):010x}", "Failed"]); hit("payments: failed attempts (must not count as revenue)")
        st = "Refunded" if rng.random() < .047 else "Paid"
        rec = [p["ts"]] + base + [p["n"], f"{price:.2f}", disc(p["disc"]), amt(loc), cur if rng.random() > .006 else "", gw, ref, st]
        if rec[7] == "": hit("payments: missing currency")
        rows.append(rec)
        if rng.random() < .010: d2 = list(rec); d2[0] += float(rng.uniform(1, 90)); rows.append(d2); hit("payments: duplicate gateway webhook (same reference, new payment_id)")
    rows.sort(key=lambda r: r[0])
    write("payments_raw", ["payment_id", "trial_id", "lead_id", "paid_at_utc", "lessons_purchased", "list_price_per_lesson_usd", "discount_pct", "amount_local", "currency", "gateway", "gateway_reference", "payment_status"],
          [[f"PAY{k+1:06d}", r[1], r[2], iso(datetime.fromtimestamp(r[0], UTC))] + r[3:] for k, r in enumerate(rows)])

    write("advisors", ["advisor_id", "shift_code", "hire_date", "exit_date"], [[a["advisor_id"], a["shift_code"], a["hire_date"], a["exit_date"] or ""] for a in advisors])
    att = {"Present": ["P", "present"], "Leave": ["L", "leave"], "Absent": ["A"]}
    write("advisor_roster_raw", ["roster_date_ist", "advisor_id", "shift_code", "shift_start_utc", "shift_end_utc", "attendance"],
          [[r[0], r[1], r[2], iso(r[3]), iso(r[4]), variant(r[5], att, .12)] for r in sorted(roster, key=lambda r: (r[0], r[1]))])
    write("tutors", ["tutor_id", "primary_subject", "tutor_country", "hourly_rate_usd", "is_supertutor", "joined_date", "avg_rating"],
          [[t["tutor_id"], t["primary_subject"], t["tutor_country"], f'{t["hourly_rate_usd"]:.0f}', "Y" if t["is_supertutor"] else "N", t["joined_date"], t["avg_rating"]] for t in tutors])
    with open(ROOT / "data" / "data_dictionary" / "injected_defects.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["defect", "rows_injected"]); w.writerows(sorted(defects.items()))

if __name__ == "__main__":
    main()
