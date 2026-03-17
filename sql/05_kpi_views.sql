-- 05_kpi_views.sql
-- KPI views for dashboards.

CREATE OR REPLACE VIEW dw.v_kpi_monthly AS
WITH orders_with_payments AS (
    SELECT
        o.order_id,
        o.customer_id,
        o.order_date,
        DATE_TRUNC('month', o.order_date) AS order_month,
        SUM(p.amount) AS revenue
    FROM dw.orders o
    LEFT JOIN dw.payments p ON o.order_id = p.order_id
    GROUP BY o.order_id, o.customer_id, o.order_date
),
first_order AS (
    SELECT
        customer_id,
        MIN(order_date) AS first_order_date,
        DATE_TRUNC('month', MIN(order_date)) AS first_order_month
    FROM dw.orders
    GROUP BY customer_id
),
repeat_customers AS (
    SELECT
        customer_id,
        DATE_TRUNC('month', order_date) AS order_month,
        COUNT(*) AS orders_in_month
    FROM dw.orders
    GROUP BY customer_id, DATE_TRUNC('month', order_date)
)
SELECT
    ow.order_month,
    COUNT(DISTINCT ow.order_id) AS total_orders,
    COUNT(DISTINCT ow.customer_id) AS total_customers,
    SUM(ow.revenue) AS total_revenue,
    COUNT(DISTINCT CASE WHEN fo.first_order_month = ow.order_month THEN ow.customer_id END) AS new_customers,
    COUNT(DISTINCT CASE WHEN rc.orders_in_month > 1 THEN rc.customer_id END) AS repeat_customers,
    AVG(ow.revenue) AS avg_order_value
FROM orders_with_payments ow
LEFT JOIN first_order fo ON ow.customer_id = fo.customer_id
LEFT JOIN repeat_customers rc
    ON ow.customer_id = rc.customer_id
   AND ow.order_month = rc.order_month
GROUP BY ow.order_month
ORDER BY ow.order_month;

-- Customer-level CLV proxy

CREATE OR REPLACE VIEW dw.v_customer_clv AS
SELECT
    c.customer_id,
    c.region,
    c.acquisition_channel,
    c.subscription_status,
    SUM(ft.revenue) AS total_revenue,
    COUNT(DISTINCT ft.order_id) AS total_orders,
    AVG(ft.revenue) AS avg_order_value,
    COUNT(DISTINCT fca.date_key) AS active_days
FROM dw.customers c
LEFT JOIN dw.fact_transactions ft ON c.customer_id = ft.customer_id
LEFT JOIN dw.fact_customer_activity fca ON c.customer_id = fca.customer_id
GROUP BY c.customer_id, c.region, c.acquisition_channel, c.subscription_status;

