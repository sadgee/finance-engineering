"""Build the SQLite database from the five synthetic SAP CSV files."""
import argparse
import csv
import sqlite3
from pathlib import Path

from build_dashboard import extract

ROOT = Path(__file__).resolve().parent
TABLES = {
    "dim_company_code": 3,
    "dim_cost_center": 36,
    "dim_gl_account": 19,
    "plan_versions": 22656,
    "acdoca_universal_journal": 159934,
}
INTEGERS = set("BUKRS RBUKRS GJAHR RYEAR MONAT POPER KOSTL RCNTR HKONT RACCT VERSION".split())
DECIMALS = set("HSL WSL DMBTR PL_RATIO".split())


def column_type(name):
    if name in INTEGERS:
        return "INTEGER"
    if name in DECIMALS:
        return "REAL"
    return "TEXT"  # keep leading zeros in document and line IDs


def load(db, source, table, expected):
    with (source / (table + ".csv")).open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        headers = next(reader)
        if not all(name.isidentifier() for name in headers):
            raise ValueError(f"Invalid column name in {table}")
        schema = ", ".join(f'"{name}" {column_type(name)}' for name in headers)
        params = ", ".join("?" for name in headers)
        db.execute(f'CREATE TABLE "{table}" ({schema})')
        rows = ([value or None for value in row] for row in reader)
        db.executemany(f'INSERT INTO "{table}" VALUES ({params})', rows)
        count = db.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
        if count != expected:
            raise ValueError(f"{table}: expected {expected:,} rows, got {count:,}")


def build(source):
    destination = ROOT / "sap-fpa-dataset-main/data/finance_analytics.db"
    destination.parent.mkdir(parents=True, exist_ok=True)
    # Never replace a database that already exists.
    destination.touch(exist_ok=False)
    try:
        db = sqlite3.connect(destination)
        try:
            for table, expected in TABLES.items():
                load(db, source, table, expected)
            db.executescript("""
                CREATE UNIQUE INDEX journal_line ON acdoca_universal_journal
                    (RLDNR, RBUKRS, GJAHR, BELNR, DOCLN);
                CREATE UNIQUE INDEX company_id ON dim_company_code(BUKRS);
                CREATE UNIQUE INDEX account_id ON dim_gl_account(HKONT);
                CREATE UNIQUE INDEX center_id ON dim_cost_center(BUKRS, KOSTL);
                CREATE UNIQUE INDEX plan_key ON plan_versions
                    (BUKRS, GJAHR, MONAT, KOSTL, HKONT, VERSION);
            """)
            for script in ("01_source_views.sql", "02_monthly_opex.sql"):
                db.executescript((ROOT / "sql" / script).read_text(encoding="utf-8"))
            if db.execute("""SELECT 1 FROM vw_actual_transactions
                    GROUP BY ledger_id, company_code, fiscal_year, document_id
                    HAVING SUM(CAST(ROUND(local_currency_amount*100) AS INTEGER)) <> 0
                    LIMIT 1""").fetchone():
                raise ValueError("At least one journal document is out of balance.")
            if len(extract(db)) != 4320:
                raise ValueError("Expected 4,320 reconciled monthly records.")
            db.commit()
        finally:
            db.close()
    except BaseException:
        destination.unlink()
        raise
    print(f"Reconciled all 4,320 monthly records. Database saved at {destination}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Folder containing the five CSV files")
    try:
        build(parser.parse_args().source)
    except FileExistsError:
        raise SystemExit("Database already exists. Use it or build in a fresh project folder.")
    except (OSError, sqlite3.Error, ValueError, ArithmeticError) as exc:
        raise SystemExit(f"Setup failed: {exc}")
