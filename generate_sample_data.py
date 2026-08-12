"""
Generates a synthetic, intentionally-messy raw sales CSV so the pipeline
has realistic problems to clean: nulls, duplicate rows, inconsistent casing,
mixed date formats, and stray whitespace.

Run: python scripts/generate_sample_data.py
"""
import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

OUTPUT_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "sales_data.csv"

PRODUCTS = [
    ("P001", "Wireless Mouse", "Electronics", 799.0),
    ("P002", "Mechanical Keyboard", "Electronics", 2499.0),
    ("P003", "Notebook", "Stationery", 60.0),
    ("P004", "Desk Lamp", "Home", 899.0),
    ("P005", "Water Bottle", "Home", 349.0),
    ("P006", "Backpack", "Accessories", 1599.0),
    ("P007", "Ballpoint Pen (Pack of 10)", "Stationery", 120.0),
    ("P008", "USB-C Cable", "Electronics", 299.0),
]

REGIONS = ["North", "South", "East", "West", "north", "SOUTH", " East "]
DATE_FORMATS = ["%Y-%m-%d", "%d/%m/%Y", "%m-%d-%Y"]

CUSTOMER_IDS = [f"C{100 + i}" for i in range(60)]


def random_date():
    start = datetime(2024, 1, 1)
    delta_days = random.randint(0, 540)
    d = start + timedelta(days=delta_days)
    fmt = random.choice(DATE_FORMATS)
    return d.strftime(fmt)


def build_rows(n=1200):
    rows = []
    for i in range(1, n + 1):
        pid, name, category, unit_price = random.choice(PRODUCTS)
        qty = random.choice([1, 1, 1, 2, 2, 3, 5, 10])

        # inject occasional missing / dirty values on purpose
        region = random.choice(REGIONS)
        customer_id = random.choice(CUSTOMER_IDS) if random.random() > 0.02 else ""
        unit_price_val = unit_price if random.random() > 0.03 else ""
        qty_val = qty if random.random() > 0.02 else None

        rows.append({
            "order_id": f"ORD{10000 + i}",
            "order_date": random_date(),
            "customer_id": customer_id,
            "product_id": pid,
            "product_name": name,
            "category": category,
            "region": region,
            "quantity": qty_val,
            "unit_price": unit_price_val,
        })

    # inject exact duplicate rows (common real-world issue)
    for _ in range(15):
        rows.append(random.choice(rows[:n]).copy())

    random.shuffle(rows)
    return rows


def main():
    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    rows = build_rows()
    fieldnames = list(rows[0].keys())

    with open(OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"Generated {len(rows)} rows -> {OUTPUT_PATH}")


if __name__ == "__main__":
    main()
