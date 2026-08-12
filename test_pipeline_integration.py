"""
End-to-end integration test: runs the full pipeline against a small
temp CSV and asserts on the resulting SQLite warehouse.
"""
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src import config
from src.pipeline import run_pipeline


@pytest.fixture
def tmp_source_csv(tmp_path, monkeypatch):
    csv_path = tmp_path / "mini_sales.csv"
    df = pd.DataFrame([
        {"order_id": "ORD1", "order_date": "2024-01-01", "customer_id": "C1",
         "product_id": "P001", "product_name": "Mouse", "category": "Electronics",
         "region": "north", "quantity": "2", "unit_price": "500"},
        {"order_id": "ORD2", "order_date": "2024-01-02", "customer_id": "",
         "product_id": "P002", "product_name": "Keyboard", "category": "Electronics",
         "region": "South", "quantity": "1", "unit_price": "1200"},  # missing customer -> reject
    ])
    df.to_csv(csv_path, index=False)

    # redirect warehouse + processed dir into tmp_path so the test doesn't
    # touch the real project data
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "warehouse.db")
    monkeypatch.setattr(config, "PROCESSED_DATA_DIR", tmp_path / "processed")

    return csv_path


def test_full_pipeline_run(tmp_source_csv):
    summary = run_pipeline(tmp_source_csv)

    assert summary["raw_rows"] == 2
    assert summary["clean_rows"] == 1
    assert summary["rejected_rows"] == 1

    conn = sqlite3.connect(config.DB_PATH)
    fact_count = conn.execute(f"SELECT COUNT(*) FROM {config.FACT_TABLE}").fetchone()[0]
    reject_count = conn.execute(f"SELECT COUNT(*) FROM {config.REJECTS_TABLE}").fetchone()[0]
    conn.close()

    assert fact_count == 1
    assert reject_count == 1
    assert (config.PROCESSED_DATA_DIR / "fact_sales.csv").exists()
