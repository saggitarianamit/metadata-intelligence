-- RCA Variant 08: Facility Revenue Core Cycle Aggregation
-- Profile: FACILITY_REVENUE_CYCLE_AGG
-- Includes additional fee calculations

SELECT
    f.facility_number, f.facility_title, f.facility_classification, f.market_region,
    cp.cycle_num, cp.cycle_start, cp.cycle_stop, cp.cycle_name,
    COUNT(DISTINCT ch.charge_id) AS total_transactions,
    COUNT(DISTINCT ch.patron_id) AS unique_customers,
    SUM(ch.base_charge + COALESCE(ch.surcharge, 0) + COALESCE(ch.tax_amt, 0)) AS total_revenue,
    AVG(ch.base_charge + COALESCE(ch.surcharge, 0) + COALESCE(ch.tax_amt, 0)) AS avg_transaction_value,
    SUM(ch.base_charge) AS base_revenue,
    SUM(COALESCE(ch.surcharge, 0)) AS surcharge_revenue,
    SUM(COALESCE(ch.tax_amt, 0)) AS tax_revenue,
    MIN(ch.charge_ts) AS first_transaction_date,
    MAX(ch.charge_ts) AS last_transaction_date,
    CASE
        WHEN SUM(ch.base_charge + COALESCE(ch.surcharge, 0) + COALESCE(ch.tax_amt, 0)) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(ch.base_charge + COALESCE(ch.surcharge, 0) + COALESCE(ch.tax_amt, 0)) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(ch.base_charge + COALESCE(ch.surcharge, 0) + COALESCE(ch.tax_amt, 0)) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT ch.charge_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT ch.charge_id) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    (cp.cycle_stop::DATE - cp.cycle_start::DATE) + 1 AS cycle_days,
    SUM(ch.base_charge + COALESCE(ch.surcharge, 0) + COALESCE(ch.tax_amt, 0)) / NULLIF((cp.cycle_stop::DATE - cp.cycle_start::DATE) + 1, 0) AS daily_avg_revenue,
    NOW() AS processed_timestamp,
    'RCA_VARIANT_08' AS source_profile
FROM facilities f
INNER JOIN charges ch ON f.facility_number = ch.location_ref
INNER JOIN cycle_periods cp ON ch.charge_ts >= cp.cycle_start AND ch.charge_ts <= cp.cycle_stop
WHERE ch.charge_status = 'FINALIZED'
    AND ch.base_charge > 0
    AND f.operational_status = 'OPEN'
    AND cp.period_classification = 'BILLING'
GROUP BY 1,2,3,4,5,6,7,8
HAVING COUNT(DISTINCT ch.charge_id) >= 1
ORDER BY cp.cycle_start DESC, total_revenue DESC;
