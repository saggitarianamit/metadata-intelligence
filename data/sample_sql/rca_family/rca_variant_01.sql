-- RCA Variant 01: Station Revenue Core Cycle Aggregation
-- Profile: STN_REVENUE_CYCLE_AGG
-- Purpose: Calculate station-level revenue metrics by billing cycle
-- Business Rule: Core cycle aggregation pattern for station revenue analysis

CREATE TABLE analytics.station_revenue_cycle_summary AS
SELECT
    s.station_id,
    s.station_name,
    s.station_type,
    s.region_code,
    bc.cycle_id,
    bc.cycle_start_date,
    bc.cycle_end_date,
    bc.cycle_period_name,

    -- Transaction metrics
    COUNT(DISTINCT t.transaction_id) AS total_transactions,
    COUNT(DISTINCT t.customer_id) AS unique_customers,
    SUM(t.transaction_amount) AS total_revenue,
    AVG(t.transaction_amount) AS avg_transaction_value,
    MIN(t.transaction_date) AS first_transaction_date,
    MAX(t.transaction_date) AS last_transaction_date,

    -- Revenue categorization
    CASE
        WHEN SUM(t.transaction_amount) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(t.transaction_amount) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(t.transaction_amount) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,

    -- Activity indicators
    CASE
        WHEN COUNT(DISTINCT t.transaction_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT t.transaction_id) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,

    -- Period calculations
    DATEDIFF(day, bc.cycle_start_date, bc.cycle_end_date) AS cycle_days,
    SUM(t.transaction_amount) / NULLIF(DATEDIFF(day, bc.cycle_start_date, bc.cycle_end_date), 0) AS daily_avg_revenue,

    -- Metadata
    CURRENT_TIMESTAMP AS processed_timestamp,
    'RCA_VARIANT_01' AS source_profile

FROM
    raw.dim_station s
INNER JOIN
    fact.transactions t ON s.station_id = t.station_id
INNER JOIN
    dim.billing_cycles bc ON t.transaction_date BETWEEN bc.cycle_start_date AND bc.cycle_end_date
WHERE
    t.transaction_status = 'COMPLETED'
    AND t.transaction_amount > 0
    AND s.station_status = 'ACTIVE'
    AND bc.cycle_type = 'BILLING'
GROUP BY
    s.station_id,
    s.station_name,
    s.station_type,
    s.region_code,
    bc.cycle_id,
    bc.cycle_start_date,
    bc.cycle_end_date,
    bc.cycle_period_name
HAVING
    COUNT(DISTINCT t.transaction_id) >= 1
ORDER BY
    bc.cycle_start_date DESC,
    total_revenue DESC;
