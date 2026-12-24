"""Write the small files the app reads (data/app/*.parquet). These are committed to git,
so the app can be deployed without the database or any download."""
from __future__ import annotations

import duckdb

from .config import APP_DATA, DB_PATH
from .labels import METRICS


def export(db_path=DB_PATH, log=print) -> None:
    APP_DATA.mkdir(parents=True, exist_ok=True)
    con = duckdb.connect(str(db_path), read_only=True)
    try:
        values = ", ".join(f"CAST(round(m.{k}, 2) AS FLOAT) AS {k}" for k in METRICS)
        ranks = ", ".join(f"CAST(round(max(percentile) FILTER (metric = '{k}')) AS UTINYINT) AS p_{k}" for k in METRICS)
        cats = ", ".join(f"CAST(round(max(category_score) FILTER (category = '{c}')) AS UTINYINT) AS {c}"
                         for c in ("capital", "liquidity", "rate", "credit", "earnings"))
        con.execute(f"""COPY (
            SELECT m.cert, m.report_date, CAST(m.assets_k AS BIGINT) AS assets_k, {values},
                   r.* EXCLUDE (cert, report_date), c.* EXCLUDE (cert, report_date),
                   CAST(round(s.score, 1) AS FLOAT) AS score,
                   CAST(round(s.peer_percentile, 1) AS FLOAT) AS peer_percentile,
                   CAST(p.peer_group AS UTINYINT) AS peer_group, CAST(p.peer_count AS USMALLINT) AS peer_count,
                   CAST(s.n_categories AS UTINYINT) AS n_categories
            FROM metrics m
            JOIN peers p USING (cert, report_date)
            LEFT JOIN scores s USING (cert, report_date)
            LEFT JOIN (SELECT cert, report_date, {ranks} FROM metric_percentiles GROUP BY ALL) r USING (cert, report_date)
            LEFT JOIN (SELECT cert, report_date, {cats} FROM category_scores GROUP BY ALL) c USING (cert, report_date)
            ORDER BY m.cert, m.report_date
        ) TO '{(APP_DATA / "bank_quarters.parquet").as_posix()}'
          (FORMAT parquet, COMPRESSION zstd, COMPRESSION_LEVEL 19, ROW_GROUP_SIZE 50000)""")
        con.execute(f"""COPY (
            SELECT report_date, peer_group, metric, CAST(round(any_value(peer_median), 2) AS FLOAT) AS peer_median
            FROM metric_percentiles JOIN peers USING (cert, report_date) GROUP BY ALL ORDER BY ALL
        ) TO '{(APP_DATA / "peer_medians.parquet").as_posix()}' (FORMAT parquet, COMPRESSION zstd)""")
        # Status: failed (FDIC failure record), closed (merged or closed without failing), or active.
        con.execute(f"""COPY (
            WITH last AS (
                SELECT cert, max(report_date) AS last_report, arg_max(name, report_date) AS filed_name,
                       arg_max(city, report_date) AS city, arg_max(state, report_date) AS state,
                       arg_max(assets_k, report_date) AS assets_k,
                       string_agg(DISTINCT name, ' | ' ORDER BY name) AS names
                FROM metrics WHERE report_date >= (SELECT score_from FROM cfg_param) GROUP BY cert)
            SELECT l.cert, coalesce(i.name, l.filed_name) AS name, l.names, l.city, l.state,
                   CAST(l.assets_k AS BIGINT) AS assets_k, l.last_report, f.fail_date,
                   CASE WHEN f.fail_date IS NOT NULL THEN 'failed' WHEN i.is_active THEN 'active' ELSE 'closed' END AS status,
                   i.end_date
            FROM last l LEFT JOIN institutions i USING (cert) LEFT JOIN failures f USING (cert)
            ORDER BY l.cert
        ) TO '{(APP_DATA / "banks.parquet").as_posix()}' (FORMAT parquet, COMPRESSION zstd)""")
        for f in sorted(APP_DATA.glob("*.parquet")):
            log(f"  {f.name}: {f.stat().st_size / 1e6:.1f} MB")
    finally:
        con.close()
