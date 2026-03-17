-- 01_schema.sql
-- PostgreSQL schema for customer retention & KPI analytics

CREATE SCHEMA IF NOT EXISTS staging;
CREATE SCHEMA IF NOT EXISTS dw;

-- =========================
-- STAGING TABLES (RAW LOAD)
-- =========================

CREATE TABLE IF NOT EXISTS staging.customers_raw (
    customer_id          VARCHAR,
    first_name           VARCHAR,
    last_name            VARCHAR,
    email                VARCHAR,
    signup_date          VARCHAR,
    region               VARCHAR,
    acquisition_channel  VARCHAR,
    subscription_status  VARCHAR,
    is_subscribed        VARCHAR,
    status               VARCHAR
);

CREATE TABLE IF NOT EXISTS staging.products_raw (
    product_id    VARCHAR,
    product_name  VARCHAR,
    category      VARCHAR,
    unit_price    VARCHAR
);

CREATE TABLE IF NOT EXISTS staging.orders_raw (
    order_id          VARCHAR,
    customer_id       VARCHAR,
    order_date        VARCHAR,
    product_id        VARCHAR,
    quantity          VARCHAR,
    unit_price        VARCHAR,
    order_status      VARCHAR,
    acquisition_channel VARCHAR,
    created_at        VARCHAR
);

CREATE TABLE IF NOT EXISTS staging.payments_raw (
    payment_id     VARCHAR,
    order_id       VARCHAR,
    payment_date   VARCHAR,
    payment_method VARCHAR,
    amount         VARCHAR,
    payment_status VARCHAR
);

CREATE TABLE IF NOT EXISTS staging.support_tickets_raw (
    ticket_id      VARCHAR,
    customer_id    VARCHAR,
    created_at     VARCHAR,
    resolved_at    VARCHAR,
    status         VARCHAR,
    category       VARCHAR,
    satisfaction_score VARCHAR
);

CREATE TABLE IF NOT EXISTS staging.marketing_campaigns_raw (
    campaign_id     VARCHAR,
    customer_id     VARCHAR,
    channel         VARCHAR,
    campaign_name   VARCHAR,
    sent_date       VARCHAR,
    opened          VARCHAR,
    clicked         VARCHAR,
    converted       VARCHAR,
    discount_offered VARCHAR
);

CREATE TABLE IF NOT EXISTS staging.web_activity_raw (
    session_id      VARCHAR,
    customer_id     VARCHAR,
    session_start   VARCHAR,
    session_end     VARCHAR,
    device_type     VARCHAR,
    pages_viewed    VARCHAR,
    source          VARCHAR,
    medium          VARCHAR
);

-- ========================================
-- CLEANED / CORE TABLES (TYPE STANDARDIZED)
-- ========================================

CREATE TABLE IF NOT EXISTS dw.customers (
    customer_id          VARCHAR PRIMARY KEY,
    first_name           VARCHAR NOT NULL,
    last_name            VARCHAR NOT NULL,
    email                VARCHAR,
    signup_date          DATE,
    region               VARCHAR(50),
    acquisition_channel  VARCHAR(50),
    subscription_status  VARCHAR(20),
    is_subscribed        BOOLEAN,
    status               VARCHAR(20),
    created_at           TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS dw.products (
    product_id    VARCHAR PRIMARY KEY,
    product_name  VARCHAR NOT NULL,
    category      VARCHAR(50),
    unit_price    NUMERIC(10,2) NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.orders (
    order_id          VARCHAR PRIMARY KEY,
    customer_id       VARCHAR NOT NULL REFERENCES dw.customers(customer_id),
    order_date        TIMESTAMP NOT NULL,
    product_id        VARCHAR NOT NULL REFERENCES dw.products(product_id),
    quantity          INTEGER NOT NULL CHECK (quantity > 0),
    unit_price        NUMERIC(10,2) NOT NULL CHECK (unit_price >= 0),
    order_status      VARCHAR(20),
    acquisition_channel VARCHAR(50),
    created_at        TIMESTAMP NOT NULL
);

CREATE TABLE IF NOT EXISTS dw.payments (
    payment_id     VARCHAR PRIMARY KEY,
    order_id       VARCHAR NOT NULL REFERENCES dw.orders(order_id),
    payment_date   TIMESTAMP NOT NULL,
    payment_method VARCHAR(30),
    amount         NUMERIC(10,2) NOT NULL CHECK (amount >= 0),
    payment_status VARCHAR(20)
);

CREATE TABLE IF NOT EXISTS dw.support_tickets (
    ticket_id      VARCHAR PRIMARY KEY,
    customer_id    VARCHAR NOT NULL REFERENCES dw.customers(customer_id),
    created_at     TIMESTAMP NOT NULL,
    resolved_at    TIMESTAMP,
    status         VARCHAR(20),
    category       VARCHAR(50),
    satisfaction_score NUMERIC(3,1)
);

CREATE TABLE IF NOT EXISTS dw.marketing_campaigns (
    campaign_id     VARCHAR,
    customer_id     VARCHAR NOT NULL REFERENCES dw.customers(customer_id),
    channel         VARCHAR(50),
    campaign_name   VARCHAR,
    sent_date       DATE,
    opened          BOOLEAN,
    clicked         BOOLEAN,
    converted       BOOLEAN,
    discount_offered NUMERIC(5,2),
    PRIMARY KEY (campaign_id, customer_id)
);

CREATE TABLE IF NOT EXISTS dw.web_activity (
    session_id      VARCHAR PRIMARY KEY,
    customer_id     VARCHAR NOT NULL REFERENCES dw.customers(customer_id),
    session_start   TIMESTAMP,
    session_end     TIMESTAMP,
    device_type     VARCHAR(30),
    pages_viewed    INTEGER,
    source          VARCHAR(50),
    medium          VARCHAR(50)
);

-- ====================
-- STAR-SCHEMA LAYER
-- ====================

CREATE TABLE IF NOT EXISTS dw.dim_date (
    date_key        DATE PRIMARY KEY,
    year            INTEGER,
    quarter         INTEGER,
    month           INTEGER,
    month_name      VARCHAR(20),
    week            INTEGER,
    day             INTEGER
);

CREATE TABLE IF NOT EXISTS dw.dim_customers (
    customer_id          VARCHAR PRIMARY KEY,
    region               VARCHAR(50),
    acquisition_channel  VARCHAR(50),
    subscription_status  VARCHAR(20),
    is_subscribed        BOOLEAN,
    signup_date          DATE
);

CREATE TABLE IF NOT EXISTS dw.dim_products (
    product_id    VARCHAR PRIMARY KEY,
    product_name  VARCHAR NOT NULL,
    category      VARCHAR(50)
);

CREATE TABLE IF NOT EXISTS dw.fact_transactions (
    transaction_id   VARCHAR PRIMARY KEY,
    order_id         VARCHAR NOT NULL REFERENCES dw.orders(order_id),
    customer_id      VARCHAR NOT NULL REFERENCES dw.customers(customer_id),
    product_id       VARCHAR NOT NULL REFERENCES dw.products(product_id),
    date_key         DATE NOT NULL REFERENCES dw.dim_date(date_key),
    quantity         INTEGER,
    unit_price       NUMERIC(10,2),
    revenue          NUMERIC(12,2),
    is_subscription  BOOLEAN DEFAULT FALSE
);

CREATE TABLE IF NOT EXISTS dw.fact_customer_activity (
    activity_id       SERIAL PRIMARY KEY,
    customer_id       VARCHAR NOT NULL REFERENCES dw.customers(customer_id),
    date_key          DATE NOT NULL REFERENCES dw.dim_date(date_key),
    orders_count      INTEGER DEFAULT 0,
    revenue           NUMERIC(12,2) DEFAULT 0,
    sessions_count    INTEGER DEFAULT 0,
    tickets_count     INTEGER DEFAULT 0
);

-- ============
-- INDEXES
-- ============

CREATE INDEX IF NOT EXISTS idx_orders_customer_date
    ON dw.orders (customer_id, order_date);

CREATE INDEX IF NOT EXISTS idx_payments_order
    ON dw.payments (order_id);

CREATE INDEX IF NOT EXISTS idx_support_customer
    ON dw.support_tickets (customer_id, created_at);

CREATE INDEX IF NOT EXISTS idx_web_activity_customer
    ON dw.web_activity (customer_id, session_start);

CREATE INDEX IF NOT EXISTS idx_fact_transactions_customer_date
    ON dw.fact_transactions (customer_id, date_key);

CREATE INDEX IF NOT EXISTS idx_fact_customer_activity_customer_date
    ON dw.fact_customer_activity (customer_id, date_key);

-- MySQL compatibility notes:
-- - Replace "SERIAL" with "BIGINT AUTO_INCREMENT".
-- - Use "ENGINE=InnoDB" and modify timestamp defaults as needed.
