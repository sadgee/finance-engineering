-- Budget vs actual at the cost center and account level.
-- Each row compares one account at one cost center for one company and month.
-- Use the original budget (version 1) and regular periods 1–12.
-- All amounts use company currency. Keep different currencies separate.

CREATE VIEW IF NOT EXISTS vw_monthly_opex AS
WITH
-- 1. Convert each signed posting to integer cents before adding it up.
-- An original accrual stays in the month in which it was recorded.
postings AS (
    SELECT a.company_code, a.fiscal_year, a.accounting_period AS month,
           a.cost_center_id, a.gl_account_id, c.currency,
           CAST(ROUND(a.local_currency_amount * 100) AS INTEGER) AS cents,
           NULLIF(TRIM(a.reversal_document_id), '') AS reverses_document
    FROM vw_actual_transactions a
    JOIN vw_company c ON c.company_code = a.company_code
    JOIN vw_gl_account g ON g.gl_account_id = a.gl_account_id
    WHERE g.financial_category = 'OPEX'
      AND a.accounting_period BETWEEN 1 AND 12
),
-- 2. Total actuals first so a budget cannot repeat for each posting.
actuals AS (
    SELECT company_code, fiscal_year, month, cost_center_id, gl_account_id, currency,
           SUM(CASE WHEN reverses_document IS NOT NULL THEN cents ELSE 0 END) AS reversal_cents,
           SUM(cents) AS actual_cents
    FROM postings
    GROUP BY company_code, fiscal_year, month, cost_center_id, gl_account_id, currency
),
-- 3. Summarize the original budget at exactly the same level.
budgets AS (
    SELECT p.company_code, p.fiscal_year, p.month, p.cost_center_id, p.gl_account_id, p.currency,
           SUM(CAST(ROUND(p.planned_amount * 100) AS INTEGER)) AS budget_cents
    FROM vw_financial_plan p
    JOIN vw_gl_account g ON g.gl_account_id = p.gl_account_id
    WHERE g.financial_category = 'OPEX'
      AND p.plan_version = 1 AND p.month BETWEEN 1 AND 12
    GROUP BY p.company_code, p.fiscal_year, p.month, p.cost_center_id, p.gl_account_id, p.currency
),
-- 4. Keep every combination, even if one side is missing.
report_keys AS (
    SELECT company_code, fiscal_year, month, cost_center_id, gl_account_id, currency FROM actuals
    UNION
    SELECT company_code, fiscal_year, month, cost_center_id, gl_account_id, currency FROM budgets
)
-- 5. Add readable labels and calculate variance. A missing amount stays NULL.
SELECT k.company_code, k.currency, k.fiscal_year, k.month,
       d.department_type, k.cost_center_id, d.cost_center_name,
       k.gl_account_id, g.account_name,
       b.budget_cents / 100.0 AS budget,
       (a.actual_cents - a.reversal_cents) / 100.0 AS expense_before_reversals,
       a.reversal_cents / 100.0 AS reversal_amount,
       a.actual_cents / 100.0 AS net_expense,
       (a.actual_cents - b.budget_cents) / 100.0 AS variance_amount,
       ROUND(100.0 * (a.actual_cents - b.budget_cents)
             / NULLIF(b.budget_cents, 0), 2) AS variance_percentage,
       CASE
           WHEN a.actual_cents IS NULL THEN 'Missing actuals'
           WHEN b.budget_cents IS NULL THEN 'Missing budget'
           WHEN a.actual_cents > b.budget_cents THEN 'Unfavorable'
           WHEN a.actual_cents < b.budget_cents THEN 'Favorable'
           ELSE 'On budget'
       END AS variance_status
FROM report_keys k
LEFT JOIN actuals a USING (company_code, fiscal_year, month, cost_center_id, gl_account_id, currency)
LEFT JOIN budgets b USING (company_code, fiscal_year, month, cost_center_id, gl_account_id, currency)
LEFT JOIN vw_cost_center d ON d.company_code = k.company_code AND d.cost_center_id = k.cost_center_id
JOIN vw_gl_account g ON g.gl_account_id = k.gl_account_id;
