-- Category score = average percentile of the ratios available in that category.
-- Total score    = weighted average of the available category scores (0-100).
-- Missing categories are dropped and the weights rescaled, never imputed; the number
-- of categories used is stored so the app can show it.
-- Scores are rounded to 6 decimals before ranking: otherwise summation order leaves
-- differences around 1e-14 that would reorder tied banks from one run to the next.

CREATE OR REPLACE TABLE category_scores AS
SELECT p.cert, p.report_date, p.category, round(avg(p.percentile), 6) AS category_score, count(*) AS n_metrics
FROM metric_percentiles p
JOIN cfg_category c USING (category)
GROUP BY p.cert, p.report_date, p.category, c.min_metrics
HAVING count(*) >= c.min_metrics;

CREATE OR REPLACE TABLE scores AS
WITH total AS (
    SELECT s.cert, s.report_date,
        round(sum(c.weight * s.category_score) / sum(c.weight), 6) AS score,
        count(*) AS n_categories,
        max(s.category_score) FILTER (s.category = 'capital')   AS capital,
        max(s.category_score) FILTER (s.category = 'liquidity') AS liquidity,
        max(s.category_score) FILTER (s.category = 'rate')      AS rate,
        max(s.category_score) FILTER (s.category = 'credit')    AS credit,
        max(s.category_score) FILTER (s.category = 'earnings')  AS earnings
    FROM category_scores s JOIN cfg_category c USING (category)
    GROUP BY s.cert, s.report_date
    HAVING count(*) >= (SELECT min_categories FROM cfg_param)
)
SELECT t.*, p.peer_group, p.peer_count, p.peer_group_merged,
    100.0 * (
        rank() OVER (PARTITION BY t.report_date, p.peer_group ORDER BY t.score) - 1
        + 0.5 * count(*) OVER (PARTITION BY t.report_date, p.peer_group, t.score)
    ) / count(*) OVER (PARTITION BY t.report_date, p.peer_group) AS peer_percentile
FROM total t JOIN peers p USING (cert, report_date);
