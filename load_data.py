#!/usr/bin/env python3
"""Load Greenweez Parquet files into DuckDB raw schema."""
import sys
import duckdb

db_path = sys.argv[1]
data_dir = sys.argv[2]

con = duckdb.connect(db_path)
con.execute("CREATE SCHEMA IF NOT EXISTS raw")
con.execute(
    f"CREATE OR REPLACE TABLE raw.raw_gz_sales AS "
    f"SELECT * FROM read_parquet('{data_dir}/raw_gz_sales.parquet')"
)
con.execute(
    f"CREATE OR REPLACE TABLE raw.raw_gz_product AS "
    f"SELECT * FROM read_parquet('{data_dir}/raw_gz_product.parquet')"
)
con.execute(
    f"CREATE OR REPLACE TABLE raw.raw_gz_ship AS "
    f"SELECT * FROM read_parquet('{data_dir}/raw_gz_ship.parquet')"
)
result = con.execute(
    "SELECT 'raw_gz_sales', COUNT(*) FROM raw.raw_gz_sales "
    "UNION ALL "
    "SELECT 'raw_gz_product', COUNT(*) FROM raw.raw_gz_product "
    "UNION ALL "
    "SELECT 'raw_gz_ship', COUNT(*) FROM raw.raw_gz_ship"
).fetchall()
for name, count in result:
    print(f"   ✓ {name}: {count:,} rows")
con.close()
