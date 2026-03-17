## Methodology

### 1. Data generation and ingestion

- Generated synthetic datasets with realistic distributions for:
  - `customers`, `products`, `orders`, `payments`, `support_tickets`, `marketing_campaigns`, `web_activity`.
- Intentionally injected data quality issues:
  - Duplicates, nulls, negative values, orphan foreign keys, inconsistent date formats, and boolean flags.
- Saved raw CSVs under `data/raw/` and used **Python + Pandas** for ingestion.

### 2. Data cleaning and validation

- Implemented `python/clean_data.py`:
  - Standardized types (dates, numerics, booleans).
  - Removed duplicates and invalid values (e.g., negative quantity/prices).
  - Enforced referential integrity between customers, orders, payments, and products.
  - Wrote cleaned CSVs to `data/cleaned/`.
- Implemented `python/validate_data.py`:
  - Compared row counts before/after cleaning.
  - Calculated null percentages by column.
  - Logged results to `validation_summary.log`.

### 3. Database design and transformations

- Defined a PostgreSQL schema with:
  - **Staging schema** (`staging.*`) mirroring CSV structures.
  - **DW schema** (`dw.*`) with cleaned tables and a star-schema layer:
    - `dim_customers`, `dim_products`, `dim_date`, `fact_transactions`, `fact_customer_activity`.
- Used SQL scripts:
  - `01_schema.sql` – create schemas and tables.
  - `02_load_data.sql` – load cleaned CSVs via `COPY`.
  - `03_data_quality_checks.sql` – row counts and orphan checks.
  - `04_transformations.sql` – core transformations and star-schema population.
  - `05_kpi_views.sql`, `06_cohort_queries.sql`, `07_churn_segmentation.sql` – analytics views.

### 4. Feature engineering and churn logic

- Implemented `python/feature_engineering.py`:
  - RFM-style features: **recency, frequency, monetary**, AOV, sessions per order.
  - Churn segmentation:
    - `churned` > 90 days since last purchase.
    - `at_risk` 61–90 days.
    - `loyal` ≤ 60 days and ≥ 3 orders.
    - `new` first purchase in last 30 days.
  - Cohort fields based on signup/acquisition month and latest order month.

### 5. Cohort and churn analysis

- SQL-based cohorts in `06_cohort_queries.sql`:
  - `v_customer_cohorts` – cohort month, order month, cohort index.
  - `v_cohort_retention_matrix` – retention rates by cohort and month index.
- Python-based cohorts in `export_dashboard_data.py`:
  - `cohort_retention_matrix.csv` as a wide retention table for dashboards.
- Churn segmentation:
  - SQL: `v_customer_churn_segments`.
  - Python: `customer_features.csv` and `customer_segments.csv`.

### 6. Hypothesis testing

- Implemented `python/hypothesis_testing.py` to test:
  - H1: Support ticket customers vs. non-ticket customers on churn rate.
  - H2: Subscription vs. non-subscription customers on churn.
  - H3: Paid vs. non-paid acquisition channels on churn.
  - H4: High-discount vs. low/no-discount customers on CLV proxy.
- Used **chi-square tests** for categorical churn comparisons and **t-tests** for CLV differences.
- Logged p-values and business interpretations to `hypothesis_testing_summary.txt`.

### 7. KPI and dashboard exports

- Implemented `python/export_dashboard_data.py` to create:
  - `fact_kpi_monthly.csv` – 15 core KPIs and date dimensions.
  - `cohort_retention_matrix.csv` – cohort retention heatmap.
  - `customer_segments.csv` – detailed segmentation and RFM features.
  - `churn_drivers_summary.csv` – churn segments with averages.
  - `executive_summary.csv` – high-level metrics for C-level views.

### 8. Automation

- Implemented `python/run_pipeline.py` as a simple monthly pipeline:
  1. Generate raw data.
  2. Clean data.
  3. Validate data.
  4. Engineer features and segments.
  5. Export dashboard datasets.
  6. Run hypothesis tests.

