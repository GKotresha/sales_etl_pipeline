"""
Unit tests for the transform stage. Run with:
    pytest -v
"""
import pandas as pd
import pytest

from src.transform import build_dim_product, clean_sales_data, _parse_date, _clean_region


def make_raw_df(rows):
    columns = ["order_id", "order_date", "customer_id", "product_id",
               "product_name", "category", "region", "quantity", "unit_price"]
    return pd.DataFrame(rows, columns=columns)


def test_parse_date_multiple_formats():
    assert _parse_date("2024-05-01").isoformat() == "2024-05-01"
    assert _parse_date("01/05/2024").isoformat() == "2024-05-01"
    assert _parse_date("05-01-2024").isoformat() == "2024-05-01"
    assert _parse_date("not-a-date") is None
    assert _parse_date("") is None


def test_clean_region_normalizes_case_and_whitespace():
    assert _clean_region(" north ") == "North"
    assert _clean_region("SOUTH") == "South"
    assert _clean_region("") == "Unknown"
    assert _clean_region(None) == "Unknown"


def test_valid_row_passes_through():
    df = make_raw_df([
        ["ORD1", "2024-01-01", "C100", "P001", "Mouse", "Electronics", "North", "2", "799.0"],
    ])
    clean_df, rejects_df = clean_sales_data(df)
    assert len(clean_df) == 1
    assert len(rejects_df) == 0
    assert clean_df.loc[0, "total_amount"] == 1598.0


def test_missing_required_field_is_rejected():
    df = make_raw_df([
        ["ORD1", "2024-01-01", "", "P001", "Mouse", "Electronics", "North", "2", "799.0"],
    ])
    clean_df, rejects_df = clean_sales_data(df)
    assert len(clean_df) == 0
    assert len(rejects_df) == 1
    assert "missing customer_id" in rejects_df.loc[0, "reject_reason"]


def test_duplicate_rows_are_dropped():
    row = ["ORD1", "2024-01-01", "C100", "P001", "Mouse", "Electronics", "North", "2", "799.0"]
    df = make_raw_df([row, row, row])
    clean_df, _ = clean_sales_data(df)
    assert len(clean_df) == 1


def test_negative_quantity_is_rejected():
    df = make_raw_df([
        ["ORD1", "2024-01-01", "C100", "P001", "Mouse", "Electronics", "North", "-2", "799.0"],
    ])
    clean_df, rejects_df = clean_sales_data(df)
    assert len(clean_df) == 0
    assert len(rejects_df) == 1


def test_unparseable_date_is_rejected():
    df = make_raw_df([
        ["ORD1", "not-a-date", "C100", "P001", "Mouse", "Electronics", "North", "2", "799.0"],
    ])
    clean_df, rejects_df = clean_sales_data(df)
    assert len(clean_df) == 0
    assert len(rejects_df) == 1


def test_build_dim_product_deduplicates():
    df = make_raw_df([
        ["ORD1", "2024-01-01", "C100", "P001", "Mouse", "Electronics", "North", "2", "799.0"],
        ["ORD2", "2024-01-02", "C101", "P001", "Mouse", "Electronics", "South", "1", "799.0"],
    ])
    clean_df, _ = clean_sales_data(df)
    dim = build_dim_product(clean_df)
    assert len(dim) == 1
    assert dim.loc[0, "product_id"] == "P001"
