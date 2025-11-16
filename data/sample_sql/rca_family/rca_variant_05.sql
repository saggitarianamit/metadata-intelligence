-- RCA Variant 05: Store Location Revenue Core Cycle Aggregation
-- Profile: STORE_REVENUE_CYCLE_AGG
-- Adds window functions for ranking

SELECT
    loc.location_id,
    loc.location_label,
    loc.location_type_cd,
    loc.district_code,
    cyc.billing_cycle_id,
    cyc.cycle_begin,
    cyc.cycle_finish,
    cyc.period_name,
    COUNT(DISTINCT ord.order_number) AS total_transactions,
    COUNT(DISTINCT ord.customer_number) AS unique_customers,
    SUM(ord.order_total) AS total_revenue,
    AVG(ord.order_total) AS avg_transaction_value,
    MIN(ord.order_placed_at) AS first_transaction_date,
    MAX(ord.order_placed_at) AS last_transaction_date,
    CASE
        WHEN SUM(ord.order_total) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(ord.order_total) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(ord.order_total) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT ord.order_number) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT ord.order_number) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    (cyc.cycle_finish::DATE - cyc.cycle_begin::DATE) AS cycle_days,
    SUM(ord.order_total) / NULLIF((cyc.cycle_finish::DATE - cyc.cycle_begin::DATE), 0) AS daily_avg_revenue,
    RANK() OVER (PARTITION BY cyc.billing_cycle_id ORDER BY SUM(ord.order_total) DESC) AS revenue_rank_in_cycle,
    CURRENT_TIMESTAMP AS processed_timestamp,
    'RCA_VARIANT_05' AS source_profile
FROM
    dimensions.locations loc
JOIN
    facts.orders ord ON loc.location_id = ord.fulfillment_location
JOIN
    reference.billing_cycles cyc ON ord.order_placed_at >= cyc.cycle_begin AND ord.order_placed_at < cyc.cycle_finish
WHERE
    ord.order_state = 'FULFILLED'
    AND ord.order_total > 0
    AND loc.is_operational = 1
    AND cyc.is_billing_period = 1
GROUP BY
    loc.location_id, loc.location_label, loc.location_type_cd, loc.district_code,
    cyc.billing_cycle_id, cyc.cycle_begin, cyc.cycle_finish, cyc.period_name
HAVING
    COUNT(DISTINCT ord.order_number) > 0;
