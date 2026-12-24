-- The backtest panel: what could be known, and when.
-- as_of = quarter-end + reporting lag. A bank is eligible only if its charter still
-- existed on that date, so a failure in the gap between quarter-end and publication
-- is never counted as a "warning".

CREATE OR REPLACE TABLE panel AS
SELECT
    s.cert, s.report_date,
    s.report_date + CAST((SELECT reporting_lag_days FROM cfg_param) AS INTEGER) AS as_of,
    s.score, m.equity_assets, s.peer_group,
    f.fail_date
FROM scores s
JOIN metrics m USING (cert, report_date)
LEFT JOIN failures f ON f.cert = s.cert
WHERE (f.fail_date IS NULL
       OR f.fail_date > s.report_date + CAST((SELECT reporting_lag_days FROM cfg_param) AS INTEGER))
  AND (m.charter_end IS NULL
       OR m.charter_end > s.report_date + CAST((SELECT reporting_lag_days FROM cfg_param) AS INTEGER));
