## Business Recommendations

1. **Targeted retention campaigns for high-value, at-risk customers**
   - Use `customer_segments.csv` to filter customers with high `monetary_value` and `churn_segment = 'at_risk'`.
   - Prioritize personalized win-back offers and reminders (email/SMS) to reduce churn in this group.

2. **Improve post-purchase support for churn-prone segments**
   - Hypothesis tests on support tickets vs. churn help identify whether ticket-heavy customers are more likely to churn.
   - If yes, invest in faster resolution, proactive outreach after negative tickets, and quality improvements in high-ticket categories.

3. **Optimize paid channel acquisition quality**
   - Compare churn rates and CLV proxies between `Paid Search`/`Paid Social` and organic/referral cohorts.
   - Reduce spend on campaigns with high churn and low CLV; reallocate to channels/cohorts with stronger long-term retention.

4. **Design win-back campaigns based on recency bands**
   - Use `recency_days` and `churn_segment` to define:
     - 0–30 days: onboarding and cross-sell.
     - 31–60 days: engagement nudges and content.
     - 61–90 days: aggressive win-back discounts.
     - >90 days: reactivation or suppression lists.

5. **Strengthen subscription offerings to lock in loyal customers**
   - If subscription customers show lower churn and higher CLV, promote subscription upgrades to frequent one-off buyers.
   - Test benefits like free shipping, exclusive products, or loyalty points to deepen retention.

6. **Focus on best-performing cohorts and regions**
   - Use `cohort_retention_matrix.csv` to identify cohorts with strong month-3 and month-6 retention.
   - Study their acquisition tactics, product mixes, and onboarding flows, then replicate these patterns to weaker cohorts.

7. **Monitor KPI trends monthly through automated dashboards**
   - Build Power BI/Tableau dashboards on top of `fact_kpi_monthly.csv` and `customer_segments.csv`.
   - Track churn rate, retention rate, repeat purchase rate, and MRR proxy; trigger investigation when metrics deviate from targets.

