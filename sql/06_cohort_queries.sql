-- 06_cohort_queries.sql
-- Cohort analysis by acquisition (first order) month.

CREATE OR REPLACE VIEW dw.v_customer_cohorts AS
WITH first_order AS (
    SELECT
        customer_id,
        MIN(order_date) AS first_order_date,
        DATE_TRUNC('month', MIN(order_date)) AS cohort_month
    FROM dw.orders
    GROUP BY customer_id
),
orders_by_month AS (
    SELECT
        o.customer_id,
        DATE_TRUNC('month', o.order_date) AS order_month
    FROM dw.orders o
)
SELECT
    fo.customer_id,
    fo.cohort_month,
    obm.order_month,
    ((EXTRACT(YEAR FROM obm.order_month) - EXTRACT(YEAR FROM fo.cohort_month)) * 12
     + (EXTRACT(MONTH FROM obm.order_month) - EXTRACT(MONTH FROM fo.cohort_month))
     + 1
    )::INT AS cohort_index
FROM first_order fo
JOIN orders_by_month obm ON fo.customer_id = obm.customer_id;


CREATE OR REPLACE VIEW dw.v_cohort_retention_matrix AS
WITH cohort_sizes AS (
    SELECT
        cohort_month,
        COUNT(DISTINCT customer_id) AS cohort_size
    FROM dw.v_customer_cohorts
    WHERE cohort_index = 1
    GROUP BY cohort_month
),
cohort_activity AS (
    SELECT
        cohort_month,
        cohort_index,
        COUNT(DISTINCT customer_id) AS active_customers
    FROM dw.v_customer_cohorts
    GROUP BY cohort_month, cohort_index
)
SELECT
    ca.cohort_month,
    ca.cohort_index,
    ca.active_customers,
    cs.cohort_size,
    ca.active_customers::DECIMAL / NULLIF(cs.cohort_size, 0) AS retention_rate
FROM cohort_activity ca
JOIN cohort_sizes cs
  ON ca.cohort_month = cs.cohort_month
ORDER BY ca.cohort_month, ca.cohort_index;

