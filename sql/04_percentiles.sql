-- Percentile of each ratio within peer group and quarter: 0 = least risky, 100 = most.
-- Mid-rank: banks tied on a value share the average position, so a group in which 80%
-- of banks report zero gives each of them 40, not 0 or 80. Ranks also cap outliers: a
-- ratio of 5,000% counts exactly as much as "the highest in the group".

CREATE OR REPLACE TABLE metric_percentiles AS
WITH long AS (
    SELECT u.cert, u.report_date, p.peer_group, u.metric, u.value
    FROM (UNPIVOT metrics ON
            equity_assets, leverage_ratio, uninsured_share, cash_sec_assets, loans_deposits,
            unrealized_loss_eq, noncurrent_loans, net_chargeoffs, cre_capital,
            roa, asset_growth, deposit_growth
          INTO NAME metric VALUE value) u          -- UNPIVOT drops NULLs
    JOIN peers p USING (cert, report_date)
),
centred AS (
    SELECT *, median(value) OVER (PARTITION BY report_date, peer_group, metric) AS peer_median
    FROM long
),
oriented AS (
    SELECT l.*, c.category,
        CASE c.riskier
            WHEN 'high'      THEN value
            WHEN 'low'       THEN -value
            WHEN 'two_sided' THEN abs(value - peer_median)
        END AS risk_value
    FROM centred l JOIN cfg_metric c USING (metric)
)
SELECT cert, report_date, metric, category, value, peer_median,
    100.0 * (
        rank() OVER (PARTITION BY report_date, peer_group, metric ORDER BY risk_value) - 1
        + 0.5 * count(*) OVER (PARTITION BY report_date, peer_group, metric, risk_value)
    ) / count(*) OVER (PARTITION BY report_date, peer_group, metric) AS percentile
FROM oriented;
