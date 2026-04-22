"""
Step 1 – Generate Raw Sales Data (simulates Kaggle / source ingestion)
Produces: data/raw/orders.csv, customers.csv, products.csv
Run: python scripts/ingestion/generate_raw_data.py
"""

import csv
import random
import os
from datetime import datetime, timedelta

random.seed(42)
BASE_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")
os.makedirs(BASE_DIR, exist_ok=True)

# ── helpers ──────────────────────────────────────────────────────────────────
REGIONS    = ["North", "South", "East", "West", "Central"]
CATEGORIES = ["Electronics", "Clothing", "Home & Garden", "Sports", "Books", "Food & Beverage"]
STATUSES   = ["Completed", "Completed", "Completed", "Returned", "Cancelled"]   # weighted

PRODUCTS = [
    (1,  "Laptop Pro 15",       "Electronics",      1200.00),
    (2,  "Wireless Headphones", "Electronics",       150.00),
    (3,  "Running Shoes",       "Sports",             89.99),
    (4,  "Python Cookbook",     "Books",              45.00),
    (5,  "Smart Watch",         "Electronics",       299.99),
    (6,  "Yoga Mat",            "Sports",             35.00),
    (7,  "Coffee Maker",        "Home & Garden",     120.00),
    (8,  "Winter Jacket",       "Clothing",          180.00),
    (9,  "Protein Powder",      "Food & Beverage",    55.00),
    (10, "Desk Lamp",           "Home & Garden",      45.00),
    (11, "Gaming Mouse",        "Electronics",        79.99),
    (12, "Novel: The Alchemist","Books",              15.00),
    (13, "Blender",             "Home & Garden",      89.00),
    (14, "Hiking Boots",        "Sports",            140.00),
    (15, "Polo T-Shirt",        "Clothing",           40.00),
]

CITIES = {
    "North":   ["Delhi", "Chandigarh", "Amritsar", "Jaipur"],
    "South":   ["Bangalore", "Chennai", "Hyderabad", "Kochi"],
    "East":    ["Kolkata", "Bhubaneswar", "Patna", "Guwahati"],
    "West":    ["Mumbai", "Pune", "Ahmedabad", "Surat"],
    "Central": ["Nagpur", "Bhopal", "Indore", "Raipur"],
}


def random_date(start_year=2022, end_year=2024):
    start = datetime(start_year, 1, 1)
    end   = datetime(end_year, 12, 31)
    return start + timedelta(days=random.randint(0, (end - start).days))


# ── 1. customers.csv ─────────────────────────────────────────────────────────
NUM_CUSTOMERS = 500
customers = []
first_names = ["Aarav","Priya","Rahul","Sneha","Vikram","Ananya","Ravi","Pooja",
               "Arjun","Neha","Siddharth","Kavya","Amit","Divya","Karan"]
last_names  = ["Sharma","Patel","Singh","Kumar","Mehta","Joshi","Nair","Reddy",
               "Das","Gupta","Iyer","Rao","Shah","Verma","Mishra"]

for i in range(1, NUM_CUSTOMERS + 1):
    region = random.choice(REGIONS)
    city   = random.choice(CITIES[region])
    signup = random_date(2020, 2022)
    customers.append({
        "customer_id":   i,
        "first_name":    random.choice(first_names),
        "last_name":     random.choice(last_names),
        "email":         f"customer{i}@email.com",
        "region":        region,
        "city":          city,
        "signup_date":   signup.strftime("%Y-%m-%d"),
        "age_group":     random.choice(["18-25","26-35","36-45","46-55","55+"]),
        "loyalty_tier":  random.choice(["Bronze","Silver","Gold","Platinum"]),
    })

with open(os.path.join(BASE_DIR, "customers.csv"), "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=customers[0].keys())
    writer.writeheader()
    writer.writerows(customers)
print(f"✅  customers.csv  → {NUM_CUSTOMERS} rows")


# ── 2. products.csv ──────────────────────────────────────────────────────────
with open(os.path.join(BASE_DIR, "products.csv"), "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=["product_id","product_name","category","unit_price","supplier"])
    writer.writeheader()
    for pid, name, cat, price in PRODUCTS:
        writer.writerow({
            "product_id":   pid,
            "product_name": name,
            "category":     cat,
            "unit_price":   price,
            "supplier":     f"Supplier_{random.randint(1,10)}",
        })
print(f"✅  products.csv   → {len(PRODUCTS)} rows")


# ── 3. orders.csv ────────────────────────────────────────────────────────────
NUM_ORDERS = 5000
orders = []
for i in range(1, NUM_ORDERS + 1):
    customer    = random.choice(customers)
    product     = random.choice(PRODUCTS)
    qty         = random.randint(1, 5)
    unit_price  = product[3] * random.uniform(0.9, 1.1)   # slight price variance
    discount    = random.choice([0, 0, 0, 5, 10, 15, 20]) / 100
    order_date  = random_date(2022, 2024)
    ship_date   = order_date + timedelta(days=random.randint(1, 7))
    status      = random.choice(STATUSES)

    # Introduce intentional dirty data (~3%) for quality-check demo
    if random.random() < 0.03:
        unit_price = -unit_price      # negative price – bad record
    if random.random() < 0.02:
        order_date = None             # missing date

    orders.append({
        "order_id":       f"ORD-{i:05d}",
        "customer_id":    customer["customer_id"],
        "product_id":     product[0],
        "order_date":     order_date.strftime("%Y-%m-%d") if order_date else "",
        "ship_date":      ship_date.strftime("%Y-%m-%d"),
        "quantity":       qty,
        "unit_price":     round(unit_price, 2),
        "discount_pct":   discount,
        "order_status":   status,
        "payment_method": random.choice(["Credit Card","UPI","Net Banking","Debit Card","COD"]),
        "channel":        random.choice(["Online","In-Store","Mobile App","Partner"]),
    })

with open(os.path.join(BASE_DIR, "orders.csv"), "w", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=orders[0].keys())
    writer.writeheader()
    writer.writerows(orders)
print(f"✅  orders.csv     → {NUM_ORDERS} rows  (includes ~{int(NUM_ORDERS*0.05)} dirty records)")
print("\n🎉  Raw data generation complete → data/raw/")
