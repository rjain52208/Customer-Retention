-- 03_data_quality_checks.sql
-- Basic row count and referential integrity checks.

SELECT 'customers_raw' AS table_name, COUNT(*) AS rows FROM staging.customers_raw
UNION ALL
SELECT 'products_raw', COUNT(*) FROM staging.products_raw
UNION ALL
SELECT 'orders_raw', COUNT(*) FROM staging.orders_raw
UNION ALL
SELECT 'payments_raw', COUNT(*) FROM staging.payments_raw
UNION ALL
SELECT 'support_tickets_raw', COUNT(*) FROM staging.support_tickets_raw
UNION ALL
SELECT 'marketing_campaigns_raw', COUNT(*) FROM staging.marketing_campaigns_raw
UNION ALL
SELECT 'web_activity_raw', COUNT(*) FROM staging.web_activity_raw;

-- Orphan checks

SELECT COUNT(*) AS orphan_orders_customers
FROM staging.orders_raw o
LEFT JOIN staging.customers_raw c ON o.customer_id = c.customer_id
WHERE c.customer_id IS NULL;

SELECT COUNT(*) AS orphan_orders_products
FROM staging.orders_raw o
LEFT JOIN staging.products_raw p ON o.product_id = p.product_id
WHERE p.product_id IS NULL;

SELECT COUNT(*) AS orphan_payments_orders
FROM staging.payments_raw p
LEFT JOIN staging.orders_raw o ON p.order_id = o.order_id
WHERE o.order_id IS NULL;

