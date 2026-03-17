import os
import random
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
from faker import Faker


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW_DIR = os.path.join(BASE_DIR, "data", "raw")

fake = Faker()
Faker.seed(42)
np.random.seed(42)
random.seed(42)


def ensure_directories() -> None:
    os.makedirs(DATA_RAW_DIR, exist_ok=True)


def generate_customers(n_customers: int = 10000) -> pd.DataFrame:
    regions = ["North", "South", "East", "West"]
    channels = ["Organic", "Paid Search", "Paid Social", "Referral", "Email"]
    subscription_statuses = ["active", "paused", "cancelled", "none"]

    records = []
    start_date = datetime.today() - timedelta(days=730)

    for i in range(1, n_customers + 1):
        customer_id = f"C{i:05d}"
        signup_offset = np.random.randint(0, 720)
        signup_date = (start_date + timedelta(days=int(signup_offset))).date()

        subscription_status = np.random.choice(
            subscription_statuses, p=[0.35, 0.05, 0.25, 0.35]
        )
        is_subscribed = subscription_status in {"active", "paused"}

        records.append(
            {
                "customer_id": customer_id,
                "first_name": fake.first_name(),
                "last_name": fake.last_name(),
                "email": fake.email(),
                "signup_date": signup_date.strftime("%Y-%m-%d")
                if np.random.rand() > 0.02
                else signup_date.strftime("%d/%m/%Y"),
                "region": np.random.choice(regions),
                "acquisition_channel": np.random.choice(channels),
                "subscription_status": subscription_status,
                "is_subscribed": str(is_subscribed),
                "status": np.random.choice(["active", "inactive", "prospect"]),
            }
        )

    df = pd.DataFrame(records)

    # Inject duplicates and nulls
    duplicates = df.sample(frac=0.02, random_state=42)
    df_with_dupes = pd.concat([df, duplicates], ignore_index=True)

    for col in ["email", "region"]:
        idx = df_with_dupes.sample(frac=0.01, random_state=42).index
        df_with_dupes.loc[idx, col] = None

    return df_with_dupes


def generate_products(n_products: int = 200) -> pd.DataFrame:
    categories = ["Home", "Electronics", "Beauty", "Grocery", "Lifestyle"]
    records = []
    for i in range(1, n_products + 1):
        product_id = f"P{i:04d}"
        category = np.random.choice(categories)
        base_price = {
            "Home": 40,
            "Electronics": 120,
            "Beauty": 25,
            "Grocery": 15,
            "Lifestyle": 35,
        }[category]
        unit_price = max(
            5, np.random.normal(loc=base_price, scale=base_price * 0.2)
        )
        records.append(
            {
                "product_id": product_id,
                "product_name": f"{category} Product {i}",
                "category": category,
                "unit_price": round(unit_price, 2),
            }
        )

    df = pd.DataFrame(records)

    # Add some inconsistent prices and nulls
    idx_neg = df.sample(frac=0.01, random_state=42).index
    df.loc[idx_neg, "unit_price"] = -df.loc[idx_neg, "unit_price"]

    idx_null = df.sample(frac=0.01, random_state=10).index
    df.loc[idx_null, "unit_price"] = None

    return df


def generate_orders(
    customers: pd.DataFrame, products: pd.DataFrame, n_orders: int = 120000
) -> pd.DataFrame:
    records = []
    start_date = datetime.today() - timedelta(days=730)

    customer_ids = customers["customer_id"].unique().tolist()
    product_ids = products["product_id"].unique().tolist()

    for i in range(1, n_orders + 1):
        order_id = f"O{i:06d}"
        customer_id = np.random.choice(customer_ids)
        product_id = np.random.choice(product_ids)

        order_date = start_date + timedelta(days=int(np.random.randint(0, 730)))
        quantity = np.random.poisson(lam=2) + 1

        if np.random.rand() < 0.01:
            quantity = -abs(quantity)

        unit_price = products.loc[
            products["product_id"] == product_id, "unit_price"
        ].values[0]

        status = np.random.choice(
            ["completed", "cancelled", "refunded", "pending"],
            p=[0.8, 0.05, 0.05, 0.1],
        )

        records.append(
            {
                "order_id": order_id,
                "customer_id": customer_id,
                "order_date": order_date.strftime("%Y-%m-%d %H:%M:%S")
                if np.random.rand() > 0.02
                else order_date.strftime("%d/%m/%Y %H:%M"),
                "product_id": product_id,
                "quantity": quantity,
                "unit_price": unit_price,
                "order_status": status,
                "acquisition_channel": np.random.choice(
                    ["Organic", "Paid Search", "Paid Social", "Referral", "Email"]
                ),
                "created_at": order_date.strftime("%Y-%m-%d %H:%M:%S"),
            }
        )

    df = pd.DataFrame(records)

    # Introduce orphan foreign keys and nulls
    idx_orphan = df.sample(frac=0.01, random_state=42).index
    df.loc[idx_orphan, "customer_id"] = "C99999"

    idx_null = df.sample(frac=0.01, random_state=11).index
    df.loc[idx_null, "product_id"] = None

    # Duplicate some rows
    duplicates = df.sample(frac=0.02, random_state=12)
    df = pd.concat([df, duplicates], ignore_index=True)

    return df


def generate_payments(orders: pd.DataFrame) -> pd.DataFrame:
    methods = ["card", "paypal", "bank_transfer"]
    records = []

    for _, row in orders.iterrows():
        order_id = row["order_id"]
        order_date_str = row["order_date"]
        try:
            if "/" in order_date_str:
                order_date = datetime.strptime(order_date_str, "%d/%m/%Y %H:%M")
            else:
                order_date = datetime.strptime(order_date_str, "%Y-%m-%d %H:%M:%S")
        except Exception:
            order_date = datetime.today()

        payment_date = order_date + timedelta(days=int(np.random.randint(0, 5)))
        amount = float(row["quantity"]) * float(row["unit_price"])
        if np.random.rand() < 0.01:
            amount = -abs(amount)

        records.append(
            {
                "payment_id": f"PMT-{order_id}",
                "order_id": order_id,
                "payment_date": payment_date.strftime("%Y-%m-%d %H:%M:%S"),
                "payment_method": np.random.choice(methods),
                "amount": round(amount, 2),
                "payment_status": np.random.choice(
                    ["paid", "refunded", "failed"], p=[0.9, 0.05, 0.05]
                ),
            }
        )

    df = pd.DataFrame(records)

    # Orphan order IDs
    idx_orphan = df.sample(frac=0.01, random_state=42).index
    df.loc[idx_orphan, "order_id"] = "O999999"

    return df


def generate_support_tickets(customers: pd.DataFrame) -> pd.DataFrame:
    records = []
    categories = ["shipping", "product", "billing", "subscription", "other"]

    for _, row in customers.iterrows():
        if np.random.rand() < 0.3:
            n_tickets = np.random.randint(1, 4)
            for i in range(n_tickets):
                created_at = datetime.today() - timedelta(
                    days=int(np.random.randint(0, 365))
                )
                resolved_at = created_at + timedelta(
                    days=int(np.random.randint(0, 14))
                )
                records.append(
                    {
                        "ticket_id": f"T-{row['customer_id']}-{i}",
                        "customer_id": row["customer_id"],
                        "created_at": created_at.strftime("%Y-%m-%d %H:%M:%S"),
                        "resolved_at": resolved_at.strftime(
                            "%Y-%m-%d %H:%M:%S"
                        ),
                        "status": np.random.choice(
                            ["open", "closed", "pending"], p=[0.1, 0.8, 0.1]
                        ),
                        "category": np.random.choice(categories),
                        "satisfaction_score": round(
                            np.clip(np.random.normal(4, 1), 1, 5), 1
                        ),
                    }
                )

    df = pd.DataFrame(records)

    # Missing satisfaction scores
    if not df.empty:
        idx_null = df.sample(frac=0.05, random_state=42).index
        df.loc[idx_null, "satisfaction_score"] = None

    return df


def generate_marketing_campaigns(customers: pd.DataFrame) -> pd.DataFrame:
    records = []
    channels = ["Email", "Push", "SMS"]
    campaigns = ["Welcome", "Winback", "Sale", "Subscription Upsell"]

    for _, row in customers.iterrows():
        n_campaigns = np.random.randint(1, 5)
        for i in range(n_campaigns):
            sent_date = datetime.today() - timedelta(
                days=int(np.random.randint(0, 365))
            )
            opened = np.random.rand() < 0.45
            clicked = opened and np.random.rand() < 0.35
            converted = clicked and np.random.rand() < 0.3
            discount = np.random.choice([0, 5, 10, 15, 20])
            records.append(
                {
                    "campaign_id": f"CMP-{i}",
                    "customer_id": row["customer_id"],
                    "channel": np.random.choice(channels),
                    "campaign_name": np.random.choice(campaigns),
                    "sent_date": sent_date.strftime("%Y-%m-%d"),
                    "opened": str(opened),
                    "clicked": str(clicked),
                    "converted": str(converted),
                    "discount_offered": discount,
                }
            )

    df = pd.DataFrame(records)

    # Inconsistent booleans
    idx = df.sample(frac=0.05, random_state=42).index
    df.loc[idx, "opened"] = "YES"

    return df


def generate_web_activity(customers: pd.DataFrame) -> pd.DataFrame:
    records = []
    devices = ["desktop", "mobile", "tablet"]

    for _, row in customers.iterrows():
        n_sessions = np.random.randint(1, 20)
        for i in range(n_sessions):
            session_start = datetime.today() - timedelta(
                days=int(np.random.randint(0, 365))
            )
            session_end = session_start + timedelta(
                minutes=int(np.random.randint(1, 90))
            )
            pages = max(1, int(np.random.normal(6, 3)))
            records.append(
                {
                    "session_id": f"S-{row['customer_id']}-{i}",
                    "customer_id": row["customer_id"],
                    "session_start": session_start.strftime("%Y-%m-%d %H:%M:%S"),
                    "session_end": session_end.strftime("%Y-%m-%d %H:%M:%S"),
                    "device_type": np.random.choice(devices),
                    "pages_viewed": pages,
                    "source": np.random.choice(
                        ["Organic", "Paid Search", "Paid Social", "Referral", "Email"]
                    ),
                    "medium": np.random.choice(["cpc", "email", "social", "direct"]),
                }
            )

    df = pd.DataFrame(records)

    # Negative pages and nulls
    idx_neg = df.sample(frac=0.01, random_state=42).index
    df.loc[idx_neg, "pages_viewed"] = -abs(df.loc[idx_neg, "pages_viewed"])

    idx_null = df.sample(frac=0.01, random_state=12).index
    df.loc[idx_null, "customer_id"] = None

    return df


def main() -> None:
    ensure_directories()

    print("Generating customers...")
    customers = generate_customers()
    print(f"Generated customers (with issues): {len(customers):,}")

    print("Generating products...")
    products = generate_products()
    print(f"Generated products: {len(products):,}")

    print("Generating orders...")
    orders = generate_orders(customers, products)
    print(f"Generated orders (with duplicates): {len(orders):,}")

    print("Generating payments...")
    payments = generate_payments(orders)
    print(f"Generated payments: {len(payments):,}")

    print("Generating support tickets...")
    tickets = generate_support_tickets(customers)
    print(f"Generated tickets: {len(tickets):,}")

    print("Generating marketing campaigns...")
    campaigns = generate_marketing_campaigns(customers)
    print(f"Generated campaigns: {len(campaigns):,}")

    print("Generating web activity...")
    web = generate_web_activity(customers)
    print(f"Generated web sessions: {len(web):,}")

    customers.to_csv(os.path.join(DATA_RAW_DIR, "customers.csv"), index=False)
    products.to_csv(os.path.join(DATA_RAW_DIR, "products.csv"), index=False)
    orders.to_csv(os.path.join(DATA_RAW_DIR, "orders.csv"), index=False)
    payments.to_csv(os.path.join(DATA_RAW_DIR, "payments.csv"), index=False)
    tickets.to_csv(os.path.join(DATA_RAW_DIR, "support_tickets.csv"), index=False)
    campaigns.to_csv(
        os.path.join(DATA_RAW_DIR, "marketing_campaigns.csv"), index=False
    )
    web.to_csv(os.path.join(DATA_RAW_DIR, "web_activity.csv"), index=False)

    print("Raw data written to data/raw/")


if __name__ == "__main__":
    main()

