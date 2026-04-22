# 🔷 End-to-End Sales Analytics Pipeline

> **Resume Project** — Data Analytics Role  
> Covers: Azure · Databricks · PySpark · Star Schema · BI Dashboard · Data Quality · Agile

---

## 📁 Project Structure

```
sales_analytics_pipeline/
│
├── run_pipeline.py                   ← ONE command to run everything
├── requirements.txt
│
├── data/
│   ├── raw/                          ← Simulated source data (Kaggle-style)
│   │   ├── orders.csv                  5,000 orders (with intentional dirty data)
│   │   ├── customers.csv               500 customers across 5 regions
│   │   └── products.csv                15 products across 6 categories
│   │
│   ├── star_schema/                  ← Dimensional model output
│   │   ├── fact_sales.csv              Central fact table (~4,720 rows after cleaning)
│   │   ├── dim_customer.csv            Customer dimension
│   │   ├── dim_product.csv             Product dimension
│   │   ├── dim_date.csv                Date dimension (year/quarter/month/week)
│   │   └── dim_geography.csv           Geography dimension
│   │
│   └── processed/
│       ├── quality_report.json         Data quality check results
│       └── analytics_summary.json      Aggregated BI metrics
│
├── scripts/
│   ├── ingestion/
│   │   └── generate_raw_data.py      ← STEP 1: Generate / simulate raw data
│   │
│   ├── quality_checks/
│   │   └── data_quality_checks.py    ← STEP 2: Validate data (6 checks)
│   │
│   └── transformation/
│       ├── build_star_schema.py      ← STEP 3: Build star schema dimensions + fact
│       └── analytics.py              ← STEP 4: Compute KPIs & aggregations
│
├── notebooks/
│   └── pyspark_transformation.py     ← Databricks/PySpark version (Azure scale-out)
│
└── dashboard/
    ├── dashboard_template.html       ← Chart.js dashboard template
    ├── build_dashboard.py            ← STEP 5: Inject JSON → HTML
    └── sales_dashboard.html          ← FINAL: Open in browser ✅
```

---

## 🚀 How to Run (Step by Step)

### Prerequisites
- Python 3.8 or higher (no extra packages needed for Steps 1–5)
- A web browser

---

### Option A — Run Everything at Once (Recommended)

```bash
# Clone / download the project, then:
cd sales_analytics_pipeline
python run_pipeline.py
```

Then open `dashboard/sales_dashboard.html` in your browser. Done! ✅

---

### Option B — Run Each Step Individually

#### Step 1 — Generate Raw Sales Data
```bash
python scripts/ingestion/generate_raw_data.py
```
Creates `data/raw/orders.csv`, `customers.csv`, `products.csv`.  
The orders dataset includes ~5% intentionally dirty records (negative prices, missing dates) to demonstrate data quality awareness.

---

#### Step 2 — Data Quality Checks
```bash
python scripts/quality_checks/data_quality_checks.py
```
Runs 6 validation checks:
| Check | What it detects |
|-------|----------------|
| NULL fields | Missing order_date, customer_id, etc. |
| Negative prices | unit_price < 0 |
| Duplicate keys | Duplicate order_id |
| Customer duplicates | Duplicate customer_id |
| Referential integrity | Orders pointing to unknown customers/products |
| Date format | Malformed date strings |

Saves a JSON report to `data/processed/quality_report.json`.

---

#### Step 3 — Build Star Schema
```bash
python scripts/transformation/build_star_schema.py
```
Transforms cleaned raw data into a **4-table star schema**:

```
fact_sales  →  dim_customer  (customer_key)
            →  dim_product   (product_key)
            →  dim_date      (order_date_key, ship_date_key)
            →  dim_geography (geo_key)
```

Key metrics computed: `gross_revenue`, `net_revenue` (after discount), `days_to_ship`.

---

#### Step 4 — Run Analytics
```bash
python scripts/transformation/analytics.py
```
Computes and saves to `data/processed/analytics_summary.json`:
- KPIs (total revenue, avg order value, return rate, etc.)
- Monthly revenue trend
- Revenue by region / category / channel
- Top 10 products
- Churn risk analysis (customers inactive in last 12 months)

---

#### Step 5 — Build Dashboard
```bash
python dashboard/build_dashboard.py
```
Injects the analytics JSON into the HTML template and produces `dashboard/sales_dashboard.html`.

**Open this file in any browser** — no server required.

---

### Option C — PySpark / Databricks Version

For the Azure + Databricks scale-out version:

```bash
# Install PySpark locally
pip install pyspark

# Run the PySpark notebook script
python notebooks/pyspark_transformation.py
```

On **Azure Databricks**: paste the contents of `pyspark_transformation.py` into a Databricks notebook, update the file paths to use `abfss://` (Azure Data Lake Storage), and run cell by cell.

---

## 📊 Dashboard Preview

The dashboard (`sales_dashboard.html`) includes:

| Panel | Insight |
|-------|---------|
| KPI Cards | Total Revenue · Orders · Avg Order Value · Days to Ship · Return Rate |
| Monthly Trend | Line chart — revenue trajectory over 2022–2024 |
| Revenue by Region | Bar chart — North / South / East / West / Central |
| Category Breakdown | Doughnut chart — Electronics, Clothing, Sports, etc. |
| Channel Mix | Pie chart — Online / In-Store / Mobile App / Partner |
| Churn Risk | Count of customers at risk + rate % |
| Top 10 Products | Table with inline bar — ranked by net revenue |

---

## ☁️ Azure Architecture (Production)

```
[Source Data / Kaggle CSV]
        ↓
[Azure Data Lake Storage Gen2]   ← Bronze layer (raw)
        ↓
[Azure Databricks + PySpark]     ← Silver layer (cleaned + star schema)
        ↓
[Delta Lake Tables]              ← Gold layer (aggregated)
        ↓
[Power BI DirectQuery]           ← BI Dashboard
```

Replace local CSV paths in `pyspark_transformation.py` with:
```python
"abfss://container@storageaccount.dfs.core.windows.net/bronze/orders/"
```

---

## 🏷️ Resume Bullet Points (Use These!)

- *Built an end-to-end sales analytics pipeline processing 5,000+ orders using Python; applied 6 automated data quality checks achieving a 94%+ quality score*
- *Designed a dimensional star schema (4 dimensions + fact table) modelling 4,700 clean order records to support BI reporting on revenue, churn, and regional performance*
- *Developed interactive BI dashboard in HTML/Chart.js visualising monthly revenue trends, category mix, churn risk, and top-10 products across 5 regions*
- *Implemented PySpark transformation notebook on Databricks replicating the full pipeline for Azure Data Lake scale-out, including Delta Lake write and DirectQuery integration*

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Data Generation | Python (csv, random, datetime) |
| Data Quality | Python custom validation framework |
| Transformation | Python → PySpark (Databricks) |
| Data Model | Star Schema (fact + 4 dimensions) |
| Storage (local) | CSV / JSON / Parquet |
| Storage (Azure) | ADLS Gen2 + Delta Lake |
| BI Dashboard | HTML + Chart.js |
| Cloud Platform | Azure (Databricks, ADLS, Power BI) |
| Methodology | Agile — documented sprints in README |
