-- The twelve ratios. All are percentages (5.0 means 5%).
-- NULL means "not reported or not computable"; nothing is ever filled in.
-- 'Infinity' marks ratios whose capital denominator is zero or negative while the
-- numerator is positive: the bank is at the worst end, not missing.

CREATE OR REPLACE TABLE metrics AS
WITH windows AS (
    -- RANGE over quarter_index counts calendar quarters, so a gap in a bank's filings
    -- gives an incomplete window (and a NULL ratio) instead of silently reaching back.
    SELECT *,
        sum(NETINCQ)   OVER w4 AS net_income_4q,   count(NETINCQ) OVER w4 AS n_income,
        sum(NTLNLSQ)   OVER w4 AS chargeoffs_4q,   count(NTLNLSQ) OVER w4 AS n_chargeoffs,
        avg(ASSET)     OVER w5 AS avg_assets_5p,   count(ASSET)   OVER w5 AS n_assets,
        avg(LNLSGR)    OVER w5 AS avg_loans_5p,    count(LNLSGR)  OVER w5 AS n_loans
    FROM bank_quarter
    WINDOW
        w4 AS (PARTITION BY cert ORDER BY quarter_index RANGE BETWEEN 3 PRECEDING AND CURRENT ROW),
        w5 AS (PARTITION BY cert ORDER BY quarter_index RANGE BETWEEN 4 PRECEDING AND CURRENT ROW)
),
parts AS (
    SELECT w.*,
        prior.ASSET AS assets_year_ago,
        prior.DEP   AS deposits_year_ago,
        (w.SCHA - w.SCHF) AS htm_loss,                    -- positive = unrealized loss
        (w.SCAA - w.SCAF) AS afs_loss,
        w.LNRECONS + w.LNREMULT + w.LNRENRES AS cre_loans,
        w.RBCT1 + w.LNATRES                  AS tier1_plus_allowance
    FROM windows w
    LEFT JOIN bank_quarter prior
      ON prior.cert = w.cert AND prior.quarter_index = w.quarter_index - 4
)
SELECT
    cert, report_date, quarter_index, name, city, state, bank_class, call_form, charter_end,
    ASSET AS assets_k, DEP AS deposits_k, EQ AS equity_k,

    100.0 * EQ / ASSET AS equity_assets,
    CASE WHEN AVASSETJ > 0 THEN 100.0 * RBCT1 / AVASSETJ END AS leverage_ratio,

    -- Shares outside 0-105% are reporting errors: treated as missing, and counted in
    -- outputs/data_quality.json. (Rounding and estimation can push a share just past 100%.)
    CASE WHEN DEPDOM > 0 AND DEPUNINS BETWEEN 0 AND 1.05 * DEPDOM
         THEN 100.0 * DEPUNINS / DEPDOM END AS uninsured_share,
    100.0 * (CHBAL + SC) / ASSET AS cash_sec_assets,
    100.0 * LNLSNET / DEP AS loans_deposits,

    -- Unrealized securities losses, without double-counting. AFS losses have already
    -- been deducted from book equity; HTM losses have not. So both go in the numerator
    -- and the AFS mark is added back to the denominator, which puts the ratio on
    -- "equity before any marks". Net gains count as zero: a gain is not a buffer to reward.
    CASE
        WHEN htm_loss IS NULL OR afs_loss IS NULL THEN NULL
        WHEN htm_loss + afs_loss <= 0 THEN 0.0
        WHEN EQ + afs_loss <= 0 THEN 'Infinity'::DOUBLE
        ELSE 100.0 * (htm_loss + afs_loss) / (EQ + afs_loss)
    END AS unrealized_loss_eq,

    CASE WHEN LNLSGR > 0 THEN 100.0 * NCLNLS / LNLSGR END AS noncurrent_loans,
    CASE WHEN n_chargeoffs = 4 AND n_loans = 5 AND avg_loans_5p > 0
         THEN 100.0 * chargeoffs_4q / avg_loans_5p END AS net_chargeoffs,
    CASE
        WHEN cre_loans IS NULL OR tier1_plus_allowance IS NULL THEN NULL
        WHEN cre_loans <= 0 THEN 0.0
        WHEN tier1_plus_allowance <= 0 THEN 'Infinity'::DOUBLE
        ELSE 100.0 * cre_loans / tier1_plus_allowance
    END AS cre_capital,

    CASE WHEN n_income = 4 AND n_assets = 5
         THEN 100.0 * net_income_4q / avg_assets_5p END AS roa,
    CASE WHEN assets_year_ago > 0
         THEN 100.0 * (ASSET / assets_year_ago - 1) END AS asset_growth,
    CASE WHEN deposits_year_ago > 0
         THEN 100.0 * (DEP / deposits_year_ago - 1) END AS deposit_growth
FROM parts;
