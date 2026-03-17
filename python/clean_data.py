import os
from typing import Dict, Tuple

import numpy as np
import pandas as pd


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
DATA_CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
LOG_PATH = os.path.join(DATA_CLEAN_DIR, "cleaning_summary.log")


def ensure_directories() -> None:
    os.makedirs(DATA_CLEAN_DIR, exist_ok=True)


def parse_date_column(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, errors="coerce", infer_datetime_format=True)


def clean_customers(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}

    # Deduplicate on business key, not full row, because raw generation can introduce
    # slight variations (nulls/formatting) for the same customer_id.
    df = df.drop_duplicates(subset=["customer_id"], keep="first").copy()
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    df["signup_date"] = parse_date_column(df["signup_date"])

    df["region"] = df["region"].fillna("Unknown")
    df["email"] = df["email"].fillna("unknown@example.com")

    df["is_subscribed"] = df["is_subscribed"].astype(str).str.lower().map(
        {"true": True, "false": False}
    )
    df["is_subscribed"] = df["is_subscribed"].fillna(False)

    df = df.dropna(subset=["customer_id"]).copy()

    stats["rows_after"] = len(df)
    return df, stats


def clean_products(df: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}
    df = df.drop_duplicates()
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df.loc[df["unit_price"] <= 0, "unit_price"] = np.nan
    df["unit_price"] = df["unit_price"].fillna(df["unit_price"].median())

    df = df.dropna(subset=["product_id"])

    stats["rows_after"] = len(df)
    return df, stats


def clean_orders(
    df: pd.DataFrame, customers: pd.DataFrame, products: pd.DataFrame
) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}

    df["order_date"] = parse_date_column(df["order_date"])
    df["created_at"] = parse_date_column(df["created_at"])

    df["quantity"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")

    df.loc[df["quantity"] <= 0, "quantity"] = np.nan
    df.loc[df["unit_price"] <= 0, "unit_price"] = np.nan

    df = df.dropna(
        subset=["order_id", "customer_id", "product_id", "order_date", "quantity"]
    )

    df = df.drop_duplicates(subset=["order_id"])
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    valid_customers = set(customers["customer_id"])
    valid_products = set(products["product_id"])
    df = df[df["customer_id"].isin(valid_customers)]
    df = df[df["product_id"].isin(valid_products)]

    stats["rows_after"] = len(df)
    return df, stats


def clean_payments(df: pd.DataFrame, orders: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}

    df["payment_date"] = parse_date_column(df["payment_date"])
    df["amount"] = pd.to_numeric(df["amount"], errors="coerce")
    df.loc[df["amount"] <= 0, "amount"] = np.nan

    df = df.dropna(subset=["payment_id", "order_id", "payment_date", "amount"])
    df = df.drop_duplicates(subset=["payment_id"])
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    valid_orders = set(orders["order_id"])
    df = df[df["order_id"].isin(valid_orders)]

    stats["rows_after"] = len(df)
    return df, stats


def clean_support_tickets(df: pd.DataFrame, customers: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}
    df = df.drop_duplicates(subset=["ticket_id"])
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    df["created_at"] = parse_date_column(df["created_at"])
    df["resolved_at"] = parse_date_column(df["resolved_at"])
    df["satisfaction_score"] = pd.to_numeric(df["satisfaction_score"], errors="coerce")

    df = df.dropna(subset=["ticket_id", "customer_id", "created_at"])

    valid_customers = set(customers["customer_id"])
    df = df[df["customer_id"].isin(valid_customers)]

    stats["rows_after"] = len(df)
    return df, stats


def clean_marketing_campaigns(df: pd.DataFrame, customers: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}
    df = df.drop_duplicates(subset=["campaign_id", "customer_id"])
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    df["sent_date"] = parse_date_column(df["sent_date"]).dt.date
    df["discount_offered"] = pd.to_numeric(df["discount_offered"], errors="coerce").fillna(0)

    df["opened"] = df["opened"].astype(str).str.lower().map(
        {"true": True, "false": False, "yes": True, "no": False}
    )
    df["clicked"] = df["clicked"].astype(str).str.lower().map(
        {"true": True, "false": False, "yes": True, "no": False}
    )
    df["converted"] = df["converted"].astype(str).str.lower().map(
        {"true": True, "false": False, "yes": True, "no": False}
    )

    df["opened"] = df["opened"].fillna(False)
    df["clicked"] = df["clicked"].fillna(False)
    df["converted"] = df["converted"].fillna(False)

    valid_customers = set(customers["customer_id"])
    df = df[df["customer_id"].isin(valid_customers)]

    stats["rows_after"] = len(df)
    return df, stats


def clean_web_activity(df: pd.DataFrame, customers: pd.DataFrame) -> Tuple[pd.DataFrame, Dict[str, int]]:
    stats = {"rows_before": len(df)}
    df = df.drop_duplicates(subset=["session_id"])
    stats["duplicates_removed"] = stats["rows_before"] - len(df)

    df["session_start"] = parse_date_column(df["session_start"])
    df["session_end"] = parse_date_column(df["session_end"])
    df["pages_viewed"] = pd.to_numeric(df["pages_viewed"], errors="coerce")
    df.loc[df["pages_viewed"] <= 0, "pages_viewed"] = np.nan

    df = df.dropna(subset=["session_id", "customer_id", "session_start", "pages_viewed"])

    valid_customers = set(customers["customer_id"])
    df = df[df["customer_id"].isin(valid_customers)]

    stats["rows_after"] = len(df)
    return df, stats


def log_stats(stats: Dict[str, Dict[str, int]]) -> None:
    lines = []
    for name, s in stats.items():
        line = (
            f"{name}: rows_before={s.get('rows_before', 0)}, "
            f"rows_after={s.get('rows_after', 0)}, "
            f"duplicates_removed={s.get('duplicates_removed', 0)}"
        )
        lines.append(line)
        print(line)

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main() -> None:
    ensure_directories()

    customers_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "customers.csv"))
    products_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "products.csv"))
    orders_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "orders.csv"))
    payments_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "payments.csv"))
    tickets_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "support_tickets.csv"))
    campaigns_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "marketing_campaigns.csv"))
    web_raw = pd.read_csv(os.path.join(DATA_RAW_DIR, "web_activity.csv"))

    stats_all: Dict[str, Dict[str, int]] = {}

    customers, stats_all["customers"] = clean_customers(customers_raw)
    products, stats_all["products"] = clean_products(products_raw)
    orders, stats_all["orders"] = clean_orders(orders_raw, customers, products)
    payments, stats_all["payments"] = clean_payments(payments_raw, orders)
    tickets, stats_all["support_tickets"] = clean_support_tickets(tickets_raw, customers)
    campaigns, stats_all["marketing_campaigns"] = clean_marketing_campaigns(campaigns_raw, customers)
    web, stats_all["web_activity"] = clean_web_activity(web_raw, customers)

    customers.to_csv(os.path.join(DATA_CLEAN_DIR, "customers_clean.csv"), index=False)
    products.to_csv(os.path.join(DATA_CLEAN_DIR, "products_clean.csv"), index=False)
    orders.to_csv(os.path.join(DATA_CLEAN_DIR, "orders_clean.csv"), index=False)
    payments.to_csv(os.path.join(DATA_CLEAN_DIR, "payments_clean.csv"), index=False)
    tickets.to_csv(os.path.join(DATA_CLEAN_DIR, "support_tickets_clean.csv"), index=False)
    campaigns.to_csv(os.path.join(DATA_CLEAN_DIR, "marketing_campaigns_clean.csv"), index=False)
    web.to_csv(os.path.join(DATA_CLEAN_DIR, "web_activity_clean.csv"), index=False)

    log_stats(stats_all)


if __name__ == "__main__":
    main()

