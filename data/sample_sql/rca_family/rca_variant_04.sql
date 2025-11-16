-- RCA Variant 04: Branch Office Revenue Core Cycle Aggregation
-- Profile: BRANCH_REVENUE_CYCLE_AGG
-- Uses LEFT JOIN instead of INNER JOIN, includes zero-revenue branches

CREATE OR REPLACE TABLE reporting.branch_cycle_performance AS
WITH branch_transactions AS (
    SELECT
        b.branch_id,
        b.branch_descriptor AS branch_name,
        b.branch_class AS branch_type,
        b.territory_id AS region_code,
        t.txn_id AS transaction_id,
        t.customer_ref AS customer_id,
        t.txn_value AS transaction_amount,
        t.txn_dt AS transaction_date,
        t.status_desc AS transaction_status
    FROM
        master.branches b
    LEFT JOIN
        transactions.txn_history t ON b.branch_id = t.branch_id
    WHERE
        b.is_active = TRUE
        AND (t.status_desc = 'COMPLETE' OR t.status_desc IS NULL)
)
SELECT
    bt.branch_id,
    bt.branch_name,
    bt.branch_type,
    bt.region_code,
    pc.period_key AS cycle_id,
    pc.period_from AS cycle_start_date,
    pc.period_to AS cycle_end_date,
    pc.period_desc AS cycle_period_name,
    COUNT(DISTINCT bt.transaction_id) AS total_transactions,
    COUNT(DISTINCT bt.customer_id) AS unique_customers,
    COALESCE(SUM(bt.transaction_amount), 0) AS total_revenue,
    COALESCE(AVG(bt.transaction_amount), 0) AS avg_transaction_value,
    MIN(bt.transaction_date) AS first_transaction_date,
    MAX(bt.transaction_date) AS last_transaction_date,
    CASE
        WHEN COALESCE(SUM(bt.transaction_amount), 0) > 50000 THEN 'HIGH_REVENUE'
        WHEN COALESCE(SUM(bt.transaction_amount), 0) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN COALESCE(SUM(bt.transaction_amount), 0) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT bt.transaction_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT bt.transaction_id) >= 10 THEN 'MODERATE'
        WHEN COUNT(DISTINCT bt.transaction_id) > 0 THEN 'INACTIVE'
        ELSE 'NO_ACTIVITY'
    END AS activity_level,
    DATE_DIFF(pc.period_to, pc.period_from, DAY) AS cycle_days,
    COALESCE(SUM(bt.transaction_amount), 0) / NULLIF(DATE_DIFF(pc.period_to, pc.period_from, DAY), 0) AS daily_avg_revenue,
    CURRENT_TIMESTAMP() AS processed_timestamp,
    'RCA_VARIANT_04' AS source_profile
FROM
    branch_transactions bt
CROSS JOIN
    ref.period_calendar pc
WHERE
    pc.period_type = 'BILLING_CYCLE'
    AND (bt.transaction_date BETWEEN pc.period_from AND pc.period_to
         OR bt.transaction_date IS NULL)
GROUP BY 1,2,3,4,5,6,7,8
ORDER BY pc.period_from DESC, total_revenue DESC;
