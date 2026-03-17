## KPI Definitions

1. **Total Revenue**  
   - **Formula**: Sum of `amount` from payments for completed orders.  
   - **Implementation**: `SUM(amount)` in `fact_kpi_monthly` and `dw.v_kpi_monthly`.

2. **Total Orders**  
   - **Formula**: Count of distinct `order_id` in the period.  
   - **Implementation**: `COUNT(DISTINCT order_id)` grouped by month.

3. **Total Customers**  
   - **Formula**: Count of distinct `customer_id` with at least one order in the period.  
   - **Implementation**: `COUNT(DISTINCT customer_id)` grouped by month.

4. **Active Customers**  
   - **Formula**: Same as Total Customers; can also be filtered to customers with revenue > 0.  
   - **Implementation**: `total_customers` in `fact_kpi_monthly`.

5. **New Customers**  
   - **Formula**: Customers whose first order month equals the current month.  
   - **Implementation**: `new_customers` derived from `first_order_month`.

6. **Repeat Purchase Rate**  
   - **Formula**: `repeat_customers / active_customers`.  
   - **Implementation**: `repeat_purchase_rate` in `fact_kpi_monthly`.

7. **Churn Rate**  
   - **Formula**: Share of customers in `churn_segment = 'churned'` in the month.  
   - **Implementation**: `churn_rate` from features grouped by `order_month`.

8. **Retention Rate**  
   - **Formula**: `1 - churn_rate`.  
   - **Implementation**: `retention_rate` in `fact_kpi_monthly`.

9. **Average Order Value (AOV)**  
   - **Formula**: `total_revenue / total_orders`.  
   - **Implementation**: `avg_order_value` in `fact_kpi_monthly`.

10. **Revenue per Customer**  
    - **Formula**: `total_revenue / total_customers`.  
    - **Implementation**: `revenue_per_customer` in `fact_kpi_monthly`.

11. **Monthly Recurring Revenue (MRR proxy)**  
    - **Formula**: Sum of monetary value for subscription customers in the month.  
    - **Implementation**: `mrr_proxy` in `fact_kpi_monthly`.

12. **Customer Lifetime Value (CLV proxy)**  
    - **Formula**: `total_revenue` per customer across lifetime, sometimes scaled by retention.  
    - **Implementation**: `dw.v_customer_clv.total_revenue`.

13. **Support Ticket Rate**  
    - **Formula**: `tickets_count / active_customers` (or per 1,000 customers).  
    - **Implementation**: Derived from `dw.fact_customer_activity` or `churn_drivers_summary`.

14. **Conversion Rate Proxy**  
    - **Formula**: `total_orders / sessions`.  
    - **Implementation**: `conversion_rate_proxy` in `fact_kpi_monthly`.

15. **High-Risk Customer Count**  
    - **Formula**: Count of customers in segments `at_risk` or `churned`.  
    - **Implementation**: `high_risk_customers` in `fact_kpi_monthly`, or filter on `customer_segments`.

These KPIs can be sliced by **year, quarter, month, region, acquisition channel, subscription status, and churn segment** for dashboard analysis.

