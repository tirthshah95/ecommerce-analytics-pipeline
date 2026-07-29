"""
generate_data.py

Generates synthetic e-commerce data for the ADF + dbt portfolio project.
Produces 4 related CSV files with realistic foreign-key relationships:

    customers.csv    -> customer_id (PK)
    products.csv      -> product_id (PK)
    orders.csv         -> order_id (PK), customer_id (FK -> customers)
    order_items.csv  -> order_item_id (PK), order_id (FK -> orders), product_id (FK -> products)

Run:
    python generate_data.py

Output lands in: ./output/
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

from faker import Faker

fake = Faker("en_IN")
Faker.seed(42)
random.seed(42)

# ---------------------------------------------------------------------------
# Config — tweak these to change the size/shape of your dataset
# ---------------------------------------------------------------------------
NUM_CUSTOMERS = 50
NUM_PRODUCTS = 30
NUM_ORDERS = 200
MAX_ITEMS_PER_ORDER = 4
DAYS_BACK = 180  # orders span the last ~6 months

OUTPUT_DIR = Path(__file__).parent / "output"

PRODUCT_CATEGORIES = [
    "Electronics", "Clothing", "Home & Kitchen", "Books",
    "Sports & Outdoors", "Beauty", "Toys & Games", "Grocery",
]

ORDER_STATUSES = ["pending", "shipped", "delivered", "cancelled"]
# weight delivered/shipped higher so the data looks realistic
ORDER_STATUS_WEIGHTS = [0.10, 0.20, 0.60, 0.10]

PAYMENT_METHODS = ["credit_card", "debit_card", "upi", "net_banking", "cod"]


def generate_customers(n):
    customers = []
    for i in range(1, n + 1):
        signup_date = fake.date_between(start_date=f"-{DAYS_BACK + 100}d", end_date=f"-{DAYS_BACK}d")
        customers.append({
            "customer_id": i,
            "first_name": fake.first_name(),
            "last_name": fake.last_name(),
            "email": fake.unique.email(),
            "city": fake.city(),
            "state": fake.state(),
            "country": "India",
            "signup_date": signup_date.isoformat(),
        })
    return customers


def generate_products(n):
    products = []
    for i in range(1, n + 1):
        category = random.choice(PRODUCT_CATEGORIES)
        products.append({
            "product_id": i,
            "product_name": fake.unique.catch_phrase(),
            "category": category,
            "unit_price": round(random.uniform(5, 500), 2),
            "cost_price": None,  # filled in below, always < unit_price
        })
    # backfill cost_price as a margin below unit_price (realistic COGS)
    for p in products:
        margin = random.uniform(0.35, 0.65)  # cost is 35-65% of price
        p["cost_price"] = round(p["unit_price"] * margin, 2)
    return products


def generate_orders(n, customer_ids):
    orders = []
    now = datetime.now()
    for i in range(1, n + 1):
        order_date = now - timedelta(
            days=random.randint(0, DAYS_BACK),
            hours=random.randint(0, 23),
            minutes=random.randint(0, 59),
        )
        status = random.choices(ORDER_STATUSES, weights=ORDER_STATUS_WEIGHTS, k=1)[0]
        orders.append({
            "order_id": i,
            "customer_id": random.choice(customer_ids),
            "order_date": order_date.strftime("%Y-%m-%d %H:%M:%S"),
            "status": status,
            "payment_method": random.choice(PAYMENT_METHODS),
        })
    return orders


def generate_order_items(orders, products):
    order_items = []
    item_id = 1
    for order in orders:
        num_items = random.randint(1, MAX_ITEMS_PER_ORDER)
        chosen_products = random.sample(products, k=min(num_items, len(products)))
        for product in chosen_products:
            quantity = random.randint(1, 3)
            order_items.append({
                "order_item_id": item_id,
                "order_id": order["order_id"],
                "product_id": product["product_id"],
                "quantity": quantity,
                "unit_price": product["unit_price"],  # price at time of order
            })
            item_id += 1
    return order_items


def write_csv(filename, rows, fieldnames):
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    path = OUTPUT_DIR / filename
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  wrote {len(rows):>5} rows -> {path}")


def main():
    print("Generating synthetic e-commerce data...\n")

    customers = generate_customers(NUM_CUSTOMERS)
    products = generate_products(NUM_PRODUCTS)
    orders = generate_orders(NUM_ORDERS, [c["customer_id"] for c in customers])
    order_items = generate_order_items(orders, products)

    write_csv("customers.csv", customers,
              ["customer_id", "first_name", "last_name", "email", "city", "state", "country", "signup_date"])
    write_csv("products.csv", products,
              ["product_id", "product_name", "category", "unit_price", "cost_price"])
    write_csv("orders.csv", orders,
              ["order_id", "customer_id", "order_date", "status", "payment_method"])
    write_csv("order_items.csv", order_items,
              ["order_item_id", "order_id", "product_id", "quantity", "unit_price"])

    print("\nDone. Files are in:", OUTPUT_DIR.resolve())


if __name__ == "__main__":
    main()
