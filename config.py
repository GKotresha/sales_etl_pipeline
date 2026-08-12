"""
Central configuration for the pipeline. In a real production system these
values would come from environment variables / a .env file / a secrets
manager rather than being hardcoded — kept simple here on purpose.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

# --- Paths -------------------------------------------------------------
RAW_DATA_PATH = Path(os.getenv("RAW_DATA_PATH", BASE_DIR / "data" / "raw" / "sales_data.csv"))
PROCESSED_DATA_DIR = Path(os.getenv("PROCESSED_DATA_DIR", BASE_DIR / "data" / "processed"))
LOG_DIR = Path(os.getenv("LOG_DIR", BASE_DIR / "logs"))

# --- Database ------------------------------------------------------------
DB_PATH = Path(os.getenv("DB_PATH", BASE_DIR / "data" / "warehouse.db"))
FACT_TABLE = "fact_sales"
DIM_PRODUCT_TABLE = "dim_product"
REJECTS_TABLE = "rejected_records"

# --- Pipeline behaviour --------------------------------------------------
# Rows missing these fields cannot be salvaged and are routed to the
# rejects table instead of silently dropped.
REQUIRED_FIELDS = ["order_id", "product_id", "quantity", "unit_price"]

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
