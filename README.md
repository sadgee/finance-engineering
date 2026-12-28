# Finance Engineering

**Project 01 · Budget vs. actual analysis** | US operations · FY2025 · Synthetic SAP data

> **Should Finance lower the travel forecast for R&D cost center 8 based on October’s results?**

**I’d keep the forecast unchanged.** October was the only month this team came in under budget, and a reversal of September’s estimated expense explains why. The team exceeded its annual travel budget by **&#36;1.48 million**, even as US operating expenses finished **&#36;5.77 million below plan**.

[Dashboard screenshots](#dashboard-screenshots) · [Offline dashboard](budget-vs-actual/OPEX_Dashboard.html) · [US expense report](budget-vs-actual/examples/us-2025.csv) · [SQL analysis](budget-vs-actual/sql/03_checks.sql) · [Run the project](budget-vs-actual/README.md)

## Which expenses went over budget?

Only **Travel & Entertainment** exceeded its budget. Professional Services came in furthest below plan in dollars, and Utilities had the largest percentage gap.

| US operating expenses | Budget (USD) | Actual (USD) | Variance (USD) | Variance % |
|:---|---:|---:|---:|---:|
| **Travel & Entertainment** | 22,891,242.11 | 23,169,842.55 | **+278,600.44** | **+1.22%** |
| Marketing | 27,993,353.40 | 27,752,615.87 | −240,737.53 | −0.86% |
| IT & Software | 27,902,423.52 | 26,797,746.42 | −1,104,677.10 | −3.96% |
| Facilities & Rent | 32,665,257.99 | 31,363,208.17 | −1,302,049.82 | −3.99% |
| Utilities | 10,151,411.99 | 8,796,726.30 | −1,354,685.69 | −13.34% |
| Professional Services | 24,329,153.89 | 22,283,813.51 | −2,045,340.38 | −8.41% |
| **Total** | **145,932,842.90** | **140,163,952.82** | **−5,768,890.08** | **−3.95%** |

*Variance = actual − budget. Positive values mean overspending. Variance % = variance ÷ budget × 100.*

## Which teams drove the travel variance?

R&D exceeded its travel budget by **&#36;1,151,827.37**. Sales spent **&#36;873,226.93** less than planned, bringing the company’s net travel overrun down to **&#36;278,600.44**.

Within R&D, **cost center 8** had the largest overrun. Its travel expenses totaled &#36;8.80 million against a &#36;7.31 million budget, **20.29% over plan**.

![Monthly travel variance for US R&D cost center 8. March had the largest overrun at &#36;290,000. An accrual reversal moved October from &#36;174,000 over budget to &#36;56,000 under budget.](budget-vs-actual/assets/us-rd-travel-2025.svg)

## Did October signal a lasting drop in travel costs?

I matched the [October 2 reversal](budget-vs-actual/sql/03_checks.sql#L25-L31) to a September 29 accrual (document `0000104798`). The accrual recorded **&#36;229,473.81** in estimated travel costs. Before the reversal, October’s expenses totaled &#36;916,187.33, or **&#36;173,707.89 over budget**.

| R&D cost center 8 | Budget (USD) | Net expense (USD) | Variance (USD) |
|:---|---:|---:|---:|
| September | 742,043.17 | 863,444.75 | +121,401.58 |
| October | 742,479.44 | 686,713.52 | −55,765.92 |
| **Both months** | **1,484,522.61** | **1,550,158.27** | **+65,635.66** |

Across both months, the accrual and reversal cancel out. Expenses were still **4.42% over budget**. November and December also exceeded budget.

### What I’d recommend

Match the accrual to the final invoice before counting any savings. Then compare trip counts and average cost per trip with the R&D manager. The ledger alone cannot tell us whether the team traveled more often or paid more per trip.

## How I checked the numbers

- **SQLite** · I [aggregated budgets and actuals separately](budget-vs-actual/sql/02_monthly_opex.sql) by company, fiscal year, month, cost center, account and currency. This prevents a monthly budget from being counted once for every transaction.
- **Python** · I [checked each account total](budget-vs-actual/dynamic_report.py) against the original budget and journal before exporting the CSV. All 4,320 monthly comparisons had both a budget and an actual amount.
- **Scope** · The source contains 159,934 journal lines covering Germany, the US and India from FY2022 to FY2025. I kept currencies separate. The analysis above uses the six US operating expense accounts and original budget version 1.

## Dashboard screenshots

These three views cover **all US Production cost centers**. The teal bars show monthly expenses, and the dashed line shows the budget. Select any screenshot to open the image on its own.

### FY2023 · Was the Facilities & Rent overrun a one-time spike?

Spending exceeded budget in **10 of 12 months**. April had the largest gap at &#36;334,575, and the team finished the year **&#36;1.29 million over budget (11.77%)**.

[![FY2023 Facilities & Rent dashboard showing monthly spending above budget in every month except February and June.](budget-vs-actual/assets/us-production-facilities-2023.webp)](budget-vs-actual/assets/us-production-facilities-2023.webp)

### FY2024 · Did Facilities & Rent spending fall?

Spending rose **11.8%** from FY2023, but the budget grew **28.5%**. That explains how the team finished **&#36;383,304 under budget (2.71%)** while spending more than the year before.

[![FY2024 Facilities & Rent dashboard showing 13.74 million dollars in expenses against a 14.13 million dollar budget, with six months over budget.](budget-vs-actual/assets/us-production-facilities-2024.webp)](budget-vs-actual/assets/us-production-facilities-2024.webp)

### FY2024 · Which month contributed most to the Utilities overrun?

Utilities finished **&#36;649,662 over budget (7.57%)**. February alone accounted for **50.6%** of the annual overrun, making it the first month I’d investigate.

[![FY2024 Utilities dashboard showing spending above budget from January through October, with the largest gap in February at 328,948 dollars.](budget-vs-actual/assets/us-production-utilities-2024.webp)](budget-vs-actual/assets/us-production-utilities-2024.webp)

## Explore the analysis

Download the [dashboard HTML file](budget-vs-actual/OPEX_Dashboard.html) using **Download raw file**, open it in a browser and select **Explore R&D travel**. It works offline. The [setup guide](budget-vs-actual/README.md) also shows how to generate a report for another company or year, such as [India FY2024](budget-vs-actual/examples/india-2024.csv).

**Data source** · Ajay Kumar and Utkarsh Khaire, [A Synthetic SAP-Structured FP&A Dataset with Plan Versions](https://doi.org/10.5281/zenodo.21888240), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). I filtered, relabeled and aggregated the synthetic data to calculate the variances shown in the reports, chart and dashboard.
