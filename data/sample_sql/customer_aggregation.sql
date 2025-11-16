-- Sample SQL: Customer Purchase Aggregation
-- Purpose: Aggregate customer purchase data by cycle
-- Business Rule: Calculate total revenue per customer per billing cycle

CREATE TABLE analytics.customer_cycle_summary AS
SELECT
    c.customer_id,
    c.customer_name,
    c.customer_segment,
    bc.cycle_id,
    bc.cycle_start_date,
    bc.cycle_end_date,
    COUNT(DISTINCT o.order_id) AS total_orders,
    SUM(o.order_amount) AS total_revenue,
    AVG(o.order_amount) AS avg_order_value,
    MAX(o.order_date) AS last_order_date,
    CASE
        WHEN SUM(o.order_amount) > 10000 THEN 'HIGH_VALUE'
        WHEN SUM(o.order_amount) > 5000 THEN 'MEDIUM_VALUE'
        ELSE 'LOW_VALUE'
    END AS customer_value_tier
FROM
    raw.customers c
INNER JOIN
    raw.orders o ON c.customer_id = o.customer_id
INNER JOIN
    dim.billing_cycles bc ON o.order_date BETWEEN bc.cycle_start_date AND bc.cycle_end_date
WHERE
    o.order_status = 'COMPLETED'
    AND o.order_amount > 0
    AND c.customer_status = 'ACTIVE'
GROUP BY
    c.customer_id,
    c.customer_name,
    c.customer_segment,
    bc.cycle_id,
    bc.cycle_start_date,
    bc.cycle_end_date
HAVING
    COUNT(DISTINCT o.order_id) >= 1
ORDER BY
    total_revenue DESC;
