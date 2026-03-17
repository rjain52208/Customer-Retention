-- 02_load_data.sql
-- Load cleaned CSVs into staging tables using COPY.
-- Adjust file paths as needed for your local environment.

TRUNCATE TABLE staging.customers_raw;
TRUNCATE TABLE staging.products_raw;
TRUNCATE TABLE staging.orders_raw;
TRUNCATE TABLE staging.payments_raw;
TRUNCATE TABLE staging.support_tickets_raw;
TRUNCATE TABLE staging.marketing_campaigns_raw;
TRUNCATE TABLE staging.web_activity_raw;

-- NOTE: Update the absolute paths below to match your machine if COPY cannot see the project directory.

COPY staging.customers_raw
FROM PROGRAM 'cat data/cleaned/customers_clean.csv'
WITH (FORMAT csv, HEADER true);

COPY staging.products_raw
FROM PROGRAM 'cat data/cleaned/products_clean.csv'
WITH (FORMAT csv, HEADER true);

COPY staging.orders_raw
FROM PROGRAM 'cat data/cleaned/orders_clean.csv'
WITH (FORMAT csv, HEADER true);

COPY staging.payments_raw
FROM PROGRAM 'cat data/cleaned/payments_clean.csv'
WITH (FORMAT csv, HEADER true);

COPY staging.support_tickets_raw
FROM PROGRAM 'cat data/cleaned/support_tickets_clean.csv'
WITH (FORMAT csv, HEADER true);

COPY staging.marketing_campaigns_raw
FROM PROGRAM 'cat data/cleaned/marketing_campaigns_clean.csv'
WITH (FORMAT csv, HEADER true);

COPY staging.web_activity_raw
FROM PROGRAM 'cat data/cleaned/web_activity_clean.csv'
WITH (FORMAT csv, HEADER true);

