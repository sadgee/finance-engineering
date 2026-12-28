import csv, sqlite3, sys
from datetime import datetime
from pathlib import Path

if len(sys.argv) != 3 or not all(s.isdigit() for s in sys.argv[1:]):
    raise SystemExit("Example: python3 dynamic_report.py 2000 2025")

company, year = map(int, sys.argv[1:])
path = Path(__file__).resolve().parent / "sap-fpa-dataset-main/data/finance_analytics.db"
db = sqlite3.connect(path.as_uri() + "?mode=ro", uri=True)

def query(sql):
    return db.execute(sql, (company, year)).fetchall()

# Get the two independent reference totals for each GL account.
budget = dict(query("""
    SELECT gl_account_id, ROUND(SUM(planned_amount), 2)
    FROM vw_financial_plan
    WHERE company_code = ? AND fiscal_year = ?
      AND financial_category = 'OPEX' AND plan_version = 1
      AND month BETWEEN 1 AND 12
    GROUP BY gl_account_id
"""))

actual = dict(query("""
    SELECT gl_account_id, ROUND(SUM(local_currency_amount), 2)
    FROM vw_actual_transactions JOIN vw_gl_account USING (gl_account_id)
    WHERE company_code = ? AND fiscal_year = ?
      AND financial_category = 'OPEX' AND accounting_period BETWEEN 1 AND 12
    GROUP BY gl_account_id
"""))

# Read the report and keep reversals in net expense.
rows = query("""
    SELECT gl_account_id, account_name, currency,
           ROUND(SUM(budget), 2), ROUND(SUM(net_expense), 2),
           ROUND(SUM(variance_amount), 2),
           ROUND(100.0 * SUM(variance_amount) / NULLIF(SUM(budget), 0), 2)
    FROM vw_monthly_opex
    WHERE company_code = ? AND fiscal_year = ?
    GROUP BY gl_account_id, account_name, currency
    HAVING COUNT(*) = COUNT(budget) AND COUNT(*) = COUNT(net_expense)
    ORDER BY 6 DESC
""")
db.close()

if not rows:
    raise SystemExit("No complete data for this company and year.")

if (len(rows) != len(budget) or
    {r[0]: r[3] for r in rows} != budget or
    {r[0]: r[4] for r in rows} != actual or
    any(round(r[4] - r[3], 2) != r[5] for r in rows)):
    raise SystemExit("Validation failed. No CSV saved.")

stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
output = Path.home() / "Downloads" / f"OPEX_{company}_{year}_{stamp}.csv"

output.parent.mkdir(parents=True, exist_ok=True)
with output.open("x", newline="") as file:
    writer = csv.writer(file)
    writer.writerow(["gl_account_id", "account_name", "currency", "budget",
                     "actual", "variance", "variance_percentage"])
    writer.writerows(rows)

print("Validation passed.", len(rows), "categories.")
print("Saved at:", output)
