"""
Load stage: writes clean data into a SQLite "warehouse" and also drops
CSV copies into data/processed/ for easy inspection.

SQLite is used here purely so the whole project runs with zero external
services. Swapping this for Postgres/Snowflake/BigQuery only requires
changing the connection string and the `to_sql` engine — the rest of the
pipeline is unaffected. That boundary is the point.
"""
import sqlite3

import pandas as pd

from src import config
from src.logger import get_logger

logger = get_logger(__name__)


def get_connection() -> sqlite3.Connection:
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    return sqlite3.connect(config.DB_PATH)


def load_to_warehouse(clean_df: pd.DataFrame, dim_product_df: pd.DataFrame,
                       rejects_df: pd.DataFrame) -> None:
    logger.info(f"Loading data into warehouse at {config.DB_PATH}")
    conn = get_connection()
    try:
        clean_df.to_sql(config.FACT_TABLE, conn, if_exists="replace", index=False)
        dim_product_df.to_sql(config.DIM_PRODUCT_TABLE, conn, if_exists="replace", index=False)
        rejects_df.to_sql(config.REJECTS_TABLE, conn, if_exists="replace", index=False)

        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_fact_order_date ON {config.FACT_TABLE}(order_date)")
        conn.execute(f"CREATE INDEX IF NOT EXISTS idx_fact_product ON {config.FACT_TABLE}(product_id)")
        conn.commit()
        logger.info(
            f"Loaded {len(clean_df)} rows into {config.FACT_TABLE}, "
            f"{len(dim_product_df)} into {config.DIM_PRODUCT_TABLE}, "
            f"{len(rejects_df)} into {config.REJECTS_TABLE}"
        )
    finally:
        conn.close()


def export_processed_csvs(clean_df: pd.DataFrame, dim_product_df: pd.DataFrame,
                           daily_summary_df: pd.DataFrame, rejects_df: pd.DataFrame) -> None:
    config.PROCESSED_DATA_DIR.mkdir(parents=True, exist_ok=True)

    clean_df.to_csv(config.PROCESSED_DATA_DIR / "fact_sales.csv", index=False)
    dim_product_df.to_csv(config.PROCESSED_DATA_DIR / "dim_product.csv", index=False)
    daily_summary_df.to_csv(config.PROCESSED_DATA_DIR / "daily_summary.csv", index=False)
    rejects_df.to_csv(config.PROCESSED_DATA_DIR / "rejected_records.csv", index=False)

    logger.info(f"Exported processed CSVs to {config.PROCESSED_DATA_DIR}")
