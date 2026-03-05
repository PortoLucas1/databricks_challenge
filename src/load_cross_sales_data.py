"""
Ingest cross-sales CSV files into Unity Catalog Delta tables.
Run as a Databricks job with parameters: catalog_name, schema_name.
Reads from Unity Catalog volume main.cross_sales.cross_sales_data (upload CSVs there first)
or from bundle data/ path if running in a context where that path is available.
"""
import os
import sys
from pathlib import Path

def get_data_path():
    """Resolve path to data: prefer volume, then bundle-relative path."""
    volume_path = os.environ.get("CROSS_SALES_VOLUME_PATH")  # e.g. /Volumes/main/cross_sales/cross_sales_data
    if volume_path:
        return Path(volume_path)
    # Bundle root: this script lives in src/, so parent is bundle root
    bundle_root = Path(__file__).resolve().parent.parent
    return bundle_root / "data"


def main():
    if len(sys.argv) < 3:
        print("Usage: load_cross_sales_data.py <catalog_name> <schema_name>")
        sys.exit(1)
    catalog_name = sys.argv[1]
    schema_name = sys.argv[2]

    from pyspark.sql import SparkSession

    spark = SparkSession.builder.getOrCreate()
    data_dir = get_data_path()

    # Try Unity Catalog volume first (main.cross_sales.cross_sales_data)
    volume_path = f"/Volumes/{catalog_name}/{schema_name}/cross_sales_data"
    tables_config = [
        ("customers.csv", "customers"),
        ("products.csv", "products"),
        ("customer_subscriptions.csv", "customer_subscriptions"),
        ("customer_attributes.csv", "customer_attributes"),
        ("product_recommendations.csv", "product_recommendations"),
    ]

    for csv_name, table_name in tables_config:
        # Prefer volume (Databricks workspace can read /Volumes/...)
        path_str = f"{volume_path}/{csv_name}"
        try:
            df = spark.read.option("header", "true").option("inferSchema", "true").csv(path_str)
        except Exception:
            # Fallback to local/bundle path
            csv_path = data_dir / csv_name
            if not csv_path.exists():
                print(f"Warning: {path_str} and {csv_path} not found, skipping {table_name}")
                continue
            path_str = f"file://{csv_path}"
            df = spark.read.option("header", "true").option("inferSchema", "true").csv(path_str)
        full_name = f"{catalog_name}.{schema_name}.{table_name}"
        df.write.format("delta").mode("overwrite").saveAsTable(full_name)
        print(f"Written {full_name}")

    print("Ingest complete.")


if __name__ == "__main__":
    main()
