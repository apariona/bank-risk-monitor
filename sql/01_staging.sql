-- Typed staging tables from the raw API responses (loaded by build.py into raw_*).
-- Dollar amounts stay in thousands of US dollars, exactly as the API reports them.

CREATE OR REPLACE TABLE failures AS
SELECT
    CAST(CERT AS INTEGER)                       AS cert,
    NAME                                        AS name,
    CAST(strptime(FAILDATE, '%m/%d/%Y') AS DATE) AS fail_date,
    CITY                                        AS city,
    PSTALP                                      AS state,
    QBFASSET                                    AS assets_at_failure_k,
    COST                                        AS estimated_loss_k
FROM raw_failures
WHERE RESTYPE = 'FAILURE';          -- open-bank ASSISTANCE transactions are not failures

CREATE OR REPLACE TABLE institutions AS
SELECT
    CAST(CERT AS INTEGER) AS cert,
    NAME                  AS name,
    CITY                  AS city,
    STALP                 AS state,
    ACTIVE = 1            AS is_active,
    CASE WHEN ACTIVE = 1 THEN NULL
         ELSE CAST(try_strptime(ENDEFYMD, '%m/%d/%Y') AS DATE) END AS end_date
FROM raw_institutions;

-- One row per bank per quarter. The universe is FDIC-insured institutions that take
-- deposits; uninsured entities and insured branches of foreign banks (class OI, which
-- report no equity capital) are left out.
CREATE OR REPLACE TABLE bank_quarter AS
SELECT
    CAST(CERT AS INTEGER)                      AS cert,
    CAST(strptime(REPDTE, '%Y%m%d') AS DATE)   AS report_date,
    CAST(REPDTE[1:4] AS INTEGER) * 4
        + CAST(REPDTE[5:6] AS INTEGER) // 3    AS quarter_index,   -- consecutive integers
    NAME AS name, CITY AS city, STALP AS state, BKCLASS AS bank_class,
    CAST(CALLFORM AS INTEGER)                  AS call_form,
    CAST(try_strptime(CAST(CAST(ENDEFYMD AS BIGINT) AS VARCHAR), '%Y%m%d') AS DATE) AS charter_end,
    ASSET, DEP, DEPDOM, EQ, RBCT1, AVASSETJ, RBC1AAJ, DEPUNINS, CHBAL, SC, LNLSNET, LNLSGR,
    SCHA, SCHF, SCAA, SCAF, NCLNLS, NCLNLSR, NTLNLSQ, LNRECONS, LNREMULT, LNRENRES, LNATRES,
    NETINCQ, ROA
FROM raw_financials
WHERE INSFDIC = 1 AND BKCLASS <> 'OI' AND ASSET > 0 AND DEP > 0;
