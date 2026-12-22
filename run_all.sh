#!/usr/bin/env bash
# Rebuilds everything from scratch. Needs PostgreSQL 14+ (psql on the PATH) and Python 3.10+.
set -euo pipefail
cd "$(dirname "$0")"
export PGDATABASE="${PGDATABASE:-trial_funnel}"
psql -d postgres -tAc "SELECT 1 FROM pg_database WHERE datname = '$PGDATABASE'" | grep -q 1 || createdb "$PGDATABASE"
[ "${1:-}" = "--regenerate" ] && python3 python/01_generate_dataset.py
python3 python/02_run_sql.py              # load, clean, validate, run every query
python3 python/03_driver_model.py         # significance and confounding check
python3 python/04_staffing_simulation.py  # roster options
python3 python/05_reconcile_pandas.py     # independent recomputation
python3 python/06_build_excel.py
python3 python/07_build_dashboard.py
python3 python/08_charts_and_exports.py
echo "Done. Open dashboards/trial_funnel_dashboard.html"
