-- Rank eligible banks on each as-of date, riskiest first, for every method in `signals`
-- (cert, report_date, method, risk). Ties are broken by certificate number so the
-- result is deterministic. A bank is flagged at rate r if position <= ceil(r * n).

CREATE OR REPLACE TABLE flags AS
SELECT p.cert, p.report_date, p.as_of, p.fail_date, s.method, s.risk,
    row_number() OVER w AS position,
    count(*)     OVER (PARTITION BY s.method, p.report_date) AS n_banks
FROM panel p JOIN signals s USING (cert, report_date)
WINDOW w AS (PARTITION BY s.method, p.report_date ORDER BY s.risk DESC, p.cert);
