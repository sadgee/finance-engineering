-- Readable column names for the five imported tables.

CREATE VIEW vw_gl_account AS
SELECT
    HKONT AS gl_account_id,
    TXT50 AS account_name,
    CATEGORY AS financial_category,
    NORMAL_SIDE AS normal_balance_side,
    SEASONALITY AS seasonal_pattern,
    PL_RATIO AS pl_ratio
FROM dim_gl_account;

CREATE VIEW vw_company AS
SELECT
    BUKRS AS company_code,
    LAND1 AS country_code,
    WAERS AS currency,
    BUTXT AS company_name
FROM dim_company_code;

CREATE VIEW vw_cost_center AS
SELECT
    BUKRS AS company_code,
    KOSTL AS cost_center_id,
    KOSTL_GROUP AS cost_center_group,
    CC_TYPE AS department_type,
    PRCTR AS profit_center_id,
    KTEXT AS cost_center_name
FROM dim_cost_center;

CREATE VIEW vw_financial_plan AS
SELECT
    BUKRS AS company_code,
    GJAHR AS fiscal_year,
    MONAT AS month,
    VERSION AS plan_version,
    VERSION_TXT AS plan_type,
    KOSTL AS cost_center_id,
    PRCTR AS profit_center_id,
    HKONT AS gl_account_id,
    CATEGORY AS financial_category,
    WAERS AS currency,
    DMBTR AS planned_amount
FROM plan_versions;

CREATE VIEW vw_actual_transactions AS
SELECT
    RLDNR AS ledger_id,
    RBUKRS AS company_code,
    GJAHR AS fiscal_year,
    BELNR AS document_id,
    DOCLN AS document_line_id,
    RYEAR AS ledger_fiscal_year,
    POPER AS accounting_period,
    BUDAT AS posting_date,
    BLDAT AS document_date,
    BLART AS document_type,
    RACCT AS gl_account_id,
    RCNTR AS cost_center_id,
    PRCTR AS profit_center_id,
    DRCRK AS debit_credit_indicator,
    RWCUR AS transaction_currency,
    HSL AS local_currency_amount,
    WSL AS transaction_currency_amount,
    USNAM AS recorded_by,
    STBLG AS reversal_document_id
FROM acdoca_universal_journal;
