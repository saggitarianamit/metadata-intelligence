-- RCA Variant 07: Vendor Partner Revenue Core Cycle Aggregation
-- Profile: VENDOR_REVENUE_CYCLE_AGG

SELECT
    v.vendor_code AS vendor_id,
    v.vendor_legal_name AS vendor_name,
    v.partnership_tier AS vendor_type,
    v.sales_territory AS region_code,
    bc.cycle_key AS cycle_id,
    bc.from_date AS cycle_start_date,
    bc.to_date AS cycle_end_date,
    bc.description AS cycle_period_name,
    COUNT(DISTINCT i.invoice_id) AS total_transactions,
    COUNT(DISTINCT i.client_account) AS unique_customers,
    SUM(i.invoice_amt_net) AS total_revenue,
    AVG(i.invoice_amt_net) AS avg_transaction_value,
    MIN(i.invoice_generated_dt) AS first_transaction_date,
    MAX(i.invoice_generated_dt) AS last_transaction_date,
    CASE
        WHEN SUM(i.invoice_amt_net) > 50000 THEN 'HIGH_REVENUE'
        WHEN SUM(i.invoice_amt_net) > 20000 THEN 'MEDIUM_REVENUE'
        WHEN SUM(i.invoice_amt_net) > 5000 THEN 'LOW_REVENUE'
        ELSE 'MINIMAL_REVENUE'
    END AS revenue_tier,
    CASE
        WHEN COUNT(DISTINCT i.invoice_id) >= 100 THEN 'ACTIVE'
        WHEN COUNT(DISTINCT i.invoice_id) >= 10 THEN 'MODERATE'
        ELSE 'INACTIVE'
    END AS activity_level,
    DAYS_BETWEEN(bc.from_date, bc.to_date) AS cycle_days,
    SUM(i.invoice_amt_net) / NULLIF(DAYS_BETWEEN(bc.from_date, bc.to_date), 0) AS daily_avg_revenue,
    LOCALTIMESTAMP AS processed_timestamp,
    'RCA_VARIANT_07' AS source_profile
FROM
    staging.vendors v
INNER JOIN
    revenue.invoices i ON v.vendor_code = i.vendor_ref
INNER JOIN
    control.billing_calendar bc ON i.invoice_generated_dt BETWEEN bc.from_date AND bc.to_date
WHERE
    i.invoice_status_cd IN ('PAID', 'PARTIALLY_PAID')
    AND i.invoice_amt_net > 0
    AND v.partnership_active = 1
    AND bc.calendar_type = 'STANDARD_BILLING'
GROUP BY v.vendor_code, v.vendor_legal_name, v.partnership_tier, v.sales_territory,
    bc.cycle_key, bc.from_date, bc.to_date, bc.description
HAVING COUNT(DISTINCT i.invoice_id) >= 1
ORDER BY bc.from_date DESC, total_revenue DESC;
