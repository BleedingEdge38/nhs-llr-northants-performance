-- Star schema. Staging tables (stg_*) are registered from Python by load.py.

CREATE OR REPLACE TABLE dim_org AS
SELECT CAST(row_number() OVER (ORDER BY org_code) AS INTEGER) AS org_key,
       org_code, org_name, org_type, parent_icb, region_code,
       is_core = '1' AS is_core, is_peer = '1' AS is_peer
FROM stg_orgs;

CREATE OR REPLACE TABLE dim_metric AS
SELECT CAST(row_number() OVER (ORDER BY metric_id) AS INTEGER) AS metric_key,
       metric_id, name, unit, direction, source, note AS metric_note
FROM stg_metrics;

CREATE OR REPLACE TABLE dim_date AS
WITH months AS (
    SELECT CAST(unnest(generate_series(
        CAST((SELECT min(period) FROM stg_long) AS TIMESTAMP),
        CAST((SELECT max(period) FROM stg_long) AS TIMESTAMP) + INTERVAL 12 MONTH,  -- room for targets/forecast
        INTERVAL 1 MONTH)) AS DATE) AS period
)
SELECT CAST(strftime(period, '%Y%m') AS INTEGER)                       AS date_key,
       period,
       CASE WHEN month(period) >= 4 THEN year(period) ELSE year(period) - 1 END AS fy_start,
       CAST(CASE WHEN month(period) >= 4 THEN year(period) ELSE year(period) - 1 END AS VARCHAR)
         || '/' || right(CAST(CASE WHEN month(period) >= 4 THEN year(period) + 1 ELSE year(period) END
                              AS VARCHAR), 2)                           AS fin_year,
       ((month(period) + 8) % 12) + 1                                   AS fin_month,
       strftime(period, '%b')                                           AS month_short,
       strftime(period, '%b %Y')                                        AS month_label
FROM months;

CREATE OR REPLACE TABLE dim_target AS
SELECT CAST(row_number() OVER (ORDER BY t.metric_id, t.fin_year, t.applies_to) AS INTEGER) AS target_key,
       m.metric_key, t.metric_id, t.fin_year,
       t.applies_to,                                  -- 'all' or an org_type such as 'National'
       CAST(t.target_value AS DOUBLE) AS target_value,
       t.target_basis,                                -- march_value | annual_average | beat_prior_year
       t.target_note
FROM stg_targets t JOIN dim_metric m USING (metric_id);

CREATE OR REPLACE TABLE dim_event AS
SELECT CAST(row_number() OVER (ORDER BY date) AS INTEGER) AS event_key,
       CAST(date AS DATE) AS event_date,
       CAST(NULLIF(end_date, '') AS DATE) AS end_date,
       CAST(strftime(CAST(date AS DATE), '%Y%m') AS INTEGER) AS date_key,
       label, metrics_affected, source_url
FROM stg_events;

CREATE OR REPLACE TABLE fact_performance AS
SELECT o.org_key, m.metric_key, CAST(strftime(l.period, '%Y%m') AS INTEGER) AS date_key,
       l.org_code, l.metric_id, CAST(l.period AS DATE) AS period,
       l.numerator, l.denominator, l.value
FROM stg_long l
JOIN dim_org o USING (org_code)
JOIN dim_metric m USING (metric_id);
