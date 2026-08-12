"""
Transform stage: cleans, validates, and reshapes raw data into
analytics-ready fact/dimension tables.

Design choice: instead of silently dropping bad rows, invalid records are
split off into a separate "rejects" DataFrame with a reason column. This is
a common real-world DE pattern (dead-letter queue equivalent) — nothing
disappears without a trace.
"""
from datetime import datetime

import numpy as np
import pandas as pd

from src import config
from src.logger import get_logger

logger = get_logger(__name__)


def _parse_date(value: str):
    """Try multiple known date formats; return None if all fail."""
    if not isinstance(value, str) or not value.strip():
        return None
    for fmt in ("%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"):
        try:
            return datetime.strptime(value.strip(), fmt).date()
        except ValueError:
            continue
    return None


def _clean_region(value: str):
    if not isinstance(value, str) or not value.strip():
        return "Unknown"
    return value.strip().title()


def clean_sales_data(raw_df: pd.DataFrame):
    """
    Returns (clean_df, rejects_df).
    """
    logger.info("Starting transformation")
    df = raw_df.copy()

    # Normalize whitespace on all string columns
    str_cols = df.select_dtypes(include="object").columns
    df[str_cols] = df[str_cols].apply(lambda s: s.str.strip())

    # Deduplicate exact duplicate rows
    before = len(df)
    df = df.drop_duplicates()
    logger.info(f"Dropped {before - len(df)} exact duplicate rows")

    # Type coercion, done explicitly so failures are visible
    df["quantity_num"] = pd.to_numeric(df["quantity"], errors="coerce")
    df["unit_price_num"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["order_date_parsed"] = df["order_date"].apply(_parse_date)
    df["region_clean"] = df["region"].apply(_clean_region)

    # Row is only valid if all required fields survived coercion
    required_ok = (
        df["order_id"].notna() & (df["order_id"] != "")
        & df["product_id"].notna() & (df["product_id"] != "")
        & df["customer_id"].notna() & (df["customer_id"] != "")
        & df["quantity_num"].notna()
        & df["unit_price_num"].notna()
        & df["order_date_parsed"].notna()
    )

    clean_df = df[required_ok].copy()
    rejects_df = df[~required_ok].copy()

    def reject_reason(row):
        reasons = []
        if not row["order_id"] or pd.isna(row["order_id"]):
            reasons.append("missing order_id")
        if not row["customer_id"] or pd.isna(row["customer_id"]):
            reasons.append("missing customer_id")
        if pd.isna(row["quantity_num"]):
            reasons.append("invalid quantity")
        if pd.isna(row["unit_price_num"]):
            reasons.append("invalid unit_price")
        if pd.isna(row["order_date_parsed"]):
            reasons.append("unparseable order_date")
        return "; ".join(reasons) if reasons else "unknown"

    if not rejects_df.empty:
        rejects_df["reject_reason"] = rejects_df.apply(reject_reason, axis=1)

    # Business-rule filters: negative or zero quantity/price make no sense
    bad_values = (clean_df["quantity_num"] <= 0) | (clean_df["unit_price_num"] < 0)
    if bad_values.any():
        extra_rejects = clean_df[bad_values].copy()
        extra_rejects["reject_reason"] = "non-positive quantity or negative price"
        rejects_df = pd.concat([rejects_df, extra_rejects], ignore_index=True)
        clean_df = clean_df[~bad_values]

    # Final shaping
    clean_df["quantity"] = clean_df["quantity_num"].astype(int)
    clean_df["unit_price"] = clean_df["unit_price_num"].astype(float)
    clean_df["order_date"] = clean_df["order_date_parsed"].astype(str)
    clean_df["region"] = clean_df["region_clean"]
    clean_df["total_amount"] = (clean_df["quantity"] * clean_df["unit_price"]).round(2)

    clean_df = clean_df[[
        "order_id", "order_date", "customer_id", "product_id",
        "product_name", "category", "region", "quantity",
        "unit_price", "total_amount",
    ]].reset_index(drop=True)

    logger.info(f"Transformation complete: {len(clean_df)} clean rows, {len(rejects_df)} rejected rows")
    return clean_df, rejects_df


def build_dim_product(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Small star-schema style dimension table, deduped from the fact rows."""
    dim = (
        clean_df[["product_id", "product_name", "category"]]
        .drop_duplicates(subset="product_id")
        .sort_values("product_id")
        .reset_index(drop=True)
    )
    return dim


def build_daily_summary(clean_df: pd.DataFrame) -> pd.DataFrame:
    """Aggregate table: useful for a quick sanity-check / dashboard query."""
    summary = (
        clean_df.groupby(["order_date", "region"], as_index=False)
        .agg(orders=("order_id", "nunique"), revenue=("total_amount", "sum"))
        .sort_values(["order_date", "region"])
        .reset_index(drop=True)
    )
    return summary
