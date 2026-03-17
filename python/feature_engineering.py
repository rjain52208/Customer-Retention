import os
from datetime import datetime

import numpy as np
import pandas as pd


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")

CHURN_DAYS = 90
AT_RISK_DAYS = 60
LOYAL_DAYS = 60


def load_clean_data():
    customers = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "customers_clean.csv"), parse_dates=["signup_date"])
    products = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "products_clean.csv"))
    orders = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "orders_clean.csv"), parse_dates=["order_date", "created_at"])
    payments = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "payments_clean.csv"), parse_dates=["payment_date"])
    tickets = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "support_tickets_clean.csv"), parse_dates=["created_at", "resolved_at"])
    campaigns = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "marketing_campaigns_clean.csv"), parse_dates=["sent_date"])
    web = pd.read_csv(os.path.join(DATA_CLEAN_DIR, "web_activity_clean.csv"), parse_dates=["session_start", "session_end"])
    return customers, products, orders, payments, tickets, campaigns, web


def build_rfm_features(customers, orders, payments, web, reference_date=None):
    if reference_date is None:
        reference_date = orders["order_date"].max()
    if isinstance(reference_date, str):
        reference_date = pd.to_datetime(reference_date)

    revenue_per_order = payments.groupby("order_id")["amount"].sum().reset_index()
    orders_with_rev = orders.merge(revenue_per_order, on="order_id", how="left")

    agg = (
        orders_with_rev.groupby("customer_id")
        .agg(
            last_order_date=("order_date", "max"),
            order_count=("order_id", "nunique"),
            total_revenue=("amount", "sum"),
        )
        .reset_index()
    )

    web_agg = (
        web.groupby("customer_id")["session_start"]
        .count()
        .rename("session_count")
        .reset_index()
    )

    df = customers.merge(agg, on="customer_id", how="left").merge(
        web_agg, on="customer_id", how="left"
    )

    df["session_count"] = df["session_count"].fillna(0)
    df["total_revenue"] = df["total_revenue"].fillna(0)
    df["order_count"] = df["order_count"].fillna(0)

    df["recency_days"] = (reference_date - pd.to_datetime(df["last_order_date"])).dt.days
    df["recency_days"] = df["recency_days"].fillna(9999)

    df["frequency"] = df["order_count"]
    df["monetary_value"] = df["total_revenue"]

    df["avg_order_value"] = np.where(
        df["order_count"] > 0, df["total_revenue"] / df["order_count"], 0
    )
    df["sessions_per_order"] = np.where(
        df["order_count"] > 0, df["session_count"] / df["order_count"], np.nan
    )

    return df


def apply_churn_segmentation(df):
    conditions = [
        (df["recency_days"] > CHURN_DAYS),
        (df["recency_days"] > AT_RISK_DAYS) & (df["recency_days"] <= CHURN_DAYS),
        (df["recency_days"] <= LOYAL_DAYS) & (df["frequency"] >= 3),
        (df["frequency"] <= 1) & (df["recency_days"] <= 30),
    ]
    choices = ["churned", "at_risk", "loyal", "new"]
    df["churn_segment"] = np.select(conditions, choices, default="active")

    df["churn_flag"] = np.where(df["churn_segment"] == "churned", 1, 0)

    return df


def build_cohort_features(df):
    df["cohort_month"] = pd.to_datetime(df["signup_date"]).dt.to_period("M").dt.to_timestamp()
    df["order_month"] = pd.to_datetime(df["last_order_date"]).dt.to_period("M").dt.to_timestamp()

    return df


def save_features(df):
    out_path = os.path.join(DATA_CLEAN_DIR, "customer_features.csv")
    df.to_csv(out_path, index=False)
    print(f"Customer features saved to {out_path}")
    print(
        f"Final customers: {len(df):,}, "
        f"churned={int((df['churn_segment'] == 'churned').sum()):,}, "
        f"at_risk={int((df['churn_segment'] == 'at_risk').sum()):,}, "
        f"loyal={int((df['churn_segment'] == 'loyal').sum()):,}"
    )


def main():
    customers, products, orders, payments, tickets, campaigns, web = load_clean_data()
    rfm = build_rfm_features(customers, orders, payments, web)
    rfm = apply_churn_segmentation(rfm)
    rfm = build_cohort_features(rfm)
    save_features(rfm)


if __name__ == "__main__":
    main()

