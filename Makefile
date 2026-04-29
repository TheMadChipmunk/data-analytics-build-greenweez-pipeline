# Makefile for Challenge 03: Build Greenweez Pipeline

BASE_URL    = https://wagon-public-datasets.s3.amazonaws.com/data-analytics/03-Data-Transformation/10-DBT-Advanced/greenweez_parquet
DATA_DIR    = greenweez_dbt/data
SHARED_DIR  = ../../dbt-shared
DB_PATH     = $(SHARED_DIR)/greenweez.duckdb

.PHONY: setup create-shared-dir download-data load-data create-symlink test help

default: test

## Full setup: create shared dir, download Parquet files, load into DuckDB, create symlink
setup: create-shared-dir download-data load-data create-symlink
	@echo "✅ Setup complete — raw schema loaded into $(DB_PATH)"
	@echo "   Symlink: greenweez_dbt/dev_database.duckdb → ../../../dbt-shared/greenweez.duckdb"

## Create shared directory for databases (at 03-Data-Transformation/ level)
create-shared-dir:
	@mkdir -p $(SHARED_DIR)

## Download the three Greenweez Parquet files
download-data:
	@echo "📥 Downloading Greenweez data..."
	@mkdir -p $(DATA_DIR)
	@echo ${DATA_DIR} >> .gitignore
	@curl -sS --fail -L -o $(DATA_DIR)/raw_gz_sales.parquet    $(BASE_URL)/raw_gz_sales.parquet
	@curl -sS --fail -L -o $(DATA_DIR)/raw_gz_product.parquet  $(BASE_URL)/raw_gz_product.parquet
	@curl -sS --fail -L -o $(DATA_DIR)/raw_gz_ship.parquet     $(BASE_URL)/raw_gz_ship.parquet
	@echo "   ✓ raw_gz_sales.parquet"
	@echo "   ✓ raw_gz_product.parquet"
	@echo "   ✓ raw_gz_ship.parquet"

## Load Parquet files into DuckDB raw schema
load-data:
	@echo "🦆 Loading data into DuckDB..."
	@python3 load_data.py "$(DB_PATH)" "$(DATA_DIR)"

## Create symlink inside greenweez_dbt/ pointing to the shared database
create-symlink:
	@rm -f greenweez_dbt/dev_database.duckdb
	@ln -s ../../../dbt-shared/greenweez.duckdb greenweez_dbt/dev_database.duckdb
	@echo "   ✓ Symlink created: greenweez_dbt/dev_database.duckdb"
test:
	PYTHONDONTWRITEBYTECODE=1 pytest -v --color=yes

help:
	@echo "Available commands:"
	@echo "  make setup          - Create shared DB, download data, load, create symlink"
	@echo "  make download-data  - Download Parquet files only"
	@echo "  make load-data      - Load Parquet files into DuckDB only"
	@echo "  make test           - Run automated tests"
