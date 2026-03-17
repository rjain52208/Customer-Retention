-- 07_churn_segmentation.sql
-- SQL-based churn segmentation logic to mirror Python RFM features.

CREATE OR REPLACE VIEW dw.v_customer_churn_segments AS
WITH last_order AS (
    SELECT
        customer_id,
        MAX(order_date) AS last_order_date,
        COUNT(DISTINCT order_id) AS order_count,
        SUM(quantity * unit_price) AS total_revenue
    FROM dw.orders
    GROUP BY customer_id
),
recency_calc AS (
    SELECT
        lo.customer_id,
        lo.last_order_date,
        lo.order_count,
        lo.total_revenue,
        DATE_PART('day', (CURRENT_DATE - lo.last_order_date::DATE)) AS recency_days
    FROM last_order lo
),
segments AS (
    SELECT
        c.customer_id,
        c.region,
        c.acquisition_channel,
        c.subscription_status,
        r.last_order_date,
        r.order_count,
        r.total_revenue,
        COALESCE(r.recency_days, 9999) AS recency_days,
        CASE
            WHEN COALESCE(r.recency_days, 9999) > 90 THEN 'churned'
            WHEN COALESCE(r.recency_days, 9999) > 60 THEN 'at_risk'
            WHEN COALESCE(r.recency_days, 9999) <= 60 AND r.order_count >= 3 THEN 'loyal'
            WHEN r.order_count <= 1 AND COALESCE(r.recency_days, 9999) <= 30 THEN 'new'
            ELSE 'active'
        END AS churn_segment
    FROM dw.customers c
    LEFT JOIN recency_calc r ON c.customer_id = r.customer_id
)
SELECT
    *,
    CASE WHEN churn_segment = 'churned' THEN 1 ELSE 0 END AS churn_flag
FROM segments;

