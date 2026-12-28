-- A. The supplied dataset should return 4,320 rows, 0 missing pairs and 0 missing labels.
SELECT COUNT(*) AS report_rows,
       SUM(CASE WHEN net_expense IS NULL OR budget IS NULL THEN 1 ELSE 0 END) AS missing_pairs,
       SUM(CASE WHEN cost_center_name IS NULL THEN 1 ELSE 0 END) AS missing_labels
FROM vw_monthly_opex;

-- B. Check US operating expenses for FY2025, periods 1–12.
-- Annual variance % uses total variance divided by total budget.
SELECT currency, ROUND(SUM(budget), 2) AS budget,
       ROUND(SUM(net_expense), 2) AS actual,
       ROUND(SUM(variance_amount), 2) AS variance_amount,
       ROUND(100.0 * SUM(variance_amount) / NULLIF(SUM(budget), 0), 2) AS variance_percentage
FROM vw_monthly_opex
WHERE company_code = 2000 AND fiscal_year = 2025
GROUP BY currency;

-- C. Reproduce the 12-month R&D travel report. October contains the reversal.
SELECT month, budget, expense_before_reversals, reversal_amount, net_expense,
       variance_amount, variance_percentage, variance_status
FROM vw_monthly_opex
WHERE company_code = 2000 AND fiscal_year = 2025
  AND cost_center_id = 20000008 AND gl_account_id = 700000
ORDER BY month;

-- D. Trace both sides of the September accrual and October reversal.
SELECT posting_date, document_id, account_name, debit_credit_indicator,
       local_currency_amount, reversal_document_id
FROM vw_actual_transactions JOIN vw_gl_account USING (gl_account_id)
WHERE company_code = 2000 AND fiscal_year = 2025
  AND document_id IN ('0000104798', '0000104970')
ORDER BY posting_date, document_line_id;
