"""
Step 5 – Build the interactive dashboard HTML
Injects analytics_summary.json into the dashboard template.
Run: python dashboard/build_dashboard.py
Opens: dashboard/sales_dashboard.html  (open in any browser)
"""

import json
import os

BASE    = os.path.dirname(__file__)
DATA    = os.path.join(BASE, "..", "data", "processed", "analytics_summary.json")
TMPL    = os.path.join(BASE, "dashboard_template.html")
OUT     = os.path.join(BASE, "sales_dashboard.html")

with open(DATA, encoding="utf-8")  as f: analytics = json.load(f)
with open(TMPL, encoding="utf-8")  as f: html      = f.read()

injected = html.replace("__ANALYTICS_JSON__", json.dumps(analytics, indent=2))

with open(OUT, "w", encoding="utf-8") as f:
    f.write(injected)

print(f"✅  Dashboard built → {os.path.abspath(OUT)}")
print("🌐  Open dashboard/sales_dashboard.html in your browser!")
