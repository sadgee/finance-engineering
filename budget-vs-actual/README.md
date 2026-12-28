# Atlas | Operating expense analysis

An offline reporting project built with Python, SQLite and browser JavaScript. Use the [HTML dashboard](OPEX_Dashboard.html) on its own or rebuild it from the synthetic source data.

## Rebuild from CSV

Use Python 3.9 or later with the standard library. Download the [source dataset ZIP](https://github.com/sapajaykumar/sap-fpa-dataset/archive/8cacc3d74db498cdc07eb339d7c9f2b6405f7b68.zip) and extract it. From the root of this repository, run the following commands. Replace the quoted path with the extracted dataset’s **data** directory.

```bash
cd budget-vs-actual
python3 setup_database.py "/path/to/extracted/data"
python3 dynamic_report.py 2000 2025
python3 build_dashboard.py
```

- **Setup** reads the company, cost center and GL account dimensions, the universal journal and plan versions. It creates a local SQLite database, applies the [source views](sql/01_source_views.sql) and [reporting view](sql/02_monthly_opex.sql), and checks document balances and reporting totals. An existing database is never overwritten.
- **CSV** takes a company code and fiscal year. Find the timestamped output in your Downloads folder. Try `python3 dynamic_report.py 3000 2024` for the [India example](examples/india-2024.csv).
- **Dashboard** saves a timestamped HTML file in the project directory. Use `--no-open` to skip opening it automatically. To use an existing database with these views, pass `--database "/path/to/finance_analytics.db"`. The generated dashboard embeds all aggregated rows, so keep any version built from confidential data private.

| Code | Company | Currency | Years |
|---|---|---|---|
| 1000 | Germany | EUR | 2022–2025 |
| 2000 | United States | USD | 2022–2025 |
| 3000 | India | INR | 2022–2025 |

## Modeling decisions

- One monthly comparison covers a company, year, accounting period, cost center, GL account and currency. Separately aggregating actuals and budget avoids repeating a monthly plan for every posting.
- Only accounts classified as OPEX are in scope. Personnel, depreciation and special periods 13–16 are excluded. Each company is reported in its own currency.
- Use original budget version 1. Net actual includes signed reversal entries. Variance equals actual minus budget. A positive expense variance is over budget. Divide the total difference by the total budget to calculate the percentage. A zero budget yields a blank percentage.
- The SQL view sums integer minor units. The builder compares the result with source amounts using Python decimal arithmetic. It stops on missing keys, unbalanced report arithmetic or a source mismatch.

## Check your results

Run [the checks](sql/03_checks.sql) in SQLite or DBeaver against `sap-fpa-dataset-main/data/finance_analytics.db`. Run `python3 -m unittest -v` after setup for the regression tests.

| Scope | Budget | Net actual | Variance |
|---|---:|---:|---:|
| US FY2025 (USD) | 145,932,842.90 | 140,163,952.82 | −5,768,890.08 |
| India FY2024 (INR) | 113,060,731.67 | 109,826,859.69 | −3,233,871.98 |

To trace the October reversal, run the final query in the checks file. The original and reversing documents both balance. An invoice-level explanation would require additional evidence.

## Source and attribution

Ajay Kumar and Utkarsh Khaire, [A Synthetic SAP-Structured FP&A Dataset with Plan Versions](https://doi.org/10.5281/zenodo.21888240), v1.1.2. [Source snapshot](https://github.com/sapajaykumar/sap-fpa-dataset/tree/8cacc3d74db498cdc07eb339d7c9f2b6405f7b68) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The derived data uses readable field names, filtered accounts, monthly aggregates and variance calculations. All results describe this synthetic case.
