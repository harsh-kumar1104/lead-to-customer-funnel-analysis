"""
02_run_sql.py
Runs every SQL file in order and saves each named query ("-- name: xyz") to analysis/query_results/xyz.csv.
Uses the psql command line, so no Python database driver is needed.
Connection: standard PGHOST / PGPORT / PGUSER / PGPASSWORD variables. Database: PGDATABASE or trial_funnel.

Run:  python python/02_run_sql.py
"""
import csv, os, re, subprocess, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "analysis" / "query_results"; OUT.mkdir(parents=True, exist_ok=True)
DB = os.environ.get("PGDATABASE", "trial_funnel")

def psql(*args, text=None):
    r = subprocess.run(["psql", "-X", "-q", "-d", DB, "-v", "ON_ERROR_STOP=1", *args], input=text, text=True, capture_output=True, cwd=ROOT,
                       env={**os.environ, "PGOPTIONS": "-c timezone=UTC -c client_min_messages=warning"})
    if r.returncode: sys.exit(f"SQL error\n{r.stderr}")
    return r.stdout

for f in ["01_schema_and_load", "03_cleaning", "04_mart"]:
    psql("-f", f"sql/{f}.sql"); print(f"built    {f}")
for f in sorted((ROOT / "sql").glob("*.sql")):
    body = f.read_text()
    for name, q in re.findall(r"-- name: (\w+)\n(.*?)(?=\n-- name: |\Z)", body, flags=re.S):
        q = q.strip().rstrip(";")
        res = psql("--csv", text=q + ";")
        (OUT / f"{name}.csv").write_text(res)
        print(f"query    {name:42s}{max(res.count(chr(10)) - 1, 0):>5} rows")
bad = [r for r in csv.DictReader(open(OUT / "qa01_validation_checks.csv")) if r["result"] != "PASS"]
if bad: sys.exit(f"{len(bad)} validation checks FAILED: {bad}")
print("all validation checks passed")
