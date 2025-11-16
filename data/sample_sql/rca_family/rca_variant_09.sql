-- RCA Variant 09: Distribution Point Revenue Core Cycle Aggregation
-- Profile: DISTRIB_PT_REVENUE_CYCLE_AGG
-- Uses materialized CTE for performance

WITH active_distribution_points AS MATERIALIZED (
    SELECT dp_id, dp_name, dp_category, coverage_area
    FROM master_data.distribution_points
    WHERE active_flag = TRUE AND dp_status != 'DECOMMISSIONED'
),
aggregated_sales AS MATERIALIZED (
    SELECT
        adp.dp_id,
        adp.dp_name,
        adp.dp_category,
        adp.coverage_area,
        rc.reporting_cycle_id,
        rc.effective_from,
        rc.effective_until,
        rc.cycle_designation,
        s.sale_record_id,
        s.purchaser_id,
        s.net_sale_value,
        s.sale_recorded_at
    FROM active_distribution_points adp
    INNER JOIN sales_ledger.sales s ON adp.dp_id = s.dist_point
    INNER JOIN time_dimension.reporting_cycles rc
        ON s.sale_recorded_at >= rc.effective_from
        AND s.sale_recorded_at < rc.effective_until
    WHERE s.record_status = 'CONFIRMED'
        AND s.net_sale_value > 0
        AND rc.cycle_usage = 'BILLING'
)
SELECT
    dp_id, dp_name, dp_category, coverage_area,
    reporting_cycle_id, effective_from, effective_until, cycle_designation,
    COUNT(DISTINCT sale_record_id) AS total_transactions,
    COUNT(DISTINCT purchaser_id) AS unique_customers,
    SUM(net_sale_value) AS total_revenue,
    AVG(net_sale_value) AS avg_transaction_value,
    MIN(sale_recorded_at) AS first_transaction_date,
    MAX(sale_recorded_at) AS last_transaction_date,
    CASE
        WHEN SUM(net_sale_value) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(net_sale_value) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(net_sale_value) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT sale_record_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT sale_record_id) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    (effective_until - effective_from)::INTEGER AS cycle_days,
    SUM(net_sale_value) / NULLIF((effective_until - effective_from)::INTEGER, 0) AS daily_avg_revenue,
    CLOCK_TIMESTAMP() AS processed_timestamp,
    'RCA_VARIANT_09' AS source_profile
FROM aggregated_sales
GROUP BY dp_id, dp_name, dp_category, coverage_area,
    reporting_cycle_id, effective_from, effective_until, cycle_designation
HAVING COUNT(DISTINCT sale_record_id) >= 1
ORDER BY effective_from DESC, total_revenue DESC;
