-- Sample SQL: Product Performance Metrics
-- Purpose: Calculate product-level KPIs for business reporting
-- Business Rule: Track product sales performance and inventory turnover

SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.subcategory,
    SUM(s.quantity_sold) AS units_sold,
    SUM(s.revenue) AS total_revenue,
    SUM(s.cost) AS total_cost,
    SUM(s.revenue - s.cost) AS gross_profit,
    ROUND((SUM(s.revenue - s.cost) / NULLIF(SUM(s.revenue), 0)) * 100, 2) AS profit_margin_pct,
    COUNT(DISTINCT s.transaction_id) AS transaction_count,
    AVG(i.inventory_level) AS avg_inventory_level
FROM
    raw.products p
LEFT JOIN
    fact.sales s ON p.product_id = s.product_id
LEFT JOIN
    raw.inventory i ON p.product_id = i.product_id
WHERE
    s.sale_date >= CURRENT_DATE - INTERVAL '90 days'
    AND p.is_active = TRUE
GROUP BY
    p.product_id,
    p.product_name,
    p.category,
    p.subcategory;
