-- 04_transformations.sql
-- Transform staging tables into cleaned DW tables and star schema.

TRUNCATE TABLE dw.customers RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.products RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.orders RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.payments RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.support_tickets RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.marketing_campaigns RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.web_activity RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.dim_date RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.dim_customers RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.dim_products RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.fact_transactions RESTART IDENTITY CASCADE;
TRUNCATE TABLE dw.fact_customer_activity RESTART IDENTITY CASCADE;

-- Customers

INSERT INTO dw.customers (
    customer_id,
    first_name,
    last_name,
    email,
    signup_date,
    region,
    acquisition_channel,
    subscription_status,
    is_subscribed,
    status
)
SELECT
    customer_id,
    COALESCE(NULLIF(first_name, ''), 'Unknown'),
    COALESCE(NULLIF(last_name, ''), 'Unknown'),
    NULLIF(email, ''),
    CAST(signup_date AS DATE),
    NULLIF(region, ''),
    NULLIF(acquisition_channel, ''),
    NULLIF(subscription_status, ''),
    CASE
        WHEN LOWER(is_subscribed) IN ('true', 't', 'yes', '1') THEN TRUE
        ELSE FALSE
    END AS is_subscribed,
    NULLIF(status, '')
FROM staging.customers_raw
WHERE customer_id IS NOT NULL;

-- Products

INSERT INTO dw.products (
    product_id,
    product_name,
    category,
    unit_price
)
SELECT
    product_id,
    product_name,
    category,
    CAST(unit_price AS NUMERIC(10,2))
FROM staging.products_raw
WHERE product_id IS NOT NULL
  AND CAST(unit_price AS NUMERIC(10,2)) > 0;

-- Orders

WITH cleaned_orders AS (
    SELECT
        order_id,
        customer_id,
        product_id,
        order_status,
        acquisition_channel,
        created_at,
        quantity::INT AS quantity,
        unit_price::NUMERIC(10,2) AS unit_price,
        CASE
            WHEN order_date ~ '^\d{4}-\d{2}-\d{2}' THEN order_date::TIMESTAMP
            ELSE to_timestamp(order_date, 'DD/MM/YYYY HH24:MI')
        END AS order_date_ts
    FROM staging.orders_raw
    WHERE order_id IS NOT NULL
)
INSERT INTO dw.orders (
    order_id,
    customer_id,
    order_date,
    product_id,
    quantity,
    unit_price,
    order_status,
    acquisition_channel,
    created_at
)
SELECT DISTINCT
    o.order_id,
    o.customer_id,
    o.order_date_ts,
    o.product_id,
    o.quantity,
    o.unit_price,
    o.order_status,
    o.acquisition_channel,
    COALESCE(o.created_at::TIMESTAMP, o.order_date_ts)
FROM cleaned_orders o
JOIN dw.customers c ON o.customer_id = c.customer_id
JOIN dw.products p ON o.product_id = p.product_id
WHERE o.quantity > 0
  AND o.unit_price >= 0
  AND o.order_date_ts IS NOT NULL;

-- Payments

WITH cleaned_payments AS (
    SELECT
        payment_id,
        order_id,
        to_timestamp(payment_date, 'YYYY-MM-DD HH24:MI:SS') AS payment_date_ts,
        payment_method,
        amount::NUMERIC(10,2) AS amount,
        payment_status
    FROM staging.payments_raw
    WHERE payment_id IS NOT NULL
)
INSERT INTO dw.payments (
    payment_id,
    order_id,
    payment_date,
    payment_method,
    amount,
    payment_status
)
SELECT
    p.payment_id,
    p.order_id,
    p.payment_date_ts,
    p.payment_method,
    p.amount,
    p.payment_status
FROM cleaned_payments p
JOIN dw.orders o ON p.order_id = o.order_id
WHERE p.amount >= 0
  AND p.payment_date_ts IS NOT NULL;

-- Support tickets

INSERT INTO dw.support_tickets (
    ticket_id,
    customer_id,
    created_at,
    resolved_at,
    status,
    category,
    satisfaction_score
)
SELECT
    t.ticket_id,
    t.customer_id,
    to_timestamp(t.created_at, 'YYYY-MM-DD HH24:MI:SS'),
    NULLIF(t.resolved_at, '')::TIMESTAMP,
    t.status,
    t.category,
    NULLIF(t.satisfaction_score, '')::NUMERIC(3,1)
FROM staging.support_tickets_raw t
JOIN dw.customers c ON t.customer_id = c.customer_id
WHERE t.ticket_id IS NOT NULL;

-- Marketing campaigns

INSERT INTO dw.marketing_campaigns (
    campaign_id,
    customer_id,
    channel,
    campaign_name,
    sent_date,
    opened,
    clicked,
    converted,
    discount_offered
)
SELECT DISTINCT
    campaign_id,
    customer_id,
    channel,
    campaign_name,
    sent_date::DATE,
    LOWER(opened) IN ('true', 't', 'yes', '1') AS opened,
    LOWER(clicked) IN ('true', 't', 'yes', '1') AS clicked,
    LOWER(converted) IN ('true', 't', 'yes', '1') AS converted,
    discount_offered::NUMERIC(5,2)
FROM staging.marketing_campaigns_raw
WHERE customer_id IS NOT NULL;

-- Web activity

INSERT INTO dw.web_activity (
    session_id,
    customer_id,
    session_start,
    session_end,
    device_type,
    pages_viewed,
    source,
    medium
)
SELECT
    w.session_id,
    w.customer_id,
    to_timestamp(w.session_start, 'YYYY-MM-DD HH24:MI:SS'),
    to_timestamp(w.session_end, 'YYYY-MM-DD HH24:MI:SS'),
    w.device_type,
    w.pages_viewed::INT,
    w.source,
    w.medium
FROM staging.web_activity_raw w
JOIN dw.customers c ON w.customer_id = c.customer_id
WHERE w.session_id IS NOT NULL
  AND w.pages_viewed::INT > 0;

-- Dim date

INSERT INTO dw.dim_date (date_key, year, quarter, month, month_name, week, day)
SELECT
    d::DATE AS date_key,
    EXTRACT(YEAR FROM d)::INT AS year,
    EXTRACT(QUARTER FROM d)::INT AS quarter,
    EXTRACT(MONTH FROM d)::INT AS month,
    TO_CHAR(d, 'Mon') AS month_name,
    EXTRACT(WEEK FROM d)::INT AS week,
    EXTRACT(DAY FROM d)::INT AS day
FROM generate_series(
    (SELECT MIN(order_date)::DATE FROM dw.orders),
    (SELECT MAX(order_date)::DATE FROM dw.orders),
    INTERVAL '1 day'
) AS d;

-- Dim customers

INSERT INTO dw.dim_customers (
    customer_id,
    region,
    acquisition_channel,
    subscription_status,
    is_subscribed,
    signup_date
)
SELECT
    customer_id,
    region,
    acquisition_channel,
    subscription_status,
    is_subscribed,
    signup_date
FROM dw.customers;

-- Dim products

INSERT INTO dw.dim_products (
    product_id,
    product_name,
    category
)
SELECT
    product_id,
    product_name,
    category
FROM dw.products;

-- Fact transactions

INSERT INTO dw.fact_transactions (
    transaction_id,
    order_id,
    customer_id,
    product_id,
    date_key,
    quantity,
    unit_price,
    revenue,
    is_subscription
)
SELECT
    o.order_id AS transaction_id,
    o.order_id,
    o.customer_id,
    o.product_id,
    o.order_date::DATE AS date_key,
    o.quantity,
    o.unit_price,
    o.quantity * o.unit_price AS revenue,
    c.is_subscribed
FROM dw.orders o
JOIN dw.customers c ON o.customer_id = c.customer_id;

-- Fact customer activity

WITH orders_daily AS (
    SELECT
        customer_id,
        order_date::DATE AS date_key,
        COUNT(DISTINCT order_id) AS orders_count,
        SUM(quantity * unit_price) AS revenue
    FROM dw.orders
    GROUP BY customer_id, order_date::DATE
),
web_daily AS (
    SELECT
        customer_id,
        session_start::DATE AS date_key,
        COUNT(DISTINCT session_id) AS sessions_count
    FROM dw.web_activity
    GROUP BY customer_id, session_start::DATE
),
tickets_daily AS (
    SELECT
        customer_id,
        created_at::DATE AS date_key,
        COUNT(DISTINCT ticket_id) AS tickets_count
    FROM dw.support_tickets
    GROUP BY customer_id, created_at::DATE
)
INSERT INTO dw.fact_customer_activity (
    customer_id,
    date_key,
    orders_count,
    revenue,
    sessions_count,
    tickets_count
)
SELECT
    COALESCE(o.customer_id, w.customer_id, t.customer_id) AS customer_id,
    COALESCE(o.date_key, w.date_key, t.date_key) AS date_key,
    COALESCE(o.orders_count, 0) AS orders_count,
    COALESCE(o.revenue, 0) AS revenue,
    COALESCE(w.sessions_count, 0) AS sessions_count,
    COALESCE(t.tickets_count, 0) AS tickets_count
FROM orders_daily o
FULL OUTER JOIN web_daily w
  ON o.customer_id = w.customer_id AND o.date_key = w.date_key
FULL OUTER JOIN tickets_daily t
  ON COALESCE(o.customer_id, w.customer_id) = t.customer_id
 AND COALESCE(o.date_key, w.date_key) = t.date_key;

