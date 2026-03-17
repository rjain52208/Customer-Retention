import os
from typing import Dict

import pandas as pd


BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA_RAW_DIR = os.path.join(BASE_DIR, "data", "raw")
DATA_CLEAN_DIR = os.path.join(BASE_DIR, "data", "cleaned")
LOG_PATH = os.path.join(DATA_CLEAN_DIR, "validation_summary.log")


def validate_row_counts(raw: pd.DataFrame, clean: pd.DataFrame, name: str) -> str:
    diff = len(raw) - len(clean)
    return (
        f"{name}: raw={len(raw):,}, clean={len(clean):,}, "
        f"removed={diff:,}, removed_pct={diff / max(len(raw), 1):.2%}"
    )


def validate_nulls(df: pd.DataFrame, name: str) -> str:
    null_pct = (df.isna().sum() / len(df)).sort_values(ascending=False)
    top = null_pct.head(5)
    parts = [f"{col}={pct:.2%}" for col, pct in top.items()]
    return f"{name} nulls (top5): " + ", ".join(parts)


def main() -> None:
    os.makedirs(DATA_CLEAN_DIR, exist_ok=True)

    messages: Dict[str, str] = {}

    for name in [
        "customers",
        "products",
        "orders",
        "payments",
        "support_tickets",
        "marketing_campaigns",
        "web_activity",
    ]:
        raw_path = os.path.join(DATA_RAW_DIR, f"{name}.csv")
        clean_path = os.path.join(DATA_CLEAN_DIR, f"{name}_clean.csv")

        raw_df = pd.read_csv(raw_path)
        clean_df = pd.read_csv(clean_path)

        msg_counts = validate_row_counts(raw_df, clean_df, name)
        msg_nulls = validate_nulls(clean_df, name)

        print(msg_counts)
        print(msg_nulls)

        messages[f"{name}_counts"] = msg_counts
        messages[f"{name}_nulls"] = msg_nulls

    with open(LOG_PATH, "w", encoding="utf-8") as f:
        for m in messages.values():
            f.write(m + "\n")


if __name__ == "__main__":
    main()

