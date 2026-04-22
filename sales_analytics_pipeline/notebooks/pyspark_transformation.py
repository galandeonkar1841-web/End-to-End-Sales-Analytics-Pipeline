# ============================================================
# Databricks / PySpark Notebook — Sales Analytics Pipeline
# File: notebooks/pyspark_transformation.py
#
# PURPOSE: This notebook shows how the SAME transformation
#          logic runs on Databricks with PySpark for scale.
#          Run locally with: pip install pyspark
#          On Databricks: paste cells into a notebook.
# ============================================================

# ── PRE-CHECK ── Java availability ───────────────────────────────────────────
import subprocess, sys
try:
    result = subprocess.run(["java", "-version"], capture_output=True)
    if result.returncode != 0:
        raise FileNotFoundError
except FileNotFoundError:
    print("=" * 60)
    print("  ⚠️  JAVA NOT FOUND — PySpark requires Java 11 or 17")
    print("=" * 60)
    print("\n  Fix (Windows):")
    print("  1. Download Java 17 from: https://adoptium.net")
    print("  2. Run the installer")
    print("  3. Restart your terminal / PowerShell")
    print("  4. Verify:  java -version")
    print("\n  NOTE: This script is the AZURE DATABRICKS version.")
    print("  Steps 1-5 (run_pipeline.py) work WITHOUT Java.")
    print("  This notebook is only needed when running on Databricks.\n")
    sys.exit(0)

# ── CELL 1 ── Imports & Spark session ────────────────────────────────────────
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StructType, StructField, StringType, DoubleType, IntegerType
import os

spark = SparkSession.builder \
    .appName("SalesAnalyticsPipeline") \
    .config("spark.sql.legacy.timeParserPolicy", "LEGACY") \
    .getOrCreate()

spark.sparkContext.setLogLevel("WARN")
print("✅  Spark session started:", spark.version)

# ── CELL 2 ── Ingest raw CSVs from Azure Data Lake (or local) ─────────────────
BASE = os.path.join(os.path.dirname(__file__), "..", "data")
RAW  = os.path.join(BASE, "raw")

# On Azure: replace paths with  "abfss://container@storage.dfs.core.windows.net/raw/"
orders_df    = spark.read.option("header", True).option("inferSchema", True).csv(os.path.join(RAW, "orders.csv"))
customers_df = spark.read.option("header", True).option("inferSchema", True).csv(os.path.join(RAW, "customers.csv"))
products_df  = spark.read.option("header", True).option("inferSchema", True).csv(os.path.join(RAW, "products.csv"))

print(f"Orders: {orders_df.count():,} rows")
print(f"Customers: {customers_df.count():,} rows")
print(f"Products: {products_df.count():,} rows")

# ── CELL 3 ── Data Quality Checks (PySpark) ───────────────────────────────────
print("\n── DATA QUALITY CHECKS ──")

# 3a. Null checks
null_orders = orders_df.filter(
    F.col("order_date").isNull() |
    F.col("order_id").isNull()   |
    F.col("customer_id").isNull()
).count()
print(f"  Null/missing order records : {null_orders}")

# 3b. Negative price check
bad_price = orders_df.filter(F.col("unit_price") < 0).count()
print(f"  Negative unit_price records: {bad_price}")

# 3c. Duplicate order IDs
dup_orders = orders_df.groupBy("order_id").count().filter(F.col("count") > 1).count()
print(f"  Duplicate order_id records : {dup_orders}")

# ── CELL 4 ── Clean & Transform ───────────────────────────────────────────────
clean_orders = orders_df \
    .filter(F.col("order_date").isNotNull()) \
    .filter(F.col("unit_price").cast("double") > 0) \
    .withColumn("order_date", F.to_date("order_date", "yyyy-MM-dd")) \
    .withColumn("ship_date",  F.to_date("ship_date",  "yyyy-MM-dd")) \
    .withColumn("gross_revenue", F.round(
        F.col("unit_price").cast("double") * F.col("quantity").cast("int"), 2)) \
    .withColumn("net_revenue", F.round(
        F.col("gross_revenue") * (1 - F.col("discount_pct").cast("double")), 2)) \
    .withColumn("days_to_ship",
        F.datediff(F.col("ship_date"), F.col("order_date")))

print(f"\nClean orders: {clean_orders.count():,}")

# ── CELL 5 ── Build Star Schema Dimensions ────────────────────────────────────

# dim_date
date_df = clean_orders.select(
    F.col("order_date").alias("full_date")
).union(
    clean_orders.select(F.col("ship_date").alias("full_date"))
).distinct().filter(F.col("full_date").isNotNull()) \
 .withColumn("date_key",      F.date_format("full_date", "yyyyMMdd").cast("int")) \
 .withColumn("year",          F.year("full_date")) \
 .withColumn("quarter",       F.quarter("full_date")) \
 .withColumn("month",         F.month("full_date")) \
 .withColumn("month_name",    F.date_format("full_date", "MMMM")) \
 .withColumn("week_of_year",  F.weekofyear("full_date")) \
 .withColumn("day_of_week",   F.dayofweek("full_date")) \
 .withColumn("day_name",      F.date_format("full_date", "EEEE")) \
 .withColumn("is_weekend",    (F.dayofweek("full_date").isin([1, 7])).cast("int"))

dim_date = date_df
print(f"dim_date      : {dim_date.count():,} rows")

# dim_customer (from customers CSV + geography split)
dim_customer = customers_df.withColumn("customer_key", F.col("customer_id").cast("string")) \
    .withColumn("full_name", F.concat_ws(" ", "first_name", "last_name")) \
    .select("customer_key","customer_id","full_name","email","age_group",
            "loyalty_tier","signup_date","region","city")
print(f"dim_customer  : {dim_customer.count():,} rows")

# dim_product
dim_product = products_df \
    .withColumnRenamed("product_id", "product_key") \
    .select("product_key","product_name","category","unit_price","supplier")
print(f"dim_product   : {dim_product.count():,} rows")

# ── CELL 6 ── Build Fact Table ────────────────────────────────────────────────
fact_sales = clean_orders \
    .withColumn("fact_id",        F.monotonically_increasing_id()) \
    .withColumn("customer_key",   F.col("customer_id").cast("string")) \
    .withColumn("product_key",    F.col("product_id").cast("string")) \
    .withColumn("order_date_key", F.date_format("order_date","yyyyMMdd").cast("int")) \
    .withColumn("ship_date_key",  F.date_format("ship_date", "yyyyMMdd").cast("int")) \
    .select("fact_id","order_id","customer_key","product_key",
            "order_date_key","ship_date_key","quantity","unit_price",
            "discount_pct","gross_revenue","net_revenue",
            "order_status","payment_method","channel","days_to_ship")

print(f"fact_sales    : {fact_sales.count():,} rows")

# ── CELL 7 ── Business Intelligence Aggregations ──────────────────────────────
print("\n── BI AGGREGATIONS ──")

# Revenue by region
rev_region = fact_sales \
    .filter(F.col("order_status") == "Completed") \
    .join(dim_customer, "customer_key") \
    .groupBy("region") \
    .agg(F.round(F.sum("net_revenue"), 2).alias("net_revenue"),
         F.count("order_id").alias("orders")) \
    .orderBy(F.desc("net_revenue"))

print("\nRevenue by Region:")
rev_region.show()

# Monthly trend
monthly = fact_sales \
    .filter(F.col("order_status") == "Completed") \
    .withColumn("month", F.date_format("order_date", "yyyy-MM")) \
    .groupBy("month") \
    .agg(F.round(F.sum("net_revenue"), 2).alias("net_revenue")) \
    .orderBy("month")

print("Monthly Revenue (last 6):")
monthly.orderBy(F.desc("month")).limit(6).show()

# ── CELL 8 ── Churn Risk Analysis ─────────────────────────────────────────────
latest_order = fact_sales \
    .filter(F.col("order_status") == "Completed") \
    .groupBy("customer_key") \
    .agg(F.max("order_date_key").alias("last_order_key"))

# Customers with no order in 2024 = churn risk
churn_risk = latest_order.filter(F.col("last_order_key") < 20240101)
print(f"\nChurn risk customers: {churn_risk.count():,}")

# ── CELL 9 ── Save to Delta/Parquet (Azure Data Lake) ─────────────────────────
# On Databricks/Azure, replace path with:
# "abfss://container@storage.dfs.core.windows.net/gold/fact_sales"
OUT_DIR = os.path.join(BASE, "star_schema", "spark_output")
os.makedirs(OUT_DIR, exist_ok=True)

fact_sales.write.mode("overwrite").parquet(os.path.join(OUT_DIR, "fact_sales.parquet"))
dim_customer.write.mode("overwrite").parquet(os.path.join(OUT_DIR, "dim_customer.parquet"))
dim_product.write.mode("overwrite").parquet(os.path.join(OUT_DIR, "dim_product.parquet"))
dim_date.write.mode("overwrite").parquet(os.path.join(OUT_DIR, "dim_date.parquet"))

print("\n✅  All tables written to Parquet (Gold layer)")
print("    → On Azure Databricks, register as Delta Lake tables for Power BI DirectQuery")

spark.stop()
print("\n🎉  PySpark pipeline complete!")
