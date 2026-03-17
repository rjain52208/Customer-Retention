## Power BI / Tableau Data Dictionary

### `fact_kpi_monthly.csv`

- **order_month**: First day of the month for the KPI period (date).
- **total_revenue**: Sum of paid amounts for all orders in the month.
- **total_orders**: Count of distinct orders in the month.
- **total_customers**: Count of distinct purchasing customers in the month.
- **new_customers**: Count of customers whose first order month equals `order_month`.
- **repeat_customers**: Number of customers with more than one order in the month.
- **repeat_purchase_rate**: `repeat_customers / total_customers`.
- **avg_order_value**: `total_revenue / total_orders`.
- **revenue_per_customer**: `total_revenue / total_customers`.
- **churn_rate**: Share of customers flagged as churned in that month.
- **retention_rate**: `1 - churn_rate`.
- **high_risk_customers**: Customers in the `at_risk` segment in that month.
- **mrr_proxy**: Sum of monetary value for active subscribers as a proxy for MRR.
- **sessions**: Count of unique web sessions in the month.
- **conversion_rate_proxy**: `total_orders / sessions`.
- **year**: Calendar year of `order_month`.
- **quarter**: Quarter (1–4) of `order_month`.
- **month**: Month number (1–12) of `order_month`.

### `cohort_retention_matrix.csv`

- **cohort_month**: Month of customer acquisition (first purchase month).
- **1, 2, 3, ...**: Columns representing cohort index (1st month, 2nd month, etc. after acquisition) with values as **retention rate** for that cohort-period pair.

### `customer_segments.csv`

- **customer_id**: Unique customer identifier.
- **first_name, last_name, email**: Basic customer attributes.
- **region**: Geographic region.
- **acquisition_channel**: Primary acquisition source (Organic, Paid Search, etc.).
- **subscription_status**: `active`, `paused`, `cancelled`, or `none`.
- **is_subscribed**: Boolean flag for subscription.
- **signup_date**: Date the customer signed up.
- **last_order_date**: Most recent order date.
- **order_count / total_revenue / avg_order_value**: RFM-style metrics.
- **recency_days**: Days since last order relative to reference date.
- **frequency**: Number of orders.
- **monetary_value**: Total revenue per customer.
- **sessions_per_order**: Average sessions per order.
- **churn_segment**: One of `loyal`, `at_risk`, `churned`, `new`, `active`.
- **churn_flag**: 1 if `churn_segment = 'churned'`, else 0.
- **cohort_month**: Acquisition (first order) month.
- **order_month**: Latest order month.
- **ticket_count**: Number of support tickets for the customer.
- **session_count**: Number of web sessions for the customer.

### `churn_drivers_summary.csv`

- **churn_segment**: Segment name.
- **customers**: Number of customers in the segment.
- **avg_recency**: Average `recency_days` for the segment.
- **avg_frequency**: Average order count.
- **avg_monetary**: Average monetary value.
- **avg_ticket_count**: Average ticket volume.
- **avg_session_count**: Average web session volume.

### `executive_summary.csv`

- **metric**: KPI / insight name.
- **value**: Numeric value for the metric.
- **comment**: Short business explanation.

