-- RCA Variant 03: Merchant Revenue Core Cycle Aggregation
-- Profile: MERCHANT_REVENUE_CYCLE_AGG
-- Different table names, same aggregation pattern

INSERT INTO analytics.merchant_cycle_metrics
SELECT
    m.merchant_id,
    m.merchant_name,
    m.merchant_tier,
    m.sales_region,
    c.cycle_number AS cycle_id,
    c.start_date AS cycle_start_date,
    c.end_date AS cycle_end_date,
    c.cycle_name AS cycle_period_name,
    COUNT(DISTINCT s.sale_id) AS total_transactions,
    COUNT(DISTINCT s.buyer_id) AS unique_customers,
    SUM(s.sale_amount) AS total_revenue,
    AVG(s.sale_amount) AS avg_transaction_value,
    MIN(s.sale_timestamp) AS first_transaction_date,
    MAX(s.sale_timestamp) AS last_transaction_date,
    CASE
        WHEN SUM(s.sale_amount) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(s.sale_amount) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(s.sale_amount) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT s.sale_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT s.sale_id) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    EXTRACT(DAY FROM (c.end_date - c.start_date)) AS cycle_days,
    SUM(s.sale_amount) / NULLIF(EXTRACT(DAY FROM (c.end_date - c.start_date)), 0) AS daily_avg_revenue,
    NOW() AS processed_timestamp,
    'RCA_VARIANT_03' AS source_profile
FROM
    raw.merchants m
INNER JOIN
    fact.sales_transactions s ON m.merchant_id = s.merchant_id
INNER JOIN
    ref.cycles c ON s.sale_timestamp BETWEEN c.start_date AND c.end_date
WHERE
    s.sale_status IN ('COMPLETED', 'SETTLED')
    AND s.sale_amount > 0
    AND m.active_flag = 'Y'
    AND c.cycle_category = 'BILLING'
GROUP BY 1,2,3,4,5,6,7,8
HAVING COUNT(DISTINCT s.sale_id) >= 1
ORDER BY c.start_date DESC, total_revenue DESC;
