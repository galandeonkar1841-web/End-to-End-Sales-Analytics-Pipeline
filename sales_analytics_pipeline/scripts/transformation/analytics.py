"""
Step 4 – Analytics: Generate business insights from star schema
Produces: data/processed/analytics_summary.json  (feeds the dashboard)
Run: python scripts/transformation/analytics.py
"""

import csv
import os
import json
from collections import defaultdict

SCHEMA_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "star_schema")
OUT_DIR    = os.path.join(os.path.dirname(__file__), "..", "..", "data", "processed")
os.makedirs(OUT_DIR, exist_ok=True)


def load_csv(name):
    with open(os.path.join(SCHEMA_DIR, name), newline="") as f:
        return list(csv.DictReader(f))


fact    = load_csv("fact_sales.csv")
dim_cust = {r["customer_key"]: r for r in load_csv("dim_customer.csv")}
dim_prod = {r["product_key"]:  r for r in load_csv("dim_product.csv")}
dim_date = {r["date_key"]:     r for r in load_csv("dim_date.csv")}


# ── 1. Revenue by month ───────────────────────────────────────────────────────
monthly = defaultdict(float)
for row in fact:
    if row["order_status"] == "Completed":
        dk   = str(row["order_date_key"])           # YYYYMMDD
        key  = f"{dk[:4]}-{dk[4:6]}"               # YYYY-MM
        monthly[key] += float(row["net_revenue"])

revenue_by_month = [{"month": k, "revenue": round(v, 2)}
                    for k, v in sorted(monthly.items())]


# ── 2. Revenue by region ──────────────────────────────────────────────────────
regional = defaultdict(float)
for row in fact:
    if row["order_status"] == "Completed":
        cust   = dim_cust.get(row["customer_key"], {})
        region = cust.get("region", "Unknown")
        regional[region] += float(row["net_revenue"])

revenue_by_region = [{"region": k, "revenue": round(v, 2)}
                     for k, v in sorted(regional.items(), key=lambda x: -x[1])]


# ── 3. Revenue by category ────────────────────────────────────────────────────
cat_rev = defaultdict(float)
for row in fact:
    if row["order_status"] == "Completed":
        prod = dim_prod.get(row["product_key"], {})
        cat  = prod.get("category", "Unknown")
        cat_rev[cat] += float(row["net_revenue"])

revenue_by_category = [{"category": k, "revenue": round(v, 2)}
                       for k, v in sorted(cat_rev.items(), key=lambda x: -x[1])]


# ── 4. Top 10 products ────────────────────────────────────────────────────────
prod_rev = defaultdict(lambda: {"revenue": 0, "units": 0, "orders": 0})
for row in fact:
    if row["order_status"] == "Completed":
        pk = row["product_key"]
        prod_rev[pk]["revenue"] += float(row["net_revenue"])
        prod_rev[pk]["units"]   += int(row["quantity"])
        prod_rev[pk]["orders"]  += 1

top_products = sorted(
    [{"product": dim_prod.get(k, {}).get("product_name", k),
      "category": dim_prod.get(k, {}).get("category", ""),
      "revenue": round(v["revenue"], 2),
      "units_sold": v["units"]}
     for k, v in prod_rev.items()],
    key=lambda x: -x["revenue"]
)[:10]


# ── 5. Churn risk (customers with no orders in last 12 months) ────────────────
# "last 12 months" = orders in 2024
cust_last_order = {}
for row in fact:
    if row["order_status"] == "Completed":
        dk   = str(row["order_date_key"])
        year = int(dk[:4])
        cid  = row["customer_key"]
        if cid not in cust_last_order or year > cust_last_order[cid]:
            cust_last_order[cid] = year

active_2024  = {cid for cid, yr in cust_last_order.items() if yr == 2024}
all_customers = set(dim_cust.keys())
churn_risk   = all_customers - active_2024

churn_by_region = defaultdict(int)
for cid in churn_risk:
    region = dim_cust.get(cid, {}).get("region", "Unknown")
    churn_by_region[region] += 1

churn_summary = {
    "total_customers":    len(all_customers),
    "active_2024":        len(active_2024),
    "churn_risk_count":   len(churn_risk),
    "churn_rate_pct":     round(len(churn_risk) / len(all_customers) * 100, 1),
    "by_region":          dict(churn_by_region),
}


# ── 6. KPI summary ────────────────────────────────────────────────────────────
completed = [r for r in fact if r["order_status"] == "Completed"]
total_rev  = sum(float(r["net_revenue"]) for r in completed)
total_ord  = len(completed)
avg_order  = total_rev / total_ord if total_ord else 0
avg_ship   = sum(int(r["days_to_ship"]) for r in completed) / len(completed) if completed else 0

kpis = {
    "total_net_revenue":   round(total_rev, 2),
    "total_orders":        total_ord,
    "avg_order_value":     round(avg_order, 2),
    "avg_days_to_ship":    round(avg_ship, 1),
    "return_rate_pct":     round(
        len([r for r in fact if r["order_status"] == "Returned"]) / len(fact) * 100, 1),
    "cancellation_rate_pct": round(
        len([r for r in fact if r["order_status"] == "Cancelled"]) / len(fact) * 100, 1),
}

# ── 7. Channel mix ────────────────────────────────────────────────────────────
channel_mix = defaultdict(float)
for row in completed:
    channel_mix[row["channel"]] += float(row["net_revenue"])

channel_mix = [{"channel": k, "revenue": round(v, 2)}
               for k, v in sorted(channel_mix.items(), key=lambda x: -x[1])]


# ── Save ──────────────────────────────────────────────────────────────────────
summary = {
    "kpis":                kpis,
    "revenue_by_month":    revenue_by_month,
    "revenue_by_region":   revenue_by_region,
    "revenue_by_category": revenue_by_category,
    "top_products":        top_products,
    "churn_summary":       churn_summary,
    "channel_mix":         channel_mix,
}

out_path = os.path.join(OUT_DIR, "analytics_summary.json")
with open(out_path, "w") as f:
    json.dump(summary, f, indent=2)

print("=" * 55)
print("  ANALYTICS SUMMARY")
print("=" * 55)
print(f"\n📊  KPIs")
for k, v in kpis.items():
    print(f"    {k:<28} {v:>12}")

print(f"\n🏆  Top 3 Products by Revenue")
for p in top_products[:3]:
    print(f"    {p['product']:<25}  ₹{p['revenue']:>12,.2f}")

print(f"\n🌍  Revenue by Region")
for r in revenue_by_region:
    bar = "█" * int(r["revenue"] / 15000)
    print(f"    {r['region']:<10} {bar} ₹{r['revenue']:,.0f}")

print(f"\n⚠️   Churn Risk: {churn_summary['churn_rate_pct']}% of customers "
      f"({churn_summary['churn_risk_count']} customers at risk)")

print(f"\n📄  Full analytics saved → data/processed/analytics_summary.json")
