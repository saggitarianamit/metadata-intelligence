-- RCA Variant 02: Service Center Revenue Core Cycle Aggregation
-- Profile: SVC_CENTER_REVENUE_CYCLE_AGG
-- Purpose: Calculate service center revenue metrics by billing period
-- Business Rule: Same pattern as station revenue, different entity

SELECT
    sc.service_center_id AS center_id,
    sc.center_name AS name,
    sc.center_category AS category,
    sc.geographic_zone AS zone,
    bp.period_id AS cycle_id,
    bp.period_start_dt AS cycle_start_date,
    bp.period_end_dt AS cycle_end_date,
    bp.period_label AS cycle_period_name,

    -- Core metrics
    COUNT(DISTINCT rev.revenue_event_id) AS total_transactions,
    COUNT(DISTINCT rev.client_id) AS unique_customers,
    SUM(rev.revenue_amt) AS total_revenue,
    AVG(rev.revenue_amt) AS avg_transaction_value,
    MIN(rev.event_date) AS first_transaction_date,
    MAX(rev.event_date) AS last_transaction_date,

    -- Tier classification
    CASE
        WHEN SUM(rev.revenue_amt) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(rev.revenue_amt) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(rev.revenue_amt) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,

    -- Performance level
    CASE
        WHEN COUNT(DISTINCT rev.revenue_event_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT rev.revenue_event_id) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,

    -- Calculated fields
    DATEDIFF(day, bp.period_start_dt, bp.period_end_dt) AS cycle_days,
    SUM(rev.revenue_amt) / NULLIF(DATEDIFF(day, bp.period_start_dt, bp.period_end_dt), 0) AS daily_avg_revenue,

    -- Audit fields
    GETDATE() AS processed_timestamp,
    'RCA_VARIANT_02' AS source_profile

FROM
    raw.service_centers sc
INNER JOIN
    fact.revenue_events rev ON sc.service_center_id = rev.center_id
INNER JOIN
    dim.billing_periods bp ON rev.event_date >= bp.period_start_dt AND rev.event_date <= bp.period_end_dt
WHERE
    rev.event_status = 'COMPLETED'
    AND rev.revenue_amt > 0
    AND sc.status_code = 'ACTIVE'
    AND bp.period_type_cd = 'BILLING'
GROUP BY
    sc.service_center_id,
    sc.center_name,
    sc.center_category,
    sc.geographic_zone,
    bp.period_id,
    bp.period_start_dt,
    bp.period_end_dt,
    bp.period_label
HAVING
    COUNT(DISTINCT rev.revenue_event_id) >= 1
ORDER BY
    bp.period_start_dt DESC,
    SUM(rev.revenue_amt) DESC;
