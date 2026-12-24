-- Asset-size peer groups, assigned separately each quarter. A group with fewer than
-- min_peer_size banks is merged with the next size down (the smallest merges up).

CREATE OR REPLACE TABLE peers AS
WITH sized AS (
    SELECT m.cert, m.report_date, g.group_id
    FROM metrics m
    JOIN cfg_peer_group g
      ON m.assets_k >= g.min_assets_k AND (g.max_assets_k IS NULL OR m.assets_k < g.max_assets_k)
    WHERE m.report_date >= (SELECT score_from FROM cfg_param)
),
counts AS (
    SELECT report_date, group_id, count(*) AS n FROM sized GROUP BY ALL
),
target AS (
    SELECT report_date, group_id,
        CASE WHEN n >= (SELECT min_peer_size FROM cfg_param) THEN group_id
             ELSE coalesce(
                lag(group_id)  OVER (PARTITION BY report_date ORDER BY group_id),
                lead(group_id) OVER (PARTITION BY report_date ORDER BY group_id),
                group_id)
        END AS merged_id
    FROM counts
)
SELECT s.cert, s.report_date, t.merged_id AS peer_group,
       count(*) OVER (PARTITION BY s.report_date, t.merged_id) AS peer_count,
       t.merged_id <> s.group_id AS peer_group_merged
FROM sized s JOIN target t USING (report_date, group_id);
