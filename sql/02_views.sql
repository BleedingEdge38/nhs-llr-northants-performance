-- Analytical views.
-- gap_to_target is signed so that POSITIVE = BETTER than target, for every metric.

-- Cluster: LLR + Northamptonshire combined from numerators and denominators (never averaged %).
CREATE OR REPLACE VIEW v_cluster AS
SELECT f.metric_id, f.period, 'CLUSTER' AS org_code,
       sum(f.numerator) AS numerator, sum(f.denominator) AS denominator,
       round(sum(f.numerator) / sum(f.denominator) * 100, 4) AS value
FROM fact_performance f
WHERE f.org_code IN ('QK1', 'QPM')
GROUP BY f.metric_id, f.period;

-- Every series (real orgs + cluster) with prior-year value and rolling 12-month rate.
CREATE OR REPLACE VIEW v_series AS
WITH s AS (
    SELECT org_code, metric_id, period, numerator, denominator, value FROM fact_performance
    UNION ALL
    SELECT org_code, metric_id, period, numerator, denominator, value FROM v_cluster
)
SELECT *,
       lag(value, 12) OVER (PARTITION BY org_code, metric_id ORDER BY period) AS value_prior_year,
       sum(numerator) OVER w12 / sum(denominator) OVER w12 * 100              AS value_12m,
       count(*) OVER w12                                                     AS months_in_12m
FROM s
WINDOW w12 AS (PARTITION BY org_code, metric_id ORDER BY period
               ROWS BETWEEN 11 PRECEDING AND CURRENT ROW);

-- Latest month per org and metric, judged against this financial year's target.
-- target_basis: march_value -> latest month vs target; annual_average -> rolling 12 months vs
-- target; beat_prior_year -> latest month vs the same month last year.
CREATE OR REPLACE VIEW v_latest AS
WITH latest AS (
    SELECT * FROM v_series
    QUALIFY row_number() OVER (PARTITION BY org_code, metric_id ORDER BY period DESC) = 1
), with_target AS (
    SELECT l.*, d.fin_year, o.org_type, m.direction,
           t.target_value, t.target_basis, t.target_note, t.applies_to
    FROM latest l
    JOIN dim_metric m USING (metric_id)
    JOIN dim_date d ON d.period = l.period
    JOIN dim_org o ON o.org_code = l.org_code
    LEFT JOIN dim_target t
           ON t.metric_id = l.metric_id AND t.fin_year = d.fin_year
          AND t.applies_to IN ('all', o.org_type)
    -- an org-type-specific target (e.g. National) beats the general one
    QUALIFY row_number() OVER (PARTITION BY l.org_code, l.metric_id
                               ORDER BY CASE WHEN t.applies_to = 'all' THEN 1 ELSE 0 END) = 1
), judged AS (
    SELECT *,
           CASE target_basis WHEN 'annual_average' THEN value_12m ELSE value END AS value_judged,
           CASE target_basis WHEN 'beat_prior_year' THEN value_prior_year
                ELSE target_value END                                           AS target_judged
    FROM with_target
)
SELECT org_code, org_type, metric_id, period, fin_year,
       round(value, 1)            AS value,
       round(value_prior_year, 1) AS value_prior_year,
       round(value_12m, 1)        AS value_12m,
       target_basis,
       round(target_judged, 1)    AS target_value,
       target_note, applies_to, direction,
       round(CASE WHEN direction = 'higher' THEN value_judged - target_judged
                  ELSE target_judged - value_judged END, 1) AS gap_to_target
FROM judged;

-- ICB benchmarking: rank (1 = best, direction-aware) and distance from the peer median.
CREATE OR REPLACE VIEW v_benchmark AS
WITH icb AS (
    SELECT f.org_code, f.metric_id, f.period, f.value, m.direction
    FROM fact_performance f
    JOIN dim_org o USING (org_code)
    JOIN dim_metric m USING (metric_id)
    WHERE o.org_type = 'ICB'
), ranked AS (
    SELECT *,
           rank() OVER (PARTITION BY metric_id, period
                        ORDER BY CASE WHEN direction = 'higher' THEN -value ELSE value END) AS rank,
           count(*) OVER (PARTITION BY metric_id, period) AS n_icbs,
           median(value) OVER (PARTITION BY metric_id, period) AS peer_median
    FROM icb
)
SELECT org_code, metric_id, period, round(value, 1) AS value, rank, n_icbs,
       round(peer_median, 1) AS peer_median,
       round(CASE WHEN direction = 'higher' THEN value - peer_median
                  ELSE peer_median - value END, 1) AS vs_median
FROM ranked;
