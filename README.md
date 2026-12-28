# Finance Engineering

I build tools that help finance teams check the numbers behind a report. This collection starts with a question from a monthly operating expense review.

## Budget vs actual · Atlas

**Did the R&D team really cut travel spending in October?** In the US company’s FY2025 ledger, cost center 8 came in **$55,765.92 under budget**. A closer look revealed a reversal of a September accrual. That one entry changed the sign of the variance.

[**Dashboard file**](budget-vs-actual/OPEX_Dashboard.html) · [US report](budget-vs-actual/examples/us-2025.csv) · [India report](budget-vs-actual/examples/india-2024.csv) · [Reproduce the analysis](budget-vs-actual/README.md)

To try it, download the HTML file using **Download raw file**, open it in a browser and select **Explore R&D travel**. The dashboard works offline with synthetic data.

| US R&D travel, cost center 8 | October 2025 |
|---|---:|
| Budget | $742,479.44 |
| Expense before reversals | $916,187.33 |
| Reversal linked to September document 0000104798 | −$229,473.81 |
| Net expense | $686,713.52 |
| **Actual minus budget** | **−$55,765.92** |

The team exceeded its travel budget in 11 of 12 months. October alone does not establish a change in spending behavior. The next step for an analyst would be to match the accrual to a vendor invoice before reporting savings.

### How the report works

The [SQLite view](budget-vs-actual/sql/02_monthly_opex.sql) aggregates journal entries and budgets separately before joining them. The [Python report](budget-vs-actual/dynamic_report.py) checks each account against both sources before writing a CSV. The [dashboard builder](budget-vs-actual/build_dashboard.py) reconciles the full set of 4,320 monthly records and generates a self-contained HTML file.

**Coverage** · 159,934 journal lines · 3 companies · 6 operating expense accounts · FY2022–2025

**Data credit** · Ajay Kumar and Utkarsh Khaire, [A Synthetic SAP-Structured FP&A Dataset with Plan Versions](https://doi.org/10.5281/zenodo.21888240), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The examples and dashboard contain filtered, aggregated and relabeled data with calculated variances.
