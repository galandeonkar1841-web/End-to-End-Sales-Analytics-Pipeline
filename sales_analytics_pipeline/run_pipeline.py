"""
run_pipeline.py  –  ONE command to run the entire pipeline end-to-end.
Usage:
    python run_pipeline.py
"""

import subprocess
import sys
import os

BASE = os.path.dirname(os.path.abspath(__file__))

steps = [
    ("STEP 1  Generate Raw Data",
     [sys.executable, os.path.join(BASE, "scripts", "ingestion",      "generate_raw_data.py")]),
    ("STEP 2  Data Quality Checks",
     [sys.executable, os.path.join(BASE, "scripts", "quality_checks", "data_quality_checks.py")]),
    ("STEP 3  Build Star Schema",
     [sys.executable, os.path.join(BASE, "scripts", "transformation", "build_star_schema.py")]),
    ("STEP 4  Run Analytics",
     [sys.executable, os.path.join(BASE, "scripts", "transformation", "analytics.py")]),
    ("STEP 5  Build Dashboard",
     [sys.executable, os.path.join(BASE, "dashboard",                 "build_dashboard.py")]),
]

print("=" * 60)
print("  SALES ANALYTICS PIPELINE — FULL RUN")
print("=" * 60)

for name, cmd in steps:
    print(f"\n{'─'*60}\n  ▶  {name}\n{'─'*60}")
    result = subprocess.run(cmd, cwd=BASE)
    if result.returncode != 0:
        print(f"\n❌  {name} FAILED. Fix errors above and re-run.")
        sys.exit(1)

dashboard_path = os.path.join(BASE, "dashboard", "sales_dashboard.html")
print("\n" + "=" * 60)
print("  ✅  PIPELINE COMPLETE!")
print(f"\n  📊  Open your dashboard:")
print(f"      {dashboard_path}")
print("=" * 60)
