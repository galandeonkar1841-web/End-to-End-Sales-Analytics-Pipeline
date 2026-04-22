"""
Step 2 – Data Quality Checks (pipeline governance)
Validates raw CSVs and produces a quality report.
Run: python scripts/quality_checks/data_quality_checks.py
"""

import csv
import os
import json
from datetime import datetime

RAW_DIR    = os.path.join(os.path.dirname(__file__), "..", "..", "data", "raw")
REPORT_DIR = os.path.join(os.path.dirname(__file__), "..", "..", "data", "processed")
os.makedirs(REPORT_DIR, exist_ok=True)


def load_csv(filename):
    path = os.path.join(RAW_DIR, filename)
    with open(path, newline="") as f:
        return list(csv.DictReader(f))


def check_nulls(rows, required_fields):
    issues = []
    for i, row in enumerate(rows, 1):
        for field in required_fields:
            if not row.get(field, "").strip():
                issues.append({"row": i, "field": field, "issue": "NULL / empty value"})
    return issues


def check_negative_prices(rows):
    issues = []
    for i, row in enumerate(rows, 1):
        try:
            if float(row["unit_price"]) < 0:
                issues.append({"row": i, "order_id": row["order_id"],
                                "issue": f"Negative unit_price: {row['unit_price']}"})
        except (ValueError, KeyError):
            pass
    return issues


def check_duplicates(rows, key_field):
    seen, dupes = set(), []
    for i, row in enumerate(rows, 1):
        val = row.get(key_field, "")
        if val in seen:
            dupes.append({"row": i, key_field: val, "issue": "Duplicate key"})
        seen.add(val)
    return dupes


def check_referential_integrity(orders, customers, products):
    cust_ids = {r["customer_id"] for r in customers}
    prod_ids = {r["product_id"]  for r in products}
    issues   = []
    for i, row in enumerate(orders, 1):
        if row["customer_id"] not in cust_ids:
            issues.append({"row": i, "order_id": row["order_id"],
                           "issue": f"Unknown customer_id: {row['customer_id']}"})
        if row["product_id"] not in prod_ids:
            issues.append({"row": i, "order_id": row["order_id"],
                           "issue": f"Unknown product_id: {row['product_id']}"})
    return issues


def check_date_format(rows, date_field, fmt="%Y-%m-%d"):
    issues = []
    for i, row in enumerate(rows, 1):
        val = row.get(date_field, "")
        if val:
            try:
                datetime.strptime(val, fmt)
            except ValueError:
                issues.append({"row": i, "field": date_field,
                                "issue": f"Bad date format: '{val}'"})
    return issues


# ── Run all checks ────────────────────────────────────────────────────────────
print("=" * 60)
print("  DATA QUALITY REPORT")
print(f"  Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
print("=" * 60)

orders    = load_csv("orders.csv")
customers = load_csv("customers.csv")
products  = load_csv("products.csv")

report = {"generated_at": datetime.now().isoformat(), "checks": []}

checks = [
    ("Orders – NULL required fields",
     check_nulls(orders, ["order_id", "customer_id", "product_id", "order_date"])),

    ("Orders – Negative unit price",
     check_negative_prices(orders)),

    ("Orders – Duplicate order_id",
     check_duplicates(orders, "order_id")),

    ("Customers – Duplicate customer_id",
     check_duplicates(customers, "customer_id")),

    ("Orders – Referential integrity",
     check_referential_integrity(orders, customers, products)),

    ("Orders – Bad order_date format",
     check_date_format(orders, "order_date")),
]

total_issues = 0
for check_name, issues in checks:
    status = "❌ FAIL" if issues else "✅ PASS"
    print(f"\n{status}  {check_name}")
    if issues:
        print(f"        {len(issues)} issue(s) found")
        for issue in issues[:3]:          # show first 3
            print(f"        → {issue}")
        if len(issues) > 3:
            print(f"        ... and {len(issues)-3} more")
    total_issues += len(issues)
    report["checks"].append({"name": check_name, "issues_found": len(issues),
                              "sample": issues[:5]})

print("\n" + "=" * 60)
print(f"  TOTAL ISSUES FOUND: {total_issues}")
print(f"  TOTAL ORDERS:       {len(orders)}")
print(f"  DATA QUALITY SCORE: {round((1 - total_issues/len(orders))*100, 1)}%")
print("=" * 60)

# Save JSON report
report_path = os.path.join(REPORT_DIR, "quality_report.json")
with open(report_path, "w") as f:
    json.dump(report, f, indent=2)
print(f"\n📄  Full report saved → data/processed/quality_report.json")
