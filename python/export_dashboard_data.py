import os

import pandas as pd


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
DATA_EXPORT_DIR = os.path.join(BASE_DIR, "data", "exports")

CHURN_DAYS = 90
AT_RISK_DAYS = 60


def ensure_directories() -> None:
    os.makedirs(DATA_EXPORT_DIR, exist_ok=True)


def load_data():
    customers = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "customers_clean.csv"), parse_dates=["signup_date"])
    orders = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "orders_clean.csv"), parse_dates=["order_date"])
    payments = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "payments_clean.csv"), parse_dates=["payment_date"])
    web = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "web_activity_clean.csv"), parse_dates=["session_start"])
    tickets = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "support_tickets_clean.csv"), parse_dates=["created_at"])
    features = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "customer_features.csv"), parse_dates=["signup_date", "cohort_month", "order_month"])
    return customers, orders, payments, web, tickets, features


def build_churn_snapshot_by_month(customers: pd.DataFrame, orders: pd.DataFrame, months: pd.Series) -> pd.DataFrame:
    """
    Compute churn_rate as-of each month end using the churn segmentation rules:
    churned = no purchase in last 90 days, at_risk = 60-89 days.
    """
    customer_ids = customers["customer_id"].dropna().unique()
    months = pd.Series(pd.to_datetime(pd.Series(months).dropna().unique())).sort_values().reset_index(drop=True)

    if len(months) == 0 or len(customer_ids) == 0:
        return pd.DataFrame(columns=["order_month", "churn_rate", "retention_rate", "high_risk_customers"])

    orders = orders[["customer_id", "order_date"]].dropna().copy()
    orders["order_month"] = orders["order_date"].dt.to_period("M").dt.to_timestamp()
    last_in_month = (
        orders.groupby(["customer_id", "order_month"])["order_date"]
        .max()
        .reset_index(name="last_order_date")
    )

    grid = pd.MultiIndex.from_product([customer_ids, months], names=["customer_id", "order_month"]).to_frame(index=False)
    grid = grid.merge(last_in_month, on=["customer_id", "order_month"], how="left")
    grid = grid.sort_values(["customer_id", "order_month"])
    grid["last_order_date"] = grid.groupby("customer_id")["last_order_date"].ffill()

    month_end = grid["order_month"] + pd.offsets.MonthEnd(0)
    grid["recency_days"] = (month_end - grid["last_order_date"]).dt.days

    has_history = grid["last_order_date"].notna()
    grid_hist = grid[has_history].copy()

    grid_hist["is_churned"] = grid_hist["recency_days"] > CHURN_DAYS
    grid_hist["is_at_risk"] = (grid_hist["recency_days"] > AT_RISK_DAYS) & (grid_hist["recency_days"] <= CHURN_DAYS)

    snap = (
        grid_hist.groupby("order_month")
        .agg(
            churn_rate=("is_churned", "mean"),
            high_risk_customers=("is_at_risk", "sum"),
        )
        .reset_index()
    )
    snap["retention_rate"] = 1 - snap["churn_rate"]
    return snap[["order_month", "churn_rate", "retention_rate", "high_risk_customers"]]


def build_kpi_monthly(customers, orders, payments, web, features) -> pd.DataFrame:
    orders_pay = orders.merge(
        payments[["order_id", "amount", "payment_status"]],
        on="order_id",
        how="left",
    )
    orders_pay["order_month"] = orders_pay["order_date"].dt.to_period("M").dt.to_timestamp()

    monthly = (
        orders_pay.groupby("order_month")
        .agg(
            total_revenue=("amount", "sum"),
            total_orders=("order_id", "nunique"),
            active_customers=("customer_id", "nunique"),
        )
        .reset_index()
    )

    first_order = (
        orders.groupby("customer_id")["order_date"]
        .min()
        .dt.to_period("M")
        .dt.to_timestamp()
        .rename("first_order_month")
        .reset_index()
    )
    customers_first = customers.merge(first_order, on="customer_id", how="left")

    new_customers = (
        customers_first.groupby("first_order_month")["customer_id"]
        .nunique()
        .reset_index()
        .rename(columns={"first_order_month": "order_month", "customer_id": "new_customers"})
    )

    repeat_orders = (
        orders.groupby(["customer_id", orders["order_date"].dt.to_period("M").dt.to_timestamp()])
        .size()
        .reset_index(name="orders_in_month")
        .rename(columns={"order_date": "order_month"})
    )
    repeat_flag = (
        repeat_orders.groupby("order_month")
        .apply(lambda x: (x["orders_in_month"] > 1).sum())
        .reset_index(name="repeat_customers")
    )

    monthly = monthly.merge(new_customers, on="order_month", how="left").merge(
        repeat_flag, on="order_month", how="left"
    )

    monthly["new_customers"] = monthly["new_customers"].fillna(0)
    monthly["repeat_customers"] = monthly["repeat_customers"].fillna(0)
    monthly["repeat_purchase_rate"] = monthly["repeat_customers"] / monthly["active_customers"].replace(0, pd.NA)
    monthly["avg_order_value"] = monthly["total_revenue"] / monthly["total_orders"].replace(0, pd.NA)
    monthly["revenue_per_customer"] = monthly["total_revenue"] / monthly["active_customers"].replace(0, pd.NA)

    churn_snapshot = build_churn_snapshot_by_month(customers, orders, monthly["order_month"])
    monthly = monthly.merge(churn_snapshot, on="order_month", how="left")

    subs = features[features["subscription_status"].isin(["active", "paused"])]
    mrr = (
        subs.groupby("order_month")["monetary_value"]
        .sum()
        .reset_index()
        .rename(columns={"monetary_value": "mrr_proxy"})
    )

    monthly = monthly.merge(mrr, on="order_month", how="left")

    web["session_month"] = web["session_start"].dt.to_period("M").dt.to_timestamp()
    sessions = (
        web.groupby("session_month")["session_id"]
        .nunique()
        .reset_index()
        .rename(columns={"session_month": "order_month", "session_id": "sessions"})
    )

    monthly = monthly.merge(sessions, on="order_month", how="left")
    monthly["conversion_rate_proxy"] = monthly["total_orders"] / monthly["sessions"].replace(0, pd.NA)

    monthly["year"] = monthly["order_month"].dt.year
    monthly["quarter"] = monthly["order_month"].dt.quarter
    monthly["month"] = monthly["order_month"].dt.month

    return monthly


def build_cohort_matrix(customers: pd.DataFrame, orders: pd.DataFrame) -> pd.DataFrame:
    """
    Cohort retention matrix based on first purchase month (cohort_month)
    and monthly activity (order_month). Output is wide for BI tools.
    """
    orders = orders[["customer_id", "order_date"]].dropna().copy()
    orders["order_month"] = orders["order_date"].dt.to_period("M").dt.to_timestamp()

    first_order = (
        orders.groupby("customer_id")["order_date"]
        .min()
        .dt.to_period("M")
        .dt.to_timestamp()
        .rename("cohort_month")
        .reset_index()
    )

    activity = orders[["customer_id", "order_month"]].drop_duplicates()
    cohort = activity.merge(first_order, on="customer_id", how="inner")

    cohort["cohort_index"] = (
        (cohort["order_month"].dt.year - cohort["cohort_month"].dt.year) * 12
        + (cohort["order_month"].dt.month - cohort["cohort_month"].dt.month)
        + 1
    )

    cohort_counts = (
        cohort.groupby(["cohort_month", "cohort_index"])["customer_id"]
        .nunique()
        .reset_index(name="active_customers")
    )
    cohort_sizes = (
        cohort_counts[cohort_counts["cohort_index"] == 1][["cohort_month", "active_customers"]]
        .rename(columns={"active_customers": "cohort_size"})
    )

    cohort_counts = cohort_counts.merge(cohort_sizes, on="cohort_month", how="left")
    cohort_counts["retention_rate"] = cohort_counts["active_customers"] / cohort_counts["cohort_size"].replace(0, pd.NA)

    matrix = cohort_counts.pivot_table(index="cohort_month", columns="cohort_index", values="retention_rate")
    matrix = matrix.sort_index().reset_index().rename_axis(None, axis=1)
    return matrix


def build_customer_segments(features, tickets, web) -> pd.DataFrame:
    ticket_agg = (
        tickets.groupby("customer_id")["ticket_id"]
        .nunique()
        .rename("ticket_count")
        .reset_index()
    )

    # features already contains session_count from feature_engineering; only add ticket_count here
    segments = features.merge(ticket_agg, on="customer_id", how="left")

    segments["ticket_count"] = segments["ticket_count"].fillna(0)

    return segments


def build_churn_drivers_summary(segments: pd.DataFrame) -> pd.DataFrame:
    summary = (
        segments.groupby("churn_segment")
        .agg(
            customers=("customer_id", "nunique"),
            avg_recency=("recency_days", "mean"),
            avg_frequency=("frequency", "mean"),
            avg_monetary=("monetary_value", "mean"),
            avg_ticket_count=("ticket_count", "mean"),
            avg_session_count=("session_count", "mean"),
        )
        .reset_index()
    )
    return summary


def build_executive_summary(monthly_kpis: pd.DataFrame, segments: pd.DataFrame) -> pd.DataFrame:
    latest = monthly_kpis.sort_values("order_month").tail(1).copy()
    row = latest.iloc[0]

    total_customers = segments["customer_id"].nunique()
    high_risk = (segments["churn_segment"].isin(["at_risk", "churned"])).sum()
    churn_snapshot_rate = float(segments["churn_flag"].mean()) if "churn_flag" in segments.columns else float("nan")

    summary_rows = [
        {
            "metric": "Latest Month Revenue",
            "value": round(row["total_revenue"], 2),
            "comment": "Total revenue in the latest full month.",
        },
        {
            "metric": "Latest Month Churn Rate",
            "value": round(float(row["churn_rate"]) if "churn_rate" in latest.columns else churn_snapshot_rate, 4),
            "comment": "Churn rate as-of month end using recency-based churn rules.",
        },
        {
            "metric": "High-Risk Customers",
            "value": int(high_risk),
            "comment": "Customers in churned/at_risk segments.",
        },
        {
            "metric": "Total Customers",
            "value": int(total_customers),
            "comment": "Distinct customers in the dataset.",
        },
    ]
    return pd.DataFrame(summary_rows)


def main() -> None:
    ensure_directories()
    customers, orders, payments, web, tickets, features = load_data()

    kpi_monthly = build_kpi_monthly(customers, orders, payments, web, features)
    cohort_matrix = build_cohort_matrix(customers, orders)
    segments = build_customer_segments(features, tickets, web)
    churn_drivers = build_churn_drivers_summary(segments)
    executive_summary = build_executive_summary(kpi_monthly, segments)

    kpi_monthly.to_csv(os.path.join(DATA_EXPORT_DIR, "fact_kpi_monthly.csv"), index=False)
    cohort_matrix.to_csv(os.path.join(DATA_EXPORT_DIR, "cohort_retention_matrix.csv"), index=False)
    segments.to_csv(os.path.join(DATA_EXPORT_DIR, "customer_segments.csv"), index=False)
    churn_drivers.to_csv(os.path.join(DATA_EXPORT_DIR, "churn_drivers_summary.csv"), index=False)
    executive_summary.to_csv(os.path.join(DATA_EXPORT_DIR, "executive_summary.csv"), index=False)

    print("Dashboard exports created in data/exports/")


if __name__ == "__main__":
    main()

