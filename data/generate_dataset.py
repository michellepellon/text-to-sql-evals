# ABOUTME: Deterministic generator for the bundled retail demo dataset (seeded, no network).
# ABOUTME: Rerunning this script reproduces data/*.csv byte-for-byte; goldens depend on that.
"""Generate the small synthetic retail dataset the golden set runs against.

Provenance: every row is produced here with random.Random(42). No real-world
data, no external downloads. If you change anything in this file, regenerate
the CSVs and re-verify the golden set (`t2s-evals verify`).

Usage: uv run python data/generate_dataset.py
"""

from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

SEED = 42
OUT_DIR = Path(__file__).parent

FIRST_NAMES = [
    "Ava", "Ben", "Carla", "Dev", "Elena", "Farid", "Grace", "Hugo", "Iris", "Jonas",
    "Kira", "Liam", "Mona", "Noel", "Omar", "Priya", "Quinn", "Rosa", "Sam", "Tara",
]
LAST_NAMES = [
    "Alvarez", "Brooks", "Chen", "Dorsey", "Ebert", "Flores", "Grant", "Hale", "Ito",
    "Jain", "Kim", "Lopez", "Meyer", "Ng", "Ortiz", "Patel", "Quist", "Reyes", "Sato", "Tran",
]
CITIES = [
    ("Houston", "TX"), ("Austin", "TX"), ("Denver", "CO"), ("Portland", "OR"),
    ("Chicago", "IL"), ("Atlanta", "GA"), ("Phoenix", "AZ"), ("Boston", "MA"),
]
CATEGORIES = {
    "Electronics": [("Wireless Mouse", 24.99), ("Mechanical Keyboard", 89.00), ("USB-C Hub", 39.50), ("Webcam", 54.25), ("Monitor Stand", 32.00)],
    "Kitchen": [("French Press", 28.00), ("Chef Knife", 62.75), ("Cutting Board", 19.99), ("Kettle", 44.10), ("Spice Rack", 21.40)],
    "Outdoors": [("Trail Backpack", 74.99), ("Camp Stove", 58.30), ("Water Filter", 36.80), ("Headlamp", 22.15), ("Sleeping Pad", 66.00)],
    "Office": [("Desk Lamp", 31.25), ("Notebook Set", 12.50), ("Standing Mat", 47.60), ("Pen Pack", 8.99), ("Paper Tray", 15.75)],
}
STATUSES = ["delivered", "shipped", "pending", "cancelled"]


def main() -> None:
    rng = random.Random(SEED)

    customers = []
    for cid in range(1, 51):
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        city, state = rng.choice(CITIES)
        signup = date(2024, 1, 1) + timedelta(days=rng.randrange(0, 500))
        customers.append([cid, name, city, state, signup.isoformat()])

    products = []
    pid = 1
    for category, items in CATEGORIES.items():
        for name, price in items:
            products.append([pid, name, category, f"{price:.2f}"])
            pid += 1

    orders = []
    order_items = []
    for oid in range(1, 301):
        cid = rng.randrange(1, 51)
        order_date = date(2024, 6, 1) + timedelta(days=rng.randrange(0, 420))
        status = rng.choices(STATUSES, weights=[60, 20, 12, 8])[0]
        orders.append([oid, cid, order_date.isoformat(), status])
        for product_id in rng.sample(range(1, pid), k=rng.randrange(1, 5)):
            quantity = rng.randrange(1, 4)
            unit_price = products[product_id - 1][3]
            order_items.append([oid, product_id, quantity, unit_price])

    tables = {
        "customers": (["customer_id", "name", "city", "state", "signup_date"], customers),
        "products": (["product_id", "name", "category", "price"], products),
        "orders": (["order_id", "customer_id", "order_date", "status"], orders),
        "order_items": (["order_id", "product_id", "quantity", "unit_price"], order_items),
    }
    for table, (header, rows) in tables.items():
        path = OUT_DIR / f"{table}.csv"
        with path.open("w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow(header)
            writer.writerows(rows)
        print(f"wrote {path.name}: {len(rows)} rows")


if __name__ == "__main__":
    main()
