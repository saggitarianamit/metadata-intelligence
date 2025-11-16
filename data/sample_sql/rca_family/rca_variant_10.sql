-- RCA Variant 10: Dealership Revenue Core Cycle Aggregation
-- Profile: DEALER_REVENUE_CYCLE_AGG
-- Simplest variant with minimal transformations

SELECT
    d.dealer_id,
    d.dealer_business_name,
    d.dealer_type,
    d.zone_assignment,
    bt.billing_term_id,
    bt.term_begins,
    bt.term_concludes,
    bt.term_description,
    COUNT(DISTINCT ct.contract_num) AS total_transactions,
    COUNT(DISTINCT ct.account_holder) AS unique_customers,
    SUM(ct.contract_value) AS total_revenue,
    AVG(ct.contract_value) AS avg_transaction_value,
    MIN(ct.executed_on) AS first_transaction_date,
    MAX(ct.executed_on) AS last_transaction_date,
    CASE
        WHEN SUM(ct.contract_value) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(ct.contract_value) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(ct.contract_value) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT ct.contract_num) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT ct.contract_num) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    DATEDIFF('day', bt.term_begins, bt.term_concludes) AS cycle_days,
    SUM(ct.contract_value) / NULLIF(DATEDIFF('day', bt.term_begins, bt.term_concludes), 0) AS daily_avg_revenue,
    GETDATE() AS processed_timestamp,
    'RCA_VARIANT_10' AS source_profile
FROM
    dealers d,
    contracts ct,
    billing_terms bt
WHERE
    d.dealer_id = ct.dealer_ref
    AND ct.executed_on BETWEEN bt.term_begins AND bt.term_concludes
    AND ct.status = 'ACTIVE'
    AND ct.contract_value > 0
    AND d.certified = 'Y'
    AND bt.term_type = 'BILLING_CYCLE'
GROUP BY
    d.dealer_id,
    d.dealer_business_name,
    d.dealer_type,
    d.zone_assignment,
    bt.billing_term_id,
    bt.term_begins,
    bt.term_concludes,
    bt.term_description
HAVING
    COUNT(DISTINCT ct.contract_num) > 0
ORDER BY
    bt.term_begins DESC,
    total_revenue DESC;
