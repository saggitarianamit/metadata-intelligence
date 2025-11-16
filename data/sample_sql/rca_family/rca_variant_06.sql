-- RCA Variant 06: Outlet Revenue Core Cycle Aggregation
-- Profile: OUTLET_REVENUE_CYCLE_AGG
-- Uses UNION for multiple transaction types

WITH payment_transactions AS (
    SELECT outlet_key, payment_date AS txn_date, payment_amt AS amount, customer_ref FROM payments.payment_log WHERE status = 'POSTED'
    UNION ALL
    SELECT outlet_key, refund_date AS txn_date, -refund_amt AS amount, customer_ref FROM payments.refund_log WHERE status = 'PROCESSED'
)
SELECT
    o.outlet_id, o.outlet_name, o.outlet_segment, o.area_id,
    p.period_id, p.start_dt, p.end_dt, p.period_label,
    COUNT(DISTINCT pt.customer_ref) AS unique_customers,
    SUM(CASE WHEN pt.amount > 0 THEN 1 ELSE 0 END) AS total_transactions,
    SUM(pt.amount) AS total_revenue,
    AVG(CASE WHEN pt.amount > 0 THEN pt.amount ELSE NULL END) AS avg_transaction_value,
    MIN(pt.txn_date) AS first_transaction_date,
    MAX(pt.txn_date) AS last_transaction_date,
    CASE
        WHEN SUM(pt.amount) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(pt.amount) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(pt.amount) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN SUM(CASE WHEN pt.amount > 0 THEN 1 ELSE 0 END) >= 100 THEN 'ACTIVE'
        WHEN SUM(CASE WHEN pt.amount > 0 THEN 1 ELSE 0 END) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    (p.end_dt - p.start_dt) AS cycle_days,
    SUM(pt.amount) / NULLIF((p.end_dt - p.start_dt), 0) AS daily_avg_revenue,
    SYSDATE AS processed_timestamp,
    'RCA_VARIANT_06' AS source_profile
FROM outlets o
JOIN payment_transactions pt ON o.outlet_id = pt.outlet_key
JOIN periods p ON pt.txn_date BETWEEN p.start_dt AND p.end_dt
WHERE o.active_ind = 'Y' AND p.period_category = 'BILLING'
GROUP BY o.outlet_id, o.outlet_name, o.outlet_segment, o.area_id, p.period_id, p.start_dt, p.end_dt, p.period_label
HAVING SUM(CASE WHEN pt.amount > 0 THEN 1 ELSE 0 END) >= 1;
