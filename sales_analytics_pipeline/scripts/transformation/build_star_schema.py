"""
Step 3 – Transform Raw Data → Star Schema (dimensional modelling)
Produces:
  data/star_schema/dim_customer.csv
  data/star_schema/dim_product.csv
  data/star_schema/dim_date.csv
  data/star_schema/dim_geography.csv
  data/star_schema/fact_sales.csv

Run: python scripts/transformation/build_star_schema.py
"""

import csv
import os
from datetime import datetime

RAW_DIR    = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")
SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "star_schema")
os.makedirs(SCHEMA_DIR, exist_ok=True)


# ── helpers ───────────────────────────────────────────────────────────────────
def load_csv(path):
    with open(path, newline="") as f:
        return list(csv.DictReader(f))

def write_csv(rows, path):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)

def get_quarter(month):
    return (month - 1) // 3 + 1


# ── load raw ──────────────────────────────────────────────────────────────────
raw_orders    = load_csv(os.path.join(RAW_DIR, "orders.csv"))
raw_customers = load_csv(os.path.join(RAW_DIR, "customers.csv"))
raw_products  = load_csv(os.path.join(RAW_DIR, "products.csv"))

# ── CLEAN: drop records with missing / negative values ───────────────────────
clean_orders = []
skipped = 0
for row in raw_orders:
    if not row["order_date"]:
        skipped += 1; continue
    try:
        price = float(row["unit_price"])
        qty   = int(row["quantity"])
        if price <= 0 or qty <= 0:
            skipped += 1; continue
    except ValueError:
        skipped += 1; continue
    clean_orders.append(row)

print(f"🧹  Cleaned orders: {len(clean_orders)} kept, {skipped} dropped")


# ── DIM CUSTOMER ──────────────────────────────────────────────────────────────
dim_customer = []
for c in raw_customers:
    dim_customer.append({
        "customer_key":  c["customer_id"],      # surrogate key = natural key here
        "customer_id":   c["customer_id"],
        "full_name":     f"{c['first_name']} {c['last_name']}",
        "email":         c["email"],
        "age_group":     c["age_group"],
        "loyalty_tier":  c["loyalty_tier"],
        "signup_date":   c["signup_date"],
        "region":        c["region"],
        "city":          c["city"],
    })

write_csv(dim_customer, os.path.join(SCHEMA_DIR, "dim_customer.csv"))
print(f"✅  dim_customer   → {len(dim_customer)} rows")


# ── DIM PRODUCT ───────────────────────────────────────────────────────────────
dim_product = []
for p in raw_products:
    dim_product.append({
        "product_key":   p["product_id"],
        "product_id":    p["product_id"],
        "product_name":  p["product_name"],
        "category":      p["category"],
        "list_price":    p["unit_price"],
        "supplier":      p["supplier"],
    })

write_csv(dim_product, os.path.join(SCHEMA_DIR, "dim_product.csv"))
print(f"✅  dim_product    → {len(dim_product)} rows")


# ── DIM DATE ──────────────────────────────────────────────────────────────────
date_set = set()
for row in clean_orders:
    date_set.add(row["order_date"])
    date_set.add(row["ship_date"])

dim_date = []
for date_str in sorted(date_set):
    if not date_str:
        continue
    dt = datetime.strptime(date_str, "%Y-%m-%d")
    dim_date.append({
        "date_key":       int(dt.strftime("%Y%m%d")),  # e.g. 20230415
        "full_date":      date_str,
        "year":           dt.year,
        "quarter":        get_quarter(dt.month),
        "month":          dt.month,
        "month_name":     dt.strftime("%B"),
        "week_of_year":   dt.isocalendar()[1],
        "day_of_week":    dt.weekday() + 1,            # 1=Mon … 7=Sun
        "day_name":       dt.strftime("%A"),
        "is_weekend":     1 if dt.weekday() >= 5 else 0,
    })

write_csv(dim_date, os.path.join(SCHEMA_DIR, "dim_date.csv"))
print(f"✅  dim_date       → {len(dim_date)} rows")


# ── DIM GEOGRAPHY ─────────────────────────────────────────────────────────────
geo_set  = {}
for c in raw_customers:
    key = (c["city"], c["region"])
    if key not in geo_set:
        geo_set[key] = len(geo_set) + 1

dim_geo = [{"geo_key": v, "city": k[0], "region": k[1], "country": "India"}
           for k, v in geo_set.items()]

write_csv(dim_geo, os.path.join(SCHEMA_DIR, "dim_geography.csv"))
print(f"✅  dim_geography  → {len(dim_geo)} rows")


# ── FACT SALES ────────────────────────────────────────────────────────────────
# Build lookup maps
cust_geo = {c["customer_id"]: (c["city"], c["region"]) for c in raw_customers}
geo_key  = {(c["city"], c["region"]): v for k, v in {} .items()
            for c in []} or {(r["city"], r["region"]): r["geo_key"] for r in dim_geo}

fact_sales = []
for i, row in enumerate(clean_orders, 1):
    unit_price = float(row["unit_price"])
    qty        = int(row["quantity"])
    discount   = float(row["discount_pct"])
    gross_rev  = round(unit_price * qty, 2)
    net_rev    = round(gross_rev * (1 - discount), 2)

    order_dt   = datetime.strptime(row["order_date"], "%Y-%m-%d")
    ship_dt    = datetime.strptime(row["ship_date"],  "%Y-%m-%d")
    days_ship  = (ship_dt - order_dt).days

    city, region = cust_geo.get(row["customer_id"], ("Unknown", "Unknown"))
    g_key = geo_key.get((city, region), 0)

    fact_sales.append({
        "fact_id":          i,
        "order_id":         row["order_id"],
        "customer_key":     row["customer_id"],
        "product_key":      row["product_id"],
        "order_date_key":   int(order_dt.strftime("%Y%m%d")),
        "ship_date_key":    int(ship_dt.strftime("%Y%m%d")),
        "geo_key":          g_key,
        "quantity":         qty,
        "unit_price":       unit_price,
        "discount_pct":     discount,
        "gross_revenue":    gross_rev,
        "net_revenue":      net_rev,
        "order_status":     row["order_status"],
        "payment_method":   row["payment_method"],
        "channel":          row["channel"],
        "days_to_ship":     days_ship,
    })

write_csv(fact_sales, os.path.join(SCHEMA_DIR, "fact_sales.csv"))
print(f"✅  fact_sales     → {len(fact_sales)} rows")

print("\n🎉  Star schema build complete → data/star_schema/")
print("\nStar Schema diagram:")
print("""
         ┌──────────────────┐
         │  dim_date        │
         │  (date_key)      │
         └────────┬─────────┘
                  │
  ┌───────────────┼───────────────────┐
  │               │                   │
┌─┴──────────┐  ┌─▼──────────────┐  ┌┴──────────────┐
│dim_customer│  │  fact_sales    │  │  dim_product  │
│(cust_key)  │──│  (fact_id)     │──│  (prod_key)   │
└────────────┘  │  net_revenue   │  └───────────────┘
                │  quantity      │
                │  discount      │
                └───────┬────────┘
                        │
               ┌────────┴─────────┐
               │  dim_geography   │
               │  (geo_key)       │
               └──────────────────┘
""")
